#!/bin/bash
set -eu
umask 077
resources=$(cd "$(dirname "$0")" && pwd)
root="$HOME/Library/Application Support/Relay Legacy RU"
profile="$root/4game-ru"
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
runner="$profile/prefix/drive_c/Program Files (x86)/4Game/4game_cis/4Game CIS.exe"
if [[ ! -f "$runner" ]]; then
    if [[ $# -gt 0 ]]; then set -- --installer "$1"; fi
    /usr/bin/python3 "$resources/regional.py" setup 4game-ru --prebuilt-dir "$root/runtime" --data "$root" "$@"
    export LINEAGE_DATA_DIR="$profile"
    exec /usr/bin/python3 "$resources/run_stock_launcher.py" --finish-setup
fi
exec /usr/bin/python3 "$resources/regional.py" run 4game-ru --data "$root"
