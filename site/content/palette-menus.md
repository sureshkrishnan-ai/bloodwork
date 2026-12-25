# Menus

A window title bar, a menu bar, a context menu and a split button.

<figure class="shot small"><img width="300" height="320" src="assets/shots/palette-menus.webp" alt="The Menus page of the Tool Palette" loading="lazy"><figcaption>The Menus page of the Tool Palette: 4 controls.</figcaption></figure>

<div class="ctl-list">
<a href="#titlebar"><img width="64" height="64" src="assets/icons/TitleBar.png" alt="">TitleBar</a>
<a href="#mainmenu"><img width="64" height="64" src="assets/icons/MenuBar.png" alt="">MainMenu</a>
<a href="#contextmenu"><img width="64" height="64" src="assets/icons/ContextMenu.png" alt="">ContextMenu</a>
<a href="#splitbutton"><img width="64" height="64" src="assets/icons/SplitButton.png" alt="">SplitButton</a>
</div>

## TitleBar

<div class="ctl"><div class="meta">

A window title bar: icon, title `frmMain.<name>`, − ☐ ×; the button pressed is `_choice` (0 minimise, 1 maximise, 2 close).

| | |
|---|---|
| Palette name | TitleBar |
| Type in the .form file | `TitleBar` |
| Name prefix | `ttl` (`ttl1`, `ttl2`…) |
| Size when placed | 400 × 38 |
| Default event | `on_choose` (double-click the control) |
| Bloodcell page | [TitleBar](../bloodcell/c-title-bar.html) |

</div><div class="pic"><img width="432" height="70" src="assets/controls/TitleBar.webp" alt="TitleBar as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `My app` | Title |
| `icon` | Content | text | `cell:grid` | cell: icon (empty: none) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_choose` (default) | `fn ttl1_choose(mut frmMain: MainForm)` | The user picked one (its index is in frmMain.&lt;name&gt;). |
| `on_click` | `fn ttl1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.ttl1` | `str` | `"My app"` |
| `frmMain.ttl1_choice` | `i64` | `-1` |

## MainMenu

<div class="ctl"><div class="meta">

Menus: top-level lines without indent, items two spaces in, sub-menu items four; - a separator, ~Text disabled, Text&lt;TAB&gt;Ctrl+S a shortcut. The line picked is `frmMain.<name>` (i64), its path `_path` ("File/Recent/notes.txt"); menus `_items`.

| | |
|---|---|
| Palette name | MainMenu |
| Type in the .form file | `MenuBar` |
| Name prefix | `mm` (`mm1`, `mm2`…) |
| Size when placed | 400 × 34 |
| Default event | `on_choose` (double-click the control) |
| Bloodcell page | [MainMenu](../bloodcell/c-menu-bar.html) |

</div><div class="pic"><img width="432" height="66" src="assets/controls/MenuBar.webp" alt="MainMenu as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `items` | Content | … text editor | `File ⏎   New	Ctrl+N ⏎   Open	Ctrl+O …` | The menus |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_choose` (default) | `fn mm1_choose(mut frmMain: MainForm)` | The user picked one (its index is in frmMain.&lt;name&gt;). |
| `on_click` | `fn mm1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.mm1` | `i64` | `-1` |
| `frmMain.mm1_items` | `str` | `"File\n  New\tCtrl+N\n  Open\tCtrl+O\n…"` |
| `frmMain.mm1_open` | `i64` | `-1` |
| `frmMain.mm1_sub` | `i64` | `-1` |
| `frmMain.mm1_path` | `str` | `""` |

## ContextMenu

<div class="ctl"><div class="meta">

A menu that opens at its place (`_x`, `_y`; move it from your code) while `frmMain.<name>` (bool). Items as the main menu's (sub-menus two spaces in). The line picked is `_choice`, its path `_path`.

| | |
|---|---|
| Palette name | ContextMenu |
| Type in the .form file | `ContextMenu` |
| Name prefix | `ctx` (`ctx1`, `ctx2`…) |
| Size when placed | 180 × 160 |
| Default event | `on_choose` (double-click the control) |
| Bloodcell page | [ContextMenu](../bloodcell/c-context-menu.html) |

</div><div class="pic"><img width="212" height="192" src="assets/controls/ContextMenu.webp" alt="ContextMenu as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `items` | Content | … text editor | `Open ⏎ Rename	F2 ⏎ Share …` | Items |
| `checked` | Content | check box | ✗ | Open when the app starts |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_choose` (default) | `fn ctx1_choose(mut frmMain: MainForm)` | The user picked one (its index is in frmMain.&lt;name&gt;). |
| `on_click` | `fn ctx1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.ctx1` | `bool` | `false` |
| `frmMain.ctx1_items` | `str` | `"Open\nRename\tF2\nShare\n  Email\n  M…"` |
| `frmMain.ctx1_x` | `f32` | `0.0` |
| `frmMain.ctx1_y` | `f32` | `0.0` |
| `frmMain.ctx1_sub` | `i64` | `-1` |
| `frmMain.ctx1_choice` | `i64` | `-1` |
| `frmMain.ctx1_path` | `str` | `""` |

## SplitButton

<div class="ctl"><div class="meta">

A button with ▾ beside it that opens more commands. The command picked is `frmMain.<name>` (i64).

| | |
|---|---|
| Palette name | SplitButton |
| Type in the .form file | `SplitButton` |
| Name prefix | `sb` (`sb1`, `sb2`…) |
| Size when placed | 140 × 36 |
| Default event | `on_click` (double-click the control) |
| Bloodcell page | [SplitButton](../bloodcell/c-split-button.html) |

</div><div class="pic"><img width="172" height="68" src="assets/controls/SplitButton.webp" alt="SplitButton as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Save` | Button text |
| `items` | Content | … list editor | `Save as… ⏎ Save a copy ⏎ Export` | Commands, one a line |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` (default) | `fn sb1_click(mut frmMain: MainForm)` | The user clicked it. |
| `on_choose` (default) | `fn sb1_choose(mut frmMain: MainForm)` | The user picked one (its index is in frmMain.&lt;name&gt;). |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.sb1` | `i64` | `-1` |
| `frmMain.sb1_items` | `str` | `"Save as…\nSave a copy\nExport"` |
| `frmMain.sb1_open` | `bool` | `false` |
