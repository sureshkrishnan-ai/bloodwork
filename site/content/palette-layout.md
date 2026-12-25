# Layout

Pages, split views, cards, a hero banner, a splitter and a dock.

<figure class="shot small"><img width="300" height="320" src="assets/shots/palette-layout.webp" alt="The Layout page of the Tool Palette" loading="lazy"><figcaption>The Layout page of the Tool Palette: 6 controls.</figcaption></figure>

<div class="ctl-list">
<a href="#notebook"><img width="64" height="64" src="assets/icons/PageStack.png" alt="">Notebook</a>
<a href="#splitview"><img width="64" height="64" src="assets/icons/SplitView.png" alt="">SplitView</a>
<a href="#card"><img width="64" height="64" src="assets/icons/Card.png" alt="">Card</a>
<a href="#banner"><img width="64" height="64" src="assets/icons/Hero.png" alt="">Banner</a>
<a href="#splitter"><img width="64" height="64" src="assets/icons/Splitter.png" alt="">Splitter</a>
<a href="#dockpanel"><img width="64" height="64" src="assets/icons/Dock.png" alt="">DockPanel</a>
</div>

## Notebook

<div class="ctl"><div class="meta">

Pages without tabs (Delphi's TNotebook): each line names the controls on one page (comma-separated); only page `frmMain.<name>` (i64) shows. Set it from your code (a button, a list...).

| | |
|---|---|
| Palette name | Notebook |
| Type in the .form file | `PageStack` |
| Name prefix | `nb` (`nb1`, `nb2`…) |
| Size when placed | 300 × 200 |

</div><div class="pic"><img width="332" height="232" src="assets/controls/PageStack.webp" alt="Notebook as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `items` | Content | … text editor | `lblOne,btnNext ⏎ lblTwo` | One page a line: control names, comma-separated |
| `selected` | Content | whole number | `0` | The page shown when the app starts |
| `border` | Appearance | colour | — | Frame colour (empty: no frame) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn nb1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.nb1` | `i64` | `0` |

## SplitView

<div class="ctl"><div class="meta">

A left pane of fixed width, a divider and a right pane (place controls over them). The left width is `frmMain.<name>` (f32).

| | |
|---|---|
| Palette name | SplitView |
| Type in the .form file | `SplitView` |
| Name prefix | `spv` (`spv1`, `spv2`…) |
| Size when placed | 400 × 240 |
| Bloodcell page | [SplitView](../bloodcell/c-split.html) |

</div><div class="pic"><img width="432" height="272" src="assets/controls/SplitView.webp" alt="SplitView as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `left_width` | Content | number | `140.0` | Left pane width |
| `left_color` | Appearance | colour | — | Left pane colour (empty: the theme's) |
| `right_color` | Appearance | colour | — | Right pane colour (empty: none) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn spv1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.spv1` | `f32` | `140.0` |

## Card

<div class="ctl"><div class="meta">

A card: picture, title `frmMain.<name>`, subtitle, text and action buttons; the action pressed is `_choice`.

| | |
|---|---|
| Palette name | Card |
| Type in the .form file | `Card` |
| Name prefix | `crd` (`crd1`, `crd2`…) |
| Size when placed | 300 × 290 |
| Default event | `on_choose` (double-click the control) |
| Bloodcell page | [Card](../bloodcell/c-card.html) |

</div><div class="pic"><img width="332" height="322" src="assets/controls/Card.webp" alt="Card as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Lake weekend` | Title |
| `subtitle` | Content | text | `2 nights` | Subtitle |
| `src` | Content | text | `asset:/picture.png` | Picture (empty: none) |
| `message` | Content | text | `A cabin by the water.` | Text |
| `items` | Content | … list editor | `Later ⏎ Book` | Actions, one a line (the last is the main one) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_choose` (default) | `fn crd1_choose(mut frmMain: MainForm)` | The user picked one (its index is in frmMain.&lt;name&gt;). |
| `on_click` | `fn crd1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.crd1` | `str` | `"Lake weekend"` |
| `frmMain.crd1_subtitle` | `str` | `"2 nights"` |
| `frmMain.crd1_media` | `str` | `"asset:/picture.png"` |
| `frmMain.crd1_text` | `str` | `"A cabin by the water."` |
| `frmMain.crd1_actions` | `str` | `"Later\nBook"` |
| `frmMain.crd1_choice` | `i64` | `-1` |

## Banner

<div class="ctl"><div class="meta">

A hero banner: a big title `frmMain.<name>`, text `_text` and a button over a colour or a picture.

| | |
|---|---|
| Palette name | Banner |
| Type in the .form file | `Hero` |
| Name prefix | `hro` (`hro1`, `hro2`…) |
| Size when placed | 380 × 200 |
| Default event | `on_click` (double-click the control) |
| Bloodcell page | [Banner](../bloodcell/c-content-card.html) |

</div><div class="pic"><img width="412" height="232" src="assets/controls/Hero.webp" alt="Banner as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Welcome` | Title |
| `message` | Content | text | `Everything in one place.` | Text |
| `button` | Content | text | `Get started` | Button (empty: none) |
| `src` | Content | text | — | Picture (empty: the colour) |
| `color` | Appearance | colour | `#5a1220` | Colour |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` (default) | `fn hro1_click(mut frmMain: MainForm)` | The user clicked it. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.hro1` | `str` | `"Welcome"` |
| `frmMain.hro1_text` | `str` | `"Everything in one place."` |

## Splitter

<div class="ctl"><div class="meta">

Two panes with a handle you drag between them (side by side, or one over the other). The first pane's share is `frmMain.<name>` (f32, 0..1).

| | |
|---|---|
| Palette name | Splitter |
| Type in the .form file | `Splitter` |
| Name prefix | `spl` (`spl1`, `spl2`…) |
| Size when placed | 360 × 160 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [Splitter](../bloodcell/c-resizable.html) |

</div><div class="pic"><img width="392" height="192" src="assets/controls/Splitter.webp" alt="Splitter as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `ratio` | Content | number | `0.4` | First pane's share (0..1) |
| `vertical` | Content | check box | ✗ | One over the other |
| `left_color` | Appearance | colour | — | First pane colour (empty: the theme's) |
| `right_color` | Appearance | colour | — | Second pane colour (empty: the theme's) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn spl1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn spl1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.spl1` | `f32` | `0.4` |
| `frmMain.spl1_start` | `f32` | `0.4` |
| `frmMain.spl1_drag` | `bool` | `false` |

## DockPanel

<div class="ctl"><div class="meta">

Groups of tabs side by side: drag a tab onto another group, or to the left / right edge to split it off (up to three groups); a tap opens it. The layout is `frmMain.<name>` ("*Files,Search|*Editor": groups by |, tabs by commas, * the open one).

| | |
|---|---|
| Palette name | DockPanel |
| Type in the .form file | `Dock` |
| Name prefix | `dk` (`dk1`, `dk2`…) |
| Size when placed | 420 × 240 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [DockPanel](../bloodcell/c-dock.html) |

</div><div class="pic"><img width="452" height="272" src="assets/controls/Dock.webp" alt="DockPanel as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `value` | Content | text | `*Files,Search\|*Editor,Preview` | Layout |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn dk1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn dk1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.dk1` | `str` | `"*Files,Search\|*Editor,Preview"` |
| `frmMain.dk1_drag` | `str` | `""` |
