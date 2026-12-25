# TUI

The controls of a terminal (TUI) form: Bloodcell TUI on batatui, drawn on a character grid. Only a terminal form shows this page; it shows no other page.

<figure class="shot small"><img width="300" height="258" src="assets/shots/palette-tui.webp" alt="The TUI page of the Tool Palette" loading="lazy"><figcaption>The TUI page of the Tool Palette: 53 controls.</figcaption></figure>

<div class="ctl-list">
<a href="#label">Label</a>
<a href="#button">Button</a>
<a href="#edit">Edit</a>
<a href="#memo">Memo</a>
<a href="#maskededit">MaskedEdit</a>
<a href="#numberedit">NumberEdit</a>
<a href="#dateedit">DateEdit</a>
<a href="#checkbox">CheckBox</a>
<a href="#switch">Switch</a>
<a href="#radiogroup">RadioGroup</a>
<a href="#combobox">ComboBox</a>
<a href="#listbox">ListBox</a>
<a href="#table">Table</a>
<a href="#datagrid">DataGrid</a>
<a href="#tree">Tree</a>
<a href="#tabs">Tabs</a>
<a href="#panel">Panel</a>
<a href="#scrollbox">ScrollBox</a>
<a href="#splitpane">SplitPane</a>
<a href="#collapsible">Collapsible</a>
<a href="#menubar">MenuBar</a>
<a href="#popupmenu">PopupMenu</a>
<a href="#statusbar">StatusBar</a>
<a href="#keyhelp">KeyHelp</a>
<a href="#shortcuts">Shortcuts</a>
<a href="#gauge">Gauge</a>
<a href="#linegauge">LineGauge</a>
<a href="#sparkline">Sparkline</a>
<a href="#barchart">BarChart</a>
<a href="#chart">Chart</a>
<a href="#piechart">PieChart</a>
<a href="#canvas">Canvas</a>
<a href="#calendar">Calendar</a>
<a href="#spinner">Spinner</a>
<a href="#slider">Slider</a>
<a href="#scrollbar">Scrollbar</a>
<a href="#log">Log</a>
<a href="#messagelist">MessageList</a>
<a href="#markdown">Markdown</a>
<a href="#bigtext">BigText</a>
<a href="#qrcode">QrCode</a>
<a href="#image">Image</a>
<a href="#link">Link</a>
<a href="#statusdot">StatusDot</a>
<a href="#alarmbanner">AlarmBanner</a>
<a href="#toast">Toast</a>
<a href="#confirmdialog">ConfirmDialog</a>
<a href="#inputdialog">InputDialog</a>
<a href="#filepicker">FilePicker</a>
<a href="#commandpalette">CommandPalette</a>
<a href="#terminal">Terminal</a>
<a href="#timer">Timer</a>
<a href="#tabsheet">TabSheet</a>
</div>

Terminal forms are designed like window forms; see [Terminal apps](tui-apps.html). The controls run in any terminal, also over SSH ([Bloodcell › Terminal](../bloodcell/tui.html)).

## Label

<div class="ctl"><div class="meta">

Text in the terminal (batatui Paragraph, wraps).

| | |
|---|---|
| Palette name | Label |
| Type in the .form file | `TuiLabel` |
| Name prefix | `lbl` (`lbl1`, `lbl2`…) |
| Size when placed | 120 × 20 (character-grid pixels: 10 × 20 a cell) |

</div><div class="pic"><img width="160" height="60" src="assets/controls/TuiLabel.webp" alt="Label as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Label` |  |
| `alignment` | Appearance | choice | `Left` |  — `Left`, `Center`, `Right` |
| `bold` | Appearance | check box | ✗ |  |
| `color` | Appearance | colour | — | Text colour (empty: the theme's) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn lbl1_click(mut frmMain: MainForm)` | A mouse click on it. |

## Button

<div class="ctl"><div class="meta">

A push button: Enter / Space / click. Default: Enter anywhere presses it; Cancel: Esc.

| | |
|---|---|
| Palette name | Button |
| Type in the .form file | `TuiButton` |
| Name prefix | `btn` (`btn1`, `btn2`…) |
| Size when placed | 100 × 20 (character-grid pixels: 10 × 20 a cell) |
| Default event | `on_click` (double-click the control) |

</div><div class="pic"><img width="140" height="60" src="assets/controls/TuiButton.webp" alt="Button as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `OK` |  |
| `default` | Behavior | check box | ✗ | Enter on the form presses it |
| `cancel` | Behavior | check box | ✗ | Esc on the form presses it |
| `enabled` | Behavior | check box | ✓ |  |
| `color` | Appearance | colour | — | Colour of a Default button |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` (default) | `fn btn1_click(mut frmMain: MainForm)` | Enter / Space on it, or a mouse click. |

## Edit

<div class="ctl"><div class="meta">

A one-line text field with a cursor.

| | |
|---|---|
| Palette name | Edit |
| Type in the .form file | `TuiEdit` |
| Name prefix | `edt` (`edt1`, `edt2`…) |
| Size when placed | 200 × 20 (character-grid pixels: 10 × 20 a cell) |
| Default event | `on_change` (double-click the control) |

</div><div class="pic"><img width="240" height="60" src="assets/controls/TuiEdit.webp" alt="Edit as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `text` | Content | text | — |  |
| `placeholder` | Appearance | text | — | Shown while empty |
| `password` | Behavior | check box | ✗ | Shows • for each character |
| `max_length` | Behavior | whole number | `0` | 0: no limit |
| `enabled` | Behavior | check box | ✓ |  |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn edt1_change(mut frmMain: MainForm)` | The user changed the value (read it with frmMain.ui.text / value / index / checked). |
| `on_enter` | `fn edt1_enter(mut frmMain: MainForm)` | Enter pressed in the field. |
| `on_click` | `fn edt1_click(mut frmMain: MainForm)` | A mouse click on it. |

## Memo

<div class="ctl"><div class="meta">

Several lines of text: Enter adds a line, arrows move.

| | |
|---|---|
| Palette name | Memo |
| Type in the .form file | `TuiMemo` |
| Name prefix | `mmo` (`mmo1`, `mmo2`…) |
| Size when placed | 300 × 120 (character-grid pixels: 10 × 20 a cell) |
| Default event | `on_change` (double-click the control) |

</div><div class="pic"><img width="340" height="160" src="assets/controls/TuiMemo.webp" alt="Memo as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `text` | Content | … text editor | — |  |
| `title` | Appearance | text | — |  |
| `read_only` | Behavior | check box | ✗ |  |
| `word_wrap` | Appearance | check box | ✓ |  |
| `border` | Appearance | choice | `Rounded` | Frame lines — `Rounded`, `Plain`, `Double`, `Thick`, `None` |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn mmo1_change(mut frmMain: MainForm)` | The user changed the value (read it with frmMain.ui.text / value / index / checked). |
| `on_click` | `fn mmo1_click(mut frmMain: MainForm)` | A mouse click on it. |

## MaskedEdit

<div class="ctl"><div class="meta">

A field with a mask: 9 a digit, A a letter, * anything; other characters as written.

| | |
|---|---|
| Palette name | MaskedEdit |
| Type in the .form file | `TuiMaskedEdit` |
| Name prefix | `msk` (`msk1`, `msk2`…) |
| Size when placed | 180 × 20 (character-grid pixels: 10 × 20 a cell) |
| Default event | `on_change` (double-click the control) |

</div><div class="pic"><img width="220" height="60" src="assets/controls/TuiMaskedEdit.webp" alt="MaskedEdit as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `mask` | Content | text | `(999) 999-9999` |  |
| `text` | Content | text | — | What was typed (no mask characters) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn msk1_change(mut frmMain: MainForm)` | The user changed the value (read it with frmMain.ui.text / value / index / checked). |
| `on_enter` | `fn msk1_enter(mut frmMain: MainForm)` | Enter pressed in the field. |
| `on_click` | `fn msk1_click(mut frmMain: MainForm)` | A mouse click on it. |

## NumberEdit

<div class="ctl"><div class="meta">

A number: type it, or Up / Down / PgUp / PgDn.

| | |
|---|---|
| Palette name | NumberEdit |
| Type in the .form file | `TuiNumberEdit` |
| Name prefix | `num` (`num1`, `num2`…) |
| Size when placed | 120 × 20 (character-grid pixels: 10 × 20 a cell) |
| Default event | `on_change` (double-click the control) |

</div><div class="pic"><img width="160" height="60" src="assets/controls/TuiNumberEdit.webp" alt="NumberEdit as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `value` | Content | number | `1.0` |  |
| `min` | Behavior | number | `0.0` |  |
| `max` | Behavior | number | `100.0` |  |
| `step` | Behavior | number | `1.0` |  |
| `decimals` | Appearance | whole number | `0` |  |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn num1_change(mut frmMain: MainForm)` | The user changed the value (read it with frmMain.ui.text / value / index / checked). |
| `on_click` | `fn num1_click(mut frmMain: MainForm)` | A mouse click on it. |

## DateEdit

<div class="ctl"><div class="meta">

A date YYYY-MM-DD: Left / Right pick the part, Up / Down change it.

| | |
|---|---|
| Palette name | DateEdit |
| Type in the .form file | `TuiDateEdit` |
| Name prefix | `dte` (`dte1`, `dte2`…) |
| Size when placed | 140 × 20 (character-grid pixels: 10 × 20 a cell) |
| Default event | `on_change` (double-click the control) |

</div><div class="pic"><img width="180" height="60" src="assets/controls/TuiDateEdit.webp" alt="DateEdit as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `date` | Content | … calendar | `2026-12-24` |  |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn dte1_change(mut frmMain: MainForm)` | The user changed the value (read it with frmMain.ui.text / value / index / checked). |
| `on_click` | `fn dte1_click(mut frmMain: MainForm)` | A mouse click on it. |

## CheckBox

<div class="ctl"><div class="meta">

[x] Caption: Space / Enter / click toggle it.

| | |
|---|---|
| Palette name | CheckBox |
| Type in the .form file | `TuiCheckBox` |
| Name prefix | `chk` (`chk1`, `chk2`…) |
| Size when placed | 160 × 20 (character-grid pixels: 10 × 20 a cell) |
| Default event | `on_change` (double-click the control) |

</div><div class="pic"><img width="200" height="60" src="assets/controls/TuiCheckBox.webp" alt="CheckBox as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `CheckBox` |  |
| `checked` | Content | check box | ✗ |  |
| `enabled` | Behavior | check box | ✓ |  |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn chk1_change(mut frmMain: MainForm)` | The user changed the value (read it with frmMain.ui.text / value / index / checked). |
| `on_click` | `fn chk1_click(mut frmMain: MainForm)` | A mouse click on it. |

## Switch

<div class="ctl"><div class="meta">

An on / off switch.

| | |
|---|---|
| Palette name | Switch |
| Type in the .form file | `TuiSwitch` |
| Name prefix | `sw` (`sw1`, `sw2`…) |
| Size when placed | 160 × 20 (character-grid pixels: 10 × 20 a cell) |
| Default event | `on_change` (double-click the control) |

</div><div class="pic"><img width="200" height="60" src="assets/controls/TuiSwitch.webp" alt="Switch as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Wi-Fi` |  |
| `checked` | Content | check box | ✗ |  |
| `enabled` | Behavior | check box | ✓ |  |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn sw1_change(mut frmMain: MainForm)` | The user changed the value (read it with frmMain.ui.text / value / index / checked). |
| `on_click` | `fn sw1_click(mut frmMain: MainForm)` | A mouse click on it. |

## RadioGroup

<div class="ctl"><div class="meta">

One choice of several (Up / Down).

| | |
|---|---|
| Palette name | RadioGroup |
| Type in the .form file | `TuiRadioGroup` |
| Name prefix | `rg` (`rg1`, `rg2`…) |
| Size when placed | 200 × 100 (character-grid pixels: 10 × 20 a cell) |
| Default event | `on_change` (double-click the control) |

</div><div class="pic"><img width="240" height="140" src="assets/controls/TuiRadioGroup.webp" alt="RadioGroup as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `title` | Appearance | text | `Choose` |  |
| `items` | Content | … list editor | `Option 1 ⏎ Option 2 ⏎ Option 3` | One a line |
| `item_index` | Content | whole number | `0` |  |
| `border` | Appearance | choice | `Rounded` | Frame lines — `Rounded`, `Plain`, `Double`, `Thick`, `None` |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn rg1_change(mut frmMain: MainForm)` | The user changed the value (read it with frmMain.ui.text / value / index / checked). |
| `on_click` | `fn rg1_click(mut frmMain: MainForm)` | A mouse click on it. |

## ComboBox

<div class="ctl"><div class="meta">

A drop-down list: Enter opens it, Up / Down change the choice.

| | |
|---|---|
| Palette name | ComboBox |
| Type in the .form file | `TuiComboBox` |
| Name prefix | `cb` (`cb1`, `cb2`…) |
| Size when placed | 160 × 20 (character-grid pixels: 10 × 20 a cell) |
| Default event | `on_change` (double-click the control) |

</div><div class="pic"><img width="200" height="60" src="assets/controls/TuiComboBox.webp" alt="ComboBox as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `items` | Content | … list editor | `Small ⏎ Medium ⏎ Large` | One a line |
| `item_index` | Content | whole number | `0` |  |
| `placeholder` | Appearance | text | — | Shown with nothing chosen |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn cb1_change(mut frmMain: MainForm)` | The user changed the value (read it with frmMain.ui.text / value / index / checked). |
| `on_click` | `fn cb1_click(mut frmMain: MainForm)` | A mouse click on it. |

## ListBox

<div class="ctl"><div class="meta">

A list (batatui List): arrows, PgUp / PgDn, Home / End, clicks.

| | |
|---|---|
| Palette name | ListBox |
| Type in the .form file | `TuiListBox` |
| Name prefix | `lb` (`lb1`, `lb2`…) |
| Size when placed | 200 × 160 (character-grid pixels: 10 × 20 a cell) |
| Default event | `on_select` (double-click the control) |

</div><div class="pic"><img width="240" height="200" src="assets/controls/TuiListBox.webp" alt="ListBox as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `title` | Appearance | text | — |  |
| `items` | Content | … list editor | `Item 1 ⏎ Item 2 ⏎ Item 3` | One a line |
| `item_index` | Content | whole number | `0` |  |
| `border` | Appearance | choice | `Rounded` | Frame lines — `Rounded`, `Plain`, `Double`, `Thick`, `None` |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_select` (default) | `fn lb1_select(mut frmMain: MainForm)` | Another row was selected (frmMain.ui.index("name"), frmMain.ui.item("name")). |
| `on_open` | `fn lb1_open(mut frmMain: MainForm, arg: str)` | Enter or a second click on a row; arg: the row's text (a FilePicker: the file's path). |
| `on_click` | `fn lb1_click(mut frmMain: MainForm)` | A mouse click on it. |

## Table

<div class="ctl"><div class="meta">

Rows and columns (batatui Table).

| | |
|---|---|
| Palette name | Table |
| Type in the .form file | `TuiTable` |
| Name prefix | `tbl` (`tbl1`, `tbl2`…) |
| Size when placed | 400 × 160 (character-grid pixels: 10 × 20 a cell) |
| Default event | `on_select` (double-click the control) |

</div><div class="pic"><img width="440" height="200" src="assets/controls/TuiTable.webp" alt="Table as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `title` | Appearance | text | — |  |
| `columns` | Content | … list editor | `Name:12\|City:12\|Age:5` | Title:width, separated by \| |
| `rows` | Content | … table editor | `Ada\|London\|36 ⏎ Linus\|Helsinki\|54 ⏎ Grace\|New …` | One row a line, cells separated by \| |
| `row_index` | Content | whole number | `0` |  |
| `border` | Appearance | choice | `Rounded` | Frame lines — `Rounded`, `Plain`, `Double`, `Thick`, `None` |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_select` (default) | `fn tbl1_select(mut frmMain: MainForm)` | Another row was selected (frmMain.ui.index("name"), frmMain.ui.item("name")). |
| `on_open` | `fn tbl1_open(mut frmMain: MainForm, arg: str)` | Enter or a second click on a row; arg: the row's text (a FilePicker: the file's path). |
| `on_click` | `fn tbl1_click(mut frmMain: MainForm)` | A mouse click on it. |

## DataGrid

<div class="ctl"><div class="meta">

A table that sorts (click a title, or &lt; &gt; to pick the column and s to reverse) and colours signed numbers.

| | |
|---|---|
| Palette name | DataGrid |
| Type in the .form file | `TuiDataGrid` |
| Name prefix | `dg` (`dg1`, `dg2`…) |
| Size when placed | 440 × 180 (character-grid pixels: 10 × 20 a cell) |
| Default event | `on_select` (double-click the control) |

</div><div class="pic"><img width="480" height="220" src="assets/controls/TuiDataGrid.webp" alt="DataGrid as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `title` | Appearance | text | — |  |
| `columns` | Content | … list editor | `Symbol:8\|Price:9\|Change:8\|Volume:9` | Title:width, separated by \| |
| `rows` | Content | … table editor | `AAPL\|227.48\|+1.24\|52.1M ⏎ MSFT\|415.10\|-0.82\|18…` | One row a line, cells separated by \| |
| `row_index` | Content | whole number | `0` |  |
| `sort_column` | Behavior | whole number | `-1` | -1: as written |
| `sort_descending` | Behavior | check box | ✗ |  |
| `signed_columns` | Appearance | text | `Change` | Columns whose + / - numbers are green / red |
| `border` | Appearance | choice | `Rounded` | Frame lines — `Rounded`, `Plain`, `Double`, `Thick`, `None` |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_select` (default) | `fn dg1_select(mut frmMain: MainForm)` | Another row was selected (frmMain.ui.index("name"), frmMain.ui.item("name")). |
| `on_open` | `fn dg1_open(mut frmMain: MainForm, arg: str)` | Enter or a second click on a row; arg: the row's text (a FilePicker: the file's path). |
| `on_sort` | `fn dg1_sort(mut frmMain: MainForm, arg: str)` | A column was sorted (click on its title, &lt; &gt; s keys); arg: the column number. |
| `on_click` | `fn dg1_click(mut frmMain: MainForm)` | A mouse click on it. |

## Tree

<div class="ctl"><div class="meta">

A tree: two leading spaces a level; Right / Left open and close, Enter opens a leaf.

| | |
|---|---|
| Palette name | Tree |
| Type in the .form file | `TuiTree` |
| Name prefix | `tv` (`tv1`, `tv2`…) |
| Size when placed | 240 × 200 (character-grid pixels: 10 × 20 a cell) |
| Default event | `on_select` (double-click the control) |

</div><div class="pic"><img width="280" height="240" src="assets/controls/TuiTree.webp" alt="Tree as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `title` | Appearance | text | — |  |
| `items` | Content | … tree editor | `Animals ⏎   Mammals ⏎     Cat …` | Two spaces a level |
| `item_index` | Content | whole number | `0` |  |
| `expanded` | Appearance | check box | ✓ | Every branch open at the start |
| `border` | Appearance | choice | `Rounded` | Frame lines — `Rounded`, `Plain`, `Double`, `Thick`, `None` |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_select` (default) | `fn tv1_select(mut frmMain: MainForm)` | Another row was selected (frmMain.ui.index("name"), frmMain.ui.item("name")). |
| `on_open` | `fn tv1_open(mut frmMain: MainForm, arg: str)` | Enter or a second click on a row; arg: the row's text (a FilePicker: the file's path). |
| `on_change` (default) | `fn tv1_change(mut frmMain: MainForm)` | The user changed the value (read it with frmMain.ui.text / value / index / checked). |
| `on_click` | `fn tv1_click(mut frmMain: MainForm)` | A mouse click on it. |

## Tabs

<div class="ctl"><div class="meta">

Pages with a tab strip (Left / Right, clicks). Style Wizard: no strip; Next / Back buttons change active_page.

| | |
|---|---|
| Palette name | Tabs |
| Type in the .form file | `TuiTabs` |
| Name prefix | `tabs` (`tabs1`, `tabs2`…) |
| Size when placed | 500 × 280 (character-grid pixels: 10 × 20 a cell) |
| Default event | `on_change` (double-click the control) |

</div><div class="pic"><img width="540" height="320" src="assets/controls/TuiTabs.webp" alt="Tabs as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `active_page` | Content | whole number | `0` |  |
| `style` | Appearance | choice | `Tabs` |  — `Tabs`, `Wizard` |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn tabs1_change(mut frmMain: MainForm)` | The user changed the value (read it with frmMain.ui.text / value / index / checked). |
| `on_click` | `fn tabs1_click(mut frmMain: MainForm)` | A mouse click on it. |

## Panel

<div class="ctl"><div class="meta">

A frame that holds controls.

| | |
|---|---|
| Palette name | Panel |
| Type in the .form file | `TuiPanel` |
| Name prefix | `pnl` (`pnl1`, `pnl2`…) |
| Size when placed | 300 × 160 (character-grid pixels: 10 × 20 a cell) |

</div><div class="pic"><img width="340" height="200" src="assets/controls/TuiPanel.webp" alt="Panel as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `title` | Appearance | text | `Panel` |  |
| `border` | Appearance | choice | `Rounded` | Frame lines — `Rounded`, `Plain`, `Double`, `Thick`, `None` |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn pnl1_click(mut frmMain: MainForm)` | A mouse click on it. |

## ScrollBox

<div class="ctl"><div class="meta">

A frame whose controls scroll (the wheel, or Tab into a control below).

| | |
|---|---|
| Palette name | ScrollBox |
| Type in the .form file | `TuiScrollBox` |
| Name prefix | `sb` (`sb1`, `sb2`…) |
| Size when placed | 300 × 160 (character-grid pixels: 10 × 20 a cell) |

</div><div class="pic"><img width="340" height="200" src="assets/controls/TuiScrollBox.webp" alt="ScrollBox as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `title` | Appearance | text | `Details` |  |
| `border` | Appearance | choice | `Rounded` | Frame lines — `Rounded`, `Plain`, `Double`, `Thick`, `None` |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn sb1_click(mut frmMain: MainForm)` | A mouse click on it. |

## SplitPane

<div class="ctl"><div class="meta">

Two sides: its first two controls fill them.

| | |
|---|---|
| Palette name | SplitPane |
| Type in the .form file | `TuiSplitPane` |
| Name prefix | `split` (`split1`, `split2`…) |
| Size when placed | 400 × 200 (character-grid pixels: 10 × 20 a cell) |

</div><div class="pic"><img width="440" height="240" src="assets/controls/TuiSplitPane.webp" alt="SplitPane as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `orientation` | Appearance | choice | `Vertical` | Vertical: left \| right — `Vertical`, `Horizontal` |
| `ratio` | Appearance | whole number | `50` | Percent for the first side |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn split1_click(mut frmMain: MainForm)` | A mouse click on it. |

## Collapsible

<div class="ctl"><div class="meta">

A section that opens and closes (Space / Enter / click on its header).

| | |
|---|---|
| Palette name | Collapsible |
| Type in the .form file | `TuiCollapsible` |
| Name prefix | `col` (`col1`, `col2`…) |
| Size when placed | 300 × 120 (character-grid pixels: 10 × 20 a cell) |
| Default event | `on_change` (double-click the control) |

</div><div class="pic"><img width="340" height="160" src="assets/controls/TuiCollapsible.webp" alt="Collapsible as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `title` | Appearance | text | `Advanced` |  |
| `open` | Content | check box | ✓ |  |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn col1_change(mut frmMain: MainForm)` | The user changed the value (read it with frmMain.ui.text / value / index / checked). |
| `on_click` | `fn col1_click(mut frmMain: MainForm)` | A mouse click on it. |

## MenuBar

<div class="ctl"><div class="meta">

The menu bar: F10 or a click opens it. Menus: "&File: &New|&Open|-|&Quit; &Help: &About"; a tab and text after a caption is its shortcut label.

| | |
|---|---|
| Palette name | MenuBar |
| Type in the .form file | `TuiMenuBar` |
| Name prefix | `menu` (`menu1`, `menu2`…) |
| Size when placed | 800 × 20 (character-grid pixels: 10 × 20 a cell) |
| Default event | `on_item` (double-click the control) |

</div><div class="pic"><img width="840" height="60" src="assets/controls/TuiMenuBar.webp" alt="MenuBar as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `menus` | Content | … text editor | `&File: &New\|&Open\|&Save\|-\|&Quit; &Edit: Cu&t\|&…` |  |
| `right_text` | Appearance | text | — | Shown at the right end |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_item` (default) | `fn menu1_item(mut frmMain: MainForm, arg: str)` | A menu item / command was picked; arg: its caption (a command palette: its id). |
| `on_click` | `fn menu1_click(mut frmMain: MainForm)` | A mouse click on it. |

## PopupMenu

<div class="ctl"><div class="meta">

A menu that opens on a right click (over its target control, or anywhere), or with frmMain.ui.popup("name", x, y).

| | |
|---|---|
| Palette name | PopupMenu |
| Type in the .form file | `TuiPopupMenu` |
| Name prefix | `pm` (`pm1`, `pm2`…) |
| Kind | non-visual: it sits in the components strip under the form |
| Default event | `on_item` (double-click the control) |

</div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `items` | Content | … list editor | `Cu&t\|&Copy\|&Paste\|-\|Select &All` | Separated by \| |
| `target` | Behavior | text | — | Control it belongs to (empty: the whole form) |

| Event | Handler | When |
|---|---|---|
| `on_item` (default) | `fn pm1_item(mut frmMain: MainForm, arg: str)` | A menu item / command was picked; arg: its caption (a command palette: its id). |

## StatusBar

<div class="ctl"><div class="meta">

A status line; panels separated by |.

| | |
|---|---|
| Palette name | StatusBar |
| Type in the .form file | `TuiStatusBar` |
| Name prefix | `status` (`status1`, `status2`…) |
| Size when placed | 800 × 20 (character-grid pixels: 10 × 20 a cell) |

</div><div class="pic"><img width="840" height="60" src="assets/controls/TuiStatusBar.webp" alt="StatusBar as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `panels` | Content | text | `Ready\|Ln 1, Col 1` |  |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn status1_click(mut frmMain: MainForm)` | A mouse click on it. |

## KeyHelp

<div class="ctl"><div class="meta">

The keys an app uses: "q=quit, ?=help".

| | |
|---|---|
| Palette name | KeyHelp |
| Type in the .form file | `TuiKeyHelp` |
| Name prefix | `keys` (`keys1`, `keys2`…) |
| Size when placed | 400 × 20 (character-grid pixels: 10 × 20 a cell) |

</div><div class="pic"><img width="440" height="60" src="assets/controls/TuiKeyHelp.webp" alt="KeyHelp as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `keys` | Content | text | `Tab=next, Enter=open, q=quit` |  |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn keys1_click(mut frmMain: MainForm)` | A mouse click on it. |

## Shortcuts

<div class="ctl"><div class="meta">

Key bindings for the whole form: "q=quit, F5=refresh" fires OnItem("quit").

| | |
|---|---|
| Palette name | Shortcuts |
| Type in the .form file | `TuiShortcuts` |
| Name prefix | `sc` (`sc1`, `sc2`…) |
| Kind | non-visual: it sits in the components strip under the form |
| Default event | `on_item` (double-click the control) |

</div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `keys` | Content | text | `q=quit, F5=refresh` |  |
| `enabled` | Behavior | check box | ✓ |  |

| Event | Handler | When |
|---|---|---|
| `on_item` (default) | `fn sc1_item(mut frmMain: MainForm, arg: str)` | A menu item / command was picked; arg: its caption (a command palette: its id). |

## Gauge

<div class="ctl"><div class="meta">

Progress as a filled bar (batatui Gauge).

| | |
|---|---|
| Palette name | Gauge |
| Type in the .form file | `TuiGauge` |
| Name prefix | `gauge` (`gauge1`, `gauge2`…) |
| Size when placed | 300 × 20 (character-grid pixels: 10 × 20 a cell) |

</div><div class="pic"><img width="340" height="60" src="assets/controls/TuiGauge.webp" alt="Gauge as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `position` | Content | whole number | `40` |  |
| `max` | Behavior | whole number | `100` |  |
| `label` | Appearance | text | — |  |
| `title` | Appearance | text | — | A frame with this title |
| `color` | Appearance | colour | — |  |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn gauge1_click(mut frmMain: MainForm)` | A mouse click on it. |

## LineGauge

<div class="ctl"><div class="meta">

Progress on one line (batatui LineGauge).

| | |
|---|---|
| Palette name | LineGauge |
| Type in the .form file | `TuiLineGauge` |
| Name prefix | `lg` (`lg1`, `lg2`…) |
| Size when placed | 300 × 20 (character-grid pixels: 10 × 20 a cell) |

</div><div class="pic"><img width="340" height="60" src="assets/controls/TuiLineGauge.webp" alt="LineGauge as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `position` | Content | whole number | `40` |  |
| `max` | Behavior | whole number | `100` |  |
| `title` | Appearance | text | — |  |
| `color` | Appearance | colour | — |  |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn lg1_click(mut frmMain: MainForm)` | A mouse click on it. |

## Sparkline

<div class="ctl"><div class="meta">

A small chart of the last values (batatui Sparkline); frmMain.ui.push_value adds one.

| | |
|---|---|
| Palette name | Sparkline |
| Type in the .form file | `TuiSparkline` |
| Name prefix | `spark` (`spark1`, `spark2`…) |
| Size when placed | 300 × 60 (character-grid pixels: 10 × 20 a cell) |

</div><div class="pic"><img width="340" height="100" src="assets/controls/TuiSparkline.webp" alt="Sparkline as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `values` | Content | text | `1 4 2 6 3 8 5 9 4 7 6 8` | Numbers separated by spaces |
| `title` | Appearance | text | — |  |
| `color` | Appearance | colour | — |  |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn spark1_click(mut frmMain: MainForm)` | A mouse click on it. |

## BarChart

<div class="ctl"><div class="meta">

Bars with labels (batatui BarChart).

| | |
|---|---|
| Palette name | BarChart |
| Type in the .form file | `TuiBarChart` |
| Name prefix | `bars` (`bars1`, `bars2`…) |
| Size when placed | 360 × 200 (character-grid pixels: 10 × 20 a cell) |

</div><div class="pic"><img width="400" height="240" src="assets/controls/TuiBarChart.webp" alt="BarChart as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `values` | Content | … list editor | `Mon:4 ⏎ Tue:7 ⏎ Wed:5 …` | label:value, one a line |
| `title` | Appearance | text | — |  |
| `bar_width` | Appearance | whole number | `5` |  |
| `bar_gap` | Appearance | whole number | `1` |  |
| `horizontal` | Appearance | check box | ✗ |  |
| `max` | Appearance | whole number | `0` | 0: the largest value |
| `color` | Appearance | colour | — | Empty: a colour per bar |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn bars1_click(mut frmMain: MainForm)` | A mouse click on it. |

## Chart

<div class="ctl"><div class="meta">

Lines, dots or bars over time (batatui Chart, Braille dots); one series a line.

| | |
|---|---|
| Palette name | Chart |
| Type in the .form file | `TuiChart` |
| Name prefix | `chart` (`chart1`, `chart2`…) |
| Size when placed | 400 × 240 (character-grid pixels: 10 × 20 a cell) |

</div><div class="pic"><img width="440" height="280" src="assets/controls/TuiChart.webp" alt="Chart as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `series` | Content | … text editor | `CPU: 10 30 25 50 40 70 55 80 ⏎ GPU: 5 15 30 20…` | name: numbers |
| `title` | Appearance | text | — |  |
| `graph_type` | Appearance | choice | `Line` |  — `Line`, `Scatter`, `Bar`, `Area` |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn chart1_click(mut frmMain: MainForm)` | A mouse click on it. |

## PieChart

<div class="ctl"><div class="meta">

Shares of a whole (drawn on a batatui Canvas).

| | |
|---|---|
| Palette name | PieChart |
| Type in the .form file | `TuiPieChart` |
| Name prefix | `pie` (`pie1`, `pie2`…) |
| Size when placed | 360 × 200 (character-grid pixels: 10 × 20 a cell) |

</div><div class="pic"><img width="400" height="240" src="assets/controls/TuiPieChart.webp" alt="PieChart as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `values` | Content | … list editor | `Rent:1200 ⏎ Food:450 ⏎ Travel:300 …` | label:value, one a line |
| `title` | Appearance | text | — |  |
| `donut` | Appearance | check box | ✗ |  |
| `legend` | Appearance | check box | ✓ |  |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn pie1_click(mut frmMain: MainForm)` | A mouse click on it. |

## Canvas

<div class="ctl"><div class="meta">

Shapes in a 0-100 world (batatui Canvas): rect x y w h colour, line x1 y1 x2 y2 colour, circle x y r colour, point x y colour, label x y text.

| | |
|---|---|
| Palette name | Canvas |
| Type in the .form file | `TuiCanvas` |
| Name prefix | `cnv` (`cnv1`, `cnv2`…) |
| Size when placed | 300 × 200 (character-grid pixels: 10 × 20 a cell) |

</div><div class="pic"><img width="340" height="240" src="assets/controls/TuiCanvas.webp" alt="Canvas as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `shapes` | Content | … text editor | `rect 10 10 80 80 cyan ⏎ line 10 10 90 90 yello…` |  |
| `title` | Appearance | text | — |  |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn cnv1_click(mut frmMain: MainForm)` | A mouse click on it. |

## Calendar

<div class="ctl"><div class="meta">

A month (batatui Monthly): arrows move the day, PgUp / PgDn a month.

| | |
|---|---|
| Palette name | Calendar |
| Type in the .form file | `TuiCalendar` |
| Name prefix | `cal` (`cal1`, `cal2`…) |
| Size when placed | 240 × 200 (character-grid pixels: 10 × 20 a cell) |
| Default event | `on_change` (double-click the control) |

</div><div class="pic"><img width="280" height="240" src="assets/controls/TuiCalendar.webp" alt="Calendar as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `date` | Content | … calendar | — | YYYY-MM-DD (empty: today) |
| `title` | Appearance | text | — |  |
| `show_surrounding` | Appearance | check box | ✓ | Days of the months around |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn cal1_change(mut frmMain: MainForm)` | The user changed the value (read it with frmMain.ui.text / value / index / checked). |
| `on_click` (default) | `fn cal1_click(mut frmMain: MainForm)` | Enter / Space on it, or a mouse click. |

## Spinner

<div class="ctl"><div class="meta">

Something is busy.

| | |
|---|---|
| Palette name | Spinner |
| Type in the .form file | `TuiSpinner` |
| Name prefix | `spin` (`spin1`, `spin2`…) |
| Size when placed | 200 × 20 (character-grid pixels: 10 × 20 a cell) |

</div><div class="pic"><img width="240" height="60" src="assets/controls/TuiSpinner.webp" alt="Spinner as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Working…` |  |
| `spinning` | Behavior | check box | ✓ |  |
| `style` | Appearance | choice | `Dots` |  — `Dots`, `Line` |
| `interval_ms` | Behavior | whole number | `100` |  |
| `color` | Appearance | colour | — |  |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn spin1_click(mut frmMain: MainForm)` | A mouse click on it. |

## Slider

<div class="ctl"><div class="meta">

A value along a track: Left / Right, PgUp / PgDn, clicks.

| | |
|---|---|
| Palette name | Slider |
| Type in the .form file | `TuiSlider` |
| Name prefix | `sld` (`sld1`, `sld2`…) |
| Size when placed | 240 × 20 (character-grid pixels: 10 × 20 a cell) |
| Default event | `on_change` (double-click the control) |

</div><div class="pic"><img width="280" height="60" src="assets/controls/TuiSlider.webp" alt="Slider as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `position` | Content | whole number | `40` |  |
| `min` | Behavior | whole number | `0` |  |
| `max` | Behavior | whole number | `100` |  |
| `step` | Behavior | whole number | `1` |  |
| `show_value` | Appearance | check box | ✓ |  |
| `color` | Appearance | colour | — |  |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn sld1_change(mut frmMain: MainForm)` | The user changed the value (read it with frmMain.ui.text / value / index / checked). |
| `on_click` | `fn sld1_click(mut frmMain: MainForm)` | A mouse click on it. |

## Scrollbar

<div class="ctl"><div class="meta">

A scroll bar (batatui Scrollbar).

| | |
|---|---|
| Palette name | Scrollbar |
| Type in the .form file | `TuiScrollbar` |
| Name prefix | `scr` (`scr1`, `scr2`…) |
| Size when placed | 10 × 160 (character-grid pixels: 10 × 20 a cell) |

</div><div class="pic"><img width="50" height="200" src="assets/controls/TuiScrollbar.webp" alt="Scrollbar as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `orientation` | Appearance | choice | `Vertical` |  — `Vertical`, `Horizontal` |
| `position` | Content | whole number | `0` |  |
| `content_length` | Content | whole number | `100` |  |
| `viewport` | Content | whole number | `10` |  |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn scr1_click(mut frmMain: MainForm)` | A mouse click on it. |

## Log

<div class="ctl"><div class="meta">

Lines that come in (frmMain.ui.log("name", "INFO ...")): ERROR / WARN / INFO coloured; follows the end unless scrolled.

| | |
|---|---|
| Palette name | Log |
| Type in the .form file | `TuiLog` |
| Name prefix | `log` (`log1`, `log2`…) |
| Size when placed | 400 × 160 (character-grid pixels: 10 × 20 a cell) |

</div><div class="pic"><img width="440" height="200" src="assets/controls/TuiLog.webp" alt="Log as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `title` | Appearance | text | `Log` |  |
| `lines` | Content | … text editor | — |  |
| `max_lines` | Behavior | whole number | `1000` |  |
| `show_time` | Appearance | check box | ✓ |  |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn log1_click(mut frmMain: MainForm)` | A mouse click on it. |

## MessageList

<div class="ctl"><div class="meta">

Messages: from|subject|date|flags a line (u: unread, s: starred).

| | |
|---|---|
| Palette name | MessageList |
| Type in the .form file | `TuiMessageList` |
| Name prefix | `msgs` (`msgs1`, `msgs2`…) |
| Size when placed | 500 × 160 (character-grid pixels: 10 × 20 a cell) |
| Default event | `on_select` (double-click the control) |

</div><div class="pic"><img width="540" height="200" src="assets/controls/TuiMessageList.webp" alt="MessageList as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `title` | Appearance | text | — |  |
| `items` | Content | … text editor | `Ada\|Engine notes\|09:12\|u ⏎ Linus\|Patch review\|…` |  |
| `item_index` | Content | whole number | `0` |  |
| `dim_read` | Appearance | check box | ✓ |  |
| `border` | Appearance | choice | `Rounded` | Frame lines — `Rounded`, `Plain`, `Double`, `Thick`, `None` |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_select` (default) | `fn msgs1_select(mut frmMain: MainForm)` | Another row was selected (frmMain.ui.index("name"), frmMain.ui.item("name")). |
| `on_open` | `fn msgs1_open(mut frmMain: MainForm, arg: str)` | Enter or a second click on a row; arg: the row's text (a FilePicker: the file's path). |
| `on_click` | `fn msgs1_click(mut frmMain: MainForm)` | A mouse click on it. |

## Markdown

<div class="ctl"><div class="meta">

Markdown text: headings, lists, quotes, code, **bold**, *italic*, `code`.

| | |
|---|---|
| Palette name | Markdown |
| Type in the .form file | `TuiMarkdown` |
| Name prefix | `md` (`md1`, `md2`…) |
| Size when placed | 400 × 200 (character-grid pixels: 10 × 20 a cell) |

</div><div class="pic"><img width="440" height="240" src="assets/controls/TuiMarkdown.webp" alt="Markdown as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `text` | Content | … text editor | `# Release notes ⏎  ⏎ A **faster** start and a …` |  |
| `title` | Appearance | text | — |  |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn md1_click(mut frmMain: MainForm)` | A mouse click on it. |

## BigText

<div class="ctl"><div class="meta">

Large letters and digits (a 3x5 font in half blocks; Large: full blocks, 5 rows).

| | |
|---|---|
| Palette name | BigText |
| Type in the .form file | `TuiBigText` |
| Name prefix | `big` (`big1`, `big2`…) |
| Size when placed | 200 × 60 (character-grid pixels: 10 × 20 a cell) |

</div><div class="pic"><img width="240" height="100" src="assets/controls/TuiBigText.webp" alt="BigText as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `12:45` |  |
| `size` | Appearance | choice | `Half` |  — `Half`, `Large` |
| `color` | Appearance | colour | — |  |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn big1_click(mut frmMain: MainForm)` | A mouse click on it. |

## QrCode

<div class="ctl"><div class="meta">

A QR code of the text (up to 106 bytes).

| | |
|---|---|
| Palette name | QrCode |
| Type in the .form file | `TuiQrCode` |
| Name prefix | `qr` (`qr1`, `qr2`…) |
| Size when placed | 330 × 340 (character-grid pixels: 10 × 20 a cell) |

</div><div class="pic"><img width="370" height="380" src="assets/controls/TuiQrCode.webp" alt="QrCode as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `text` | Content | text | `https://example.com` |  |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn qr1_click(mut frmMain: MainForm)` | A mouse click on it. |

## Image

<div class="ctl"><div class="meta">

A picture in true-colour half blocks (converted when the form is saved).

| | |
|---|---|
| Palette name | Image |
| Type in the .form file | `TuiImage` |
| Name prefix | `img` (`img1`, `img2`…) |
| Size when placed | 200 × 160 (character-grid pixels: 10 × 20 a cell) |

</div><div class="pic"><img width="240" height="200" src="assets/controls/TuiImage.webp" alt="Image as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `path` | Content | … file picker | — | A PNG / JPEG, relative to the project |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn img1_click(mut frmMain: MainForm)` | A mouse click on it. |

## Link

<div class="ctl"><div class="meta">

A hyperlink (terminals with OSC 8 open it on click).

| | |
|---|---|
| Palette name | Link |
| Type in the .form file | `TuiLink` |
| Name prefix | `lnk` (`lnk1`, `lnk2`…) |
| Size when placed | 200 × 20 (character-grid pixels: 10 × 20 a cell) |
| Default event | `on_click` (double-click the control) |

</div><div class="pic"><img width="240" height="60" src="assets/controls/TuiLink.webp" alt="Link as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `example.com` |  |
| `url` | Content | text | `https://example.com` |  |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` (default) | `fn lnk1_click(mut frmMain: MainForm)` | Enter / Space on it, or a mouse click. |

## StatusDot

<div class="ctl"><div class="meta">

● Caption, coloured by state.

| | |
|---|---|
| Palette name | StatusDot |
| Type in the .form file | `TuiStatusDot` |
| Name prefix | `dot` (`dot1`, `dot2`…) |
| Size when placed | 160 × 20 (character-grid pixels: 10 × 20 a cell) |

</div><div class="pic"><img width="200" height="60" src="assets/controls/TuiStatusDot.webp" alt="StatusDot as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Database` |  |
| `state` | Content | choice | `Ok` |  — `Ok`, `Warn`, `Error`, `Off`, `Busy` |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn dot1_click(mut frmMain: MainForm)` | A mouse click on it. |

## AlarmBanner

<div class="ctl"><div class="meta">

An alarm line: Enter acknowledges it.

| | |
|---|---|
| Palette name | AlarmBanner |
| Type in the .form file | `TuiAlarmBanner` |
| Name prefix | `alarm` (`alarm1`, `alarm2`…) |
| Size when placed | 500 × 20 (character-grid pixels: 10 × 20 a cell) |
| Default event | `on_click` (double-click the control) |

</div><div class="pic"><img width="540" height="60" src="assets/controls/TuiAlarmBanner.webp" alt="AlarmBanner as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `text` | Content | text | `Tank 2 level high (92 %)` |  |
| `severity` | Appearance | choice | `Critical` |  — `Critical`, `Warning`, `Info` |
| `acknowledged` | Content | check box | ✗ |  |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` (default) | `fn alarm1_click(mut frmMain: MainForm)` | Enter / Space on it, or a mouse click. |
| `on_change` (default) | `fn alarm1_change(mut frmMain: MainForm)` | The user changed the value (read it with frmMain.ui.text / value / index / checked). |

## Toast

<div class="ctl"><div class="meta">

Short messages at the bottom right: frmMain.ui.toast("Saved").

| | |
|---|---|
| Palette name | Toast |
| Type in the .form file | `TuiToast` |
| Name prefix | `toast` (`toast1`, `toast2`…) |
| Kind | non-visual: it sits in the components strip under the form |

</div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `duration_ms` | Behavior | whole number | `3000` |  |

## ConfirmDialog

<div class="ctl"><div class="meta">

A yes / no question: frmMain.ui.show("name"); OnClose gets "ok" or "cancel".

| | |
|---|---|
| Palette name | ConfirmDialog |
| Type in the .form file | `TuiConfirmDialog` |
| Name prefix | `dlg` (`dlg1`, `dlg2`…) |
| Kind | non-visual: it sits in the components strip under the form |
| Default event | `on_close` (double-click the control) |

</div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `title` | Appearance | text | `Confirm` |  |
| `text` | Content | text | `Are you sure?` |  |
| `ok_caption` | Appearance | text | `OK` |  |
| `cancel_caption` | Appearance | text | `Cancel` |  |

| Event | Handler | When |
|---|---|---|
| `on_close` (default) | `fn dlg1_close(mut frmMain: MainForm, arg: str)` | The dialog closed; arg: "ok" or "cancel". |

## InputDialog

<div class="ctl"><div class="meta">

Asks for a line of text: frmMain.ui.show("name"); the text is frmMain.ui.text("name").

| | |
|---|---|
| Palette name | InputDialog |
| Type in the .form file | `TuiInputDialog` |
| Name prefix | `inp` (`inp1`, `inp2`…) |
| Kind | non-visual: it sits in the components strip under the form |
| Default event | `on_close` (double-click the control) |

</div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `title` | Appearance | text | `Input` |  |
| `prompt` | Content | text | `Value:` |  |
| `text` | Content | text | — |  |
| `password` | Behavior | check box | ✗ |  |

| Event | Handler | When |
|---|---|---|
| `on_close` (default) | `fn inp1_close(mut frmMain: MainForm, arg: str)` | The dialog closed; arg: "ok" or "cancel". |

## FilePicker

<div class="ctl"><div class="meta">

Folders and files: Enter opens a folder or picks a file (OnOpen gets its path).

| | |
|---|---|
| Palette name | FilePicker |
| Type in the .form file | `TuiFilePicker` |
| Name prefix | `fp` (`fp1`, `fp2`…) |
| Size when placed | 300 × 240 (character-grid pixels: 10 × 20 a cell) |
| Default event | `on_open` (double-click the control) |

</div><div class="pic"><img width="340" height="280" src="assets/controls/TuiFilePicker.webp" alt="FilePicker as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `directory` | Content | text | `.` |  |
| `mask` | Appearance | text | `*` | *.txt: only those files |
| `show_hidden` | Appearance | check box | ✗ |  |
| `title` | Appearance | text | `Files` |  |
| `border` | Appearance | choice | `Rounded` | Frame lines — `Rounded`, `Plain`, `Double`, `Thick`, `None` |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_open` | `fn fp1_open(mut frmMain: MainForm, arg: str)` | Enter or a second click on a row; arg: the row's text (a FilePicker: the file's path). |
| `on_select` (default) | `fn fp1_select(mut frmMain: MainForm)` | Another row was selected (frmMain.ui.index("name"), frmMain.ui.item("name")). |
| `on_click` | `fn fp1_click(mut frmMain: MainForm)` | A mouse click on it. |

## CommandPalette

<div class="ctl"><div class="meta">

Ctrl+P (or the trigger key) opens it; type to filter. Commands: id=Label|key, one a line.

| | |
|---|---|
| Palette name | CommandPalette |
| Type in the .form file | `TuiCommandPalette` |
| Name prefix | `cmd` (`cmd1`, `cmd2`…) |
| Kind | non-visual: it sits in the components strip under the form |
| Default event | `on_item` (double-click the control) |

</div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `title` | Appearance | text | `Command` |  |
| `commands` | Content | … text editor | `save=Save\|Ctrl+S ⏎ find=Find\|/ ⏎ theme=Toggle …` |  |
| `trigger` | Behavior | text | `:` | A key that opens it (empty: Ctrl+P only) |
| `enabled` | Behavior | check box | ✓ |  |

| Event | Handler | When |
|---|---|---|
| `on_item` (default) | `fn cmd1_item(mut frmMain: MainForm, arg: str)` | A menu item / command was picked; arg: its caption (a command palette: its id). |

## Terminal

<div class="ctl"><div class="meta">

Output of a command (lines your code adds with frmMain.ui.log). Running a shell in it is planned (needs a PTY).

| | |
|---|---|
| Palette name | Terminal |
| Type in the .form file | `TuiTerminal` |
| Name prefix | `term` (`term1`, `term2`…) |
| Size when placed | 400 × 160 (character-grid pixels: 10 × 20 a cell) |

</div><div class="pic"><img width="440" height="200" src="assets/controls/TuiTerminal.webp" alt="Terminal as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `command` | Content | text | `make test` |  |
| `title` | Appearance | text | `Terminal` |  |
| `lines` | Content | … text editor | — |  |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn term1_click(mut frmMain: MainForm)` | A mouse click on it. |

## Timer

<div class="ctl"><div class="meta">

Calls OnTimer every Interval milliseconds while Enabled.

| | |
|---|---|
| Palette name | Timer |
| Type in the .form file | `TuiTimer` |
| Name prefix | `tmr` (`tmr1`, `tmr2`…) |
| Kind | non-visual: it sits in the components strip under the form |
| Default event | `on_timer` (double-click the control) |

</div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `interval_ms` | Behavior | whole number | `1000` |  |
| `enabled` | Behavior | check box | ✓ |  |

| Event | Handler | When |
|---|---|---|
| `on_timer` (default) | `fn tmr1_timer(mut frmMain: MainForm)` | Interval milliseconds passed. |

## TabSheet

<div class="ctl"><div class="meta">

One page of a TuiTabs.

| | |
|---|---|
| Palette name | TabSheet |
| Type in the .form file | `TuiTabSheet` |
| Name prefix | `tab` (`tab1`, `tab2`…) |
| Size when placed | 480 × 220 (character-grid pixels: 10 × 20 a cell) |

</div><div class="pic"><img width="520" height="260" src="assets/controls/TuiTabSheet.webp" alt="TabSheet as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Page` |  |
| `visible` | Behavior | check box | ✓ | Shown when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn tab1_click(mut frmMain: MainForm)` | A mouse click on it. |
