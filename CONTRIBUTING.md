# Contributing to Bloodwork

Thank you for helping. Issues and pull requests are welcome.

- **Set up:** clone Bloodwork and [Bloodcell](https://github.com/sureshkrishnan-ai/bloodcell) side by side and run
  `./install.sh --with-tests` (see the README).
- **Before a pull request:** the IDE tests pass: `cd ide && ../.venv/bin/python -m pytest -q` (they run offscreen
  with `QT_QPA_PLATFORM=offscreen`). New controls come with a palette entry, a generator test and a docs page.
- **Style:** follow the code around you; the IDE is a set of Spyder plugins and patches in `ide/src/bloodwork_ide`.
  Generated Blood code must type-check with `blood check` in a sample project.
- **Docs:** pages are Markdown in `site/content`, listed in `site/nav.txt`, built with Bloodcell's
  `tools/site/cell_site site`; copy `site/out/` to `docs-site/` when the published docs should change.
- **Licence:** contributions are under the MIT licence of this repository; list any third-party code or art in
  `THIRD_PARTY.md`.
