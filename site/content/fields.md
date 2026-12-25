# Fields at run time

The generated form struct has one field for each value your code can read or change, plus your data. A handler
reaches them through the form: `frmMain.lbl_total`, `frmMain.lst_people_items`.

```blood
@derive(std.Json) pub struct MainForm {
    lbl_total: str = "0.00"            // a Label: its text
    sld_tip: f32 = 0.15                // a Slider: its value
    lst_people: i64 = 0                // a ListBox: the chosen row
    lst_people_items: str = "Ann\nBob" // ... and its rows
    data: MainFormData = MainFormData {}
    closed: bool = false
}
```


<figure class="shot"><img width="1200" height="760" src="assets/shots/code-completion.webp" alt="The editor completes frmMain. with the form's fields." loading="lazy"><figcaption>The editor completes frmMain. with the form's fields.</figcaption></figure>

## The rules

| Rule | Means |
|---|---|
| the field is named after the control | `<name>` is the control's name; some controls add `<name>_items`, `<name>_open`… |
| it starts at the property | a field's default is the value you set in the Object Inspector (the "Starts as" column) |
| setting it shows it | after your handler returns, the form is drawn again from its fields |
| reading it gives what the user did | in a handler the field already holds the new text, number, index or bool |
| lists are text | items are one a line: `"One\nTwo\nThree"`; indexes count from 0 |
| everything else is fixed | colours, fonts, sizes and positions come from the designer and do not change at run time |

Change a list and its index together, so the index stays in range:

```blood
frmMain.lst_people_items = "Ann\nBob\nCleo"
frmMain.lst_people = 0
```

Read the chosen item from a list:

```blood
let rows = frmMain.lst_people_items.split("\n")
let who = rows[frmMain.lst_people.to_u64()].clone()
```

Show and hide an overlay:

```blood
frmMain.dlg_confirm = true     // the dialog opens
frmMain.tst_saved_shown = true // the toast shows
frmMain.spn_busy = false       // the spinner goes
```

## Every control

## Basic

| Control | Field | Type | Holds | Starts as |
|---|---|---|---|---|
| Label | `<name>` | `str` | the text | `caption` |
| Button | `<name>` | `str` | the caption | `caption` |
| ToggleButton | `<name>` | `bool` | down (`true`) or up | `checked` |
| Panel | (none) | | | |
| Divider | (none) | | | |
| Badge | `<name>` | `str` | the text | `caption` |
| Image | `<name>` | `str` | the picture: a path or `asset:/name.png` | `src` |
| Link | `<name>` | `str` | the text | `caption` |
| Avatar | `<name>` | `str` | the name (initials are drawn from it) | `caption` |
| Chip | `<name>` | `bool` | on or off | `checked` |

## Lists

| Control | Field | Type | Holds | Starts as |
|---|---|---|---|---|
| ListBox | `<name>` | `i64` | the chosen row, from 0 | `selected` |
|  | `<name>_items` | `str` | the rows, one a line | `items` |
| Tabs | `<name>` | `i64` | the chosen tab, from 0 | `selected` |
|  | `<name>_items` | `str` | the titles, one a line | `items` |
| PopupMenu | `<name>` | `i64` | the command picked last, from 0 |  |
|  | `<name>_items` | `str` | the commands, one a line | `items` |
|  | `<name>_open` | `bool` | the list is open |  |
| Breadcrumb | `<name>` | `i64` | the place pressed, from 0 |  |
|  | `<name>_items` | `str` | the places, one a line | `items` |
| Accordion | `<name>` | `i64` | the open section, `-1` none | `selected` |
|  | `<name>_items` | `str` | sections: `Title<TAB>Text`, one a line | `items` |
| Toolbar | `<name>` | `i64` | the button pressed, from 0 (`-1` none yet) |  |
|  | `<name>_items` | `str` | the buttons, one a line | `items` |
| NavBar | `<name>` | `str` | the title | `caption` |
|  | `<name>_back` | `str` | the back text (empty: no back) | `back` |
|  | `<name>_items` | `str` | the actions, one a line | `items` |
|  | `<name>_choice` | `i64` | the press: `-1` back, else the action |  |
| Combobox | `<name>` | `str` | the text | `value` |
|  | `<name>_items` | `str` | the suggestions, one a line | `items` |
|  | `<name>_open` | `bool` | the suggestions show |  |

## Inputs

| Control | Field | Type | Holds | Starts as |
|---|---|---|---|---|
| TextBox | `<name>` | `str` | the text | `value` |
| NumberInput | `<name>` | `f64` | the number | `value` |
| CheckBox | `<name>` | `bool` | ticked | `checked` |
| RadioButton | `<name>` | `bool` | on | `checked` |
| Switch | `<name>` | `bool` | on | `checked` |
| Slider | `<name>` | `f32` | the value, between `min` and `max` | `value` |
| Segmented | `<name>` | `i64` | the chosen item, from 0 | `selected` |
|  | `<name>_items` | `str` | the items, one a line | `items` |
| ComboBox | `<name>` | `i64` | the chosen item, from 0 | `selected` |
|  | `<name>_items` | `str` | the items, one a line | `items` |
|  | `<name>_open` | `bool` | the list is open |  |
| Memo | `<name>` | `str` | the text, lines joined with `\n` | `value` |
| PasswordBox | `<name>` | `str` | the text typed | `value` |
| SearchBox | `<name>` | `str` | the text | `value` |
| Rating | `<name>` | `i64` | the stars given | `value` |
|  | `<name>_count` | `i64` | how many stars | `count` |
| ToggleGroup | `<name>` | `str` | the items on, as `,0,2,` | `selected` |
|  | `<name>_items` | `str` | the items, one a line | `items` |
| ColorPicker | `<name>` | `str` | the colour, `#rrggbb` | `value` |
| OtpInput | `<name>` | `str` | the code typed |  |
|  | `<name>_length` | `i64` | how many cells | `length` |

## Dates

| Control | Field | Type | Holds | Starts as |
|---|---|---|---|---|
| Calendar | `<name>` | `str` | the date, `YYYY-MM-DD` | `value` |
|  | `<name>_month` | `str` | the month shown, `YYYY-MM` (empty: the date's) |  |
| DatePicker | `<name>` | `str` | the date, `YYYY-MM-DD` (empty: none) | `value` |
|  | `<name>_month` | `str` | the month shown |  |
|  | `<name>_open` | `bool` | the calendar is open |  |
| TimeField | `<name>` | `str` | the time, `HH:MM` | `value` |

## Data

| Control | Field | Type | Holds | Starts as |
|---|---|---|---|---|
| Grid | `<name>` | `i64` | the chosen row, from 0 (`-1` none) | `selected` |
|  | `<name>_columns` | `str` | the headings, tab-separated | `columns` |
|  | `<name>_rows` | `str` | the rows, one a line, cells tab-separated | `rows` |
| TreeView | `<name>` | `i64` | the chosen line, from 0 (`-1` none) | `selected` |
|  | `<name>_items` | `str` | the lines; two spaces per level | `items` |
|  | `<name>_expanded` | `str` | the open lines, as `,0,3,` | `expanded` |
| BarChart | `<name>` | `str` | the values, comma-separated | `values` |
|  | `<name>_labels` | `str` | the labels, one a line | `labels` |
| Pagination | `<name>` | `i64` | the page, from 0 | `selected` |
|  | `<name>_pages` | `i64` | how many pages | `pages` |
| LineChart | `<name>` | `str` | the series: one a line, values comma-separated | `series` |
|  | `<name>_labels` | `str` | the labels, one a line | `labels` |
| DonutChart | `<name>` | `str` | the values, comma-separated | `values` |
|  | `<name>_labels` | `str` | the labels, one a line | `labels` |
| StatCard | `<name>` | `str` | the value | `value` |
|  | `<name>_caption` | `str` | the caption | `caption` |
|  | `<name>_change` | `str` | the change line (`+12%`) | `change` |
| Timeline | `<name>` | `str` | the events: `When<TAB>What`, one a line | `items` |
| DiffView | `<name>_old` | `str` | the old text | `old` |
|  | `<name>_new` | `str` | the new text | `new` |
| Markdown | `<name>` | `str` | the Markdown text | `value` |

## Feedback

| Control | Field | Type | Holds | Starts as |
|---|---|---|---|---|
| ProgressBar | `<name>` | `f32` | the fill, 0 to 1 | `value` |
| Alert | `<name>` | `str` | the title | `caption` |
|  | `<name>_message` | `str` | the line under it | `message` |
|  | `<name>_kind` | `str` | `success`, `warning`, `error` or `info` | `kind` |
| Steps | `<name>` | `i64` | the current step, from 0 | `selected` |
|  | `<name>_items` | `str` | the steps, one a line | `items` |
| Spinner | `<name>` | `bool` | shown and turning | `checked` |
| Toast | `<name>` | `str` | the text | `caption` |
|  | `<name>_shown` | `bool` | shown | `checked` |
| Hint | `<name>` | `str` | the text | `caption` |
|  | `<name>_shown` | `bool` | shown | `checked` |
| Dialog | `<name>` | `bool` | open | `checked` |
|  | `<name>_title` | `str` | the title | `caption` |
|  | `<name>_message` | `str` | the text | `message` |
|  | `<name>_items` | `str` | the buttons, one a line | `items` |
|  | `<name>_choice` | `i64` | the button pressed, from 0 |  |
| Popover | `<name>` | `bool` | shown | `checked` |
|  | `<name>_title` | `str` | the title | `caption` |
|  | `<name>_text` | `str` | the text | `message` |
| BottomSheet | `<name>` | `bool` | open | `checked` |
|  | `<name>_title` | `str` | the title | `caption` |
|  | `<name>_text` | `str` | the text | `message` |
|  | `<name>_items` | `str` | the buttons, one a line | `items` |
|  | `<name>_choice` | `i64` | the button pressed (`-1` closed outside) |  |
| CommandPalette | `<name>` | `bool` | open | `checked` |
|  | `<name>_query` | `str` | the text typed |  |
|  | `<name>_items` | `str` | the commands, one a line | `items` |
|  | `<name>_choice` | `i64` | the command run: its line in `_items` |  |
| EmptyState | `<name>` | `str` | the title | `caption` |
|  | `<name>_text` | `str` | the line under it | `message` |
| Skeleton | `<name>` | `bool` | shown | `checked` |
| KeyCap | `<name>` | `str` | the key's text | `caption` |
| AvatarGroup | `<name>` | `str` | the names, one a line | `items` |

## Media

| Control | Field | Type | Holds | Starts as |
|---|---|---|---|---|
| Carousel | `<name>` | `i64` | the picture shown, from 0 |  |
|  | `<name>_items` | `str` | the pictures, one a line | `items` |
| WebBrowser | `<name>` | `str` | the address | `src` |
| MediaPlayer | `<name>` | `str` | the source: a path or `asset:/clip.mp4` | `src` |

`<TAB>` is a tab character (`\t` in a Blood string).

## Not fields

| Not a field | Because |
|---|---|
| colours, font sizes, radius, bold | designer-only today |
| position and size | fixed at design time |
| `placeholder`, `step`, `min`, `max`, `group` | designer-only |
| a control's visibility | only overlays have a "shown" field |
| enabled / disabled | not there yet |

For anything the form cannot change at run time, write the screen in code with `cell.Ui` instead
([Writing apps in Blood](../bloodcell/blood-api.html)).
