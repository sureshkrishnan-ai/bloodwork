# Menu designer

A form's menu bar and its popup menus are made in the **menu designer**: a tree of items with their captions,
shortcuts and names. Each item has its own `on_click` handler.

## Open it

1. Put a **MainMenu** (or a **PopupMenu**) on the form from the **Basic** page of the Tool Palette. It goes to the
   components strip under the form.
2. Double-click it, or click **Menu editor…** on its Items row in the Object Inspector.

A new MainMenu starts with **File** (New, Open…, Save, a separator, Exit) and **Help** (About); a new PopupMenu with
two items.

<figure class="shot"><img width="700" height="420" src="assets/shots/menu-editor.webp" alt="The menu designer with a main menu" loading="lazy"><figcaption>The menu designer for a new MainMenu: captions, shortcuts and the names of the items.</figcaption></figure>

## Editing

| Do | Does |
|---|---|
| + Item | adds an item after the current one |
| + Sub-item | adds an item under the current one (a sub-menu) |
| + Separator | adds a line (its caption is `-`) |
| Delete | removes the current item and its sub-items |
| ▲ ▼ | moves the current item |
| double-click a cell | edits the caption, the shortcut or the name |

| Column | Is |
|---|---|
| Caption | the text; `&` marks the access key (`&File` shows File with F underlined); `-` is a separator |
| Shortcut | the key, such as `Ctrl+N`, shown at the right of the item |
| Name | the item's name: its field and its handler's prefix (`mnu_new` → `mnu_new_click`) |

**OK** applies the whole menu as one undo step.

## The items' handlers

Each item is a control of type `MenuItem` inside the menu. Select it in the [Structure view](structure.html) and
double-click `on_click` in the Events tab:

```blood
/// mnu_exit.on_click
fn mnu_exit_click(mut frmMain: MainForm) {
    frmMain.close()
}
```

## Popup menus

<figure class="shot"><img width="700" height="360" src="assets/shots/menu-editor-popup.webp" alt="The menu designer with a popup menu" loading="lazy"><figcaption>A PopupMenu has items, no bar.</figcaption></figure>

A PopupMenu shows where your code opens it:

```blood
/// lst_files.on_change
fn lst_files_change(mut frmMain: MainForm) {
    frmMain.popupMenu1_popup(120.0, 80.0)      // opens the menu at that point of the form
}
```

Its items' `on_click` handlers run as the main menu's do.

## Other menus on the palette

| Control | Page | Is |
|---|---|---|
| MainMenu | Basic | the form's menu bar, made in the menu designer |
| PopupMenu | Basic | a menu your code opens at a point, made in the menu designer |
| PopupMenu | Lists | a button that drops down a list of commands (items one a line); its palette type is `Menu` |
| MainMenu | Menus | a menu bar drawn as a control (type `MenuBar`), items one a line |
| ContextMenu | Menus | a menu for a right-click |
| SplitButton | Menus | a button with a drop-down arrow |

Two pairs share a name on the palette (PopupMenu on Basic and Lists, MainMenu on Basic and Menus); hover them in the
palette, or check the Type row in the Object Inspector, to tell them apart.
