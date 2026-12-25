# Visual Blood

**Visual Blood** is the form framework of **Bloodwork**, the Blood IDE. You draw a form, set its properties and
write its event handlers in Blood. Bloodwork turns the form into plain Blood code that runs in a window on Linux
as real views on Android, as WebAssembly in the browser, and as bundles that finish on Windows and macOS.
Terminal forms run in a terminal.

Visual Blood is to Bloodwork what a form library is to a classic RAD tool: the controls on the Tool Palette, the
form file the designer saves, the code it writes and the rules your handlers follow.

## The parts

| Part | Is |
|---|---|
| Bloodwork | the IDE: designer, code editor, Object Inspector, build, run, debug |
| a form | a `.form` file (JSON): its size, caption and controls |
| controls | the 99 controls on the [Tool Palette](palette.html), drawn by Bloodcell, and 53 terminal controls |
| the form struct | `MainForm`, generated: one field per value the program can change |
| your unit | `main_form.blood`: your data and your handlers |
| the host | `cell.run` on Linux, Windows and macOS; the Android bridge on a phone; Blood's browser host on the web |

<figure class="shot"><img width="1200" height="760" src="assets/shots/tut-4-placed.webp" alt="A Visual Blood form in the designer" loading="lazy"><figcaption>A Visual Blood form: controls from the Tool Palette, their properties in the Object Inspector.</figcaption></figure>

## From form to running app

1. You place controls on the form and set their properties in the [Object Inspector](inspector.html).
2. You save (Ctrl+S). Bloodwork writes `main_form.form`.
3. From the form it writes two Blood files in `gen/`: the form struct with its screen and events, and the
   Linux window ([Generated files](generated.html)).
4. It adds a stub in `main_form.blood` for every event you bound, and removes empty stubs no event uses.
5. Run (F9) builds the package with `blood build` and starts the program.
6. The program opens the form with `main_form_run()`. Each press or edit sets the control's field and calls your
   handler. The form is drawn again from its fields.

```text
main_form.form ──save──▶ gen/main_form.gen.blood       (form struct, ops, press, edit)
                         gen/main_form.host.gen.blood  (Linux window: cell.App + main_form_run)
                         main_form.blood               (your handlers: stubs added)
```

## A handler

```blood
/// btn_order.on_click
fn btn_order_click(mut frmMain: MainForm) {
    frmMain.data.orders = frmMain.data.orders + 1
    frmMain.lbl_status = "Ordered ${frmMain.data.orders}"
}
```

`frmMain` is the open form. Set a field and the screen shows it after the handler returns. See
[Events and handlers](events.html) and [Fields at run time](fields.html).

## Where it runs

Linux and Android side by side (the web and the Windows / macOS bundles work as Linux does, with their own
hosts; see [Run targets](run-targets.html)):

| | Linux | Android |
|---|---|---|
| what runs | your package, built with `blood build` | the same form code, built into an APK |
| the screen | `MainForm.ops()` drawn by Bloodcell's GPU host | `MainForm.ops()` placed as Android views |
| events | `cell.App.on` calls `press` / `edit` | the Java side calls `app_step`, which calls `press` / `edit` |
| state | the `MainForm` value in memory | `MainForm` as JSON between steps |
| started by | F9 in Bloodwork, or the built program | **Run on Android** or **Project › Deploy › Android APK** |

The generated form file has no `ui.` calls, so the same file builds for both. Only the host file and `main.blood`
are Linux-only.

## What it is not, yet

| Limit | Means |
|---|---|
| fixed positions | controls sit where you drew them; a form does not reflow when the window grows |
| anchors, tab order, window style | the Inspector stores them in the form; the generated code does not use them yet |
| one form per package | a second form in the same package does not build today ([Several forms](forms-namespaces.html)) |
| no panels as containers | a control dropped on a Panel sits on the form, in front of the panel |
| no variable values | the debugger stops on `.blood` lines; it shows no local variables yet |

## Pages in this section

| Page | You learn |
|---|---|
| [The form designer](designer.html) | placing, moving, sizing, grid, guides, copy, undo, phone frames, tab order |
| [Structure view](structure.html) | the form as a tree |
| [Object Inspector](inspector.html) | properties and events |
| [Property editors](property-editors.html) | the "…" dialogs for lists, tables, trees, text, dates and shortcuts |
| [Events and handlers](events.html) | stubs, `frmMain`, closing a form |
| [Fields at run time](fields.html) | what your code can change on each control |
| [Menu designer](menu-designer.html) | a main menu and popup menus, item by item |
| [Non-visual components](non-visual.html) | Timer, MainMenu and PopupMenu |
| [Generated files](generated.html) | `gen/`, and why you never edit it |
| [Several forms and namespaces](forms-namespaces.html) | form names, `frm` names, the package namespace |
| [Terminal (TUI) forms](tui-apps.html) | forms for the terminal |
| [The .form file](form-file.html) | the file format |
