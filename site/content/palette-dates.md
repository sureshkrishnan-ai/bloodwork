# Dates

A month calendar, date and time fields and a date range.

<figure class="shot small"><img width="300" height="320" src="assets/shots/palette-dates.webp" alt="The Dates page of the Tool Palette" loading="lazy"><figcaption>The Dates page of the Tool Palette: 4 controls.</figcaption></figure>

<div class="ctl-list">
<a href="#calendar"><img width="64" height="64" src="assets/icons/Calendar.png" alt="">Calendar</a>
<a href="#datepicker"><img width="64" height="64" src="assets/icons/DatePicker.png" alt="">DatePicker</a>
<a href="#timefield"><img width="64" height="64" src="assets/icons/TimeField.png" alt="">TimeField</a>
<a href="#daterangepicker"><img width="64" height="64" src="assets/icons/DateRange.png" alt="">DateRangePicker</a>
</div>

## Calendar

<div class="ctl"><div class="meta">

A month calendar. The picked date is `frmMain.<name>` ("YYYY-MM-DD"); the month shown `frmMain.<name>_month` ("YYYY-MM", empty: the date's).

| | |
|---|---|
| Palette name | Calendar |
| Type in the .form file | `Calendar` |
| Name prefix | `cal` (`cal1`, `cal2`…) |
| Size when placed | 280 × 260 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [Calendar](../bloodcell/c-calendar.html) |

</div><div class="pic"><img width="312" height="292" src="assets/controls/Calendar.webp" alt="Calendar as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `value` | Content | … calendar | `2026-12-24` | The date it starts with (YYYY-MM-DD) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn cal1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn cal1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.cal1` | `str` | `"2026-12-24"` |
| `frmMain.cal1_month` | `str` | `""` |

**At run time**

Fields: `frmMain.cal_x: str`, `frmMain.cal_x_month: str` (`"YYYY-MM"`, `""`: the date's)

Property: `value` (`2026-12-24`). Set `_month` to show another month from code.

## DatePicker

<div class="ctl"><div class="meta">

A date field that opens a calendar. The date is `frmMain.<name>` ("YYYY-MM-DD").

| | |
|---|---|
| Palette name | DatePicker |
| Type in the .form file | `DatePicker` |
| Name prefix | `dt` (`dt1`, `dt2`…) |
| Size when placed | 180 × 36 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [DatePicker](../bloodcell/c-date-picker.html) |

</div><div class="pic"><img width="212" height="68" src="assets/controls/DatePicker.webp" alt="DatePicker as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `value` | Content | … calendar | — | The date it starts with (YYYY-MM-DD, empty: none) |
| `placeholder` | Content | text | `Pick a date` | Shown with no date |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn dt1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn dt1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.dt1` | `str` | `""` |
| `frmMain.dt1_month` | `str` | `""` |
| `frmMain.dt1_open` | `bool` | `false` |

**At run time**

Fields: `frmMain.dt_x: str`, `dt_x_month: str`, `dt_x_open: bool`

Properties: `value`, `placeholder` (`Pick a date`). The open calendar floats over the form.

## TimeField

<div class="ctl"><div class="meta">

A time with − and + for hours and minutes. The time is `frmMain.<name>` ("HH:MM").

| | |
|---|---|
| Palette name | TimeField |
| Type in the .form file | `TimeField` |
| Name prefix | `tm` (`tm1`, `tm2`…) |
| Size when placed | 240 × 36 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [TimeField](../bloodcell/c-time-field.html) |

</div><div class="pic"><img width="272" height="68" src="assets/controls/TimeField.webp" alt="TimeField as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `value` | Content | … calendar | `09:30` | The time it starts with (HH:MM) |
| `step` | Content | whole number | `5` | Minutes per − / + |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn tm1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn tm1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.tm1` | `str` | `"09:30"` |

**At run time**

Field: `frmMain.tm_x: str`

Properties: `value` (`09:30`), `step` (minutes per − and +, 5).

## DateRangePicker

<div class="ctl"><div class="meta">

A month calendar picking a range: `frmMain.<name>` is "YYYY-MM-DD..YYYY-MM-DD" (end empty while only the start is picked); the month shown `_month`.

| | |
|---|---|
| Palette name | DateRangePicker |
| Type in the .form file | `DateRange` |
| Name prefix | `dr` (`dr1`, `dr2`…) |
| Size when placed | 280 × 300 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [DateRangePicker](../bloodcell/c-date-range.html) |

</div><div class="pic"><img width="312" height="332" src="assets/controls/DateRange.webp" alt="DateRangePicker as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `value` | Content | text | `2026-12-21..2026-12-27` | Start..end |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn dr1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn dr1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.dr1` | `str` | `"2026-12-21..2026-12-27"` |
| `frmMain.dr1_month` | `str` | `""` |
