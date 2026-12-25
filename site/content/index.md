# Bloodwork

**Bloodwork** is the IDE for the [Blood](https://github.com/anomalyco/blood) language. It is a RAD tool in the
classic style: you draw a form, set its properties in the Object Inspector, double-click a button and write what it
does in Blood. Press F9 and the form runs as a native window on Linux, as real views on Android, in the browser, or
as a bundle that finishes on Windows or a Mac. Terminal forms run in any terminal, also over SSH.

The controls come from [Bloodcell](../bloodcell/index.html), the Blood UI toolkit. Bloodwork's form framework is
called **Visual Blood**.

<figure class="shot"><img width="1200" height="760" src="assets/shots/ide-overview.webp" alt="Bloodwork with the calculator sample open" loading="lazy"><figcaption>Bloodwork with the calculator sample: Structure and Object Inspector on the left, the form in the middle, Projects and the Tool Palette on the right.</figcaption></figure>

## What it does

| | |
|---|---|
| **Form designer** | place controls, drag them on an 8-point grid with guides, phone-frame previews, tab order |
| **Tool Palette** | 99 Bloodcell controls on 9 pages for window forms, and 53 terminal controls on the TUI page |
| **Object Inspector** | every property with its own editor, "…" dialogs for lists, tables, trees, dates and menus; the events |
| **Code editor** | Blood highlighting, `blood lsp` (errors, hover, go to definition) and completion of `frmMain.`, `ui.`, `cell.`, `std.` |
| **Run targets** | Linux, Android, Web (WebAssembly), Windows and macOS bundles; iOS builds on a Mac |
| **Debugger** | breakpoints in your `.blood` files, step over / into / out, call stack, through gdb |
| **Samples** | calculator, component galleries, terminal apps and Bloodcell's code examples, from **File › New** |

## Start here

| Page | You learn |
|---|---|
| [Install and run](install.html) | what Bloodwork needs and how to start it |
| [A tour of Bloodwork](tour.html) | the panes, the toolbar and the menus |
| [Create a project](new-project.html) | the New Project gallery and what a project is |
| [Tutorial: a tip calculator](tutorial.html) | a small app from an empty form to a running window |
| [Tool Palette](palette.html) | every control, page by page, with pictures and properties |
| [Run targets](run-targets.html) | desktop, Android, web, Windows, macOS, iOS and the terminal |

## Two sites

These pages are about the IDE. The toolkit — its components, the `cell.Ui` API for apps written in code, TSX, the
platforms and their hosts — has its own site: **[the Bloodcell docs](../bloodcell/index.html)**.

| You want to | Read |
|---|---|
| draw a form and write handlers | these Bloodwork pages |
| write a screen in Blood code (`impl cell.App`) | [Bloodcell › Writing apps in Blood](../bloodcell/blood-api.html) |
| write components in TSX | [Bloodcell › Writing apps in TSX](../bloodcell/tsx.html) |
| know how a component looks and behaves on each platform | [Bloodcell › Components](../bloodcell/components.html) |
