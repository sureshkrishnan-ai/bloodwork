# Completion and the language server

Blood's compiler has a language server, `blood lsp`: errors, hover, go to definition, symbols and folding. It has
no completion yet, so Bloodwork starts it behind a small proxy that adds completion and passes everything else
through.

<figure class="shot"><img width="1200" height="760" src="assets/shots/code-completion.webp" alt="Completion of frmMain fields" loading="lazy"><figcaption><code>frmMain.lbl</code>: the form's fields, read from its generated file.</figcaption></figure>

## What completes

| After | You get |
|---|---|
| `frmMain.` (or any name whose type ends in `Form`) | the form's fields: every control, its `_visible`, `_items`, `_selected`… fields, `data`, and the form's methods such as `close()` and `<menu>_popup(x, y)` |
| `ui.` (a `cell.Ui`) | every `cell.Ui` call with its parameters |
| `e.` (a `cell.Event`) | the event's fields and tests: `pressed`, `changed`, `chosen`, `ticked`… |
| `cell.` | Bloodcell's public functions and types, and the `App` trait |
| `std.` | the namespaces and functions of Blood's standard library |
| `s.`, `x.` | the fields of the struct the name was declared with (`mut s: Counter`, `let x = Point {…}`) |
| anywhere else | keywords, snippets and the names in the file and the project |

Ctrl+Space asks for completion; typing `.` asks by itself.

A call is inserted with its parameters as placeholders: Tab moves to the next one.

<figure class="shot"><img width="1200" height="760" src="assets/shots/code-snippet.webp" alt="A completed call with placeholders" loading="lazy"><figcaption><code>ui.sl</code> completes to <code>ui.slider(key, value, lo, hi)</code>; each parameter is a placeholder.</figcaption></figure>

## Where it reads from

| Completion of | Comes from |
|---|---|
| `frmMain.` | the form's `gen/<form>.gen.blood` (so save the form after adding controls) |
| `ui.`, `e.`, `cell.` | Bloodcell's sources (`src/app/ui*.blood` and the rest) |
| `std.` | the Blood checkout's `std/` (`$BLOOD_SRC`) |

The lists are refreshed when the files change.

## When the server is not running

The status bar shows the server's state. If `blood` is not found, the editor still highlights Blood and completes
names in the file, but shows no errors and no hover. See [Install and run](install.html) for where Bloodwork looks
for `blood`.
