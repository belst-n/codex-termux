# Codex CLI on Termux

The Linux ARM64 build of Codex uses a resolver that expects `/etc/resolv.conf`. Termux keeps that file in `$PREFIX/etc/`, so Codex can fail to resolve API hosts even when other Termux programs have working internet access.

`launcher.py` starts a local HTTP CONNECT proxy using Python's Android DNS resolution, supplies the Termux CA bundle, and runs the official standalone Codex binary with `--no-daemon`. Tested with ARM64 Android 15 and Codex CLI 0.175.0.

## Install

Run in Termux:

```sh
pkg install python curl git ca-certificates
curl -fsSL https://chatgpt.com/codex/install.sh -o codex-install.sh
sh codex-install.sh
git clone https://github.com/belst-n/codex-termux.git
cd codex-termux
mkdir -p ~/.local/bin
install -m 755 launcher.py ~/.local/bin/codex-termux
export PATH="$HOME/.local/bin:$PATH"
```

The [official installer](https://github.com/openai/codex) must install the standalone binary under `~/.codex/packages/standalone/current/bin/codex`. Skip the installer if that binary is already present.

## Usage

Start Codex from the regular Termux shell:

```sh
codex-termux
```

Sign in when prompted. For device-code authentication, run `codex-termux login --device-auth`.

To use the shorter command in Bash, add the following to `~/.bashrc`:

```sh
export PATH="$HOME/.local/bin:$PATH"
alias codex=codex-termux
```

The Linux sandbox used by Codex can fail on Android. If that happens, launch with:

```sh
codex-termux --sandbox danger-full-access
```

This gives Codex the permissions of the Termux app. Approval settings are controlled separately.

If local ADB or Shizuku's `rish` is configured, Codex can also run commands such as `adb shell id` and `rish -c id` from its Termux session.

## How it works

The proxy listens on an ephemeral loopback port for the lifetime of the CLI. Python resolves hostnames through Android and relays the TCP connection. TLS runs between Codex and the remote server. The `--no-daemon` option keeps the app server within the CLI session, avoiding the daemon control socket error on Android.

No root or PRoot is required.

## Remove

Delete `~/.local/bin/codex-termux` and remove the optional alias from `~/.bashrc`. The official Codex installation and its configuration stay in place.
