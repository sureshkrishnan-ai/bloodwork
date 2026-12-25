# Data

Tables, trees, charts, statistics, text views, a drawing surface and a terminal.

<figure class="shot small"><img width="300" height="320" src="assets/shots/palette-data.webp" alt="The Data page of the Tool Palette" loading="lazy"><figcaption>The Data page of the Tool Palette: 19 controls.</figcaption></figure>

<div class="ctl-list">
<a href="#grid"><img width="64" height="64" src="assets/icons/Table.png" alt="">Grid</a>
<a href="#treeview"><img width="64" height="64" src="assets/icons/TreeView.png" alt="">TreeView</a>
<a href="#barchart"><img width="64" height="64" src="assets/icons/BarChart.png" alt="">BarChart</a>
<a href="#pagination"><img width="64" height="64" src="assets/icons/Pagination.png" alt="">Pagination</a>
<a href="#linechart"><img width="64" height="64" src="assets/icons/LineChart.png" alt="">LineChart</a>
<a href="#donutchart"><img width="64" height="64" src="assets/icons/DonutChart.png" alt="">DonutChart</a>
<a href="#statcard"><img width="64" height="64" src="assets/icons/Stat.png" alt="">StatCard</a>
<a href="#timeline"><img width="64" height="64" src="assets/icons/Timeline.png" alt="">Timeline</a>
<a href="#diffview"><img width="64" height="64" src="assets/icons/DiffView.png" alt="">DiffView</a>
<a href="#markdown"><img width="64" height="64" src="assets/icons/Markdown.png" alt="">Markdown</a>
<a href="#datagrid"><img width="64" height="64" src="assets/icons/DataTable.png" alt="">DataGrid</a>
<a href="#treegrid"><img width="64" height="64" src="assets/icons/TreeTable.png" alt="">TreeGrid</a>
<a href="#areachart"><img width="64" height="64" src="assets/icons/AreaChart.png" alt="">AreaChart</a>
<a href="#scatterchart"><img width="64" height="64" src="assets/icons/ScatterChart.png" alt="">ScatterChart</a>
<a href="#piechart"><img width="64" height="64" src="assets/icons/PieChart.png" alt="">PieChart</a>
<a href="#stackedbarchart"><img width="64" height="64" src="assets/icons/MultiBarChart.png" alt="">StackedBarChart</a>
<a href="#sparkline"><img width="64" height="64" src="assets/icons/Sparkline.png" alt="">Sparkline</a>
<a href="#paintbox"><img width="64" height="64" src="assets/icons/Canvas.png" alt="">PaintBox</a>
<a href="#console"><img width="64" height="64" src="assets/icons/Terminal.png" alt="">Console</a>
</div>

## Grid

<div class="ctl"><div class="meta">

A table (Delphi's TStringGrid). Columns `frmMain.<name>_columns` (tab-separated), rows `frmMain.<name>_rows` (one a line, cells tab-separated), the chosen row `frmMain.<name>` (i64). In the designer separate cells with |.

| | |
|---|---|
| Palette name | Grid |
| Type in the .form file | `Table` |
| Name prefix | `grd` (`grd1`, `grd2`…) |
| Size when placed | 320 × 180 |
| Default event | `on_choose` (double-click the control) |
| Bloodcell page | [Grid](../bloodcell/c-table.html) |

</div><div class="pic"><img width="352" height="212" src="assets/controls/Table.webp" alt="Grid as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `columns` | Content | … list editor | `Item\|Qty\|Price` | Column titles, separated by \| |
| `rows` | Content | … table editor | `Apples\|3\|1.20 ⏎ Bread\|1\|2.50 ⏎ Milk\|2\|0.99` | One row a line, cells separated by \| |
| `selected` | Content | whole number | `-1` | Chosen row (-1: none) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_choose` (default) | `fn grd1_choose(mut frmMain: MainForm)` | The user picked one (its index is in frmMain.&lt;name&gt;). |
| `on_click` | `fn grd1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.grd1` | `i64` | `-1` |
| `frmMain.grd1_columns` | `str` | `"Item\tQty\tPrice"` |
| `frmMain.grd1_rows` | `str` | `"Apples\t3\t1.20\nBread\t1\t2.50\nMilk…"` |

**At run time**

Fields: `frmMain.grd_x: i64`, `grd_x_columns: str`, `grd_x_rows: str`

Properties: `columns` (`Item|Qty|Price`), `rows`, `selected`. **In the designer you separate cells with `|`**; the
generated fields hold tabs.

## TreeView

<div class="ctl"><div class="meta">

A tree: items one a line, two leading spaces per level. The chosen line is `frmMain.<name>` (i64), open rows `frmMain.<name>_expanded`.

| | |
|---|---|
| Palette name | TreeView |
| Type in the .form file | `TreeView` |
| Name prefix | `tv` (`tv1`, `tv2`…) |
| Size when placed | 220 × 200 |
| Default event | `on_choose` (double-click the control) |
| Bloodcell page | [TreeView](../bloodcell/c-tree.html) |

</div><div class="pic"><img width="252" height="232" src="assets/controls/TreeView.webp" alt="TreeView as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `items` | Content | … tree editor | `Documents ⏎   Tax ⏎   Letters …` | Two spaces per level |
| `expanded` | Content | text | `,0,` | Open rows, e.g. ,0,3, |
| `selected` | Content | whole number | `-1` | Chosen line (-1: none) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_choose` (default) | `fn tv1_choose(mut frmMain: MainForm)` | The user picked one (its index is in frmMain.&lt;name&gt;). |
| `on_click` | `fn tv1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.tv1` | `i64` | `-1` |
| `frmMain.tv1_items` | `str` | `"Documents\n  Tax\n  Letters\nPictures…"` |
| `frmMain.tv1_expanded` | `str` | `",0,"` |

**At run time**

Fields: `frmMain.tv_x: i64`, `tv_x_items: str`, `tv_x_expanded: str`

Properties: `items`, `expanded` (`,0,`), `selected`. `_expanded` lists the open lines between commas: `",0,3,"`.
Use [`cell.tree_toggle`](../bloodcell/api-helpers-text.html) to change it from code.

## BarChart

<div class="ctl"><div class="meta">

Bars. Values `frmMain.<name>` (comma-separated), labels `frmMain.<name>_labels` (one a line).

| | |
|---|---|
| Palette name | BarChart |
| Type in the .form file | `BarChart` |
| Name prefix | `chr` (`chr1`, `chr2`…) |
| Size when placed | 280 × 160 |
| Bloodcell page | [BarChart](../bloodcell/c-bar-chart.html) |

</div><div class="pic"><img width="312" height="192" src="assets/controls/BarChart.webp" alt="BarChart as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `values` | Content | text | `12,19,7,15,22` | Comma-separated numbers |
| `labels` | Content | … list editor | `Mon ⏎ Tue ⏎ Wed …` | One a line |
| `color` | Appearance | colour | `#0066cc` | Bar colour |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn chr1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.chr1` | `str` | `"12,19,7,15,22"` |
| `frmMain.chr1_labels` | `str` | `"Mon\nTue\nWed\nThu\nFri"` |

**At run time**

Fields: `frmMain.chr_x: str` (values), `frmMain.chr_x_labels: str`

Properties: `values`, `labels`, `color`.

## Pagination

<div class="ctl"><div class="meta">

Page buttons. The page (from 0) is `frmMain.<name>` (i64), the count `frmMain.<name>_pages`.

| | |
|---|---|
| Palette name | Pagination |
| Type in the .form file | `Pagination` |
| Name prefix | `pg` (`pg1`, `pg2`…) |
| Size when placed | 300 × 32 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [Pagination](../bloodcell/c-pagination.html) |

</div><div class="pic"><img width="332" height="64" src="assets/controls/Pagination.webp" alt="Pagination as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `pages` | Content | whole number | `5` | How many pages |
| `selected` | Content | whole number | `0` | The page it starts on (from 0) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn pg1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn pg1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.pg1` | `i64` | `0` |
| `frmMain.pg1_pages` | `i64` | `5` |

**At run time**

Fields: `frmMain.pg_x: i64`, `frmMain.pg_x_pages: i64`

Properties: `pages` (5), `selected` (0).

## LineChart

<div class="ctl"><div class="meta">

Lines over a light grid. Series `frmMain.<name>` (one a line, comma-separated), labels `_labels`.

| | |
|---|---|
| Palette name | LineChart |
| Type in the .form file | `LineChart` |
| Name prefix | `lc` (`lc1`, `lc2`…) |
| Size when placed | 300 × 180 |
| Bloodcell page | [LineChart](../bloodcell/c-line-chart.html) |

</div><div class="pic"><img width="332" height="212" src="assets/controls/LineChart.webp" alt="LineChart as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `series` | Content | … text editor | `12,19,7,15,22 ⏎ 8,11,14,9,16` | One series a line |
| `labels` | Content | … list editor | `Mon ⏎ Tue ⏎ Wed …` | Under the x axis, one a line |
| `colors` | Appearance | text | — | Comma-separated colours (empty: the palette) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn lc1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.lc1` | `str` | `"12,19,7,15,22\n8,11,14,9,16"` |
| `frmMain.lc1_labels` | `str` | `"Mon\nTue\nWed\nThu\nFri"` |

**At run time**

Fields: `frmMain.lc_x: str` (series), `frmMain.lc_x_labels: str`

Properties: `series`, `labels`, `colors` (comma-separated colours; empty: the palette).

## DonutChart

<div class="ctl"><div class="meta">

A ring of shares with a legend. Values `frmMain.<name>` (comma-separated), labels `_labels`.

| | |
|---|---|
| Palette name | DonutChart |
| Type in the .form file | `DonutChart` |
| Name prefix | `dc` (`dc1`, `dc2`…) |
| Size when placed | 300 × 130 |
| Bloodcell page | [DonutChart](../bloodcell/c-donut-chart.html) |

</div><div class="pic"><img width="332" height="162" src="assets/controls/DonutChart.webp" alt="DonutChart as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `values` | Content | text | `45,25,20,10` | Comma-separated |
| `labels` | Content | … list editor | `Food ⏎ Rent ⏎ Travel …` | One a line |
| `colors` | Appearance | text | — | Comma-separated colours (empty: the palette) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn dc1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.dc1` | `str` | `"45,25,20,10"` |
| `frmMain.dc1_labels` | `str` | `"Food\nRent\nTravel\nOther"` |

**At run time**

Fields: `frmMain.dc_x: str` (values), `frmMain.dc_x_labels: str`

Properties: `values`, `labels`, `colors`.

## StatCard

<div class="ctl"><div class="meta">

A number at a glance: caption, value `frmMain.<name>`, change `_change`.

| | |
|---|---|
| Palette name | StatCard |
| Type in the .form file | `Stat` |
| Name prefix | `kpi` (`kpi1`, `kpi2`…) |
| Size when placed | 140 × 90 |
| Bloodcell page | [StatCard](../bloodcell/c-stat.html) |

</div><div class="pic"><img width="172" height="122" src="assets/controls/Stat.webp" alt="StatCard as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Orders` | Caption |
| `value` | Content | text | `1,284` | Value |
| `change` | Content | text | `+12%` | Change |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn kpi1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.kpi1` | `str` | `"1,284"` |
| `frmMain.kpi1_caption` | `str` | `"Orders"` |
| `frmMain.kpi1_change` | `str` | `"+12%"` |

**At run time**

Fields: `frmMain.kpi_x: str` (value), `_caption: str`, `_change: str`

## Timeline

<div class="ctl"><div class="meta">

Events ("When\tWhat" a line) on a line with dots. Items `frmMain.<name>`.

| | |
|---|---|
| Palette name | Timeline |
| Type in the .form file | `Timeline` |
| Name prefix | `tl` (`tl1`, `tl2`…) |
| Size when placed | 280 × 160 |
| Bloodcell page | [Timeline](../bloodcell/c-timeline.html) |

</div><div class="pic"><img width="312" height="192" src="assets/controls/Timeline.webp" alt="Timeline as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `items` | Content | … text editor | `09:00	Placed ⏎ 10:30	Packed ⏎ 13:15	Out for de…` | When&lt;TAB&gt;What a line |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn tl1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.tl1` | `str` | `"09:00\tPlaced\n10:30\tPacked\n13:15\t…"` |

**At run time**

Field: `frmMain.tl_x: str`

## DiffView

<div class="ctl"><div class="meta">

Two texts compared line by line. Old `frmMain.<name>_old`, new `frmMain.<name>_new`.

| | |
|---|---|
| Palette name | DiffView |
| Type in the .form file | `DiffView` |
| Name prefix | `dif` (`dif1`, `dif2`…) |
| Size when placed | 320 × 160 |
| Bloodcell page | [DiffView](../bloodcell/c-diff-view.html) |

</div><div class="pic"><img width="352" height="192" src="assets/controls/DiffView.webp" alt="DiffView as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `old` | Content | … text editor | `a ⏎ b ⏎ c` | Old text |
| `new` | Content | … text editor | `a ⏎ B ⏎ c …` | New text |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn dif1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.dif1_old` | `str` | `"a\nb\nc"` |
| `frmMain.dif1_new` | `str` | `"a\nB\nc\nd"` |

**At run time**

Fields: `frmMain.dif_x_old: str`, `frmMain.dif_x_new: str`

## Markdown

<div class="ctl"><div class="meta">

Markdown text: headings, lists, quotes, code. The text is `frmMain.<name>`.

| | |
|---|---|
| Palette name | Markdown |
| Type in the .form file | `Markdown` |
| Name prefix | `md` (`md1`, `md2`…) |
| Size when placed | 320 × 200 |
| Bloodcell page | [Markdown](../bloodcell/c-markdown.html) |

</div><div class="pic"><img width="352" height="232" src="assets/controls/Markdown.webp" alt="Markdown as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `value` | Content | … text editor | `# Title ⏎ Some **text**. ⏎ - one …` | Markdown |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn md1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.md1` | `str` | `"# Title\nSome **text**.\n- one\n- two"` |

**At run time**

Field: `frmMain.md_x: str`

Property: `value`.

## DataGrid

<div class="ctl"><div class="meta">

A data table: sortable columns (Name:3 weights a column), striped rows, a chosen row `frmMain.<name>` (i64), an optional check box column (`_checked`, ",1,4,"), a row count. Columns `_columns`, rows `_rows` (tab-separated cells; | in the designer). Pressing a header sorts the rows (`_sort`, `_desc`).

| | |
|---|---|
| Palette name | DataGrid |
| Type in the .form file | `DataTable` |
| Name prefix | `dg` (`dg1`, `dg2`…) |
| Size when placed | 360 × 250 |
| Default event | `on_choose` (double-click the control) |
| Bloodcell page | [DataGrid](../bloodcell/c-data-table.html) |

</div><div class="pic"><img width="392" height="282" src="assets/controls/DataTable.webp" alt="DataGrid as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `columns` | Content | … text editor | `Item:3\|Qty:1\|Price:1` | Titles separated by \|, :weight optional |
| `rows` | Content | … table editor | `Apples\|3\|1.20 ⏎ Bread\|1\|2.50 ⏎ Milk\|2\|0.99 …` | One a line, cells separated by \| |
| `checks` | Content | check box | ✗ | A check box column |
| `empty` | Content | text | `No rows` | Shown with no rows |
| `selected` | Content | whole number | `-1` | Chosen row (-1: none) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_choose` (default) | `fn dg1_choose(mut frmMain: MainForm)` | The user picked one (its index is in frmMain.&lt;name&gt;). |
| `on_sort` | `fn dg1_sort(mut frmMain: MainForm)` | A column header was pressed (frmMain.&lt;name&gt;_sort is the column, _desc the direction; the rows are sorted). |
| `on_check` | `fn dg1_check(mut frmMain: MainForm)` | A row's check box was pressed (frmMain.&lt;name&gt;_checked lists the checked rows). |
| `on_click` | `fn dg1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.dg1` | `i64` | `-1` |
| `frmMain.dg1_columns` | `str` | `"Item:3\tQty:1\tPrice:1"` |
| `frmMain.dg1_rows` | `str` | `"Apples\t3\t1.20\nBread\t1\t2.50\nMilk…"` |
| `frmMain.dg1_sort` | `i64` | `-1` |
| `frmMain.dg1_desc` | `bool` | `false` |
| `frmMain.dg1_checked` | `str` | `""` |

## TreeGrid

<div class="ctl"><div class="meta">

A tree with columns: items one a line, two leading spaces per level, cells separated by | in the designer. The chosen line is `frmMain.<name>` (i64), open rows `_expanded`.

| | |
|---|---|
| Palette name | TreeGrid |
| Type in the .form file | `TreeTable` |
| Name prefix | `tt` (`tt1`, `tt2`…) |
| Size when placed | 340 × 220 |
| Default event | `on_choose` (double-click the control) |
| Bloodcell page | [TreeGrid](../bloodcell/c-tree-table.html) |

</div><div class="pic"><img width="372" height="252" src="assets/controls/TreeTable.webp" alt="TreeGrid as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `columns` | Content | text | `Name:3\|Size:1` | Titles separated by \| |
| `items` | Content | … tree editor | `Documents\|3 items ⏎   Tax.pdf\|240 KB ⏎   Lette…` | Two spaces per level, cells by \| |
| `expanded` | Content | text | `,0,` | Open rows, e.g. ,0,2, |
| `selected` | Content | whole number | `-1` | Chosen line (-1: none) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_choose` (default) | `fn tt1_choose(mut frmMain: MainForm)` | The user picked one (its index is in frmMain.&lt;name&gt;). |
| `on_click` | `fn tt1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.tt1` | `i64` | `-1` |
| `frmMain.tt1_columns` | `str` | `"Name:3\tSize:1"` |
| `frmMain.tt1_items` | `str` | `"Documents\t3 items\n  Tax.pdf\t240 KB…"` |
| `frmMain.tt1_expanded` | `str` | `",0,"` |

## AreaChart

<div class="ctl"><div class="meta">

Lines with their areas filled. Series `frmMain.<name>` (one a line, comma-separated), labels `_labels`.

| | |
|---|---|
| Palette name | AreaChart |
| Type in the .form file | `AreaChart` |
| Name prefix | `ac` (`ac1`, `ac2`…) |
| Size when placed | 300 × 180 |
| Bloodcell page | [AreaChart](../bloodcell/c-charts-more.html) |

</div><div class="pic"><img width="332" height="212" src="assets/controls/AreaChart.webp" alt="AreaChart as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `series` | Content | … text editor | `12,19,7,15,22 ⏎ 4,8,5,9,11` | One series a line |
| `labels` | Content | … list editor | `Mon ⏎ Tue ⏎ Wed …` | Under the x axis, one a line |
| `colors` | Appearance | text | — | Comma-separated colours (empty: the palette) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn ac1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.ac1` | `str` | `"12,19,7,15,22\n4,8,5,9,11"` |
| `frmMain.ac1_labels` | `str` | `"Mon\nTue\nWed\nThu\nFri"` |

## ScatterChart

<div class="ctl"><div class="meta">

Dots: series `frmMain.<name>` one a line, each "x,y x,y ..."; names `_names` (a legend).

| | |
|---|---|
| Palette name | ScatterChart |
| Type in the .form file | `ScatterChart` |
| Name prefix | `sc` (`sc1`, `sc2`…) |
| Size when placed | 300 × 200 |
| Bloodcell page | [ScatterChart](../bloodcell/c-charts-more.html) |

</div><div class="pic"><img width="332" height="232" src="assets/controls/ScatterChart.webp" alt="ScatterChart as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `series` | Content | … text editor | `1,2 2,3.5 3,3 4,5 5,4.2 ⏎ 1,5 2,4 3,4.5 4,3 5,…` | One series a line |
| `names` | Content | … text editor | `Sales ⏎ Returns` | Series names, one a line |
| `colors` | Appearance | text | — | Comma-separated colours (empty: the palette) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn sc1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.sc1` | `str` | `"1,2 2,3.5 3,3 4,5 5,4.2\n1,5 2,4 3,4.…"` |
| `frmMain.sc1_names` | `str` | `"Sales\nReturns"` |

## PieChart

<div class="ctl"><div class="meta">

Filled slices with a legend. Values `frmMain.<name>` (comma-separated), labels `_labels`.

| | |
|---|---|
| Palette name | PieChart |
| Type in the .form file | `PieChart` |
| Name prefix | `pc` (`pc1`, `pc2`…) |
| Size when placed | 300 × 130 |
| Bloodcell page | [PieChart](../bloodcell/c-charts-more.html) |

</div><div class="pic"><img width="332" height="162" src="assets/controls/PieChart.webp" alt="PieChart as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `values` | Content | text | `45,25,20,10` | Comma-separated |
| `labels` | Content | … list editor | `Food ⏎ Rent ⏎ Travel …` | One a line |
| `colors` | Appearance | text | — | Comma-separated colours (empty: the palette) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn pc1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.pc1` | `str` | `"45,25,20,10"` |
| `frmMain.pc1_labels` | `str` | `"Food\nRent\nTravel\nOther"` |

## StackedBarChart

<div class="ctl"><div class="meta">

Bars of several series, stacked or side by side. Series `frmMain.<name>` (one a line), groups `_labels`, series names `_names`.

| | |
|---|---|
| Palette name | StackedBarChart |
| Type in the .form file | `MultiBarChart` |
| Name prefix | `mb` (`mb1`, `mb2`…) |
| Size when placed | 300 × 200 |
| Bloodcell page | [StackedBarChart](../bloodcell/c-charts-more.html) |

</div><div class="pic"><img width="332" height="232" src="assets/controls/MultiBarChart.webp" alt="StackedBarChart as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `series` | Content | … text editor | `5,7,4,8 ⏎ 3,2,5,4` | One series a line, a value per group |
| `labels` | Content | … list editor | `Q1 ⏎ Q2 ⏎ Q3 …` | Groups, one a line |
| `names` | Content | … text editor | `North ⏎ South` | Series, one a line |
| `stacked` | Content | check box | ✓ | Stacked (else grouped) |
| `colors` | Appearance | text | — | Comma-separated colours (empty: the palette) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn mb1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.mb1` | `str` | `"5,7,4,8\n3,2,5,4"` |
| `frmMain.mb1_labels` | `str` | `"Q1\nQ2\nQ3\nQ4"` |
| `frmMain.mb1_names` | `str` | `"North\nSouth"` |

## Sparkline

<div class="ctl"><div class="meta">

A small line. Values `frmMain.<name>` (comma-separated); its colour `_color` at run time ("": Color).

| | |
|---|---|
| Palette name | Sparkline |
| Type in the .form file | `Sparkline` |
| Name prefix | `spk` (`spk1`, `spk2`…) |
| Size when placed | 110 × 30 |
| Bloodcell page | [Sparkline](../bloodcell/c-charts-more.html) |

</div><div class="pic"><img width="142" height="62" src="assets/controls/Sparkline.webp" alt="Sparkline as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `values` | Content | text | `3,5,4,8,6,9,7,11` | Comma-separated |
| `color` | Appearance | colour | `#0066cc` | Line colour |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn spk1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.spk1` | `str` | `"3,5,4,8,6,9,7,11"` |
| `frmMain.spk1_color` | `str` | `""` |

## PaintBox

<div class="ctl"><div class="meta">

A canvas: what `frmMain.<name>` says to draw (build it with cell.Paint.new(w, h): line, rect, fill_rect, circle, fill_circle, arc, pie, polyline, fill_poly, text; then .ops()). Presses report where (`_x`, `_y`).

| | |
|---|---|
| Palette name | PaintBox |
| Type in the .form file | `Canvas` |
| Name prefix | `cv` (`cv1`, `cv2`…) |
| Size when placed | 300 × 200 |
| Default event | `on_tap` (double-click the control) |
| Bloodcell page | [PaintBox](../bloodcell/c-canvas.html) |

</div><div class="pic"><img width="332" height="232" src="assets/controls/Canvas.webp" alt="PaintBox as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `color` | Appearance | colour | — | Background (empty: the theme's field colour) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_tap` (default) | `fn cv1_tap(mut frmMain: MainForm)` | The canvas was pressed at (frmMain.&lt;name&gt;_x, frmMain.&lt;name&gt;_y). |
| `on_click` | `fn cv1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.cv1` | `str` | `""` |
| `frmMain.cv1_x` | `f32` | `0.0` |
| `frmMain.cv1_y` | `f32` | `0.0` |

## Console

<div class="ctl"><div class="meta">

A terminal-style view: output `frmMain.<name>` (lines; ANSI colour codes show as colours, the last 40 lines) and an input line; Enter puts the command in `_command`. It runs no programs: your handler answers.

| | |
|---|---|
| Palette name | Console |
| Type in the .form file | `Terminal` |
| Name prefix | `con` (`con1`, `con2`…) |
| Size when placed | 380 × 220 |
| Default event | `on_submit` (double-click the control) |
| Bloodcell page | [Console](../bloodcell/c-terminal.html) |

</div><div class="pic"><img width="412" height="252" src="assets/controls/Terminal.webp" alt="Console as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `value` | Content | … text editor | `Ready.` | Output |
| `prompt` | Content | text | `$` | Prompt |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_submit` (default) | `fn con1_submit(mut frmMain: MainForm)` | Enter in the input line: the command is frmMain.&lt;name&gt;_command (add the answer to frmMain.&lt;name&gt;). |
| `on_click` | `fn con1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.con1` | `str` | `"Ready."` |
| `frmMain.con1_input` | `str` | `""` |
| `frmMain.con1_command` | `str` | `""` |
