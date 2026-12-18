#!/usr/bin/env bash
# Install Eclipse jdtls outside Mason and put a `jdtls` command on PATH.
#
#   install_jdtls.sh [VERSION]      e.g. install_jdtls.sh v1.64.0   (default: 1.64.0)
#
# Why not Mason: Mason's registry builds the download URL from a fixed snapshot timestamp,
# and Eclipse deletes old snapshots, so the Mason install 404s. Milestone builds stay up.
#
# What it does (safe to re-run; it exits early when the version is already installed):
#   1. finds a JDK new enough to run jdtls (1.64.0 needs Java 25: its bundles require
#      JavaSE 25, though its launcher only checks for 21)
#   2. downloads the milestone build, checks its SHA-256, extracts it to $JDTLS_ROOT/jdtls-<version>
#   3. writes $BIN_DIR/jdtls, a wrapper that runs that build on that JDK, leaving your
#      own JAVA_HOME (and your projects' JDKs) untouched
#
# Settings (environment variables):
#   JDTLS_ROOT      where builds go           (default: ~/App)
#   BIN_DIR         where the wrapper goes    (default: ~/.local/bin)
#   JDTLS_MIN_JAVA  lowest JDK major to use   (default: 25)
#   JDTLS_JAVA_HOME use this JDK, skip the search

set -euo pipefail

# Set once by init_config, read-only afterwards. JDTLS_ROOT and BIN_DIR are set there too,
# but not cleared here: they may come from the environment.
VERSION=""       # e.g. 1.64.0 (no leading "v")
MIN_JAVA=""      # lowest JDK major version to run jdtls on
INSTALL_DIR=""   # $JDTLS_ROOT/jdtls-$VERSION
WRAPPER=""       # $BIN_DIR/jdtls
BASE_URL=""      # Eclipse milestone folder for $VERSION
TMP_DIR=""       # download folder, removed on exit


# --- Helpers ---------------------------------------------------------------------

log() { printf '[install_jdtls] %s\n' "$*" >&2; }
die() { log "ERROR: $*"; exit 1; }

cleanup() {
    if [[ -n "$TMP_DIR" ]]; then
        rm -rf "$TMP_DIR"
    fi
}


# --- Setup -----------------------------------------------------------------------

# init_config [VERSION]: set the globals from the argument and the environment.
init_config() {
    local version="${1:-1.64.0}"

    VERSION="${version#v}"
    JDTLS_ROOT="${JDTLS_ROOT:-$HOME/App}"
    BIN_DIR="${BIN_DIR:-$HOME/.local/bin}"
    MIN_JAVA="${JDTLS_MIN_JAVA:-25}"
    INSTALL_DIR="$JDTLS_ROOT/jdtls-$VERSION"
    WRAPPER="$BIN_DIR/jdtls"
    BASE_URL="https://download.eclipse.org/jdtls/milestones/$VERSION"

    readonly VERSION JDTLS_ROOT BIN_DIR MIN_JAVA INSTALL_DIR WRAPPER BASE_URL
}

# acquire_lock: allow one install at a time (e.g. two Neovim windows opened together).
# The lock is held by file descriptor 9 until the script exits.
acquire_lock() {
    mkdir -p "$JDTLS_ROOT" "$BIN_DIR"
    exec 9>"$JDTLS_ROOT/.jdtls-install.lock"
    flock -n 9 || die "another jdtls install is running"
}

# is_installed: true when this version is extracted and the wrapper points at it.
is_installed() {
    [[ -x "$INSTALL_DIR/bin/jdtls" && -x "$WRAPPER" ]] && grep -qF "$INSTALL_DIR/" "$WRAPPER"
}

check_dependencies() {
    local cmd
    for cmd in curl tar sha256sum python3 flock; do
        command -v "$cmd" >/dev/null || die "'$cmd' is required"
    done
}


# --- 1. JDK ----------------------------------------------------------------------

# java_major JAVA_BIN: print the major version of a java binary (e.g. 25).
java_major() {
    "$1" -version 2>&1 | sed -nE '1s/.*version "([0-9]+).*/\1/p'
}

# find_java_home: print the newest JDK home with major >= MIN_JAVA; fail if none.
# JDTLS_JAVA_HOME, when set, is used as is.
find_java_home() {
    if [[ -n "${JDTLS_JAVA_HOME:-}" ]]; then
        printf '%s\n' "${JDTLS_JAVA_HOME%/}"
        return 0
    fi

    local best="" best_major=0 home major
    for home in "${JAVA_HOME:-}" /usr/lib/jvm/* /opt/java/* "$HOME"/.sdkman/candidates/java/*; do
        # Skip symlinked homes: /usr/lib/jvm lists most JDKs twice.
        [[ -n "$home" && -x "$home/bin/java" && ! -L "$home" ]] || continue
        major="$(java_major "$home/bin/java")"
        [[ -n "$major" ]] || continue
        if (( major >= MIN_JAVA && major > best_major )); then
            best="${home%/}"
            best_major="$major"
        fi
    done

    [[ -n "$best" ]] || return 1
    printf '%s\n' "$best"
}


# --- 2. Download, verify, extract --------------------------------------------------

# fetch CURL_ARGS...: curl which gives up on a server that does not answer (20 s), or sends
# under 1000 bytes/s for a minute. Without these the script would wait forever, holding the lock.
fetch() {
    curl -fsSL --connect-timeout 20 --speed-limit 1000 --speed-time 60 "$@"
}

# find_tarball: print the file name of the $VERSION milestone build; fail if none.
find_tarball() {
    local name
    name="$(fetch "$BASE_URL/" \
        | grep -oE "jdt-language-server-${VERSION//./\\.}-[0-9]+\.tar\.gz" \
        | sort -u | tail -1)" || true
    [[ -n "$name" ]] || return 1
    printf '%s\n' "$name"
}

# download_verified TARBALL DEST_DIR: download the build and its .sha256 into DEST_DIR
# and check they match.
download_verified() {
    local tarball="$1" dest="$2" expected actual

    log "downloading $tarball"
    fetch "$BASE_URL/$tarball" -o "$dest/$tarball"
    fetch "$BASE_URL/$tarball.sha256" -o "$dest/$tarball.sha256"

    expected="$(cut -d' ' -f1 "$dest/$tarball.sha256")"
    actual="$(sha256sum "$dest/$tarball" | cut -d' ' -f1)"
    [[ -n "$expected" && "$expected" == "$actual" ]] \
        || die "checksum mismatch for $tarball (expected $expected, got $actual)"
    log "checksum OK"
}

# extract_build ARCHIVE: extract into INSTALL_DIR. Extracts next to it first, then swaps
# it in, so a failed run never leaves half a build.
extract_build() {
    local archive="$1" stage="$INSTALL_DIR.partial"

    rm -rf "$stage"
    mkdir -p "$stage"
    tar -xzf "$archive" -C "$stage"
    [[ -x "$stage/bin/jdtls" ]] || die "archive has no bin/jdtls"

    rm -rf "$INSTALL_DIR"
    mv "$stage" "$INSTALL_DIR"
}


# --- 3. Wrapper ------------------------------------------------------------------

# write_wrapper JAVA_HOME: write $WRAPPER, which runs the build on that JDK.
write_wrapper() {
    local java_home="$1" major
    major="$(java_major "$java_home/bin/java")"

    rm -f "$WRAPPER"   # may be a symlink from an older setup
    cat > "$WRAPPER" <<EOF
#!/usr/bin/env bash
# Generated by ~/.config/nvim/scripts/install_jdtls.sh: runs jdtls $VERSION on Java $major.
# Only jdtls itself uses this JDK; your shell's JAVA_HOME and project JDKs are untouched.
JAVA_HOME="$java_home" exec "$INSTALL_DIR/bin/jdtls" "\$@"
EOF
    chmod +x "$WRAPPER"
}


# --- Main ------------------------------------------------------------------------

main() {
    local java_home tarball

    init_config "$@"
    check_dependencies # before the lock, which itself needs flock
    acquire_lock

    if is_installed; then
        log "jdtls $VERSION is already installed ($INSTALL_DIR)"
        return 0
    fi

    java_home="$(find_java_home)" \
        || die "no JDK >= $MIN_JAVA found. Install one (e.g. sudo apt install openjdk-25-jdk-headless) or set JDTLS_JAVA_HOME"
    log "using JDK $(java_major "$java_home/bin/java") at $java_home"

    log "looking up jdtls $VERSION at $BASE_URL/"
    tarball="$(find_tarball)" || die "no jdtls $VERSION milestone build found at $BASE_URL/"

    TMP_DIR="$(mktemp -d)"
    trap cleanup EXIT

    download_verified "$tarball" "$TMP_DIR"
    extract_build "$TMP_DIR/$tarball"
    write_wrapper "$java_home"

    log "installed jdtls $VERSION: $WRAPPER -> $INSTALL_DIR"
}

main "$@"
