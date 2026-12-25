#!/bin/sh
# Start Bloodwork, the visual IDE for Blood.
#   ./run-bloodwork.sh [PROJECT_DIR | FILE]      the IDE (first run: the Ledgerline app)
#   ./run-bloodwork.sh <tool> …                  the agent tools without the IDE (index, form, check, mcp…)
# Settings for this machine (toolchain paths, another venv) go in ~/.config/bloodwork/env, a shell file read
# first: BLOODWORK_VENV, BLOOD, BLOOD_CC, BLOOD_SRC, BLOODCELL_HOME, BLOODWORK_PROJECTS (see install.sh).
here=$(dirname "$(readlink -f "$0" 2>/dev/null || echo "$0")")
here=$(cd "$here" && pwd)
conf="${XDG_CONFIG_HOME:-$HOME/.config}/bloodwork"
# shellcheck disable=SC1091
[ -f "$conf/env" ] && . "$conf/env"
venv="${BLOODWORK_VENV:-$here/.venv}"
if [ ! -x "$venv/bin/python" ]; then
    echo "bloodwork: no Python environment at $venv; run $here/install.sh first" >&2
    exit 1
fi
export PYTHONPATH="$here/ide/src${PYTHONPATH:+:$PYTHONPATH}"
if [ $# -eq 0 ] && [ ! -d "$conf/config" ]; then
    set -- "${BLOODCELL_HOME:-$here/../bloodcell}/apps/ledgerline"   # the first start opens a real app; later ones reopen the last project
fi
exec "$venv/bin/python" -m bloodwork_ide.launcher "$@"
