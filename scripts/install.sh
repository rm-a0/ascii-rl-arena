#!/usr/bin/env bash
# Install Rust, uv, Python and the packages into your home folder and this folder.
# Needs no admin rights. Needs a C compiler (`cc`): Rust uses it as its linker.
set -euo pipefail
cd "$(dirname "$0")/.."

if ! command -v cc > /dev/null; then
    echo "error: no C compiler (cc) found. Install gcc first." >&2
    exit 1
fi

# The rustup and uv installers also use wget when there is no curl. Keep wget from
# printing hundreds of lines of progress dots.
wgetrc=$(mktemp)
trap 'rm -f -- "$wgetrc"' EXIT
echo "quiet = on" > "$wgetrc"
export WGETRC="$wgetrc"

# Write the file at URL $1 to stdout. The course VM has wget but no curl.
fetch() {
    if command -v curl > /dev/null; then
        curl --proto '=https' --tlsv1.2 -LsSf "$1"
    elif command -v wget > /dev/null; then
        wget --https-only -qO- "$1"
    else
        echo "error: neither curl nor wget found." >&2
        exit 1
    fi
}

if ! command -v cargo > /dev/null; then
    # Into ~/.cargo and ~/.rustup. rust-toolchain.toml selects the version.
    fetch https://sh.rustup.rs | sh -s -- -y --profile minimal --no-modify-path
fi
export PATH="$HOME/.cargo/bin:$PATH"

if ! command -v uv > /dev/null; then
    # Into ~/.local/bin.
    fetch https://astral.sh/uv/install.sh | env UV_NO_MODIFY_PATH=1 sh
fi
export PATH="$HOME/.local/bin:$PATH"

# Python, CPU PyTorch, SB3, and the Rust env built as the module `arena`, all in .venv.
# A download can fail on a bad network. Try three times.
for try in 1 2 3; do
    uv sync && break
    if [ "$try" = 3 ]; then exit 1; fi
    echo "uv sync failed. Trying again."
    sleep 5
done
uv run python -m train.smoke

echo
echo "Installed. In each new shell, run first:"
echo "  export PATH=\"\$HOME/.cargo/bin:\$HOME/.local/bin:\$PATH\""
