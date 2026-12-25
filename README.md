# Bloodwork

**Bloodwork** is a visual IDE for the [Blood](https://github.com/anomalyco/blood) language, in the classic RAD style:
draw a form, set its properties in the Object Inspector, double-click a button and write what it does in Blood.
Press F9 and the form runs as a native window on Linux, as real views on Android, in the browser, or as a bundle
that finishes on Windows or a Mac. Terminal forms run in any terminal, also over SSH.

The controls come from **[Bloodcell](https://github.com/sureshkrishnan-ai/bloodcell)**, the Blood UI toolkit (its own
repository). Bloodwork is built on [Spyder](https://www.spyder-ide.org/) (MIT) and Qt.

- **Documentation:** <https://sureshkrishnan-ai.github.io/bloodcell-docs/bloodwork/> (the source is in `site/`); the toolkit's docs are at
  <https://sureshkrishnan-ai.github.io/bloodcell-docs/>.

![Bloodwork with the calculator sample](site/assets/shots/ide-overview.webp)

## Install (from source)

Linux, with Python 3.11 or newer:

```sh
mkdir blood-work && cd blood-work
git clone https://github.com/sureshkrishnan-ai/bloodwork
git clone https://github.com/sureshkrishnan-ai/bloodcell         # beside it: projects use it by path
cp bloodcell/workspace.blood.example workspace.blood  # one Blood workspace holds both
blood pkg lock                                        # needs Blood 0.0.22 (see below)
cd bloodwork
./install.sh --check      # what is there, what an install would do (changes nothing)
./install.sh              # .venv + pinned dependencies, the `bloodwork` command, a desktop entry
bloodwork                 # or ./run-bloodwork.sh [project folder]
```

Bloodcell may also live elsewhere: set `BLOODCELL_HOME` (in `~/.config/bloodwork/env`, below).

`install.sh` makes a virtual environment in `.venv` (or `--venv DIR`), installs `requirements.txt`, links
`~/.local/bin/bloodwork` to `run-bloodwork.sh` and adds Bloodwork to the desktop's menu. `./install.sh --uninstall`
takes the command and the menu entry away again.

For Android, `./install.sh --with-android` installs the SDK pieces with `sdkmanager` (platform-tools, build-tools,
platform 35, NDK r28, the emulator and an x86_64 Android 14 image; you accept the SDK licences yourself) and makes
the emulator `Bloodwork_Phone`. Then the toolbar target **Android emulator** runs your app on it with F9, no phone
needed. `./install.sh --check` reports the Android pieces too.

To build and run apps you also need the **Blood toolchain**, [Blood 0.0.22](https://github.com/anomalyco/blood/releases) (`blood` on `PATH`, or `BLOOD=/path/to/blood`): see
[Install and run](site/content/install.md) for Blood, CPUs without AVX2 (QEMU), the Blood workspace, gdb, Android,
macOS and Windows.

Machine-specific settings (toolchain paths, another venv) go in `~/.config/bloodwork/env`, a shell file that
`run-bloodwork.sh` reads first:

```sh
BLOOD=/opt/blood/blood                # the Blood compiler (or a QEMU wrapper)
BLOOD_CC=/opt/wgpu-native/bin/cc      # a C compiler wrapper for Blood's ui package, if you need one
BLOODCELL_HOME=$HOME/src/bloodcell    # when Bloodcell is not beside this checkout
BLOODWORK_PROJECTS=$HOME/blood        # where File › New puts projects (default: projects/)
```

## What is here

| Folder | |
|---|---|
| `ide/` | the IDE: Python package `ide/src/bloodwork_ide`, its tests (`ide/tests`, run with `pytest` from `ide/`) |
| `projects/` | sample projects: calculator, the component gallery (every palette component), terminal (TUI) apps |
| `site/` | the documentation site (Markdown in `site/content`, built with Bloodcell's `tools/site/cell_site site`) |
| `install.sh`, `run-bloodwork.sh` | install from source; start the IDE |
| `requirements.txt` | the pinned Python dependencies |

## A project

A project is any Blood package (a folder with `package.blood`). Forms are `<form>.form` files the designer owns;
saving one writes `gen/<form>.gen.blood`. Your code goes in `<form>.blood`: handlers such as
`fn btn_ok_click(mut frmMain: MainForm)`, where the form's controls are fields. Bloodwork keeps its own builds and
IDE-only settings in the project's `.bloodwork/` folder.

## Licence

MIT (see `LICENSE`). Credits and third-party licences: [THIRD_PARTY.md](THIRD_PARTY.md) (Spyder, PyQt5/Qt, Lucide
icons, IBM Plex Sans, batatui); the full list of Python packages is in Help › About › Third-party licenses and in
`ide/src/bloodwork_ide/assets/THIRD_PARTY_LICENSES.txt`. Contributions: [CONTRIBUTING.md](CONTRIBUTING.md).

The prebuilt documentation site is in `docs-site/` and is published by GitHub Pages (`.github/workflows/pages.yml`).
