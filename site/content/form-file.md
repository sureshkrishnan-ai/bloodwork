# The .form file

A form is JSON. The designer writes it; the generator reads it to write `gen/<form>.gen.blood` and
`gen/<form>.host.gen.blood`.

```json
{
  "name": "MainForm",
  "caption": "Gallery",
  "size": [460, 1100],
  "components": [],
  "children": [
    { "type": "SearchBox", "name": "sch_find", "bounds": [20, 52, 200, 36],
      "props": { "placeholder": "Search" },
      "events": { "on_change": "sch_find_change" } }
  ]
}
```

| Key | Is |
|---|---|
| `name` | the form's type name (`MainForm`); handlers get `frmMain` |
| `caption` | the window title |
| `size` | width and height in points (terminal forms: pixels of the 10 × 20 character grid) |
| `props.color` | the form's colour (optional); dark or light text follows from it |
| `children` | the controls, in order; a control may have `children` of its own (inside a panel; written by hand, the designer does not nest controls yet) |
| `components` | kept for non-visual components; Bloodwork writes Timer, MainMenu and PopupMenu in `children` like other controls (the designer shows them in the strip under the form) |
| `events` | the form's own events: `{"on_create": "form_create"}` |
| `kind` | `"Tui"` for a terminal form; absent for a window form |

Keys the Object Inspector writes but the generated code does not use yet:

| Key | Is |
|---|---|
| `presentation` | `Page`, `Sheet` or `Dialog`; left out for `Window` |
| `rtl` | `true` for a right-to-left form; left out when false |
| `window` | the Window rows that differ from their defaults: `border_style`, `window_state`, `position`, `left`, `top`, `minimize`, `maximize`, `close`, `stay_on_top`, `movable`, `min_width`, `min_height`, `max_width`, `max_height`, `icon` |

## A control

| Key | Is |
|---|---|
| `type` | the palette type: `Button`, `Label`, `Input` (TextBox), `Radio`, `Toggle`, `Select` (ComboBox), `TextArea` (Memo), `Password`, `Table` (Grid), `Menu` (PopupMenu), `Tooltip` (Hint), `Sheet` (BottomSheet), `Stat` (StatCard), `Kbd` (KeyCap), `WebView` (WebBrowser), `Video` (MediaPlayer), … |
| `name` | the field name in the form |
| `bounds` | `[x, y, w, h]` inside its parent |
| `props` | the properties set in the Object Inspector; others take the palette defaults |
| `events` | event name to handler name |
| `anchors` | `["Left", "Top"]` and so on; stored, not used by the generated code yet |
| `props.tab_order` | the control's place in the tab order, written by **Edit Tab Order**; not used yet |

The designer sorts `props` and `events` by name, so a form diffs cleanly in version control. Bloodwork reads files written by hand too: missing `props`, `events`, `anchors`, `size` and `caption` get
their defaults.

The palette name and the type differ for some controls (`TextBox` is `Input`): [Designer palette](palette-reference.html).

## A whole form

The [tutorial](tutorial.html)'s form, shortened:

```json
{
  "name": "MainForm",
  "caption": "Tip calculator",
  "size": [320, 300],
  "components": [],
  "children": [
    { "type": "NumberInput", "name": "num_bill", "bounds": [16, 40, 160, 36], "anchors": ["Left", "Top"],
      "props": { "step": 5.0 }, "events": { "on_change": "num_bill_change" } },
    { "type": "Slider", "name": "sld_tip", "bounds": [16, 112, 288, 28], "anchors": ["Left", "Top"],
      "props": { "max": 0.3, "value": 0.15 }, "events": { "on_change": "sld_tip_change" } },
    { "type": "Label", "name": "lbl_result", "bounds": [16, 240, 288, 32], "anchors": ["Left", "Top"],
      "props": { "bold": true, "caption": "Each pays 0.00", "font_size": 20.0 } }
  ]
}
```

Lists are JSON strings with `\n` between items: `"items": "One\nTwo\nThree"`.

## Ids

Controls get blocks in the order they come in the file, children of a panel after their panel: the first control
2000, the next 3000, and so on. Drop-downs, menus, date pickers, comboboxes, hints, popovers, toasts, sheets, command palettes and dialogs are
written last in the
screen so they float, but keep their block.

## The form name in handlers

`MainForm` gives `frmMain`, `OrderForm` gives `frmOrder`, `Form2` gives `frmForm2`.

## Menus in the file

A MainMenu or PopupMenu keeps its items as `children` of type `MenuItem`, nested for sub-menus:

```json
{ "type": "MainMenu", "name": "mainMenu1", "bounds": [20, 20, 32, 32],
  "children": [
    { "type": "MenuItem", "name": "mnu_file", "props": { "caption": "&File" },
      "children": [
        { "type": "MenuItem", "name": "mnu_new", "props": { "caption": "&New", "shortcut": "Ctrl+N" },
          "events": { "on_click": "mnu_new_click" } },
        { "type": "MenuItem", "name": "mnu_sep", "props": { "caption": "-" } }
      ] }
  ] }
```

Edit them with the [menu designer](menu-designer.html) rather than by hand.
