#!/bin/zsh
set -e
TASK_ROOT=${0:A:h}
cd "$TASK_ROOT"
for option in "$@"; do
    if [[ "$option" == "--prepare-only" ]]; then
        exec /usr/bin/python3 "$TASK_ROOT/bootstrap_setup.py" "$@"
    fi
done
exec /usr/bin/python3 "$TASK_ROOT/setup_console.py" "$@"
