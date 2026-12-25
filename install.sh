#!/bin/sh
# Install Bloodwork from this source checkout (Linux; macOS works the same way without the desktop entry).
#
#   ./install.sh                 Python environment + dependencies, the `bloodwork` command, a desktop entry
#   ./install.sh --check         change nothing: check what is there and say what an install would do
#   ./install.sh --venv DIR      use (or create) the Python environment in DIR (default: ./.venv)
#   ./install.sh --with-tests    also install pytest (to run ide/tests)
#   ./install.sh --no-desktop    no menu entry / icons
#   ./install.sh --with-android  also the Android SDK pieces (platform-tools, build-tools, platform, NDK, emulator,
#                                an x86_64 system image) via sdkmanager, and the "Bloodwork_Phone" emulator (AVD)
#   ./install.sh --uninstall     remove the command, the desktop entry and the icons (not the checkout or venv)
#
# Needs: Python 3.11 or newer with venv and pip; the Blood toolchain (https://github.com/anomalyco/blood) to build
# apps. Optional: gdb 14+ (debugging), the Android SDK + NDK and a JDK (Android builds).
set -eu

here=$(cd "$(dirname "$0")" && pwd)
check=0; tests=0; android=0; desktop=1; uninstall=0; venv_given=0
venv="${BLOODWORK_VENV:-$here/.venv}"
while [ $# -gt 0 ]; do
    case "$1" in
        --check|--dry-run) check=1 ;;
        --venv) shift; venv="${1:?--venv needs a folder}"; venv_given=1 ;;
        --venv=*) venv="${1#--venv=}"; venv_given=1 ;;
        --with-tests) tests=1 ;;
        --no-desktop) desktop=0 ;;
        --with-android) android=1 ;;
        --uninstall) uninstall=1 ;;
        -h|--help) sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) echo "install.sh: unknown option $1 (try --help)" >&2; exit 2 ;;
    esac
    shift
done

conf_env="${XDG_CONFIG_HOME:-$HOME/.config}/bloodwork/env"
if [ "$venv_given" = 0 ] && [ -z "${BLOODWORK_VENV:-}" ] && [ -f "$conf_env" ]; then   # the one an earlier install named
    v=$(sh -c '. "$1" >/dev/null 2>&1; echo "${BLOODWORK_VENV:-}"' sh "$conf_env")
    [ -n "$v" ] && venv="$v"
fi
case "$venv" in /*) ;; *) venv="$(pwd)/$venv" ;; esac
bin_dir="$HOME/.local/bin"
data_dir="${XDG_DATA_HOME:-$HOME/.local/share}"
conf_dir="${XDG_CONFIG_HOME:-$HOME/.config}/bloodwork"
problems=0
ok()   { printf '  [ok]   %s\n' "$*"; }
info() { printf '  [..]   %s\n' "$*"; }
warn() { printf '  [!!]   %s\n' "$*"; }
bad()  { printf '  [XX]   %s\n' "$*"; problems=$((problems + 1)); }
step() { printf '\n%s\n' "$*"; }
# run CMD…: do it, or with --check only say it
run() { if [ "$check" = 1 ]; then printf '  would: %s\n' "$*"; else "$@"; fi; }

# ----------------------------------------------------------------------------------------------- uninstall
if [ "$uninstall" = 1 ]; then
    step "Removing Bloodwork's command and desktop entry"
    for f in "$bin_dir/bloodwork" "$data_dir/applications/bloodwork.desktop"; do
        if [ -e "$f" ] || [ -L "$f" ]; then run rm -f "$f"; ok "removed $f"; fi
    done
    for s in 16 32 48 64 128 256; do
        f="$data_dir/icons/hicolor/${s}x${s}/apps/bloodwork.png"
        if [ -e "$f" ]; then run rm -f "$f"; fi
    done
    command -v update-desktop-database >/dev/null 2>&1 && run update-desktop-database "$data_dir/applications" || true
    echo
    echo "Left in place (delete them yourself if you want): this checkout ($here),"
    echo "the Python environment ($venv) and your settings ($conf_dir)."
    exit 0
fi

[ "$check" = 1 ] && echo "Checking only (--check): nothing is changed."
echo "Bloodwork checkout: $here"

# ----------------------------------------------------------------------------------------------- Python
step "1. Python 3.11 or newer"
py=""
for cand in python3.13 python3.12 python3.11 python3; do
    p=$(command -v "$cand" 2>/dev/null) || continue
    if "$p" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then py=$p; break; fi
done
if [ -z "$py" ]; then
    bad "no python3 >= 3.11 found. Install it (Debian/Ubuntu: sudo apt install python3 python3-venv python3-pip;"
    echo "         Fedora: sudo dnf install python3; macOS: brew install python@3.13) and run install.sh again."
    exit 1
fi
ok "$("$py" --version 2>&1) at $py"
if ! "$py" -c 'import venv, ensurepip' 2>/dev/null && [ ! -x "$venv/bin/python" ]; then
    bad "Python's venv module is missing (Debian/Ubuntu: sudo apt install python3-venv)"
    exit 1
fi

# ----------------------------------------------------------------------------------------------- venv + deps
step "2. Python environment and dependencies (requirements.txt)"
if [ -x "$venv/bin/python" ]; then
    ok "environment: $venv ($("$venv/bin/python" --version 2>&1))"
else
    info "environment: $venv (new)"
    run "$py" -m venv "$venv"
fi
reqs="$here/requirements.txt"
[ "$tests" = 1 ] && reqs="$here/requirements-test.txt"
if [ -x "$venv/bin/python" ]; then
    # which pinned packages are missing or at another version
    missing=$("$venv/bin/python" - "$reqs" <<'PY'
import re, sys
from importlib.metadata import PackageNotFoundError, version
def reqs(path):
    for line in open(path, encoding="utf-8"):
        line = line.split("#", 1)[0].strip()
        if line.startswith("-r "):
            yield from reqs(__import__("os").path.join(__import__("os").path.dirname(path), line[3:].strip()))
        elif line:
            yield line
for r in reqs(sys.argv[1]):
    name, _, want = r.partition("==")
    try:
        have = version(name)
    except PackageNotFoundError:
        print(f"{name} (not installed)")
        continue
    if want and have != want:
        print(f"{name} {have} (wants {want})")
PY
)
    if [ -z "$missing" ]; then
        ok "every pinned package is installed at its version"
    else
        echo "$missing" | sed 's/^/  [..]   needs: /'
    fi
else
    missing="all"
fi
if [ -n "$missing" ]; then
    run "$venv/bin/python" -m pip install --upgrade pip
    run "$venv/bin/python" -m pip install -r "$reqs"
fi
if [ "$check" = 0 ] || [ -x "$venv/bin/python" ]; then
    if [ "$check" = 1 ] && [ -n "$missing" ]; then
        info "the IDE import check runs after the install"
    elif PYTHONPATH="$here/ide/src" QT_QPA_PLATFORM=offscreen "$venv/bin/python" -c \
            'import qtpy, spyder, tomlkit, PIL, pygments; import bloodwork_ide.launcher' 2>/dev/null; then
        ok "the IDE's modules import"
    else
        bad "the IDE's modules do not import in $venv (see: PYTHONPATH=$here/ide/src $venv/bin/python -c 'import bloodwork_ide.launcher')"
        echo "         Qt needs some system libraries; on Debian/Ubuntu: sudo apt install libxcb-xinerama0 libxkbcommon-x11-0 libxcb-cursor0 libgl1"
    fi
fi

# ----------------------------------------------------------------------------------------------- Blood
step "3. The Blood toolchain"
blood="${BLOOD:-}"
[ -z "$blood" ] && [ -f "$conf_dir/env" ] && blood=$(sh -c '. "$1" >/dev/null 2>&1; echo "${BLOOD:-}"' sh "$conf_dir/env")
[ -z "$blood" ] && blood=$(command -v blood 2>/dev/null || true)
[ -z "$blood" ] && [ -x "$HOME/.blood/bin/blood" ] && blood="$HOME/.blood/bin/blood"
if [ -n "$blood" ] && [ -x "$blood" ]; then
    ok "blood: $blood"
else
    warn "blood not found (not on PATH, no BLOOD variable). The IDE opens and designs forms without it, but"
    echo "         building and running apps needs it. Install a release from https://github.com/anomalyco/blood/releases"
    echo "         (unpack it and put the folder with 'blood' on PATH, or set BLOOD=/path/to/blood in $conf_dir/env)."
fi
if [ "$(uname -s)" = Linux ] && [ -r /proc/cpuinfo ] && ! grep -qw avx2 /proc/cpuinfo; then
    if [ -n "$blood" ] && grep -q qemu "$blood" 2>/dev/null; then
        ok "this CPU has no AVX2; $blood runs the compiler under QEMU"
    else
    warn "this CPU has no AVX2: Blood's release compiler needs it. Run it under QEMU with a wrapper script, e.g."
    echo "           #!/bin/sh"
    echo "           export BLOOD_CPU=\"\${BLOOD_CPU:-generic}\"     # the programs it builds then run natively"
    echo "           exec qemu-x86_64 -cpu max /path/to/blood-release/blood \"\$@\""
    echo "         (Debian/Ubuntu: sudo apt install qemu-user) and set BLOOD to that script in $conf_dir/env."
    fi
fi
info "Blood's ui package draws with wgpu-native: see Bloodcell's docs, Linux (bloodcell/site/content/linux.md). If"
echo "         your C compiler needs a wrapper for it, set BLOOD_CC in $conf_dir/env."

# ----------------------------------------------------------------------------------------------- Bloodcell
step "4. Bloodcell (the UI toolkit the apps are built on)"
cell="${BLOODCELL_HOME:-}"
if [ -z "$cell" ]; then
    for d in bloodcell Bloodcell; do
        if [ -f "$here/../$d/package.blood" ]; then cell=$(cd "$here/../$d" && pwd); break; fi
    done
fi
if [ -n "$cell" ] && [ -f "$cell/package.blood" ]; then
    ok "Bloodcell: $cell"
else
    warn "Bloodcell not found next to this checkout. Clone it beside it (../bloodcell) or set BLOODCELL_HOME;"
    echo "         projects depend on it by path, so both must sit in one Blood workspace (see the docs: Install)."
fi
parent=$(cd "$here/.." && pwd)
if [ -f "$parent/workspace.blood" ]; then
    ok "Blood workspace: $parent/workspace.blood"
else
    info "no workspace.blood in $parent: projects build against Bloodcell by path only inside one workspace."
    echo "         Put this in $parent/workspace.blood (folder names as yours are), then run 'blood pkg lock' there:"
    echo "           Workspace {"
    echo "               members: [\"bloodcell\", \"bloodcell/tui\", \"bloodcell/third_party/batatui\", \"$(basename "$here")/projects/*\"]"
    echo "           }"
fi

# ----------------------------------------------------------------------------------------------- optional
step "5. Optional tools"
if command -v gdb >/dev/null 2>&1; then
    v=$(gdb --version | head -1 | sed 's/.* \([0-9][0-9]*\)\.[0-9.]*.*/\1/')
    if [ "${v:-0}" -ge 14 ] 2>/dev/null; then ok "gdb $v (breakpoints and stepping)"; else warn "gdb $v: debugging needs gdb 14 or newer"; fi
else
    info "no gdb: F9 runs without the debugger (Debian/Ubuntu: sudo apt install gdb)"
fi
# ----------------------------------------------------------------------------------------------- Android
# The versions Bloodcell's APK build uses (bloodcell/tools/android/build-apk.sh) and the emulator Bloodwork's
# "Android emulator" target starts.
android_pkgs="platform-tools build-tools;35.0.1 platforms;android-35 ndk;28.2.13676358 emulator system-images;android-34;default;x86_64"
avd_name="${BLOODWORK_AVD:-Bloodwork_Phone}"
step "6. Android (phone and emulator builds)$( [ "$android" = 1 ] && echo ': --with-android' )"
sdk="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}"
[ -z "$sdk" ] && [ -f "$conf_dir/env" ] && sdk=$(sh -c '. "$1" >/dev/null 2>&1; echo "${ANDROID_HOME:-}"' sh "$conf_dir/env")
[ -z "$sdk" ] && sdk="$HOME/Android/Sdk"
sdkm="$sdk/cmdline-tools/latest/bin/sdkmanager"
avdm="$sdk/cmdline-tools/latest/bin/avdmanager"
# pkg_dir "a;b;c" -> the folder sdkmanager installs it to
pkg_dir() { printf '%s/%s' "$sdk" "$(printf '%s' "$1" | tr ';' '/')"; }
if [ -d "$sdk" ]; then ok "Android SDK: $sdk"; else info "no Android SDK at $sdk (set ANDROID_HOME to use another folder)"; fi
if [ -x "$sdkm" ]; then ok "sdkmanager: $sdkm"; else
    info "no Android command-line tools ($sdkm). Get \"Command line tools only\" from"
    echo "         https://developer.android.com/studio#command-line-tools-only and unpack it so that"
    echo "         $sdk/cmdline-tools/latest/bin/sdkmanager exists (about 150 MB), then run install.sh --with-android again."
fi
need=""
for p in $android_pkgs; do
    if [ -d "$(pkg_dir "$p")" ]; then ok "$p"; else info "$p: not installed"; need="$need $p"; fi
done
command -v javac >/dev/null 2>&1 && ok "JDK: $(command -v javac)" || info "Android builds need a JDK (javac), 17 or newer (Debian/Ubuntu: sudo apt install openjdk-21-jdk-headless)"
if [ -e /dev/kvm ]; then
    if [ -r /dev/kvm ] && [ -w /dev/kvm ]; then ok "/dev/kvm usable (the emulator runs at full speed)"
    else warn "/dev/kvm is not usable by $(id -un): add yourself to the kvm group (sudo adduser $(id -un) kvm) and log in again"; fi
else
    info "no /dev/kvm: the emulator needs hardware virtualisation (enable VT-x/AMD-V in the firmware)"
fi
avd_found=0
for d in "${ANDROID_AVD_HOME:-}" "$HOME/.android/avd" "${ANDROID_USER_HOME:-$HOME/.android}/avd"; do
    [ -n "$d" ] && [ -f "$d/$avd_name.ini" ] && avd_found=1
done
if [ "$avd_found" = 1 ]; then ok "emulator: $avd_name (Run > target \"Android emulator\")"
else info "no emulator \"$avd_name\" yet (install.sh --with-android creates it)"; fi
if [ "$android" = 1 ]; then
    if [ ! -x "$sdkm" ]; then
        bad "--with-android needs sdkmanager (see above)"
    else
        if [ -n "$need" ]; then
            # the person installing reads and accepts the licences themselves: never piped `yes`
            echo "  sdkmanager asks you to accept the Android SDK licences (read them; answer y to each):"
            # shellcheck disable=SC2086
            run "$sdkm" --sdk_root="$sdk" --licenses
            # shellcheck disable=SC2086
            run "$sdkm" --sdk_root="$sdk" $need
        fi
        if [ "$avd_found" = 0 ]; then
            # "no" answers avdmanager's "custom hardware profile?" question (not a licence)
            if [ "$check" = 1 ]; then
                printf '  would: %s create avd -n %s -k "system-images;android-34;default;x86_64" -d pixel_7\n' "$avdm" "$avd_name"
            else
                echo no | ANDROID_HOME="$sdk" "$avdm" create avd -n "$avd_name" -k "system-images;android-34;default;x86_64" -d pixel_7 \
                    ${BLOODWORK_AVD_DIR:+-p "$BLOODWORK_AVD_DIR/$avd_name.avd"} >/dev/null 2>&1 || true
                cfg=$(sed -n 's/^path=//p' "${ANDROID_AVD_HOME:-$HOME/.android/avd}/$avd_name.ini" 2>/dev/null)/config.ini
                if [ -f "$cfg" ]; then
                    sed -i 's/^hw.gpu.enabled=no/hw.gpu.enabled=yes/; s/^hw.keyboard=no/hw.keyboard=yes/' "$cfg"
                    grep -q '^hw.keyboard=' "$cfg" || echo hw.keyboard=yes >> "$cfg"
                    ok "emulator: $avd_name (Pixel 7 size, Android 14, x86_64)"
                else
                    bad "avdmanager could not create $avd_name"
                fi
            fi
        fi
        if [ -f "$conf_dir/env" ] && grep -q '^ANDROID_HOME=' "$conf_dir/env"; then
            ok "$conf_dir/env names the SDK"
        elif [ "$check" = 1 ]; then
            printf '  would: add ANDROID_HOME=%s and ANDROID_NDK_HOME to %s\n' "$sdk" "$conf_dir/env"
        else
            mkdir -p "$conf_dir"
            printf 'ANDROID_HOME="%s"\nANDROID_NDK_HOME="%s/ndk/28.2.13676358"\nexport ANDROID_HOME ANDROID_NDK_HOME\n' "$sdk" "$sdk" >> "$conf_dir/env"
        fi
    fi
elif [ -n "$need" ] || [ "$avd_found" = 0 ]; then
    info "install.sh --with-android installs the missing pieces and the emulator"
fi

# ----------------------------------------------------------------------------------------------- command + desktop
step "7. The bloodwork command and the desktop entry"
run mkdir -p "$bin_dir"
if [ "$(readlink -f "$bin_dir/bloodwork" 2>/dev/null)" = "$here/run-bloodwork.sh" ]; then
    ok "$bin_dir/bloodwork -> run-bloodwork.sh"
else
    run ln -sf "$here/run-bloodwork.sh" "$bin_dir/bloodwork"
fi
case ":$PATH:" in *":$bin_dir:"*) ;; *) info "add $bin_dir to PATH to type 'bloodwork' in a terminal" ;; esac
# the agent tools: AI agents started in a project run `bloodwork <tool>` beside the environment's Python
if [ -x "$venv/bin/bloodwork" ] && grep -q run-bloodwork.sh "$venv/bin/bloodwork" 2>/dev/null; then
    ok "$venv/bin/bloodwork (agent tools)"
elif [ "$check" = 1 ]; then
    printf '  would: write %s (runs run-bloodwork.sh)\n' "$venv/bin/bloodwork"
elif [ -d "$venv/bin" ]; then
    printf '#!/bin/sh\nexec "%s" "$@"\n' "$here/run-bloodwork.sh" > "$venv/bin/bloodwork"
    chmod +x "$venv/bin/bloodwork"
fi
if [ "$venv" != "$here/.venv" ]; then
    if [ -f "$conf_dir/env" ] && grep -q "^BLOODWORK_VENV=" "$conf_dir/env"; then
        ok "$conf_dir/env names the environment"
    elif [ "$check" = 1 ]; then
        printf '  would: add BLOODWORK_VENV=%s to %s\n' "$venv" "$conf_dir/env"
    else
        mkdir -p "$conf_dir"
        printf 'BLOODWORK_VENV="%s"\n' "$venv" >> "$conf_dir/env"
    fi
fi
if [ "$desktop" = 1 ] && [ "$(uname -s)" = Linux ]; then
    entry="$data_dir/applications/bloodwork.desktop"
    for s in 16 32 48 64 128 256; do
        run mkdir -p "$data_dir/icons/hicolor/${s}x${s}/apps"
        run cp "$here/ide/src/bloodwork_ide/assets/bloodwork-$s.png" "$data_dir/icons/hicolor/${s}x${s}/apps/bloodwork.png"
    done
    text="[Desktop Entry]
Type=Application
Name=Bloodwork
GenericName=Blood IDE
Comment=Visual IDE for the Blood language: design forms, write Blood, run on desktop, phone and web
Exec=\"$here/run-bloodwork.sh\" %F
Icon=bloodwork
Terminal=false
Categories=Development;IDE;
Keywords=Blood;IDE;RAD;forms;
StartupWMClass=Bloodwork"
    if [ -f "$entry" ] && [ "$(cat "$entry")" = "$text" ]; then
        ok "desktop entry: $entry"
    elif [ "$check" = 1 ]; then
        printf '  would: write %s (Exec: %s)\n' "$entry" "$here/run-bloodwork.sh"
    else
        mkdir -p "$(dirname "$entry")"
        printf '%s\n' "$text" > "$entry"
        command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$data_dir/applications" || true
        ok "desktop entry: $entry"
    fi
fi

echo
if [ "$check" = 1 ]; then
    echo "Check done ($problems problem(s)). Run ./install.sh without --check to install."
else
    echo "Done. Start it with: bloodwork   (or $here/run-bloodwork.sh, or from your desktop's menu)"
fi
[ "$problems" = 0 ]
