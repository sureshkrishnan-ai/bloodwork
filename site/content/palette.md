# Tool Palette

The Tool Palette is the lower pane on the right, under Projects. It lists every Visual Blood control, page by page:
99 controls on nine pages for window forms, and the TUI page with 53 controls for terminal forms.

<figure class="shot small"><img width="1200" height="109" src="assets/shots/pane-palette.webp" alt="The Tool Palette" loading="lazy"><figcaption>The Tool Palette: search, the pointer (↖), close all (⊟), then the pages.</figcaption></figure>

## Using it

| Part | Does |
|---|---|
| Search | filters by name or description as you type (`date` shows Calendar, DatePicker) |
| Enter in Search | places the first control shown |
| ↖ (pointer) | back to selecting; cancels a pick |
| ⊟ | closes every category |
| a category header | opens or closes it |
| click a control | picks it: the next click on the form places it |
| double-click a control | places it on the form now, near the top-left |
| hover a control | its description |

Details of placing: [The form designer](designer.html). After a control is placed the palette goes back to the
pointer, unless you held Shift.

## The pages

| Page | Has | Controls |
|---|---|---|
| [Basic](palette-basic.html) | text, buttons, boxes, pictures; Timer, MainMenu, PopupMenu | 13 |
| [Lists](palette-lists.html) | lists, tabs, menus, navigation | 11 |
| [Inputs](palette-inputs.html) | text, numbers, choices, colours, codes, tags, shortcuts, code | 22 |
| [Dates](palette-dates.html) | calendar, date and time fields, a date range | 4 |
| [Data](palette-data.html) | tables, trees, charts, text views, a drawing surface, a terminal | 19 |
| [Feedback](palette-feedback.html) | progress, messages, dialogs and other overlays | 17 |
| [Media](palette-media.html) | pictures one at a time, web pages, video | 3 |
| [Layout](palette-layout.html) | pages, split views, cards, a banner, a splitter, a dock | 6 |
| [Menus](palette-menus.html) | a title bar, a menu bar, a context menu, a split button | 4 |
| [TUI](palette-tui.html) | terminal forms only: 53 controls on a character grid | 53 |

Each page has a section per control: the control as the designer draws it, its type in the `.form` file, the
prefix of its names, its size when placed, every property with its group, editor and default, its events with the
handler's signature, the fields it adds to the form struct, and a link to the component's page in the Bloodcell docs.
[All controls at a glance](palette-reference.html) has them all in one table.

<div class="shots2">
<figure class="shot"><img width="300" height="320" src="assets/shots/palette-inputs.webp" alt="The Inputs page" loading="lazy"><figcaption>Inputs</figcaption></figure>
<figure class="shot"><img width="300" height="320" src="assets/shots/palette-data.webp" alt="The Data page" loading="lazy"><figcaption>Data</figcaption></figure>
<figure class="shot"><img width="300" height="320" src="assets/shots/palette-feedback.webp" alt="The Feedback page" loading="lazy"><figcaption>Feedback</figcaption></figure>
</div>

## Names on the palette and in the file

The palette shows the classic RAD name of a control; the `.form` file and the Structure view use Bloodcell's type.
They differ for: TextBox (`Input`), Memo (`TextArea`), PasswordBox (`Password`), ComboBox (`Select`), RadioButton
(`Radio`), ToggleButton (`Toggle`), Grid (`Table`), DataGrid (`DataTable`), TreeGrid (`TreeTable`), Hint
(`Tooltip`), BottomSheet (`Sheet`), StatCard (`Stat`), KeyCap (`Kbd`), WebBrowser (`WebView`), MediaPlayer
(`Video`), Notebook (`PageStack`), Banner (`Hero`), PaintBox (`Canvas`), Console (`Terminal`), SynEdit
(`CodeEditor`), RichEdit (`RichEditor`), TagEdit (`TagInput`), HotKey (`ShortcutInput`), TriStateCheckBox
(`CheckBox3`), DateRangePicker (`DateRange`), DragListBox (`DragList`), VirtualListBox (`VirtualList`),
StackedBarChart (`MultiBarChart`), DockPanel (`Dock`), PopupMenu on the Lists page (`Menu`) and MainMenu on the
Menus page (`MenuBar`).

## On every platform

Every control on the window-form pages works on Linux, Windows, macOS, the web and Android. A few show less on the
GPU host (Linux, Windows, macOS, web) than on a phone:

| Control | GPU host | Android |
|---|---|---|
| WebBrowser | the address | a web view |
| MediaPlayer | the file name | a video player |

The Timer does not tick on Android yet.
