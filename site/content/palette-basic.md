# Basic

Text, buttons, boxes and pictures, and the three non-visual components: Timer, MainMenu and PopupMenu.

<figure class="shot small"><img width="300" height="320" src="assets/shots/palette-basic.webp" alt="The Basic page of the Tool Palette" loading="lazy"><figcaption>The Basic page of the Tool Palette: 14 controls.</figcaption></figure>

<div class="ctl-list">
<a href="#label"><img width="64" height="64" src="assets/icons/Label.png" alt="">Label</a>
<a href="#button"><img width="64" height="64" src="assets/icons/Button.png" alt="">Button</a>
<a href="#togglebutton"><img width="64" height="64" src="assets/icons/Toggle.png" alt="">ToggleButton</a>
<a href="#panel"><img width="64" height="64" src="assets/icons/Panel.png" alt="">Panel</a>
<a href="#divider"><img width="64" height="64" src="assets/icons/Divider.png" alt="">Divider</a>
<a href="#badge"><img width="64" height="64" src="assets/icons/Badge.png" alt="">Badge</a>
<a href="#image"><img width="64" height="64" src="assets/icons/Image.png" alt="">Image</a>
<a href="#link"><img width="64" height="64" src="assets/icons/Link.png" alt="">Link</a>
<a href="#avatar"><img width="64" height="64" src="assets/icons/Avatar.png" alt="">Avatar</a>
<a href="#chip"><img width="64" height="64" src="assets/icons/Chip.png" alt="">Chip</a>
<a href="#timer"><img width="64" height="64" src="assets/icons/Timer.png" alt="">Timer</a>
<a href="#action">Action</a>
<a href="#mainmenu"><img width="64" height="64" src="assets/icons/MainMenu.png" alt="">MainMenu</a>
<a href="#popupmenu"><img width="64" height="64" src="assets/icons/PopupMenu.png" alt="">PopupMenu</a>
</div>

## Label

<div class="ctl"><div class="meta">

Text: Bloodcell label. Change it at run time with `frmMain.<name> = "..."`, its colour with `frmMain.<name>_color = "#30d158"` ("": the designer's Text colour).

| | |
|---|---|
| Palette name | Label |
| Type in the .form file | `Label` |
| Name prefix | `lbl` (`lbl1`, `lbl2`…) |
| Size when placed | 120 × 24 |
| Bloodcell page | [Label](../bloodcell/c-label.html) |

</div><div class="pic"><img width="152" height="56" src="assets/controls/Label.webp" alt="Label as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Label` | The text |
| `text_color` | Appearance | colour | `#ffffff` | Text colour |
| `font_size` | Appearance | number | `13.0` | Text size in points |
| `align` | Appearance | choice | `Left` | Horizontal alignment — `Left`, `Center`, `Right` |
| `bold` | Appearance | check box | ✗ | Semibold text |
| `fit_text` | Appearance | check box | ✗ | Long text gets smaller to stay on one line (a calculator's result) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn lbl1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.lbl1` | `str` | `"Label"` |
| `frmMain.lbl1_color` | `str` | `""` |

**At run time**

Field: `frmMain.lbl_x: str`

Properties: `caption`, `text_color`, `font_size`, `align` (Left, Center, Right), `bold`.

```blood
frmMain.lbl_status = "Saved"
```

## Button

<div class="ctl"><div class="meta">

A push button: Bloodcell button.

| | |
|---|---|
| Palette name | Button |
| Type in the .form file | `Button` |
| Name prefix | `btn` (`btn1`, `btn2`…) |
| Size when placed | 96 × 36 |
| Default event | `on_click` (double-click the control) |
| Bloodcell page | [Button](../bloodcell/c-button.html) |

</div><div class="pic"><img width="128" height="68" src="assets/controls/Button.webp" alt="Button as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Button` | The text on the button |
| `color` | Appearance | colour | `#3a3a3c` | Fill colour |
| `text_color` | Appearance | colour | `#ffffff` | Text colour |
| `font_size` | Appearance | number | `14.0` | Text size in points |
| `radius` | Appearance | number | `8.0` | Corner radius in points |
| `bold` | Appearance | check box | ✗ | Semibold text |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` (default) | `fn btn1_click(mut frmMain: MainForm)` | The user clicked the control (or pressed Enter / Space on it). |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.btn1` | `str` | `"Button"` |

**At run time**

Field: `frmMain.btn_x: str` (the caption)

Properties: `caption`, `color`, `text_color`, `font_size` (15), `radius` (8), `bold`.

```blood
/// btn_order.on_click
fn btn_order_click(mut frmMain: MainForm) {
    frmMain.btn_order = "Ordered"
}
```

## ToggleButton

<div class="ctl"><div class="meta">

A button that stays down while on. Its state is `frmMain.<name>` (bool), its text `frmMain.<name>_caption`.

| | |
|---|---|
| Palette name | ToggleButton |
| Type in the .form file | `Toggle` |
| Name prefix | `tgl` (`tgl1`, `tgl2`…) |
| Size when placed | 120 × 36 |
| Default event | `on_toggle` (double-click the control) |
| Bloodcell page | [ToggleButton](../bloodcell/c-toggle.html) |

</div><div class="pic"><img width="152" height="68" src="assets/controls/Toggle.webp" alt="ToggleButton as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Toggle` | The text |
| `checked` | Content | check box | ✗ | Down when the app starts |
| `color` | Appearance | colour | `#3a3a3c` | Fill when up |
| `accent` | Appearance | colour | `#0066cc` | Fill when down |
| `font_size` | Appearance | number | `13.0` | Text size in points |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_toggle` (default) | `fn tgl1_toggle(mut frmMain: MainForm)` | The user flipped it (frmMain.&lt;name&gt; already holds the new state). |
| `on_click` | `fn tgl1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.tgl1` | `bool` | `false` |
| `frmMain.tgl1_caption` | `str` | `"Toggle"` |

**At run time**

Field: `frmMain.tgl_x: bool`

Properties: `caption`, `checked`, `color` (up), `accent` (down), `font_size`. The generated code flips the field
before your `on_toggle` handler runs.

## Panel

<div class="ctl"><div class="meta">

A coloured rounded box: Bloodcell panel. Clickable when you bind on_click. Its fill at run time: `frmMain.<name>_color` ("": the designer's Color).

| | |
|---|---|
| Palette name | Panel |
| Type in the .form file | `Panel` |
| Name prefix | `pnl` (`pnl1`, `pnl2`…) |
| Size when placed | 160 × 100 |
| Default event | `on_click` (double-click the control) |
| Bloodcell page | [Panel](../bloodcell/c-panel.html) |

</div><div class="pic"><img width="192" height="132" src="assets/controls/Panel.webp" alt="Panel as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `color` | Appearance | colour | `#1c1c1e` | Fill colour |
| `radius` | Appearance | number | `10.0` | Corner radius in points |
| `border_color` | Appearance | colour | — | Border colour (empty: none) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn pnl1_click(mut frmMain: MainForm)` | The user clicked the control (or pressed Enter / Space on it). |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.pnl1_color` | `str` | `""` |

**At run time**

Field: none

Properties: `color` (`#1c1c1e`), `radius` (10), `border_color` (empty: none). Put controls inside it in the
designer; their positions are then inside the panel.

## Divider

<div class="ctl"><div class="meta">

A thin line between groups.

| | |
|---|---|
| Palette name | Divider |
| Type in the .form file | `Divider` |
| Name prefix | `div` (`div1`, `div2`…) |
| Size when placed | 200 × 1 |
| Bloodcell page | [Divider](../bloodcell/c-divider.html) |

</div><div class="pic"><img width="232" height="33" src="assets/controls/Divider.webp" alt="Divider as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `color` | Appearance | colour | `#48484a` | Line colour |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn div1_click(mut frmMain: MainForm)` | The user clicked the control. |

**At run time**

Field: none

Property: `color` (`#48484a`).

## Badge

<div class="ctl"><div class="meta">

A small pill with a count or a word. Its text is `frmMain.<name>`.

| | |
|---|---|
| Palette name | Badge |
| Type in the .form file | `Badge` |
| Name prefix | `bdg` (`bdg1`, `bdg2`…) |
| Size when placed | 44 × 20 |
| Bloodcell page | [Badge](../bloodcell/c-badge.html) |

</div><div class="pic"><img width="76" height="52" src="assets/controls/Badge.webp" alt="Badge as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `3` | The text |
| `color` | Appearance | colour | `#ff453a` | Fill colour |
| `text_color` | Appearance | colour | `#ffffff` | Text colour |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn bdg1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.bdg1` | `str` | `"3"` |

**At run time**

Field: `frmMain.bdg_x: str`

Properties: `caption`, `color` (`#ff453a`), `text_color`.

## Image

<div class="ctl"><div class="meta">

A picture (png, jpeg, webp, gif, bmp): a file path, or asset:/name.png from the project's assets folder. Its source is `frmMain.<name>` (str).

| | |
|---|---|
| Palette name | Image |
| Type in the .form file | `Image` |
| Name prefix | `img` (`img1`, `img2`…) |
| Size when placed | 120 × 90 |
| Bloodcell page | [Image](../bloodcell/c-picture.html) |

</div><div class="pic"><img width="152" height="122" src="assets/controls/Image.webp" alt="Image as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `src` | Content | … file picker | `asset:/picture.png` | File path or asset:/name |
| `fit` | Appearance | choice | `cover` | cover fills the box, contain shows all of it — `cover`, `contain`, `stretch` |
| `radius` | Appearance | number | `8.0` | Corner radius (Android) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn img1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.img1` | `str` | `"asset:/picture.png"` |

**At run time**

Field: `frmMain.img_x: str` (the src)

Properties: `src` (`asset:/picture.png`), `fit` (`cover`, `contain`, `stretch`), `radius` (8). `cell.Ui` pictures
have no radius.

## Link

<div class="ctl"><div class="meta">

Text that acts like a button. Its text is `frmMain.<name>`.

| | |
|---|---|
| Palette name | Link |
| Type in the .form file | `Link` |
| Name prefix | `lnk` (`lnk1`, `lnk2`…) |
| Size when placed | 120 × 24 |
| Default event | `on_click` (double-click the control) |
| Bloodcell page | [Link](../bloodcell/c-link.html) |

</div><div class="pic"><img width="152" height="56" src="assets/controls/Link.webp" alt="Link as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Learn more` | The text |
| `text_color` | Appearance | colour | `#0066cc` | Text colour |
| `font_size` | Appearance | number | `13.0` | Text size |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` (default) | `fn lnk1_click(mut frmMain: MainForm)` | The user clicked it. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.lnk1` | `str` | `"Learn more"` |

**At run time**

Field: `frmMain.lnk_x: str` (the text)

Properties: `caption`, `text_color` (`#dc1f3a`), `font_size`.

## Avatar

<div class="ctl"><div class="meta">

Someone's initials in a circle. The name is `frmMain.<name>`.

| | |
|---|---|
| Palette name | Avatar |
| Type in the .form file | `Avatar` |
| Name prefix | `av` (`av1`, `av2`…) |
| Size when placed | 40 × 40 |
| Bloodcell page | [Avatar](../bloodcell/c-avatar.html) |

</div><div class="pic"><img width="72" height="72" src="assets/controls/Avatar.webp" alt="Avatar as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Ada Lovelace` | The name (its initials show) |
| `color` | Appearance | colour | `#0066cc` | Fill colour |
| `text_color` | Appearance | colour | `#ffffff` | Initials colour |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn av1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.av1` | `str` | `"Ada Lovelace"` |

**At run time**

Field: `frmMain.av_x: str` (the name)

Properties: `caption` (the name), `color`, `text_color`.

## Chip

<div class="ctl"><div class="meta">

A pill that is on or off (a filter). Its state is `frmMain.<name>` (bool).

| | |
|---|---|
| Palette name | Chip |
| Type in the .form file | `Chip` |
| Name prefix | `chp` (`chp1`, `chp2`…) |
| Size when placed | 90 × 30 |
| Default event | `on_toggle` (double-click the control) |
| Bloodcell page | [Chip](../bloodcell/c-chip.html) |

</div><div class="pic"><img width="122" height="62" src="assets/controls/Chip.webp" alt="Chip as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Vegan` | The text |
| `checked` | Content | check box | ✗ | On when the app starts |
| `accent` | Appearance | colour | `#0066cc` | Fill when on |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_toggle` (default) | `fn chp1_toggle(mut frmMain: MainForm)` | The user flipped it (frmMain.&lt;name&gt; already holds the new state). |
| `on_click` | `fn chp1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.chp1` | `bool` | `false` |

**At run time**

Field: `frmMain.chp_x: bool`

Properties: `caption`, `checked`, `accent`.

## Timer

<div class="ctl"><div class="meta">

Calls its OnTimer handler every Interval milliseconds while Enabled (`frmMain.<name>_enabled`, `frmMain.<name>_interval`). Linux and Web: real ticks; Android: not yet.

| | |
|---|---|
| Palette name | Timer |
| Type in the .form file | `Timer` |
| Name prefix | `tmr` (`tmr1`, `tmr2`…) |
| Kind | non-visual: it sits in the components strip under the form |
| Default event | `on_timer` (double-click the control) |
| Bloodcell page | [Timer](../bloodcell/api-shortcuts-timers.html) |

</div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `interval` | Behavior | whole number | `1000` | Milliseconds between OnTimer calls |
| `enabled` | Behavior | check box | ✓ | Ticking when the app starts |

| Event | Handler | When |
|---|---|---|
| `on_timer` (default) | `fn tmr1_timer(mut frmMain: MainForm)` | Interval milliseconds passed. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.tmr1_enabled` | `bool` | `true` |
| `frmMain.tmr1_interval` | `i64` | `1000` |
| `frmMain.tmr1_elapsed` | `i64` | `0` |

## Action

<div class="ctl"><div class="meta">

A keyboard command: pressing Shortcut ("mod+b": mod is Ctrl, or Cmd on a Mac; several combinations separated by commas; f1, escape, enter, up, down...) runs its OnExecute handler while Enabled (`frmMain.<name>_enabled`). Linux and Web; Android has no keyboard shortcuts.

| | |
|---|---|
| Palette name | Action |
| Type in the .form file | `Action` |
| Name prefix | `act` (`act1`, `act2`…) |
| Kind | non-visual: it sits in the components strip under the form |
| Default event | `on_execute` (double-click the control) |

</div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `shortcut` | Behavior | text | `mod+s` | Key combination(s), e.g. mod+b or mod+enter |
| `enabled` | Behavior | check box | ✓ | Runs when the keys are pressed |

| Event | Handler | When |
|---|---|---|
| `on_execute` (default) | `fn act1_execute(mut frmMain: MainForm)` | The shortcut was pressed. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.act1_enabled` | `bool` | `true` |

## MainMenu

<div class="ctl"><div class="meta">

The form's menu bar (over the form's controls). Double-click it or use "Menu editor…" to add menus and items; each item's OnClick runs when it is picked.

| | |
|---|---|
| Palette name | MainMenu |
| Type in the .form file | `MainMenu` |
| Name prefix | `mainMenu` (`mainMenu1`, `mainMenu2`…) |
| Kind | non-visual: it sits in the components strip under the form |
| Bloodcell page | [MainMenu](../bloodcell/c-menu-bar.html) |

</div></div>

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.mainMenu1` | `i64` | `-1` |
| `frmMain.mainMenu1_items` | `str` | `""` |
| `frmMain.mainMenu1_open` | `i64` | `-1` |
| `frmMain.mainMenu1_sub` | `i64` | `-1` |
| `frmMain.mainMenu1_path` | `str` | `""` |

## PopupMenu

<div class="ctl"><div class="meta">

A menu your code opens at a point: `frmMain.<name>_popup(x, y)`. Items as the main menu's.

| | |
|---|---|
| Palette name | PopupMenu |
| Type in the .form file | `PopupMenu` |
| Name prefix | `popupMenu` (`popupMenu1`, `popupMenu2`…) |
| Kind | non-visual: it sits in the components strip under the form |
| Bloodcell page | [PopupMenu](../bloodcell/c-context-menu.html) |

</div></div>

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.popupMenu1` | `bool` | `false` |
| `frmMain.popupMenu1_items` | `str` | `""` |
| `frmMain.popupMenu1_x` | `f32` | `0.0` |
| `frmMain.popupMenu1_y` | `f32` | `0.0` |
| `frmMain.popupMenu1_sub` | `i64` | `-1` |
| `frmMain.popupMenu1_choice` | `i64` | `-1` |
| `frmMain.popupMenu1_path` | `str` | `""` |
