#!/data/data/com.termux/files/usr/bin/python
import os
import select
import signal
import socket
import socketserver
import subprocess
import sys
import threading
from pathlib import Path


class Tunnel(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.settimeout(15)
        try:
            data = b""
            while b"\r\n\r\n" not in data and len(data) < 16384:
                chunk = self.request.recv(4096)
                if not chunk:
                    return
                data += chunk
            header, separator, pending = data.partition(b"\r\n\r\n")
            if not separator or len(header) > 16384:
                return
            method, target, _ = header.split(b"\r\n", 1)[0].decode("ascii").split()
            if method != "CONNECT":
                raise ValueError("CONNECT required")
            host, port = target.rsplit(":", 1)
            upstream = socket.create_connection((host.strip("[]"), int(port)), timeout=15)
        except (OSError, ValueError):
            try:
                self.request.sendall(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n")
            except OSError:
                pass
            return

        with upstream:
            try:
                self.request.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
                if pending:
                    upstream.sendall(pending)
                self.request.settimeout(None)
                upstream.settimeout(None)
                sockets = (self.request, upstream)
                while True:
                    ready, _, _ = select.select(sockets, [], [], 60)
                    for source in ready:
                        chunk = source.recv(65536)
                        if not chunk:
                            return
                        destination = upstream if source is self.request else self.request
                        destination.sendall(chunk)
            except OSError:
                return


class Proxy(socketserver.ThreadingTCPServer):
    daemon_threads = True


def main():
    codex_home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    binary = codex_home / "packages/standalone/current/bin/codex"
    if not binary.is_file():
        print(f"Codex binary not found: {binary}", file=sys.stderr)
        return 1

    cert = os.path.join(os.environ["PREFIX"], "etc/tls/cert.pem")
    env = os.environ.copy()
    env.setdefault("SSL_CERT_FILE", cert)
    env.setdefault("CODEX_CA_CERTIFICATE", cert)
    with Proxy(("127.0.0.1", 0), Tunnel) as proxy:
        threading.Thread(target=proxy.serve_forever, daemon=True).start()
        address = f"http://127.0.0.1:{proxy.server_address[1]}"
        for name in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy"):
            env[name] = address
        env["NO_PROXY"] = env["no_proxy"] = "localhost,127.0.0.1,::1"
        signal.signal(signal.SIGINT, lambda *_: None)
        try:
            # The shared app-server daemon fails to create its control socket on Android.
            args = sys.argv[1:]
            if "--no-daemon" not in args:
                args = ["--no-daemon", *args]
            result = subprocess.call([binary, *args], env=env)
        finally:
            proxy.shutdown()
        return result if result >= 0 else 128 - result


if __name__ == "__main__":
    raise SystemExit(main())
