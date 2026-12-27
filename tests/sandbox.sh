#!/usr/bin/env bash
# Run a command in a throwaway HOME, so that nothing the config writes on startup or on save reaches the real one.
# Usage: tests/sandbox.sh <command> [args...]
#
# HOME is an empty tmpfs; only the repository and the installed tools are mounted back, all read-only.
# /run and /var are empty too: a read-only mount would still let a test connect to the sockets in there
# (D-Bus, the systemd user manager, gpg-agent, ...).
# There is no network. Work files belong in $HOME/work (not /tmp, which 'backupskip' excludes).
set -euo pipefail

repo="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
data="$HOME/.local/share/nvim"

args=(
    --ro-bind / /
    --dev /dev
    --proc /proc
    --unshare-net
    --unshare-pid
    --die-with-parent
    --new-session
    --tmpfs /tmp
    --tmpfs /run
    --tmpfs /var
    --symlink /run /var/run
    --tmpfs "$HOME"
    --ro-bind "$repo" "$HOME/.config/nvim"
)

# Installed tools: plugins, language servers, parsers, the CLI helpers and the nvim install itself
for path in "$data/lazy" "$data/mason" "$data/site" "$HOME/.local/bin" "$HOME/.asdf" "$HOME/.tool-versions" \
    "$HOME/App/nvim" "$HOME/App/asdf"; do
    args+=(--ro-bind-try "$path" "$path")
done

# What the Java tests start the server with: jdtls itself and the jars Maven has downloaded
for path in "$HOME"/App/jdtls-* "$HOME/.m2/repository"; do
    args+=(--ro-bind-try "$path" "$path")
done

# lua_ls writes its log into its own install folder
luals_log="$data/mason/packages/lua-language-server/libexec/log"
if [[ -d "$luals_log" ]]; then
    args+=(--tmpfs "$luals_log")
fi

args+=(
    --dir "$HOME/work"
    --dir "$HOME/work/run"
    --dir "$HOME/src"
    --chdir "$HOME/work"

    # A minimal environment: no display (so the real clipboard is out of reach) and no secrets
    --clearenv
    --setenv HOME "$HOME"
    --setenv USER "${USER:-nobody}"
    --setenv SHELL /bin/bash
    --setenv LANG C.UTF-8
    --setenv TERM xterm-256color
    --setenv PATH "$HOME/.local/bin:$HOME/.asdf/shims:$HOME/App/asdf:$HOME/App/nvim/bin:/usr/local/bin:/usr/bin:/bin"
    --setenv SOURCE_ROOT src
    --setenv XDG_RUNTIME_DIR "$HOME/work/run"
    --setenv NVIM_TEST_SANDBOX 1
)

exec bwrap "${args[@]}" "$@"
