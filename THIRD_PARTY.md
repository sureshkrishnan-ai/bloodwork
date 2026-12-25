# Third-party code and credits

Bloodwork is MIT licensed (see `LICENSE`). The full list of the Python packages an install pulls in, with
their licences, is in `ide/src/bloodwork_ide/assets/THIRD_PARTY_LICENSES.txt` (also in the IDE under
Help › About › Third-party licenses).

## Built on

| What | Licence | Notes |
|---|---|---|
| [Spyder](https://www.spyder-ide.org/) 6 (editor, panes, plugins, LSP client) | MIT | installed from PyPI; Bloodwork is a set of Spyder plugins and patches |
| [PyQt5](https://www.riverbankcomputing.com/software/pyqt/) and PyQtWebEngine | GPL-3.0 or commercial (Riverbank Computing) | installed from PyPI, not included here. Spyder 6 runs on PyQt5; if you redistribute Bloodwork bundled together with PyQt5, that bundle falls under PyQt5's licence terms |
| Qt 5 (through the PyQt5-Qt5 wheels) | LGPL-3.0 | installed from PyPI, not included here |
| [Bloodcell](https://github.com/sureshkrishnan-ai/bloodcell), the UI toolkit Bloodwork's forms build on | MIT | a separate repository, checked out beside this one |
| [batatui](https://github.com/orhun/batatui) (terminal widgets of TUI apps, shipped inside Bloodcell) | MIT | |
| [Blood](https://github.com/anomalyco/blood), the language and compiler (`blood`) | MIT | installed separately |
| GNU gdb (optional debugger, run as a DAP server) | GPL-3.0-or-later | installed separately, run as a separate program |

## Included files

| What | Where | Licence |
|---|---|---|
| [Lucide](https://lucide.dev) glyphs (the Component Palette's icons) | `ide/src/bloodwork_ide/assets/palette_blood/`, `palette_tui/`, `site/assets/icons/` | ISC, Copyright (c) Lucide Contributors |
| IBM Plex Sans | `ide/src/bloodwork_ide/assets/fonts/` (licence text `IBMPlexSans-OFL.txt` beside it) | SIL Open Font License 1.1 |
