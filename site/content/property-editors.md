# Property editors

Most properties are edited in their row of the [Object Inspector](inspector.html): a text box, a spin box, a check
box, a drop-down or a colour swatch. Properties that hold structure — a list, a table, a tree, long text, a date, a
shortcut, a file — show a summary and a **…** button. The button opens an editor made for that shape. Every editor
works on a copy: **OK** applies the whole change as one undo step, **Cancel** leaves the form as it was.

<figure class="shot small"><img width="300" height="567" src="assets/shots/inspector-table.webp" alt="A Grid's properties with … buttons" loading="lazy"><figcaption>A Grid: <code>columns</code> shows <code>Item, Qty, Price</code> and <code>rows</code> shows <code>3 rows × 3 columns</code>, each with a … button.</figcaption></figure>

## The row editors

| Property type | Editor | Example |
|---|---|---|
| text | a line | `caption`, `placeholder` |
| number | a spin box (3 decimals) | `font_size`, `radius`, `value`, `step`, `min`, `max` |
| whole number | a spin box | `selected`, `count`, `pages`, `interval` |
| yes / no | a check box | `checked`, `bold`, `visible`, `enabled` |
| choice | a drop-down | `align` (Left, Center, Right), `fit`, `kind` |
| colour | a swatch and a code | `#DC1F3A`; click the swatch for a colour dialog; `#RRGGBBAA` adds transparency |

A colour must be `#RRGGBB` or `#RRGGBBAA`; anything else is refused and the old value comes back. Right-click a row
› **Reset to default** removes the value so the palette default applies again.

## Lists

`items` of a ListBox, ComboBox, Tabs, Segmented, Breadcrumb, PopupMenu, Toolbar, Steps and many more; a Grid's
`columns`; a chart's `labels`. One entry a row; the value is written one a line (or with the control's separator).

<figure class="shot"><img width="815" height="480" src="assets/shots/edit-menu-items.webp" alt="The list editor" loading="lazy"><figcaption>The list editor for a PopupMenu's <code>items</code>.</figcaption></figure>

| Button | Does |
|---|---|
| + Row | adds a row at the end |
| Insert | adds a row above the current one |
| Delete, Duplicate | the current rows |
| ▲ ▼ | moves the current row up or down |
| Paste | rows from the clipboard (one a line, or cells from a spreadsheet) |
| Import…, Export… | replaces the rows with a CSV file's, or saves them as CSV |
| Undo, Redo | inside the editor |

The **Value** box under the table shows the text the property will hold, as you edit. Lists that take icons
(`icon:Text`) show the icon in its own column.

## Tables

A Grid's or a DataGrid's `rows`, a terminal Table's and DataGrid's `rows`. The columns come from the control's
`columns` property; cells are checked as you type (a number column refuses words).

<figure class="shot"><img width="912" height="480" src="assets/shots/edit-table-rows.webp" alt="The table editor" loading="lazy"><figcaption>The table editor for a Grid's rows: + Column adds a column; the Value box shows the rows as <code>Apples|3|1.20</code> lines.</figcaption></figure>

## Trees

A TreeView's, a TreeGrid's and a terminal Tree's `items`. Each line of the value is an item; two spaces of indent
make it a child of the line above.

<figure class="shot"><img width="679" height="460" src="assets/shots/edit-tree-items.webp" alt="The tree editor" loading="lazy"><figcaption>The tree editor: + Item, + Child, Delete, ← Outdent, Indent →, ▲ ▼.</figcaption></figure>

## Long text

A Memo's `value`, Markdown, a DiffView's two texts, a LineChart's `series`, an Accordion's or a Carousel's items:
text with line numbers.

<figure class="shot"><img width="680" height="480" src="assets/shots/edit-text-value.webp" alt="The text editor" loading="lazy"><figcaption>The text editor: line numbers, Wrap lines, Find (Ctrl+F) with match case and ▲ ▼.</figcaption></figure>

Markdown, code and JSON values are highlighted in their language.

## Dates and times

A Calendar's and a DatePicker's `value`, a TimeField's `value`, a terminal DateEdit's and Calendar's `date`.

<div class="shots2">
<figure class="shot"><img width="358" height="304" src="assets/shots/edit-date.webp" alt="The date editor" loading="lazy"><figcaption>A date: pick a day, or a relative word.</figcaption></figure>
<figure class="shot"><img width="204" height="114" src="assets/shots/edit-time.webp" alt="The time editor" loading="lazy"><figcaption>A time.</figcaption></figure>
</div>

A date is `YYYY-MM-DD` or a word relative to the day the app starts: `today`, `today+1`, `today-1`, `today+1w`,
`today+3`. Relative words keep a form fresh: a DatePicker set to `today` always opens on the current day.

## Shortcuts

<figure class="shot small"><img width="204" height="144" src="assets/shots/edit-shortcut.webp" alt="The shortcut editor" loading="lazy"><figcaption>Press the keys; <b>No shortcut</b> clears it.</figcaption></figure>

The shortcut is written as `Ctrl+Shift+S`. Menu items use the same editor in the [menu designer](menu-designer.html).

## Files

An Image's `src`, a MediaPlayer's `src`, a terminal Image's `path`: **…** opens a file dialog. A file inside the
project is stored relative to the project; pictures in `assets/` can be written `asset:/name.png`.

## Menus and pages

| Property | Editor |
|---|---|
| a MainMenu's or PopupMenu's items | the [menu designer](menu-designer.html) |
| a terminal Tabs control's pages | the Pages editor: add, delete, rename and reorder pages; a page keeps its controls |
