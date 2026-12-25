# Create a project

A Visual Blood project is a Blood package: a folder with a `package.blood`. Nothing in it is special to the IDE, so
`blood build` builds it without Bloodwork.

## The New Project gallery

**File › New › Application…** (Ctrl+Shift+N) opens the gallery. Categories are on the left, the kinds of project in
the middle, and under them what the chosen one is, where it runs, which palette it uses, and its Name and Location.

<figure class="shot"><img width="1040" height="720" src="assets/shots/dlg-new-project.webp" alt="The New Bloodwork Project gallery" loading="lazy"><figcaption>New Bloodwork Project: a Visual Blood app is chosen.</figcaption></figure>

| Tile | Category | Makes | Runs on |
|---|---|---|---|
| **Visual Blood app** | Visual Blood | a form designed in the Form Designer, handlers in Blood (`frmMain`) | Linux, Android, Web; Windows and macOS (bundle) |
| **Bloodcell app in code** | Code | a state struct, `view` draws it with `cell.Ui`, `on` handles each event | the same |
| **Terminal UI app** | Terminal | a terminal form on a character grid, from the TUI palette page | Linux and macOS terminals, SSH |
| **Console app** | Console | a plain Blood program with `main`; no window | Linux (and every Blood target) |
| a sample | Samples | a copy of a sample under your project's name ([Samples](samples.html)) | as the sample |

<div class="shots2">
<figure class="shot"><img width="1040" height="720" src="assets/shots/dlg-new-project-code.webp" alt="The code app tile" loading="lazy"><figcaption>An app in code.</figcaption></figure>
<figure class="shot"><img width="1040" height="720" src="assets/shots/dlg-new-project-tui.webp" alt="The terminal app tile" loading="lazy"><figcaption>A terminal UI app.</figcaption></figure>
</div>

## A new form project

1. **File › New › Application…**.
2. Pick the **Visual Blood app** tile.
3. Type a **Name**: lowercase letters, digits, `-` or `_` (`tip-calc`).
4. Check the **Location** line: the project is a new folder there, in the Blood workspace.
5. **Create**.

Bloodwork makes the package and opens it with the main form in the designer.

<figure class="shot"><img width="1200" height="760" src="assets/shots/tut-1-new.webp" alt="A new project in the designer" loading="lazy"><figcaption>A new Visual Blood project: an empty 400 × 300 form whose caption is the folder name.</figcaption></figure>

## What it writes

| File | Is | Yours to edit |
|---|---|---|
| `package.blood` | the package: name, entry, `caps: [.Fs]`, the `ui` and `cell` dependencies | yes |
| `main.blood` | `pub fn main`: opens the main form | yes |
| `main_form.form` | the form: `MainForm`, 400 × 300, no controls | through the designer |
| `main_form.blood` | your unit: the `MainFormData` struct, then your handlers | yes |
| `gen/main_form.gen.blood` | the form struct, its screen and its events | never |
| `gen/main_form.host.gen.blood` | the Linux window | never |

The package name is the folder name with `-` turned into `_` (`tip-calc` → `tip_calc`). It is also the
namespace of every file, and the form's caption starts as the folder name.

```blood
Package {
    name: "tip_calc"
    version: "0.1.0"
    entry: "tip_calc.main"
    caps: [.Fs]
    deps: [
        Dep { name: "ui", source: .Blood, allow_ffi: true, allow_callbacks: ["blood_ui_live_relayout_cb"] }
        Dep { name: "bloodcell", source: .Path { path: "../../../bloodcell" }, allow_ffi: true }
    ]
}
```

The `cell` path is relative from the project to Bloodcell. Blood wants both packages in one workspace: list the
project in the `workspace.blood` above them, or `blood build` says the dependency "does not resolve to a workspace
member".

```blood
namespace tip_calc

pub fn main() -> u8 {
    provide { std.sys.SystemFs } { provide { ui.WindowHost } { main_form_run() } }
}
```

`main` gives the program a file system (pictures are read from files) and a window host, then opens the form.
`main_form_run()` returns when the window closes.

```blood
namespace tip_calc

/// Your own data for MainForm: add fields here; the form keeps it in `frmMain.data`.
@derive(std.Json) pub struct MainFormData {
}
```

## Opening a package

**File › Open Project…** (Ctrl+F11) takes a `package.blood` or a `.form` file; Bloodwork opens the folder that holds
the package. It then:

- opens every `.form` of the package (the package folder and its `src` folder) in the designer;
- opens each form's unit in the editor;
- shows the folder in Projects, with only folders, `.blood` and `.form` files;
- reopens the same project the next time Bloodwork starts.

The main form is the one `main` opens first: the first `<form>_run()` call in a file with `fn main`.

A package with no `.form` files opens as a code project: the editor, Build, Run and the debugger, without the
designer and the Tool Palette. A terminal form (`"kind": "Tui"` in the `.form` file) gets the TUI page of the palette.

## Folders Bloodwork uses

| Folder | Holds |
|---|---|
| `gen/` | generated code (Blood compiles it with the rest of the package) |
| `assets/` | pictures and other files for `asset:/name.png`; packed into the APK |
| `.bloodwork/bin/` | the built program |
| `.bloodwork/android/` | the Android package and the APK |
| `dist/` | an APK from **Project › Deploy › Android APK** |

Add `.bloodwork/` and `dist/` to your `.gitignore`.

## Next

- [Tutorial: a tip calculator](tutorial.html)
- [Samples](samples.html)
- [The form designer](designer.html)
