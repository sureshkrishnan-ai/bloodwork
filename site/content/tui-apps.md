# Terminal (TUI) forms

A terminal form is designed like a window form, on a character grid, and runs full-screen in a terminal: a local
one, the Terminal pane, or one over SSH. Its controls are Bloodcell TUI, built on batatui (a Blood port of Ratatui,
MIT).

<figure class="shot"><img width="1200" height="760" src="assets/shots/tui-sysmon.webp" alt="A terminal form in Bloodwork" loading="lazy"><figcaption>The <code>tui-sysmon</code> sample in Bloodwork: the form is drawn as the terminal will show it.</figcaption></figure>

## Make one

**File › New › Application…** › **Terminal UI app**, or copy one of the terminal samples (`tui-gallery`,
`tui-sysmon`, `tui-mail`, `tui-installer`; each one with pictures on [Samples](samples.html)). The `.form` file says `"kind": "Tui"`; the Object Inspector shows the
Kind as **TUI form (.tui)**.

## The designer

| | Window form | Terminal form |
|---|---|---|
| grid | 8 points | one character cell: 10 × 20 pixels in the designer |
| palette | Basic … Menus | the [TUI page](palette-tui.html) only: 53 controls |
| look | Bloodcell's GPU drawing | the terminal's cells, in the form's theme (dark or light) |
| form events | `on_create` | `on_create` and `on_key` (a key no control used) |

<div class="shots2">
<figure class="shot"><img width="367" height="567" src="assets/shots/tui-gallery-design.webp" alt="tui-gallery" loading="lazy"><figcaption><code>tui-gallery</code>: a menu bar, tabs and charts.</figcaption></figure>
<figure class="shot"><img width="367" height="567" src="assets/shots/tui-installer-design.webp" alt="tui-installer" loading="lazy"><figcaption><code>tui-installer</code>: wizard-style tabs.</figcaption></figure>
</div>

The palette shown with a terminal form should be the TUI page; in this version it can still show the window-form
pages after switching projects. Pick controls from the TUI page (search for `Tui`), or see
[TUI](palette-tui.html) for the list.

## The code

The controls live in `frmMain.ui` (a `celltui.Form`); handlers read and change them by name:

```blood
/// dgProc.on_select
fn dgProc_select(mut frmMain: MainForm) {
    let it = frmMain.ui.item("dgProc").replace("|", "  ")
    frmMain.ui.set_text("status", "Live from /proc|every second|$it")
}

/// sc.on_item: p pause, t theme, q quit
fn sc_item(mut frmMain: MainForm, arg: str) {
    match arg {
        "theme" => frmMain.ui.set_theme("light")
        "quit" => frmMain.close()
        _ => {}
    }
}
```

| Generated | Is |
|---|---|
| `struct MainForm { ui: celltui.Form, data: MainFormData }` | the controls in `ui`, your data in `data` |
| `main_form_new()` | adds every control (positions in cells) and calls `on_create` |
| `MainForm.dispatch` | calls your handler for each event the form fired |
| `main_form_run()` | the terminal loop: raw mode, alternate screen, mouse, timers, resize; returns when the form closes (`frmMain.close()`, Ctrl+Q, Ctrl+C) |
| `main_form_dump(w, h, keys)` | draws the form as text after feeding it keys: for tests and `--dump` |

Events with a text (`on_item`, `on_key`, `on_open`, `on_close`, `on_sort`) pass it as `arg`. A handler may read
files and the clock (`needs { std.sys.Fs, std.sys.Clock }`): the loop provides them.

## Run

F9 builds the program and runs it in the **Terminal** pane, because a terminal app needs a real terminal. The built
program is `.bloodwork/bin/<name>`; run it in any terminal or over SSH. The samples' `main` also takes `--dump 100x30`, which prints the form as text
instead.

<figure class="shot"><img width="1354" height="760" src="assets/shots/pane-terminal.webp" alt="The Terminal pane" loading="lazy"><figcaption>The Terminal pane, under the designer.</figcaption></figure>

Bloodcell's side of the terminal host: [Bloodcell › Terminal (TUI)](../bloodcell/tui.html).
