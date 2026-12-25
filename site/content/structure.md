# Structure view

The Structure view is the top of the left column, over the Object Inspector. It shows the open form as a tree.

```text
MainForm   Gallery
├─ lbl_title: Label
├─ sch_find: SearchBox
├─ pwd_pin: Password
├─ mem_note: TextArea
└─ …
```

<figure class="shot small"><img width="300" height="567" src="assets/shots/pane-inspector.webp" alt="Structure over the Object Inspector" loading="lazy"><figcaption>Structure (top) shows the calculator form; btn_7 is selected.</figcaption></figure>

## What it shows

| Row | Is |
|---|---|
| the top row | the form's type name and its caption |
| one row per control | `name: Type`, in the order of the form file |
| rows under a row | the controls inside it, when the form file nests them |

The type is the one the `.form` file uses. For most controls it is the palette name; a few differ: `Input`
(TextBox), `TextArea` (Memo), `Password` (PasswordBox), `Select` (ComboBox), `Table` (Grid), `Menu` (PopupMenu),
`Tooltip` (Hint), `Sheet` (BottomSheet), `DataTable` (DataGrid), `TreeTable` (TreeGrid), `PageStack` (Notebook), `Hero`
(Banner), `MenuBar` (MainMenu), `Canvas` (PaintBox), `Terminal` (Console), `CodeEditor` (SynEdit), `RichEditor` (RichEdit),
`TagInput` (TagEdit), `ShortcutInput` (HotKey), `CheckBox3` (TriStateCheckBox), `Stat` (StatCard), `Kbd` (KeyCap), `WebView` (WebBrowser), `Video`
(MediaPlayer), `Radio` (RadioButton), `Toggle` (ToggleButton). See [the .form file](form-file.html).

The order is the drawing order: a row lower in the tree is drawn on top of the rows above it.

## Using it

| Do | Does |
|---|---|
| click a row | selects that control on the form and in the Object Inspector |
| Ctrl+click, Shift+click | selects several |
| click the top row | selects the form |
| select on the form | the matching rows are selected here |

The tree follows every change: placing, deleting, renaming, pasting, bring to front, undo. It is the easiest way to
reach a control that sits under another one, or one too small to click.
