# Forms with the designer

A form app from an empty project to a running window, in Bloodwork. For a full walk-through with exact values, see
[Tutorial: a tip calculator](tutorial.html).

## 1. A new project

**File › New › Application…** › **Visual Blood app**. The IDE writes `package.blood` (with `caps: [.Fs]` and the `ui` and `cell`
dependencies), `main.blood`, `main_form.form` (400 × 300) and `main_form.blood`.

## 2. Place controls

Pick controls from the Tool Palette on the right (pages Basic, Lists, Inputs, Dates, Data, Feedback, Media, Layout, Menus) and
click on the form to place them. Each gets a name from its prefix: `btn1`, `lbl1`, `txt1`… Rename them in the Object
Inspector (`btn_order`, `lbl_status`). Details: [The form designer](designer.html),
[Tool Palette](palette.html).

## 3. Set properties

The Object Inspector shows each control's properties: caption, colours, font size, items. They become the starting
values of the form's fields. Every control and its properties: [Designer palette](palette-reference.html).

## 4. Handle events

Double-click an event (`on_click`, `on_change`, `on_toggle`, `on_choose`) and the IDE writes a stub in
`main_form.blood`:

```blood
/// btn_order.on_click
fn btn_order_click(mut frmMain: MainForm) {
    frmMain.data.orders = frmMain.data.orders + 1
    frmMain.lbl_status = "Ordered ${frmMain.data.orders}"
}
```

| You use | Is |
|---|---|
| `frmMain.<control>` | the control's value (a label's text, a check box's bool, a list's index) |
| `frmMain.<control>_items`, `_open`, `_shown`, … | the extra fields some controls have |
| `frmMain.data` | your own data: add fields to `MainFormData` |
| `frmMain.close()` | close the form |

When your handler runs, the field already holds the new value (the text typed, the index picked, the flipped
bool).

## 5. Your data

```blood
@derive(std.Json) pub struct MainFormData {
    orders: i64 = 0
}
```

The data struct derives `std.Json`: on Android the form's whole state travels as JSON between steps.

## 6. Run

F9 runs (under the debugger when gdb is installed), Ctrl+F9 builds. The generated host opens a window of the form's
size with `cell.run`.

## What is generated

| In `gen/main_form.gen.blood` | Does |
|---|---|
| `pub struct MainForm` | one field per value, plus `data` and `closed` |
| `MainForm.ops()` | the form as operations (overlays last) |
| `MainForm.press(id)` | a press: sets fields, calls your handler |
| `MainForm.edit(id, text)` | an edit: sets the field, calls your handler |

Never edit `gen/`; it is written again on every change.

## Changing controls from code

```blood
frmMain.lst_people_items = "Ann\nBob\nCleo"
frmMain.lst_people = 0
frmMain.dlg_confirm = true
frmMain.spn_busy = false
```

## Limits

- Controls sit at fixed positions: a form does not reflow to the window size (Android scales it down to fit).
- Controls cannot be hidden from code, except those with a `_shown` or bool field (spinner, toast, hint, dialog).
- One form per package for now ([Several forms](forms-namespaces.html)).
