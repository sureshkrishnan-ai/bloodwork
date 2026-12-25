# Events and handlers

A handler is a plain Blood function in your unit (`main_form.blood`). The generated code calls it when the user
presses or types in a control. It gets the open form, changes its fields, and returns.

## The four events

| Event | Means | The control's field already holds |
|---|---|---|
| `on_click` | pressed | (nothing changes) |
| `on_toggle` | flipped on or off | the new bool |
| `on_change` | the value changed | the new value: text, number, index, date |
| `on_choose` | one of several was picked | the index picked (or `_choice` on dialogs, sheets, nav bars, command palettes) |

| Event | Controls |
|---|---|
| `on_click` | almost every control (96 of the 99): a press anywhere on it; it is the default event of Button, Link, Panel and EmptyState |
| `on_toggle` | ToggleButton, Chip, CheckBox, TriStateCheckBox, Switch |
| `on_change` | TextBox, NumberInput, RadioButton, Slider, Segmented, ComboBox, Memo, PasswordBox, SearchBox, Rating, ToggleGroup, ColorPicker, OtpInput, EmojiPicker, RangeSlider, TagEdit, HotKey, SynEdit, RichEdit, ListBox, Tabs, Accordion, Combobox, Calendar, DatePicker, TimeField, DateRangePicker, Pagination, Carousel, Splitter, DockPanel |
| `on_choose` | PopupMenu, Breadcrumb, Toolbar, NavBar, TitleBar, MainMenu, ContextMenu, SplitButton, Grid, DataGrid, TreeView, TreeGrid, ListView, VirtualListBox, Card, Steps, Dialog, BottomSheet, CommandPalette |
| `on_sort`, `on_check` | DataGrid: a column header was clicked; a row's check box changed |
| `on_drop` | DragListBox: a row was dropped in a new place |
| `on_tap` | PaintBox (Canvas): a press on the drawing |
| `on_submit` | Console (Terminal): Enter on a line |
| `on_timer` | Timer ([Non-visual components](non-visual.html)) |
| `on_create`, `on_key` | the form itself ([Object Inspector](inspector.html#events)) |

Each control's events and their handler signatures are in its section of the [Tool Palette](palette.html) pages.
Terminal forms have their own events (`on_select`, `on_open`, `on_item`, `on_enter`, `on_close`, `on_sort`…):
see [TUI](palette-tui.html).

<figure class="shot small"><img width="300" height="567" src="assets/shots/pane-inspector-events.webp" alt="The Events tab" loading="lazy"><figcaption>The Events tab: the default event in bold, the bound handler beside it, → to jump to it.</figcaption></figure>

## Making a handler

Double-click the control, or its event in the Object Inspector's Events tab. Bloodwork:

1. binds the event to the default name: the control's name, `_`, the event without `on_`;
2. saves the form, which adds the stub to your unit;
3. opens the unit with the cursor in the stub.

```blood
/// btn_add.on_click
fn btn_add_click(mut frmMain: MainForm) {
}
```

| Control | Event | Default handler |
|---|---|---|
| `btn_add` | `on_click` | `btn_add_click` |
| `sw_dark` | `on_toggle` | `sw_dark_toggle` |
| `txt_name` | `on_change` | `txt_name_change` |
| `mnu_actions` | `on_choose` | `mnu_actions_choose` |

The `///` line says which control and event the stub was made for. Keep it: Bloodwork removes an unused stub only
when it is still empty and has that line above it.

## One handler for several events

Type the same name into several events' handler boxes. Two radio buttons can share one:

```blood
/// rb_card.on_change
fn pay_change(mut frmMain: MainForm) {
    frmMain.lbl_pay = if frmMain.rb_cash { "Paying in cash" } else { "Paying by card" }
}
```

## The form in a handler

The parameter is named after the form: `MainForm` gives `frmMain`, `OrderForm` gives `frmOrder`, `Form2` gives
`frmForm2`. It is `mut`: you change the form through it.

| You write | Does |
|---|---|
| `frmMain.lbl_total = "12.50"` | sets a control's value; the screen shows it after the handler |
| `frmMain.data.count = frmMain.data.count + 1` | your own data (below) |
| `frmMain.dlg_confirm = true` | opens a dialog |
| `frmMain.close()` | closes the form |
| `update(mut frmMain)` | calls your own helper with the form |
| `frmMain = MainForm {}` | every control back to its designed value |

What each control's fields are: [Fields at run time](fields.html).

## What runs when

1. The user presses or types.
2. The generated `press` or `edit` sets the control's field (a TextBox's text, a CheckBox's flipped bool, a ListBox's
   index).
3. It calls your handler, if one is bound.
4. The form is drawn again from its fields.

Some controls do more before the handler:

| Control | Before your handler |
|---|---|
| NumberInput | − or + adds or takes `step` |
| RadioButton | turns itself on and the others of its `group` off |
| ComboBox, PopupMenu, DatePicker, Combobox | closes its drop-down |
| Dialog, BottomSheet, CommandPalette | closes itself and sets `_choice` |
| SearchBox | its × empties the text |
| Accordion | pressing the open section closes it (`-1`) |

A drop-down that opens or closes without a choice, a calendar's month arrows, a tree's ▸ and a popover's × change
the form without calling a handler.

## Your data

Your unit starts with a data struct for the form. Add fields with defaults:

```blood
@derive(std.Json) pub struct MainFormData {
    orders: i64 = 0
    last: str = ""
}
```

The form holds it as `frmMain.data`. It must derive `std.Json`: on Android the whole form travels as JSON between
steps. Bloodwork adds the `@derive(std.Json)` when it is missing. Use types JSON can carry: numbers, `bool`, `str`,
structs and `Vec`s of them.

To clear the controls but keep your data:

```blood
fn btn_reset_click(mut frmMain: MainForm) {
    let orders = frmMain.data.orders
    frmMain = MainForm {}
    frmMain.data.orders = orders
}
```

## Closing a form

```blood
/// btn_close.on_click
fn btn_close_click(mut frmMain: MainForm) {
    frmMain.close()
}
```

`close()` sets the form's `closed` field. When the handler returns, the screen asks the host to quit:

| Where | Then |
|---|---|
| Linux | the window closes and `main_form_run()` returns; `main` goes on |
| Android | the screen finishes |


## Stubs Bloodwork adds and removes

Each save looks at your unit:

| Case | Bloodwork |
|---|---|
| an event is bound and no `fn <name>(` exists | adds an empty stub at the end |
| an empty stub (its `///` line, then `{` and `}` on their own lines) that no event uses | removes it |
| a function with code that no event uses | leaves it |
| your own functions and comments | leaves them |

So unbinding an event you never filled in tidies up after itself, and nothing you wrote is deleted.

## Limits

- The form has two events of its own: `on_create` (set up your data before the form shows) and, on terminal forms,
  `on_key`. For work every so often, use a [Timer](non-visual.html).
- Handlers cannot open another window: `main_form_run()` needs the window host that only `main` has.
- Most controls have a `visible` property and a `frmMain.<name>_visible` field; overlays (dialogs, sheets, toasts,
  hints, popovers) show only while their own bool field is `true`.
