#!/bin/bash
set -eu
umask 077
resources=$(dirname "$0")
root="$HOME/Library/Application Support/Relay Legacy RU"
mkdir -p "$root"
stage=$(mktemp -d "$root/preparation.XXXXXXXX")
trap '/bin/rm -rf "$stage"' EXIT
fetch() {
    local key="$1" dest="$2" hash url actual
    hash=$(cat "$resources/$key.sha256")
    url=$(cat "$resources/$key.url")
    if [[ ! -f "$dest" ]]; then
        /usr/bin/curl --fail --location --silent --show-error --proto '=https' --proto-redir '=https' --output "$stage/download" "$url"
        actual=$(/usr/bin/shasum -a 256 "$stage/download")
        [[ "${actual%% *}" = "$hash" ]] || { echo "Downloaded $key failed SHA-256 verification." >&2; return 1; }
        mv "$stage/download" "$dest"
    else
        actual=$(/usr/bin/shasum -a 256 "$dest")
        [[ "${actual%% *}" = "$hash" ]] || { echo "Cached $key failed SHA-256 verification." >&2; return 1; }
    fi
}
wineRoot="$root/Wine Devel.app/Contents/Resources/wine"
if [[ ! -d "$root/Wine Devel.app" ]]; then
    fetch support "$root/wine.tar.xz"
    /usr/bin/tar -xf "$root/wine.tar.xz" -C "$stage"
    mv "$stage/Wine Devel.app" "$root/"
fi
wine="$wineRoot/bin/wine"
[[ -x "$wine" ]] || wine="$wineRoot/bin/wine64"
[[ -x "$wine" ]] || { echo "The upstream Wine executable is missing." >&2; exit 1; }
export PATH="$wineRoot/bin:/usr/bin:/bin" WINEPREFIX="$root/prefix" LANG=ru_RU.UTF-8 LC_ALL=ru_RU.UTF-8
runner="$WINEPREFIX/drive_c/Program Files (x86)/4Game/4game_cis/4Game CIS.exe"
if [[ -f "$runner" ]]; then
    cd "$(dirname "$runner")"
    "$wine" "$runner"
else
    fetch 4game_installer "$root/4game-Setup.exe"
    "$wine" "$root/4game-Setup.exe"
fi
