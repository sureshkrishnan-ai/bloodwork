# Code editor

The **Editor** tab in the middle of the window holds your `.blood` files, one tab each. It is Spyder's code editor
with Blood added: highlighting, the Blood language server and completion.

<figure class="shot"><img width="1200" height="760" src="assets/shots/code-editor.webp" alt="The code editor with a form's unit" loading="lazy"><figcaption>The tip calculator's unit, <code>main_form.blood</code>, with the caret in <code>update</code>.</figcaption></figure>

## Form and unit

Every form has a unit: `main_form.form` and `main_form.blood`. The unit holds your data struct (`MainFormData`) and
your handlers. The designer and the editor work together:

| Do | Does |
|---|---|
| F12 | toggles between the form and its unit |
| double-click a control, or an event in the Object Inspector | opens the unit at the handler, creating the stub |
| save the form | adds stubs for new events and reloads the unit |
| Shift+F12 | Forms…: opens another form of the project |

The **Design** and **Editor** tabs at the bottom of the centre area switch between the two views.

## What the editor knows about Blood

| Feature | From |
|---|---|
| highlighting: keywords (`namespace`, `needs`, `provide`, `try`, `catch`, `defer`…), strings, numbers, comments | Bloodwork's Blood lexer |
| errors and warnings, underlined as you type | `blood lsp` |
| hover: the type and the doc comment of a name | `blood lsp` |
| go to definition (Ctrl+click a name, or Ctrl+G) | `blood lsp` |
| symbols of the file, code folding | `blood lsp` |
| completion after `frmMain.`, `ui.`, `e.`, `cell.`, `std.` and of names in the project | Bloodwork's proxy in front of `blood lsp` ([Completion](completion.html)) |

The status bar shows **LSP: Blood** while the server runs.

## Editing

| Key | Does |
|---|---|
| Ctrl+S | save |
| Ctrl+Z, Ctrl+Shift+Z | undo, redo |
| Ctrl+1 | comment or uncomment the lines |
| Ctrl+P | file switcher: open a file of the project by name |
| Ctrl+Alt+P | symbol finder |
| Alt+Left, Alt+Right | back to the previous cursor place, and forward |
| Ctrl+Space | completion |
| F5 | set or clear a breakpoint on the line ([Debugging](debugging.html)) |

Searching: **Search › Find Text**, **Find Next**, **Find Previous**, **Replace Text**; searching all files is in the
[Find pane](panes.html).

## Generated files

`gen/<form>.gen.blood` and `gen/<form>.host.gen.blood` open in the editor too, but you never edit them: each form
save writes them again. See [Generated files](generated.html).

<figure class="shot"><img width="1200" height="760" src="assets/shots/code-generated-host.webp" alt="The generated host file" loading="lazy"><figcaption>The host file: the window that runs the form on Linux.</figcaption></figure>

## The editor's settings

The editor font and its size are in **Tools › Options…** ([Settings and themes](settings.html)). Ctrl+= and Ctrl+-
zoom the editor, Ctrl+0 resets it.
