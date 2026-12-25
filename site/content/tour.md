# A tour of Bloodwork

Bloodwork has the classic RAD layout: the form's structure and the Object Inspector on the left, the form and the
code in the middle, the project and the Tool Palette on the right, messages under the form.

<figure class="shot"><img width="1200" height="760" src="assets/shots/ide-selected.webp" alt="Bloodwork with a button selected" loading="lazy"><figcaption>The calculator sample with the 7 button selected: its handles on the form, its row in Structure, its properties in the Object Inspector.</figcaption></figure>

## The panes

| Where | Pane | Does |
|---|---|---|
| left, top | [Structure](structure.html) | the form and its controls as a tree |
| left, below | [Object Inspector](inspector.html) | the selected control's properties and events |
| centre | **Design** | the [form designer](designer.html): one tab per open form, with its own toolbar |
| centre | **Editor** | the [code editor](code-editor.html): your `.blood` files |
| centre, below | **Output** | build and run messages and what the program prints ([Messages, Terminal and Find](panes.html)) |
| centre, below | **Debug** | call stack, variables, watches, breakpoints and the gdb console ([Debugging](debugging.html)) |
| centre, below | **Terminal** | a terminal in the project folder; terminal (TUI) apps run here |
| centre, below | **Find** | search in the project's files |
| right, top | **Projects** | the package's folders, `.blood` and `.form` files |
| right, below | [Tool Palette](palette.html) | the controls, page by page, with a search field |

**Design** and **Editor** are the tabs at the bottom of the centre area; F12 switches between a form and its unit.
The bottom panes have their tabs at the bottom too.

<div class="shots2">
<figure class="shot"><img width="300" height="567" src="assets/shots/pane-inspector.webp" alt="Structure and Object Inspector" loading="lazy"><figcaption>Left: Structure over the Object Inspector.</figcaption></figure>
<figure class="shot"><img width="1200" height="109" src="assets/shots/pane-palette.webp" alt="Tool Palette" loading="lazy"><figcaption>Right, below: the Tool Palette (search, ↖ pointer, ⊟ close all).</figcaption></figure>
<figure class="shot"><img width="200" height="280" src="assets/shots/pane-projects.webp" alt="Projects pane" loading="lazy"><figcaption>Right, top: Projects shows only folders, <code>.blood</code> and <code>.form</code> files.</figcaption></figure>
</div>

| Key | Shows or hides |
|---|---|
| Ctrl+B | the left panes |
| Ctrl+J | the bottom panes |
| Ctrl+Alt+B | the right panes |

Drag a pane by its title to move it. **View › Reset Layout** puts every pane back.

## The toolbar

One row under the menus.

| Button | Does | Key |
|---|---|---|
| New | **File › New › Application…** | Ctrl+Shift+N |
| Open | **File › Open Project…** | Ctrl+F11 |
| Save, Save All | the current file, or every file | Ctrl+S |
| Run (green ▶) | build and run on the target; under the debugger when gdb 14+ is installed | F9 |
| Run Without Debugging (▷) | build and run, no debugger | Ctrl+Shift+F9 |
| Pause | stop the program where it is (while debugging) | |
| Program Reset (■) | end the program or the build | Ctrl+F2 |
| Trace Into, Step Over, Run Until Return | step while stopped | F7, F8, Shift+F8 |
| **Target** | what Run and Build build for | |

<figure class="shot small"><img width="273" height="194" src="assets/shots/target-list.webp" alt="The Target list" loading="lazy"><figcaption>The Target list of a Blood package. iOS is greyed: it needs a Mac.</figcaption></figure>

See [Run targets](run-targets.html).

## The menus

<div class="shots2">
<figure class="shot"><img width="262" height="245" src="assets/shots/menu-file.webp" alt="File menu" loading="lazy"><figcaption>File</figcaption></figure>
<figure class="shot"><img width="256" height="297" src="assets/shots/menu-view.webp" alt="View menu" loading="lazy"><figcaption>View</figcaption></figure>
<figure class="shot"><img width="235" height="193" src="assets/shots/menu-project.webp" alt="Project menu" loading="lazy"><figcaption>Project</figcaption></figure>
<figure class="shot"><img width="324" height="262" src="assets/shots/menu-run.webp" alt="Run menu" loading="lazy"><figcaption>Run</figcaption></figure>
</div>

| Menu | Items |
|---|---|
| File | New › Application…, Form · Open Project… · Save, Save All · Close, Close All, Close Project · Quit |
| Edit | Undo, Redo · Cut, Copy, Paste · Select All |
| Search | Find Text, Find Next, Find Previous, Replace Text |
| View | Project Manager, Object Inspector, Component Palette · Toggle Form/Unit, Forms… · Debug Windows › Debug · Messages, Terminal · Reset Layout |
| Project | Form · Build, Check, Run Tests · Deploy › Linux .deb, Linux AppImage, Android APK · Options… |
| Run | Run, Run Without Debugging, Run on Android · Step Over, Trace Into, Run Until Return, Pause, Program Reset · Toggle breakpoint |
| Tools | Options… (Ctrl+,): [Settings](settings.html) |
| Help | About Bloodwork… |

<div class="shots2">
<figure class="shot"><img width="248" height="62" src="assets/shots/menu-file-new.webp" alt="File New submenu" loading="lazy"><figcaption>File › New</figcaption></figure>
<figure class="shot"><img width="314" height="36" src="assets/shots/menu-project-deploy.webp" alt="Project Deploy submenu" loading="lazy"><figcaption>Project › Deploy</figcaption></figure>
</div>

| Item | For a Blood package |
|---|---|
| Build | `blood build -o .bloodwork/bin/<name>` |
| Check | `blood check` |
| Run Tests | `blood test` |
| Deploy › Android APK | builds the APK ([Android](android.html)) |
| Deploy › Linux .deb, AppImage | listed; not made for Blood packages yet |
| Project › Options… | title, version, run parameters, Android id ([Project options](project-options.html)) |

More commands — Run in Browser, Package: Web, Package: Windows installer, Package: macOS app — are in the
[command palette](command-palette.html) (Ctrl+Shift+P).

## Forms and units

| Key | Does |
|---|---|
| F12 | Toggle Form/Unit: the form's `.blood` file, or back to the form |
| Shift+F12 | Forms…: pick a form of the project to open |

<figure class="shot mid"><img width="620" height="420" src="assets/shots/dlg-forms.webp" alt="The Forms list" loading="lazy"><figcaption>Shift+F12 lists the project's forms; type to filter.</figcaption></figure>

## The status bar

| Part | Shows |
|---|---|
| left | **Blood ready** when the compiler was found; the cursor's line and column; the file's encoding |
| right | **LSP: Blood** while the language server runs; the open form and its number of controls; the theme |

## See also

- [Keyboard shortcuts](keys.html): every key in one table.
- [Create a project](new-project.html).
