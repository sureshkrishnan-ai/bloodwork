# Lists

Lists of rows, tabs, menus and navigation bars.

<figure class="shot small"><img width="300" height="320" src="assets/shots/palette-lists.webp" alt="The Lists page of the Tool Palette" loading="lazy"><figcaption>The Lists page of the Tool Palette: 11 controls.</figcaption></figure>

<div class="ctl-list">
<a href="#listbox"><img width="64" height="64" src="assets/icons/ListBox.png" alt="">ListBox</a>
<a href="#tabs"><img width="64" height="64" src="assets/icons/Tabs.png" alt="">Tabs</a>
<a href="#popupmenu"><img width="64" height="64" src="assets/icons/Menu.png" alt="">PopupMenu</a>
<a href="#breadcrumb"><img width="64" height="64" src="assets/icons/Breadcrumb.png" alt="">Breadcrumb</a>
<a href="#accordion"><img width="64" height="64" src="assets/icons/Accordion.png" alt="">Accordion</a>
<a href="#toolbar"><img width="64" height="64" src="assets/icons/Toolbar.png" alt="">Toolbar</a>
<a href="#navbar"><img width="64" height="64" src="assets/icons/NavBar.png" alt="">NavBar</a>
<a href="#combobox"><img width="64" height="64" src="assets/icons/Combobox.png" alt="">Combobox</a>
<a href="#listview"><img width="64" height="64" src="assets/icons/ListView.png" alt="">ListView</a>
<a href="#draglistbox"><img width="64" height="64" src="assets/icons/DragList.png" alt="">DragListBox</a>
<a href="#virtuallistbox"><img width="64" height="64" src="assets/icons/VirtualList.png" alt="">VirtualListBox</a>
</div>

## ListBox

<div class="ctl"><div class="meta">

A scrolling list; one row is chosen. The index is `frmMain.<name>` (i64); its rows `frmMain.<name>_items`.

| | |
|---|---|
| Palette name | ListBox |
| Type in the .form file | `ListBox` |
| Name prefix | `lst` (`lst1`, `lst2`…) |
| Size when placed | 200 × 140 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [ListBox](../bloodcell/c-list.html) |

</div><div class="pic"><img width="232" height="172" src="assets/controls/ListBox.webp" alt="ListBox as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `items` | Content | … list editor | `One ⏎ Two ⏎ Three` | One item a line ("icon:Text" shows Text) |
| `selected` | Content | whole number | `0` | Chosen when the app starts |
| `color` | Appearance | colour | — | Fill (empty: the theme's) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn lst1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn lst1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.lst1` | `i64` | `0` |
| `frmMain.lst1_items` | `str` | `"One\nTwo\nThree"` |

**At run time**

Fields: `frmMain.lst_x: i64`, `frmMain.lst_x_items: str`

Properties: `items`, `selected`, `color`. Change the rows at run time with `frmMain.lst_x_items`.

## Tabs

<div class="ctl"><div class="meta">

A row of tabs. The chosen index is `frmMain.<name>` (i64); its titles `frmMain.<name>_items`.

| | |
|---|---|
| Palette name | Tabs |
| Type in the .form file | `Tabs` |
| Name prefix | `tab` (`tab1`, `tab2`…) |
| Size when placed | 300 × 38 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [Tabs](../bloodcell/c-tabs.html) |

</div><div class="pic"><img width="332" height="70" src="assets/controls/Tabs.webp" alt="Tabs as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `items` | Content | … list editor | `General ⏎ Advanced` | One item a line ("icon:Text" shows Text) |
| `selected` | Content | whole number | `0` | Chosen when the app starts |
| `accent` | Appearance | colour | `#0066cc` | The line under the chosen tab |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn tab1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn tab1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.tab1` | `i64` | `0` |
| `frmMain.tab1_items` | `str` | `"General\nAdvanced"` |

**At run time**

Fields: `frmMain.tab_x: i64`, `frmMain.tab_x_items: str`

Properties: `items` (`General\nAdvanced`), `selected`, `accent`. A form has no tab pages: show and hide controls
from the handler, or use separate forms.

## PopupMenu

<div class="ctl"><div class="meta">

A button that opens a list of commands. The command picked is `frmMain.<name>` (i64).

| | |
|---|---|
| Palette name | PopupMenu |
| Type in the .form file | `Menu` |
| Name prefix | `mnu` (`mnu1`, `mnu2`…) |
| Size when placed | 110 × 36 |
| Default event | `on_choose` (double-click the control) |
| Bloodcell page | [PopupMenu](../bloodcell/c-menu.html) |

</div><div class="pic"><img width="142" height="68" src="assets/controls/Menu.webp" alt="PopupMenu as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Actions` | Button text (empty: ⋯) |
| `items` | Content | … list editor | `Copy ⏎ Rename ⏎ Delete` | One a line |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_choose` (default) | `fn mnu1_choose(mut frmMain: MainForm)` | The user picked one (its index is in frmMain.&lt;name&gt;). |
| `on_click` | `fn mnu1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.mnu1` | `i64` | `-1` |
| `frmMain.mnu1_items` | `str` | `"Copy\nRename\nDelete"` |
| `frmMain.mnu1_open` | `bool` | `false` |

**At run time**

Fields: `frmMain.mnu_x: i64`, `mnu_x_items: str`, `mnu_x_open: bool`

Properties: `caption` (`Actions`), `items`. The open list floats over the form.

## Breadcrumb

<div class="ctl"><div class="meta">

A path of places, one a line. The place pressed is `frmMain.<name>` (i64).

| | |
|---|---|
| Palette name | Breadcrumb |
| Type in the .form file | `Breadcrumb` |
| Name prefix | `bc` (`bc1`, `bc2`…) |
| Size when placed | 260 × 24 |
| Default event | `on_choose` (double-click the control) |
| Bloodcell page | [Breadcrumb](../bloodcell/c-breadcrumb.html) |

</div><div class="pic"><img width="292" height="56" src="assets/controls/Breadcrumb.webp" alt="Breadcrumb as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `items` | Content | … list editor | `Home ⏎ Documents ⏎ Tax` | One a line |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_choose` (default) | `fn bc1_choose(mut frmMain: MainForm)` | The user picked one (its index is in frmMain.&lt;name&gt;). |
| `on_click` | `fn bc1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.bc1` | `i64` | `-1` |
| `frmMain.bc1_items` | `str` | `"Home\nDocuments\nTax"` |

**At run time**

Fields: `frmMain.bc_x: i64` (`-1` at start), `frmMain.bc_x_items: str`

Property: `items`.

## Accordion

<div class="ctl"><div class="meta">

Sections that open and close ("Title\tText" a line). The open one is `frmMain.<name>` (i64, -1 none).

| | |
|---|---|
| Palette name | Accordion |
| Type in the .form file | `Accordion` |
| Name prefix | `acc` (`acc1`, `acc2`…) |
| Size when placed | 300 × 140 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [Accordion](../bloodcell/c-accordion.html) |

</div><div class="pic"><img width="332" height="172" src="assets/controls/Accordion.webp" alt="Accordion as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `items` | Content | … text editor | `Shipping	Two to four days. ⏎ Returns	Within 30…` | Title&lt;TAB&gt;Text a line |
| `selected` | Content | whole number | `0` | Open when the app starts (-1: none) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn acc1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn acc1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.acc1` | `i64` | `0` |
| `frmMain.acc1_items` | `str` | `"Shipping\tTwo to four days.\nReturns\…"` |

**At run time**

Fields: `frmMain.acc_x: i64`, `frmMain.acc_x_items: str`

Properties: `items`, `selected` (open at start, 0). The generated code opens or closes the section before your
handler.

## Toolbar

<div class="ctl"><div class="meta">

Tool buttons: cell:icon, cell:icon:Label or text a line, | a separator. The one pressed is `frmMain.<name>`.

| | |
|---|---|
| Palette name | Toolbar |
| Type in the .form file | `Toolbar` |
| Name prefix | `tb` (`tb1`, `tb2`…) |
| Size when placed | 300 × 40 |
| Default event | `on_choose` (double-click the control) |
| Bloodcell page | [Toolbar](../bloodcell/c-toolbar.html) |

</div><div class="pic"><img width="332" height="72" src="assets/controls/Toolbar.webp" alt="Toolbar as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `items` | Content | … list editor | `cell:plus:New ⏎ cell:folder ⏎ cell:file …` | One a line |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_choose` (default) | `fn tb1_choose(mut frmMain: MainForm)` | The user picked one (its index is in frmMain.&lt;name&gt;). |
| `on_click` | `fn tb1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.tb1` | `i64` | `-1` |
| `frmMain.tb1_items` | `str` | `"cell:plus:New\ncell:folder\ncell:file…"` |

**At run time**

Fields: `frmMain.tb_x: i64` (`-1` at start), `frmMain.tb_x_items: str`

## NavBar

<div class="ctl"><div class="meta">

A title bar with ‹ Back and actions. Title `frmMain.<name>`; the press: `_choice` (-1 back, else the action).

| | |
|---|---|
| Palette name | NavBar |
| Type in the .form file | `NavBar` |
| Name prefix | `nav` (`nav1`, `nav2`…) |
| Size when placed | 400 × 48 |
| Default event | `on_choose` (double-click the control) |
| Bloodcell page | [NavBar](../bloodcell/c-nav-bar.html) |

</div><div class="pic"><img width="432" height="80" src="assets/controls/NavBar.webp" alt="NavBar as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Orders` | Title |
| `back` | Content | text | `Back` | Back text (empty: none) |
| `items` | Content | … list editor | `cell:search ⏎ cell:more` | Actions, one a line |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_choose` (default) | `fn nav1_choose(mut frmMain: MainForm)` | The user picked one (its index is in frmMain.&lt;name&gt;). |
| `on_click` | `fn nav1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.nav1` | `str` | `"Orders"` |
| `frmMain.nav1_back` | `str` | `"Back"` |
| `frmMain.nav1_items` | `str` | `"cell:search\ncell:more"` |
| `frmMain.nav1_choice` | `i64` | `-2` |

**At run time**

Fields: `frmMain.nav_x: str` (title), `_back: str`, `_items: str`, `_choice: i64` (`-2` at start)

Properties: `caption` (`Orders`), `back` (`Back`), `items`. The generated code sets `_choice` before your handler.

## Combobox

<div class="ctl"><div class="meta">

A field with suggestions. The text is `frmMain.<name>`; items `_items`.

| | |
|---|---|
| Palette name | Combobox |
| Type in the .form file | `Combobox` |
| Name prefix | `cbo` (`cbo1`, `cbo2`…) |
| Size when placed | 220 × 36 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [Combobox](../bloodcell/c-combobox.html) |

</div><div class="pic"><img width="252" height="68" src="assets/controls/Combobox.webp" alt="Combobox as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `value` | Content | text | — | The text it starts with |
| `items` | Content | … list editor | `Apple ⏎ Apricot ⏎ Banana …` | Suggestions |
| `placeholder` | Content | text | `Fruit` | Grey hint |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn cbo1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn cbo1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.cbo1` | `str` | `""` |
| `frmMain.cbo1_items` | `str` | `"Apple\nApricot\nBanana\nCherry"` |
| `frmMain.cbo1_open` | `bool` | `false` |

## ListView

<div class="ctl"><div class="meta">

Phone-style rows: lead|Title|Subtitle|Value a line (lead cell:icon, @Name or a picture), #Title a section. The row pressed is `frmMain.<name>` (i64, its line); items `_items`.

| | |
|---|---|
| Palette name | ListView |
| Type in the .form file | `ListView` |
| Name prefix | `lv` (`lv1`, `lv2`…) |
| Size when placed | 320 × 230 |
| Default event | `on_choose` (double-click the control) |
| Bloodcell page | [ListView](../bloodcell/c-list-view.html) |

</div><div class="pic"><img width="352" height="262" src="assets/controls/ListView.webp" alt="ListView as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `items` | Content | … text editor | `#Account ⏎ cell:user\|Profile\|Ada Lovelace\| ⏎ c…` | One a line, fields separated by \| |
| `selected` | Content | whole number | `-1` | Chosen line (-1: none) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_choose` (default) | `fn lv1_choose(mut frmMain: MainForm)` | The user picked one (its index is in frmMain.&lt;name&gt;). |
| `on_click` | `fn lv1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.lv1` | `i64` | `-1` |
| `frmMain.lv1_items` | `str` | `"#Account\ncell:user\tProfile\tAda Lov…"` |

## DragListBox

<div class="ctl"><div class="meta">

Rows you drag to reorder, or onto a drop target under them. Rows `frmMain.<name>` (one a line); the last drop is `_from` / `_to`.

| | |
|---|---|
| Palette name | DragListBox |
| Type in the .form file | `DragList` |
| Name prefix | `dl` (`dl1`, `dl2`…) |
| Size when placed | 300 × 280 |
| Default event | `on_drop` (double-click the control) |
| Bloodcell page | [DragListBox](../bloodcell/c-drag-list.html) |

</div><div class="pic"><img width="332" height="312" src="assets/controls/DragList.webp" alt="DragListBox as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `items` | Content | … list editor | `Write the plan ⏎ Buy milk ⏎ Call the bank …` | One a line |
| `target` | Content | text | `Drop here to remove` | Drop target caption (empty: none) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_drop` (default) | `fn dl1_drop(mut frmMain: MainForm)` | A row was dropped (frmMain.&lt;name&gt;_from the row, _to where it went: before row N, -2 the target); the rows are already moved. |
| `on_click` | `fn dl1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.dl1` | `str` | `"Write the plan\nBuy milk\nCall the ba…"` |
| `frmMain.dl1_drag` | `str` | `""` |
| `frmMain.dl1_from` | `i64` | `-1` |
| `frmMain.dl1_to` | `i64` | `-1` |

## VirtualListBox

<div class="ctl"><div class="meta">

A long list that only makes the rows on the screen. Rows `frmMain.<name>_items` (one a line; set thousands from code, e.g. cell.numbered_rows(10000, "Row ")); the chosen row is `frmMain.<name>` (i64).

| | |
|---|---|
| Palette name | VirtualListBox |
| Type in the .form file | `VirtualList` |
| Name prefix | `vl` (`vl1`, `vl2`…) |
| Size when placed | 280 × 300 |
| Default event | `on_choose` (double-click the control) |
| Bloodcell page | [VirtualListBox](../bloodcell/c-virtual-list.html) |

</div><div class="pic"><img width="312" height="332" src="assets/controls/VirtualList.webp" alt="VirtualListBox as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `items` | Content | … list editor | `Row 1 ⏎ Row 2 ⏎ Row 3 …` | One a line |
| `row_height` | Content | number | `36.0` | Row height |
| `selected` | Content | whole number | `-1` | Chosen row (-1: none) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_choose` (default) | `fn vl1_choose(mut frmMain: MainForm)` | The user picked one (its index is in frmMain.&lt;name&gt;). |
| `on_click` | `fn vl1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.vl1` | `i64` | `-1` |
| `frmMain.vl1_items` | `str` | `"Row 1\nRow 2\nRow 3\nRow 4\nRow 5\nRo…"` |
| `frmMain.vl1_offset` | `f32` | `0.0` |
