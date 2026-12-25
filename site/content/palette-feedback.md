# Feedback

Progress, messages, dialogs and the other overlays that float over the form.

<figure class="shot small"><img width="300" height="320" src="assets/shots/palette-feedback.webp" alt="The Feedback page of the Tool Palette" loading="lazy"><figcaption>The Feedback page of the Tool Palette: 17 controls.</figcaption></figure>

<div class="ctl-list">
<a href="#progressbar"><img width="64" height="64" src="assets/icons/ProgressBar.png" alt="">ProgressBar</a>
<a href="#alert"><img width="64" height="64" src="assets/icons/Alert.png" alt="">Alert</a>
<a href="#steps"><img width="64" height="64" src="assets/icons/Steps.png" alt="">Steps</a>
<a href="#spinner"><img width="64" height="64" src="assets/icons/Spinner.png" alt="">Spinner</a>
<a href="#toast"><img width="64" height="64" src="assets/icons/Toast.png" alt="">Toast</a>
<a href="#hint"><img width="64" height="64" src="assets/icons/Tooltip.png" alt="">Hint</a>
<a href="#dialog"><img width="64" height="64" src="assets/icons/Dialog.png" alt="">Dialog</a>
<a href="#popover"><img width="64" height="64" src="assets/icons/Popover.png" alt="">Popover</a>
<a href="#bottomsheet"><img width="64" height="64" src="assets/icons/Sheet.png" alt="">BottomSheet</a>
<a href="#commandpalette"><img width="64" height="64" src="assets/icons/CommandPalette.png" alt="">CommandPalette</a>
<a href="#emptystate"><img width="64" height="64" src="assets/icons/EmptyState.png" alt="">EmptyState</a>
<a href="#skeleton"><img width="64" height="64" src="assets/icons/Skeleton.png" alt="">Skeleton</a>
<a href="#keycap"><img width="64" height="64" src="assets/icons/Kbd.png" alt="">KeyCap</a>
<a href="#avatargroup"><img width="64" height="64" src="assets/icons/AvatarGroup.png" alt="">AvatarGroup</a>
<a href="#busybar"><img width="64" height="64" src="assets/icons/BusyBar.png" alt="">BusyBar</a>
<a href="#statusbadge"><img width="64" height="64" src="assets/icons/StatusBadge.png" alt="">StatusBadge</a>
<a href="#hovercard"><img width="64" height="64" src="assets/icons/HoverCard.png" alt="">HoverCard</a>
</div>

## ProgressBar

<div class="ctl"><div class="meta">

A bar filled from 0 to 100 %. Its value is `frmMain.<name>` (f32, 0..1).

| | |
|---|---|
| Palette name | ProgressBar |
| Type in the .form file | `ProgressBar` |
| Name prefix | `pb` (`pb1`, `pb2`…) |
| Size when placed | 200 × 8 |
| Bloodcell page | [ProgressBar](../bloodcell/c-progress.html) |

</div><div class="pic"><img width="232" height="40" src="assets/controls/ProgressBar.webp" alt="ProgressBar as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `value` | Content | number | `0.5` | Fill, 0 to 1 |
| `color` | Appearance | colour | `#0a84ff` | Fill colour |
| `track_color` | Appearance | colour | `#3a3a3c` | Track colour |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn pb1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.pb1` | `f32` | `0.5` |

**At run time**

Field: `frmMain.pb_x: f32`

Properties: `value` (0.5), `color`, `track_color`.

## Alert

<div class="ctl"><div class="meta">

A message box in the colour of its kind. Title `frmMain.<name>`, line `frmMain.<name>_message`, kind `frmMain.<name>_kind`.

| | |
|---|---|
| Palette name | Alert |
| Type in the .form file | `Alert` |
| Name prefix | `alr` (`alr1`, `alr2`…) |
| Size when placed | 300 × 64 |
| Bloodcell page | [Alert](../bloodcell/c-alert.html) |

</div><div class="pic"><img width="332" height="96" src="assets/controls/Alert.webp" alt="Alert as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Saved` | The title |
| `message` | Content | text | `Your order is on its way.` | The line under it |
| `kind` | Appearance | choice | `success` | Its colour — `info`, `success`, `warning`, `error` |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn alr1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.alr1` | `str` | `"Saved"` |
| `frmMain.alr1_message` | `str` | `"Your order is on its way."` |
| `frmMain.alr1_kind` | `str` | `"success"` |

**At run time**

Fields: `frmMain.alr_x: str` (title), `alr_x_message: str`, `alr_x_kind: str`

Properties: `caption` (`Saved`), `message`, `kind`.

```blood
frmMain.alr_saved = "Delivery on ${frmMain.dt_when}"
frmMain.alr_saved_kind = "info"
```

## Steps

<div class="ctl"><div class="meta">

Steps of a task, done up to `frmMain.<name>` (i64).

| | |
|---|---|
| Palette name | Steps |
| Type in the .form file | `Steps` |
| Name prefix | `stp` (`stp1`, `stp2`…) |
| Size when placed | 320 × 28 |
| Bloodcell page | [Steps](../bloodcell/c-steps.html) |

</div><div class="pic"><img width="352" height="60" src="assets/controls/Steps.webp" alt="Steps as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `items` | Content | … list editor | `Cart ⏎ Address ⏎ Pay` | One a line |
| `selected` | Content | whole number | `1` | The current step (from 0) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_choose` (default) | `fn stp1_choose(mut frmMain: MainForm)` | The user picked one (its index is in frmMain.&lt;name&gt;). |
| `on_click` | `fn stp1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.stp1` | `i64` | `1` |
| `frmMain.stp1_items` | `str` | `"Cart\nAddress\nPay"` |

**At run time**

Fields: `frmMain.stp_x: i64`, `frmMain.stp_x_items: str`

Properties: `items`, `selected` (1). A press sets the field to the step pressed.

## Spinner

<div class="ctl"><div class="meta">

A busy spinner. Hide it with `frmMain.<name> = false`.

| | |
|---|---|
| Palette name | Spinner |
| Type in the .form file | `Spinner` |
| Name prefix | `spn` (`spn1`, `spn2`…) |
| Size when placed | 24 × 24 |
| Bloodcell page | [Spinner](../bloodcell/c-spinner.html) |

</div><div class="pic"><img width="56" height="56" src="assets/controls/Spinner.webp" alt="Spinner as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `checked` | Content | check box | ✓ | Shown when the app starts |
| `color` | Appearance | colour | `#0066cc` | Colour |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn spn1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.spn1` | `bool` | `true` |

**At run time**

Field: `frmMain.spn_x: bool` (shown)

Properties: `checked` (shown at start), `color`. Hide it with `frmMain.spn_x = false`.

## Toast

<div class="ctl"><div class="meta">

A short message at the bottom of the form. Text `frmMain.<name>`, shown while `frmMain.<name>_shown`.

| | |
|---|---|
| Palette name | Toast |
| Type in the .form file | `Toast` |
| Name prefix | `tst` (`tst1`, `tst2`…) |
| Size when placed | 200 × 36 |
| Bloodcell page | [Toast](../bloodcell/c-toast.html) |

</div><div class="pic"><img width="232" height="68" src="assets/controls/Toast.webp" alt="Toast as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Copied` | The message |
| `checked` | Content | check box | ✗ | Shown when the app starts |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn tst1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.tst1` | `str` | `"Copied"` |
| `frmMain.tst1_shown` | `bool` | `false` |

**At run time**

Fields: `frmMain.tst_x: str`, `frmMain.tst_x_shown: bool`

Properties: `caption` (`Copied`), `checked` (shown at start). The designer puts toasts last.

## Hint

<div class="ctl"><div class="meta">

A small dark label. Text `frmMain.<name>`, shown while `frmMain.<name>_shown`.

| | |
|---|---|
| Palette name | Hint |
| Type in the .form file | `Tooltip` |
| Name prefix | `hnt` (`hnt1`, `hnt2`…) |
| Size when placed | 140 × 26 |
| Bloodcell page | [Hint](../bloodcell/c-tooltip.html) |

</div><div class="pic"><img width="172" height="58" src="assets/controls/Tooltip.webp" alt="Hint as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Saved 2 min ago` | The text |
| `checked` | Content | check box | ✓ | Shown when the app starts |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn hnt1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.hnt1` | `str` | `"Saved 2 min ago"` |
| `frmMain.hnt1_shown` | `bool` | `true` |

**At run time**

Fields: `frmMain.hnt_x: str`, `frmMain.hnt_x_shown: bool`

Properties: `caption` (`Saved 2 min ago`), `checked` (shown at start).

```blood
/// lnk_help.on_click
fn lnk_help_click(mut frmMain: MainForm) {
    frmMain.hnt_cal_shown = !frmMain.hnt_cal_shown
}
```

The hint sits where you put it in the form and floats over the controls under it.

## Dialog

<div class="ctl"><div class="meta">

A modal dialog over the form (open with `frmMain.<name> = true`). Title `frmMain.<name>_title`, text `frmMain.<name>_message`; the button pressed is `frmMain.<name>_choice` (i64) and closes it.

| | |
|---|---|
| Palette name | Dialog |
| Type in the .form file | `Dialog` |
| Name prefix | `dlg` (`dlg1`, `dlg2`…) |
| Size when placed | 300 × 160 |
| Default event | `on_choose` (double-click the control) |
| Bloodcell page | [Dialog](../bloodcell/c-dialog.html) |

</div><div class="pic"><img width="332" height="192" src="assets/controls/Dialog.webp" alt="Dialog as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Delete file?` | The title |
| `message` | Content | text | `This cannot be undone.` | The text |
| `items` | Content | … list editor | `Cancel ⏎ Delete` | Buttons, one a line (the last is the main one) |
| `checked` | Content | check box | ✗ | Open when the app starts |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_choose` (default) | `fn dlg1_choose(mut frmMain: MainForm)` | The user picked one (its index is in frmMain.&lt;name&gt;). |
| `on_click` | `fn dlg1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.dlg1` | `bool` | `false` |
| `frmMain.dlg1_title` | `str` | `"Delete file?"` |
| `frmMain.dlg1_message` | `str` | `"This cannot be undone."` |
| `frmMain.dlg1_items` | `str` | `"Cancel\nDelete"` |
| `frmMain.dlg1_choice` | `i64` | `-1` |

**At run time**

Fields: `frmMain.dlg_x: bool` (open), `_title`, `_message`, `_items`, `_choice: i64`

Properties: `caption` (title), `message`, `items` (`Cancel\nDelete`), `checked` (open at start). The generated
code closes the dialog and sets `_choice` before your handler runs.

```blood
/// dlg_confirm.on_choose
fn dlg_confirm_choose(mut frmMain: MainForm) {
    frmMain.tst_done = if frmMain.dlg_confirm_choice == 1 { "Deleted" } else { "Kept" }
    frmMain.tst_done_shown = true
}
```

## Popover

<div class="ctl"><div class="meta">

A raised card with a title and text, shown while `frmMain.<name>` (bool); × closes it.

| | |
|---|---|
| Palette name | Popover |
| Type in the .form file | `Popover` |
| Name prefix | `pop` (`pop1`, `pop2`…) |
| Size when placed | 260 × 90 |
| Bloodcell page | [Popover](../bloodcell/c-popover.html) |

</div><div class="pic"><img width="292" height="122" src="assets/controls/Popover.webp" alt="Popover as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Tip` | Title |
| `message` | Content | text | `Swipe left to delete.` | Text |
| `checked` | Content | check box | ✓ | Shown when the app starts |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn pop1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.pop1` | `bool` | `true` |
| `frmMain.pop1_title` | `str` | `"Tip"` |
| `frmMain.pop1_text` | `str` | `"Swipe left to delete."` |

**At run time**

Fields: `frmMain.pop_x: bool`, `_title: str`, `_text: str`

Properties: `caption` (`Tip`), `message`, `checked` (shown at start).

## BottomSheet

<div class="ctl"><div class="meta">

A panel from the bottom of the form while `frmMain.<name>` (bool). The button pressed is `_choice`.

| | |
|---|---|
| Palette name | BottomSheet |
| Type in the .form file | `Sheet` |
| Name prefix | `sht` (`sht1`, `sht2`…) |
| Size when placed | 400 × 220 |
| Default event | `on_choose` (double-click the control) |
| Bloodcell page | [BottomSheet](../bloodcell/c-sheet.html) |

</div><div class="pic"><img width="432" height="252" src="assets/controls/Sheet.webp" alt="BottomSheet as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Share` | Title |
| `message` | Content | text | `Send this to a friend.` | Text |
| `items` | Content | … list editor | `Cancel ⏎ Share` | Buttons, one a line |
| `checked` | Content | check box | ✗ | Open when the app starts |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_choose` (default) | `fn sht1_choose(mut frmMain: MainForm)` | The user picked one (its index is in frmMain.&lt;name&gt;). |
| `on_click` | `fn sht1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.sht1` | `bool` | `false` |
| `frmMain.sht1_title` | `str` | `"Share"` |
| `frmMain.sht1_text` | `str` | `"Send this to a friend."` |
| `frmMain.sht1_items` | `str` | `"Cancel\nShare"` |
| `frmMain.sht1_choice` | `i64` | `-1` |

**At run time**

Fields: `frmMain.sht_x: bool`, `_title`, `_text`, `_items: str`, `_choice: i64`

Properties: `caption` (`Share`), `message`, `items` (`Cancel\nShare`), `checked`. The generated code closes the
sheet and sets `_choice` (`-1` for the dim) before your handler.

## CommandPalette

<div class="ctl"><div class="meta">

Search-and-run commands over the form while `frmMain.<name>` (bool). The command run is `_choice`.

| | |
|---|---|
| Palette name | CommandPalette |
| Type in the .form file | `CommandPalette` |
| Name prefix | `cmdp` (`cmdp1`, `cmdp2`…) |
| Size when placed | 360 × 300 |
| Default event | `on_choose` (double-click the control) |
| Bloodcell page | [CommandPalette](../bloodcell/c-command-palette.html) |

</div><div class="pic"><img width="392" height="332" src="assets/controls/CommandPalette.webp" alt="CommandPalette as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `items` | Content | … list editor | `New file ⏎ Open file ⏎ Save …` | Commands, one a line |
| `checked` | Content | check box | ✗ | Open when the app starts |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_choose` (default) | `fn cmdp1_choose(mut frmMain: MainForm)` | The user picked one (its index is in frmMain.&lt;name&gt;). |
| `on_click` | `fn cmdp1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.cmdp1` | `bool` | `false` |
| `frmMain.cmdp1_query` | `str` | `""` |
| `frmMain.cmdp1_items` | `str` | `"New file\nOpen file\nSave\nSettings"` |
| `frmMain.cmdp1_choice` | `i64` | `-1` |

**At run time**

Fields: `frmMain.cmdp_x: bool`, `_query: str`, `_items: str`, `_choice: i64`

Properties: `items`, `checked`. The generated code closes it on the dim and on a choice, and sets `_choice` before
your handler.

## EmptyState

<div class="ctl"><div class="meta">

An icon, a title, a line and a button for an empty screen.

| | |
|---|---|
| Palette name | EmptyState |
| Type in the .form file | `EmptyState` |
| Name prefix | `emp` (`emp1`, `emp2`…) |
| Size when placed | 300 × 200 |
| Default event | `on_click` (double-click the control) |
| Bloodcell page | [EmptyState](../bloodcell/c-empty-state.html) |

</div><div class="pic"><img width="332" height="232" src="assets/controls/EmptyState.webp" alt="EmptyState as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `icon` | Content | text | `cell:folder` | cell: icon |
| `caption` | Content | text | `No files yet` | Title |
| `message` | Content | text | `Files you add show here.` | Text |
| `button` | Content | text | `Add a file` | Button (empty: none) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` (default) | `fn emp1_click(mut frmMain: MainForm)` | The user clicked it. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.emp1` | `str` | `"No files yet"` |
| `frmMain.emp1_text` | `str` | `"Files you add show here."` |

**At run time**

Fields: `frmMain.emp_x: str` (title), `frmMain.emp_x_text: str`

Properties: `icon`, `caption`, `message`, `button`.

## Skeleton

<div class="ctl"><div class="meta">

Grey bars where content will come; shown while `frmMain.<name>`.

| | |
|---|---|
| Palette name | Skeleton |
| Type in the .form file | `Skeleton` |
| Name prefix | `skl` (`skl1`, `skl2`…) |
| Size when placed | 260 × 60 |
| Bloodcell page | [Skeleton](../bloodcell/c-skeleton.html) |

</div><div class="pic"><img width="292" height="92" src="assets/controls/Skeleton.webp" alt="Skeleton as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `count` | Content | whole number | `3` | Bars |
| `checked` | Content | check box | ✓ | Shown when the app starts |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn skl1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.skl1` | `bool` | `true` |

**At run time**

Field: `frmMain.skl_x: bool` (shown)

Properties: `count` (3), `checked` (shown at start).

## KeyCap

<div class="ctl"><div class="meta">

A key on the keyboard. Text `frmMain.<name>`.

| | |
|---|---|
| Palette name | KeyCap |
| Type in the .form file | `Kbd` |
| Name prefix | `kbd` (`kbd1`, `kbd2`…) |
| Size when placed | 44 × 22 |
| Bloodcell page | [KeyCap](../bloodcell/c-kbd.html) |

</div><div class="pic"><img width="76" height="54" src="assets/controls/Kbd.webp" alt="KeyCap as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Ctrl` | The key |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn kbd1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.kbd1` | `str` | `"Ctrl"` |

**At run time**

Field: `frmMain.kbd_x: str`

Property: `caption` (`Ctrl`).

## AvatarGroup

<div class="ctl"><div class="meta">

Overlapping avatars (names one a line), at most `limit`. Names `frmMain.<name>`.

| | |
|---|---|
| Palette name | AvatarGroup |
| Type in the .form file | `AvatarGroup` |
| Name prefix | `avg` (`avg1`, `avg2`…) |
| Size when placed | 140 × 36 |
| Bloodcell page | [AvatarGroup](../bloodcell/c-avatar-group.html) |

</div><div class="pic"><img width="172" height="68" src="assets/controls/AvatarGroup.webp" alt="AvatarGroup as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `items` | Content | … list editor | `Ada Lovelace ⏎ Alan Turing ⏎ Grace Hopper …` | Names |
| `count` | Content | whole number | `3` | At most |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn avg1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.avg1` | `str` | `"Ada Lovelace\nAlan Turing\nGrace Hopp…"` |

**At run time**

Field: `frmMain.avg_x: str`

Properties: `items` (the names), `count` (3).

## BusyBar

<div class="ctl"><div class="meta">

A progress bar without an end: its segment moves one step each time your code adds 1 to `frmMain.<name>` (i64; 40 steps go across).

| | |
|---|---|
| Palette name | BusyBar |
| Type in the .form file | `BusyBar` |
| Name prefix | `bsy` (`bsy1`, `bsy2`…) |
| Size when placed | 220 × 6 |
| Bloodcell page | [BusyBar](../bloodcell/c-busy-bar.html) |

</div><div class="pic"><img width="252" height="38" src="assets/controls/BusyBar.webp" alt="BusyBar as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `value` | Content | whole number | `10` | Step it starts at |
| `color` | Appearance | colour | `#0066cc` | Segment colour |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn bsy1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.bsy1` | `i64` | `10` |

## StatusBadge

<div class="ctl"><div class="meta">

A badge in a status colour. Text `frmMain.<name>`, kind `_kind`, variant `_variant`.

| | |
|---|---|
| Palette name | StatusBadge |
| Type in the .form file | `StatusBadge` |
| Name prefix | `sbg` (`sbg1`, `sbg2`…) |
| Size when placed | 80 × 22 |
| Bloodcell page | [StatusBadge](../bloodcell/c-status-badge.html) |

</div><div class="pic"><img width="112" height="54" src="assets/controls/StatusBadge.webp" alt="StatusBadge as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Paid` | Text |
| `kind` | Appearance | choice | `success` | Colour — `info`, `success`, `warning`, `error`, `neutral` |
| `variant` | Appearance | choice | `soft` | Look — `solid`, `soft`, `outline`, `dot` |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn sbg1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.sbg1` | `str` | `"Paid"` |
| `frmMain.sbg1_kind` | `str` | `"success"` |
| `frmMain.sbg1_variant` | `str` | `"soft"` |

## HoverCard

<div class="ctl"><div class="meta">

A text that shows a card with a title and text while the pointer is over it (on a phone: a long press; a press on the card closes it). `frmMain.<name>` is true while it shows.

| | |
|---|---|
| Palette name | HoverCard |
| Type in the .form file | `HoverCard` |
| Name prefix | `hc` (`hc1`, `hc2`…) |
| Size when placed | 120 × 28 |
| Bloodcell page | [HoverCard](../bloodcell/c-hover-card.html) |

</div><div class="pic"><img width="152" height="60" src="assets/controls/HoverCard.webp" alt="HoverCard as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `@ada` | The text to hover |
| `title` | Content | text | `Ada Lovelace` | Card title |
| `message` | Content | … text editor | `Wrote the first program.` | Card text |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn hc1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.hc1` | `bool` | `false` |
| `frmMain.hc1_x` | `f32` | `0.0` |
| `frmMain.hc1_y` | `f32` | `0.0` |
