# The form designer

The Design tab shows each open form as a window: a title bar with the caption and window buttons, and the form's
client area under it. What you see is drawn from the same properties the program uses.

## The design surface

<figure class="shot"><img width="367" height="567" src="assets/shots/pane-designer.webp" alt="The Design pane: the designer toolbar, a tab per form, the form as a window, its size under it and the status line." loading="lazy"><figcaption>The Design pane: the designer toolbar, a tab per form, the form as a window, its size under it and the status line.</figcaption></figure>

| Part | Is |
|---|---|
| the window frame | caption and title bar; not part of the form's size |
| the client area | the form: its `Width` × `Height` in points |
| the dot grid | a dot every 8 points; controls snap to it |
| the red outline and handles | the selection |
| the form's handles | right edge, bottom edge and corner: drag to resize the form |
| the status line | the file, the size, the number of controls and how long the drawing took |

The canvas around the window has its own dot pattern; only the form is part of your app.

## Placing a control

| Do | Gets |
|---|---|
| click a control in the Tool Palette, then click on the form | the control at that point, its default size, snapped to the grid |
| the same with Shift held on the form | place several; the palette stays on that control |
| the same with Alt held | no grid snap |
| double-click in the Tool Palette | the control near the top-left of the form at once; the next ones cascade down by 16 points |
| Esc while placing | back to the pointer |

A new control gets a name from its prefix and the first free number: `btn1`, `btn2`, `lbl1`. Its properties start
at the palette defaults (a Button's caption is `Button`). Rename it in the
[Object Inspector](inspector.html) before you bind events: handler names come from the control's name.

## Selecting

| Do | Selects |
|---|---|
| click a control | that control |
| Ctrl+click or Shift+click | adds or removes one |
| drag on empty form | every control the rectangle touches (a rubber band) |
| Ctrl+A | every control |
| click empty form, or Esc | the form itself |
| a node in [Structure](structure.html) | that control; Ctrl and Shift work there too |

## Moving and sizing

| Do | Does |
|---|---|
| drag a control | moves the selection; snaps to the grid |
| drag with Alt held | moves without snapping |
| drag a handle | resizes; snaps to the grid |
| arrow key | moves 1 point |
| Shift+arrow | moves 8 points (one grid step) |
| Ctrl+arrow | resizes by 1 point |
| Ctrl+Shift+arrow | resizes by 8 points |
| type in Left, Top, Width, Height | exact values (Object Inspector, Bounds) |

A whole drag is one undo step.

## Guides

While you drag, the moving control's edges snap to the edges of the other controls when they come within 4 points.
A dashed line in the accent colour shows the edge it snapped to. Hold Alt to drag without guides or grid.

## Grid

The grid is 8 points. Turn the dots off with **Show grid** in the designer pane's options menu (the ☰ button at
its right). Controls still snap when the dots are hidden.

## Copy, paste, delete

| Key | Does |
|---|---|
| Ctrl+C | copies the selection |
| Ctrl+X | cuts it |
| Ctrl+V | pastes 16 points right and down of the original |
| Del or Backspace | deletes the selection |

Pasted controls get new names (`btn1` becomes `btn2`) and start without event handlers. The clipboard holds the
controls as text, so you can paste them into another form.

## Undo

Ctrl+Z undoes, Ctrl+Y or Ctrl+Shift+Z redoes. Each placement, move, resize, property change, paste, delete and
event binding is one step. The designer keeps the last 200 steps per form.

## Order on the form

Controls are drawn in the order of the form file: later ones are on top. Right-click a control:

| Item | Does |
|---|---|
| Go to on_click handler | creates or opens the default event's handler |
| Bring to front | draws it last |
| Send to back | draws it first |
| Edit Tab Order | the tab-order mode (below) |
| Tab Order… | the tab order as a list |
| Copy, Cut, Delete | as the keys |

Right-click on the empty form: **Paste** and the tab-order items.

Drop-downs, menus, date pickers, comboboxes, hints, popovers, toasts, sheets, command palettes and dialogs are
written last in the generated screen, so at run time they float over the rest wherever they are in the file.

## Tab order

<figure class="shot mid"><img width="367" height="567" src="assets/shots/designer-taborder.webp" alt="Edit Tab Order: each control shows its number; click them in the order you want." loading="lazy"><figcaption>Edit Tab Order: each control shows its number; click them in the order you want.</figcaption></figure>

**Edit Tab Order** (the numbered-list button in the designer toolbar, or the right-click menu) shows a number on
each control. Click the controls in the order you want. Esc leaves the mode. **Tab Order…** does the same in a list.

<figure class="shot small"><img width="360" height="420" src="assets/shots/dlg-tab-order.webp" alt="Tab Order…: the controls of a container in order, with Up and Down." loading="lazy"><figcaption>Tab Order…: the controls of a container in order, with Up and Down.</figcaption></figure>

The order is saved in the form as each control's `tab_order`. The generated code does not use it yet.

## The designer toolbar

| Button | Does |
|---|---|
| Save | saves the form and regenerates its code (Ctrl+S) |
| Undo, Redo | as Ctrl+Z, Ctrl+Y |
| Delete, Copy, Paste | the selection |
| Toggle form / unit | the form's `.blood` file (F12) |
| preview frame | **No frame (the form)**, or a phone frame: 360 × 800 (small Android), 390 × 844 (iPhone 12-15), 412 × 915 (large Android), 411 × 846 (Pixel 3 XL) |
| Landscape | turns the phone frame |
| Touch density | phone previews with touch-sized spacing |
| Fit form to phone | sets the form's size to the phone screen it is shown in |
| Edit Tab Order | the tab-order mode |

<div class="shots2">
<figure class="shot"><img width="367" height="567" src="assets/shots/designer-phone.webp" alt="Phone 390 × 844: the form in a phone frame." loading="lazy"><figcaption>Phone 390 × 844: the form in a phone frame.</figcaption></figure>

<figure class="shot"><img width="367" height="567" src="assets/shots/designer-phone-landscape.webp" alt="The same, Landscape." loading="lazy"><figcaption>The same, Landscape.</figcaption></figure>

</div>

The phone frame only changes the preview. Your form keeps its own size unless you press **Fit form to phone**.

## Double-click

| On | Does |
|---|---|
| a control | goes to its default event's handler, creating it (Button: `on_click`, Switch: `on_toggle`, ListBox: `on_change`) |
| a MainMenu or PopupMenu | opens the [menu designer](menu-designer.html) |
| a control with no default event (Label, Divider, a chart) | nothing |
| Enter with a control selected | the same as a double-click |

See [Events and handlers](events.html).

## Non-visual components

Timer, MainMenu and PopupMenu have no place on the form. They sit in the **components strip** under the
form ("timers, queries, menus and other non-visual components land here"), and you select them there. See
[Non-visual components](non-visual.html).

<figure class="shot"><img width="1200" height="760" src="assets/shots/designer-nonvisual.webp" alt="A Timer, a MainMenu and a PopupMenu in the components strip; the Timer is selected." loading="lazy"><figcaption>A Timer, a MainMenu and a PopupMenu in the components strip; the Timer is selected.</figcaption></figure>

## Overlays in the designer

A Dialog, Popover, BottomSheet, CommandPalette, Toast or Hint is drawn on the form where you put it, so you can
size and style it. At run time it shows only while its field says so (`frmMain.dlg_confirm = true`).

## Saving

Ctrl+S saves the form. Saving:

1. saves the form's unit first if it has unsaved edits;
2. writes the `.form` file;
3. writes `gen/<form>.gen.blood` and `gen/<form>.host.gen.blood` again;
4. adds a stub for each bound event that has no function yet, and removes empty stubs no event uses;
5. reloads those files in the editor.

The status line says what changed: `Saved main_form.form; added btn_add_click`.

Run (F9) and Build save every open file first.
