# Install and run

Bloodwork is a Python application: a Qt IDE built on Spyder 6 and PyQt5. You install it from source. It drives the
Blood compiler (`blood`) for building, `blood lsp` for the editor and gdb for debugging.

## What it needs

| Part | Version | For |
|---|---|---|
| Python | 3.11 or newer, with `venv` and `pip` | Bloodwork itself |
| Spyder, PyQt5, PyQtWebEngine, QtPy, Pillow, tomlkit… | pinned in `requirements.txt` | installed by `install.sh` |
| Blood | 0.0.22 | building, checking and the language server |
| Bloodcell | its repository, beside Bloodwork's | the controls every form uses (package `bloodcell`, namespace `cell`) |
| wgpu-native and a C compiler | as Blood's `pkg/ui/README.md` says | linking a desktop app (Blood's `ui` package) |
| GTK 4 development files | `libgtk-4-dev` (Debian/Ubuntu) | linking a desktop app (Bloodcell's Linux host) |
| gdb | 14 or newer | the debugger (optional: without it F9 runs without debugging) |
| Android SDK, NDK and a JDK | NDK r28, JDK 17 | Android builds (optional) |

## Install on Linux

Clone Bloodwork and Bloodcell side by side, then run the installer:

```sh
git clone {{repo}}
git clone {{github}}/bloodcell
cd bloodwork
./install.sh --check      # changes nothing: checks Python, the toolchain and says what it would do
./install.sh
```

`install.sh` does seven things, each checked first and skipped when it is already done:

1. finds Python 3.11 or newer (`python3.13`, `python3.12`, `python3.11`, then `python3`);
2. makes a virtual environment in `.venv` and installs the pinned packages from `requirements.txt`;
3. looks for the Blood toolchain and says how to get it (below);
4. looks for Bloodcell beside the checkout (or `BLOODCELL_HOME`);
5. reports the optional tools: gdb;
6. reports the Android pieces (SDK packages, JDK, `/dev/kvm`, the emulator) and, with `--with-android`, installs them;
7. links `~/.local/bin/bloodwork` to `run-bloodwork.sh` and installs a desktop entry with the Bloodwork icon.

| Option | Does |
|---|---|
| `--check` | check only; print what an install would do |
| `--venv DIR` | use or make the virtual environment in `DIR` (remembered in `~/.config/bloodwork/env`) |
| `--with-tests` | also install pytest, for `ide/tests` |
| `--no-desktop` | no menu entry and no icons |
| `--with-android` | also the Android SDK pieces and the `Bloodwork_Phone` emulator (see Android, below) |
| `--uninstall` | remove the command, the desktop entry and the icons |

Qt needs a few system libraries. If the IDE does not start, install them (Debian/Ubuntu:
`sudo apt install libxcb-xinerama0 libxkbcommon-x11-0 libxcb-cursor0 libgl1`).

## The Blood toolchain

Install a Blood release from [github.com/anomalyco/blood/releases](https://github.com/anomalyco/blood/releases):
unpack it and put the folder with `blood` on `PATH`, or name it in `~/.config/bloodwork/env`:

```sh
BLOOD=/opt/blood-0.0.22/blood
```

Blood's `ui` package draws with wgpu-native: install it as Blood's `pkg/ui/README.md` describes. If your C compiler
needs a wrapper to find it, set `BLOOD_CC` to that wrapper. Built apps use `BLOOD_CPU=generic` (set for you), so
they run on any x86-64 machine.

**A CPU without AVX2.** Blood's release compiler needs AVX2. On an older CPU run it under QEMU's emulated CPU with
a small wrapper script, and point `BLOOD` at the wrapper (Debian/Ubuntu: `sudo apt install qemu-user`):

```sh
#!/bin/sh
export BLOOD_CPU="${BLOOD_CPU:-generic}"   # the programs it builds still run natively
exec qemu-x86_64 -cpu max /opt/blood-0.0.22/blood "$@"
```

A check then takes about a minute instead of seconds; the apps themselves run at full speed.

## The workspace

A Visual Blood project depends on Bloodcell by path. Blood resolves path dependencies only between members of one
workspace, so put a `workspace.blood` in the folder that holds both checkouts:

```
Workspace {
    members: ["bloodcell", "bloodcell/tui", "bloodcell/third_party/batatui", "bloodwork/projects/*"]
}
```

Bloodcell ships a fuller one with its examples and apps: `cp bloodcell/workspace.blood.example workspace.blood`.
Run `blood pkg lock` in that folder after adding a project. Without it `blood build` says the dependency "does not
resolve to a workspace member". **File › New** puts projects in Bloodwork's `projects` folder (or
`BLOODWORK_PROJECTS`), which the workspace lists as `bloodwork/projects/*`.

## Android (optional)

Android builds need the Android SDK (platform-tools, build-tools 35.0.1, platform 35), the NDK r28 and a JDK 17 or
newer; running apps without a phone needs the Android emulator too. With the SDK's
[command-line tools](https://developer.android.com/studio#command-line-tools-only) unpacked in
`$ANDROID_HOME/cmdline-tools/latest` (default `~/Android/Sdk`), one command installs the rest:

```sh
./install.sh --check --with-android   # what is there, what is missing
./install.sh --with-android
```

It:

1. runs `sdkmanager --licenses`: read the Android SDK licences and accept them yourself (the installer never answers
   for you);
2. installs what is missing of `platform-tools`, `build-tools;35.0.1`, `platforms;android-35`,
   `ndk;28.2.13676358`, `emulator` and `system-images;android-34;default;x86_64` (about 4 GB in all);
3. makes the emulator `Bloodwork_Phone` (Pixel 7 size, 1080 × 2400, Android 14, x86_64; `-p` folder:
   `BLOODWORK_AVD_DIR`);
4. writes `ANDROID_HOME` and `ANDROID_NDK_HOME` to `~/.config/bloodwork/env`.

`./install.sh --check` always lists the Android pieces, `/dev/kvm` and the emulator. Set the variables by hand if you
keep the SDK elsewhere:

```sh
ANDROID_HOME=$HOME/Android/Sdk
ANDROID_NDK_HOME=$HOME/Android/Sdk/ndk/28.2.13676358
```

Put them in `~/.config/bloodwork/env` (with `export`) or your shell's profile. Bloodwork builds the APK without
Gradle and installs it with `adb` on the phone you connect, or on the emulator (target **Android emulator**).
See [Android](android.html).

## macOS and Windows

`install.sh` works on macOS too (Python from Homebrew: `brew install python@3.13`); it skips the desktop entry, so
start Bloodwork with `./run-bloodwork.sh` or the `bloodwork` command. On Windows, make the environment by hand and
start the launcher with Python:

```bat
py -3.13 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
set PYTHONPATH=%CD%\ide\src
.venv\Scripts\python -m bloodwork_ide.launcher projects\calculator
```

On both, apps for the desktop you run on are built as bundles that finish on that machine (see
[Run targets](run-targets.html)).

## Start it

```sh
bloodwork                                # the last project (the first time: the calculator sample)
bloodwork projects/gallery               # any Blood package
bloodwork path/to/package --light        # the light theme, remembered
```

| Option | Does |
|---|---|
| `PATH` | a project folder, a `.form` file or a single file to open |
| `--light`, `--dark`, `--system-theme` | the IDE theme (remembered) |
| `--reset-layout` | puts every pane back where it started |
| `--reset` | deletes Bloodwork's settings and starts fresh |

`run-bloodwork.sh` reads `~/.config/bloodwork/env` first, a shell file for this machine's settings:

| Variable | Is |
|---|---|
| `BLOOD` | the `blood` command (else `blood` on `PATH`, then `~/.blood/bin/blood`) |
| `BLOOD_CC` | a C compiler (wrapper) for Blood's `ui` package |
| `BLOOD_SRC` | Blood's sources, for the editor's signatures of `std` (optional) |
| `BLOODCELL_HOME` | the Bloodcell checkout, when it is not beside Bloodwork's |
| `BLOODWORK_PROJECTS` | where **File › New** puts projects |
| `BLOODWORK_VENV` | the Python environment, when it is not `.venv` |

Bloodwork keeps its own settings folder, so a normal Spyder install is left alone:

| System | Settings folder |
|---|---|
| Linux | `~/.config/bloodwork` (or `$XDG_CONFIG_HOME/bloodwork`) |
| macOS | `~/Library/Application Support/Bloodwork` |
| Windows | `%APPDATA%\Bloodwork` |

## First run

<figure class="shot"><img width="1200" height="760" src="assets/shots/ide-overview.webp" alt="Bloodwork's main window" loading="lazy"><figcaption>The first window: the calculator sample.</figcaption></figure>

The first start opens the calculator sample; after that Bloodwork reopens the last project. Press F9 to build and
run it (the first build of a project takes a while: Blood compiles Bloodcell too). The status bar shows
**LSP: Blood** when the language server runs. Next: [A tour of Bloodwork](tour.html).

## Uninstall

```sh
./install.sh --uninstall          # the bloodwork command, the desktop entry, the icons
rm -rf .venv                      # the Python environment
rm -rf ~/.config/bloodwork        # your settings (theme, layout, recent projects)
```

Then delete the checkout. Your projects are untouched; each keeps its builds in its own `.bloodwork` folder.
