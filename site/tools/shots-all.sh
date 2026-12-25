#!/bin/sh
# Re-takes every screenshot of the Bloodwork docs at 2x device scale (sharp on HiDPI screens), stores them lossless,
# writes their CSS sizes into the pages and rebuilds site/out.
#
#   site/tools/shots-all.sh                 everything
#   SHOT_ONLY=ide-overview,menu-file site/tools/shots-all.sh      only these IDE pictures
#   SHOT_STEPS=calculator_overview,menus                         only these steps of tools/ide_steps.py
#   SKIP_CONTROLS=1 / SKIP_IDE=1 / SKIP_RUNS=1                    leave a group as it is
#
# Needs: Xvfb, the IDE's Python (BLOODWORK_VENV, read from ~/.config/bloodwork/env), tesseract for the privacy check,
# Bloodcell next to this checkout (cell_site builds the site). Nothing touches your own Bloodwork settings: the IDE runs
# with a throw-away HOME and config folder under $SHOT_WORK.
set -u
here=$(cd "$(dirname "$0")/../.." && pwd)        # the bloodwork checkout
site="$here/site"
conf="${XDG_CONFIG_HOME:-$HOME/.config}/bloodwork"
# shellcheck disable=SC1091
[ -f "$conf/env" ] && . "$conf/env"
py="${BLOODWORK_VENV:-$here/.venv}/bin/python"
cellhome="${BLOODCELL_HOME:-$here/../bloodcell}"
work="${SHOT_WORK:-/tmp/bloodwork-shots}"
scale="${SHOT_SCALE:-2}"
raw="$work/raw"
rm -rf "$work"; mkdir -p "$raw" "$work/home/projects"

# --- 1. the Tool Palette's control drawings (no display needed) -----------------------------------------------------
if [ -z "${SKIP_CONTROLS:-}" ]; then
  env -u WAYLAND_DISPLAY QT_QPA_PLATFORM=offscreen nice "$py" "$site/tools/render_controls.py" > "$work/controls.log" 2>&1 \
    && echo "controls: $(grep -c ' [0-9]* [0-9]* [0-9]*$' "$work/controls.log") drawn" || { echo "controls FAILED"; tail "$work/controls.log"; }
fi

# --- 2. the IDE ------------------------------------------------------------------------------------------------------
if [ -z "${SKIP_IDE:-}" ]; then
  for p in calculator gallery tui-gallery tui-installer tui-mail tui-sysmon; do
    [ -d "$here/projects/$p" ] && rsync -a --exclude .bloodwork "$here/projects/$p" "$work/home/projects/"
  done
  cp -r "$site/tools/shot-projects/my-code" "$work/home/projects/"
  printf "PS1='dev@bloodwork:\\\\w\\\\$ '\nexport PS1\n" > "$work/home/.bashrc"
  d=93; while [ -e /tmp/.X$d-lock ] || [ -e /tmp/.X11-unix/X$d ]; do d=$((d+1)); done
  # a 3840x2160 screen = 1920x1080 at 2x (menus and dialogs fit)
  Xvfb :$d -screen 0 3840x2160x24 -nolisten tcp > "$work/xvfb.log" 2>&1 & xp=$!
  sleep 2
  env -u WAYLAND_DISPLAY XDG_SESSION_TYPE=x11 QT_QPA_PLATFORM=xcb GDK_BACKEND=x11 DISPLAY=:$d \
      HOME="$work/home" XDG_CONFIG_HOME="$work/home/.config" XDG_DATA_HOME="$work/home/.local/share" \
      XDG_CACHE_HOME="$work/home/.cache" BLOODWORK_CONFDIR="$work/conf" BLOODWORK_PROJECTS="$work/home/projects" \
      BLOODCELL_HOME="$cellhome" SHOT_OUT="$raw" SHOT_PROJECTS="$work/home/projects" SHOT_SCALE="$scale" \
      SHOT_ONLY="${SHOT_ONLY:-}" SHOT_STEPS="${SHOT_STEPS:-}" SHOT_OPEN="$work/home/projects/calculator" PS1='dev@bloodwork:\w\$ ' \
      HOSTNAME=bloodwork timeout 1500 nice "$py" "$site/tools/ide_shoot.py" > "$work/ide.log" 2>&1
  kill $xp 2>/dev/null; wait $xp 2>/dev/null
  grep -E '^(DONE|STEP FAILED|docks:)' "$work/steps.log"
fi

# --- 3. Bloodwork samples running on Linux (the Linux GPU host's own 2x headless render) ---------------------------------
if [ -z "${SKIP_RUNS:-}" ]; then
  # Blood's headless renderer plays a short input script (Tab, Space, arrows, typing "a") before the frame, which
  # presses the first button: Bloodcell's tools/site/shots.py still_copy runs a copy of the program with those
  # steps turned into ticks (<binary>.still beside it; the build is not changed)
  run() {   # run <binary> <name> : a frame drawn headless at 2x
    [ -x "$1" ] || { echo "runs: no $1 (build it first: Run in Bloodwork, or blood build)"; return; }
    still=$(python3 -c "import sys; sys.path.insert(0, '$cellhome/tools/site'); import shots; from pathlib import Path; print(shots.still_copy(Path('$1').resolve()))" 2>/dev/null | tail -1)
    [ -x "$still" ] || still="$1"
    ( cd "$(dirname "$1")" && env -u WAYLAND_DISPLAY -u DISPLAY BLOODCELL_DATA="$work/data-$2" timeout 120 \
        "$still" --headless-render "$raw/$2.png" --frames 90 > "$work/run-$2.log" 2>&1 ) || echo "runs: $2 failed"
  }
  run "$here/projects/gallery/.bloodwork/bin/gallery" run-vgallery
fi

# --- 3b. pictures shared with the Bloodcell docs (the same view): copied from there once Bloodcell has them at 2x ------
python3 - "$cellhome" "$site" <<'PY'
import json, shutil, sys
from pathlib import Path
cell, site = Path(sys.argv[1]) / "site", Path(sys.argv[2])
try:
    ch = json.loads((cell / "assets/hidpi.json").read_text())
except OSError:
    sys.exit(0)
f = site / "assets/hidpi.json"
h = json.loads(f.read_text()) if f.exists() else {}
for ours, theirs in (("web-gallery", "web-gallery"), ("web-counter", "web-counter"), ("run-cell_gallery", "linux-gallery"),
                     ("run-showcase", "linux-showcase")):
    for ext in (".webp", ".png"):
        k = f"assets/shots/platforms/{theirs}{ext}"
        if k in ch and (cell / k).exists():
            for e in (".webp", ".png"):
                (site / f"assets/shots/{ours}{e}").unlink(missing_ok=True)
                h.pop(f"assets/shots/{ours}{e}", None)
            shutil.copy(cell / k, site / f"assets/shots/{ours}{ext}")
            h[f"assets/shots/{ours}{ext}"] = ch[k]
            print("shared:", ours, "<-", k)
f.write_text(json.dumps(dict(sorted(h.items())), indent=1) + "\n")
PY

# --- 4. store, privacy check, sizes, site ----------------------------------------------------------------------------
"$py" "$site/tools/store_shots.py" "$raw" "$scale"
echo "privacy check (OCR of the new pictures):"
hits=0
pat="/home/|/zorin|$(id -un)|$(hostname)|@[a-z0-9-]+\\.(com|org|net|io)|claude-1000|$work"
for f in "$raw"/*.png; do
  [ -e "$f" ] || continue
  t=$(OMP_THREAD_LIMIT=1 tesseract "$f" - 2>/dev/null)
  if echo "$t" | grep -Eiq "$pat"; then
    echo "  CHECK $(basename "$f"): $(echo "$t" | grep -Eio ".{0,30}($pat).{0,30}" | head -2 | tr '\n' ' ')"
    hits=$((hits+1))
  fi
done
echo "  $hits picture(s) to check"
( cd "$here" && "$py" "$site/tools/gen_palette.py" > /dev/null ) || echo "gen_palette failed"
python3 "$site/tools/img_sizes.py"
( cd "$here" && "$cellhome/tools/site/cell_site" site > "$work/site.log" 2>&1 ) && echo "site: $site/out" || { echo "site build FAILED"; tail -3 "$work/site.log"; }
du -cb "$site"/assets/shots/* "$site"/assets/controls/* | tail -1 | awk '{printf "pictures: %.2f MB\n", $1/1048576}'
