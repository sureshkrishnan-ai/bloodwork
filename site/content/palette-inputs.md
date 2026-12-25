# Inputs

Everything the user types or picks: text, numbers, choices, colours, codes, tags, shortcuts and code.

<figure class="shot small"><img width="300" height="320" src="assets/shots/palette-inputs.webp" alt="The Inputs page of the Tool Palette" loading="lazy"><figcaption>The Inputs page of the Tool Palette: 22 controls.</figcaption></figure>

<div class="ctl-list">
<a href="#textbox"><img width="64" height="64" src="assets/icons/Input.png" alt="">TextBox</a>
<a href="#numberinput"><img width="64" height="64" src="assets/icons/NumberInput.png" alt="">NumberInput</a>
<a href="#checkbox"><img width="64" height="64" src="assets/icons/CheckBox.png" alt="">CheckBox</a>
<a href="#radiobutton">RadioButton</a>
<a href="#switch"><img width="64" height="64" src="assets/icons/Switch.png" alt="">Switch</a>
<a href="#slider">Slider</a>
<a href="#segmented"><img width="64" height="64" src="assets/icons/Segmented.png" alt="">Segmented</a>
<a href="#combobox"><img width="64" height="64" src="assets/icons/Select.png" alt="">ComboBox</a>
<a href="#memo"><img width="64" height="64" src="assets/icons/TextArea.png" alt="">Memo</a>
<a href="#passwordbox"><img width="64" height="64" src="assets/icons/Password.png" alt="">PasswordBox</a>
<a href="#searchbox"><img width="64" height="64" src="assets/icons/SearchBox.png" alt="">SearchBox</a>
<a href="#rating"><img width="64" height="64" src="assets/icons/Rating.png" alt="">Rating</a>
<a href="#togglegroup"><img width="64" height="64" src="assets/icons/ToggleGroup.png" alt="">ToggleGroup</a>
<a href="#colorpicker"><img width="64" height="64" src="assets/icons/ColorPicker.png" alt="">ColorPicker</a>
<a href="#otpinput"><img width="64" height="64" src="assets/icons/OtpInput.png" alt="">OtpInput</a>
<a href="#emojipicker"><img width="64" height="64" src="assets/icons/EmojiPicker.png" alt="">EmojiPicker</a>
<a href="#tristatecheckbox"><img width="64" height="64" src="assets/icons/CheckBox3.png" alt="">TriStateCheckBox</a>
<a href="#rangeslider"><img width="64" height="64" src="assets/icons/RangeSlider.png" alt="">RangeSlider</a>
<a href="#tagedit"><img width="64" height="64" src="assets/icons/TagInput.png" alt="">TagEdit</a>
<a href="#hotkey"><img width="64" height="64" src="assets/icons/ShortcutInput.png" alt="">HotKey</a>
<a href="#synedit"><img width="64" height="64" src="assets/icons/CodeEditor.png" alt="">SynEdit</a>
<a href="#richedit"><img width="64" height="64" src="assets/icons/RichEditor.png" alt="">RichEdit</a>
</div>

## TextBox

<div class="ctl"><div class="meta">

A one-line text field. Its text is `frmMain.<name>` (str).

| | |
|---|---|
| Palette name | TextBox |
| Type in the .form file | `Input` |
| Name prefix | `txt` (`txt1`, `txt2`…) |
| Size when placed | 220 × 36 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [TextBox](../bloodcell/c-text-box.html) |

</div><div class="pic"><img width="252" height="68" src="assets/controls/Input.webp" alt="TextBox as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `value` | Content | text | — | The text it starts with |
| `placeholder` | Content | text | — | Grey hint when empty |
| `color` | Appearance | colour | — | Fill colour (empty: the theme's) |
| `text_color` | Appearance | colour | — | Text colour (empty: the theme's) |
| `font_size` | Appearance | number | `13.0` | Text size in points |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn txt1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn txt1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.txt1` | `str` | `""` |

**At run time**

Field: `frmMain.txt_x: str`

Properties: `value`, `placeholder`, `color`, `text_color`, `font_size`. The field holds the new text before your
handler runs.

## NumberInput

<div class="ctl"><div class="meta">

A number with − and + buttons. Its value is `frmMain.<name>` (f64).

| | |
|---|---|
| Palette name | NumberInput |
| Type in the .form file | `NumberInput` |
| Name prefix | `num` (`num1`, `num2`…) |
| Size when placed | 160 × 36 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [NumberInput](../bloodcell/c-number.html) |

</div><div class="pic"><img width="192" height="68" src="assets/controls/NumberInput.webp" alt="NumberInput as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `value` | Content | number | `0.0` | The number it starts with |
| `step` | Content | number | `1.0` | What − and + change it by |
| `color` | Appearance | colour | — | Fill colour (empty: the theme's) |
| `font_size` | Appearance | number | `13.0` | Text size in points |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn num1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn num1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.num1` | `f64` | `0.0` |

**At run time**

Field: `frmMain.num_x: f64`

Properties: `value`, `step`, `color`, `font_size`. A typed value that is not a number keeps the old one.

## CheckBox

<div class="ctl"><div class="meta">

A check box with a label. Its state is `frmMain.<name>` (bool).

| | |
|---|---|
| Palette name | CheckBox |
| Type in the .form file | `CheckBox` |
| Name prefix | `chk` (`chk1`, `chk2`…) |
| Size when placed | 180 × 28 |
| Default event | `on_toggle` (double-click the control) |
| Bloodcell page | [CheckBox](../bloodcell/c-check.html) |

</div><div class="pic"><img width="212" height="60" src="assets/controls/CheckBox.webp" alt="CheckBox as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `CheckBox` | The label |
| `checked` | Content | check box | ✗ | Ticked when the app starts |
| `accent` | Appearance | colour | `#0a84ff` | Tick colour |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_toggle` (default) | `fn chk1_toggle(mut frmMain: MainForm)` | The user flipped it (frmMain.&lt;name&gt; already holds the new state). |
| `on_click` | `fn chk1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.chk1` | `bool` | `false` |

**At run time**

Field: `frmMain.chk_x: bool`

Properties: `caption`, `checked`, `accent` (`#0a84ff`).

## RadioButton

<div class="ctl"><div class="meta">

One of a group of choices. Radio buttons with the same `group` turn each other off. Its state is `frmMain.<name>` (bool).

| | |
|---|---|
| Palette name | RadioButton |
| Type in the .form file | `Radio` |
| Name prefix | `rb` (`rb1`, `rb2`…) |
| Size when placed | 160 × 28 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [RadioButton](../bloodcell/c-radio.html) |

</div><div class="pic"><img width="192" height="60" src="assets/controls/Radio.webp" alt="RadioButton as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Option` | The label |
| `group` | Content | text | `group1` | Buttons with the same group: one is on |
| `checked` | Content | check box | ✗ | On when the app starts |
| `accent` | Appearance | colour | `#0066cc` | Colour when on |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn rb1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn rb1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.rb1` | `bool` | `false` |

**At run time**

Field: `frmMain.rb_x: bool`

Properties: `caption`, `group` (`group1`), `checked`, `accent`. Radio buttons with the same `group` turn each
other off: the generated code sets the others to `false` and this one to `true` before your handler.

## Switch

<div class="ctl"><div class="meta">

An on/off switch with a label: Bloodcell switch. Its state is `frmMain.<name>` (bool).

| | |
|---|---|
| Palette name | Switch |
| Type in the .form file | `Switch` |
| Name prefix | `sw` (`sw1`, `sw2`…) |
| Size when placed | 180 × 32 |
| Default event | `on_toggle` (double-click the control) |
| Bloodcell page | [Switch](../bloodcell/c-switch.html) |

</div><div class="pic"><img width="212" height="64" src="assets/controls/Switch.webp" alt="Switch as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `Switch` | The label |
| `checked` | Content | check box | ✗ | On when the app starts |
| `accent` | Appearance | colour | `#0a84ff` | Colour when on |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_toggle` (default) | `fn sw1_toggle(mut frmMain: MainForm)` | The user flipped the switch (frmMain.&lt;name&gt; already holds the new state). |
| `on_click` | `fn sw1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.sw1` | `bool` | `false` |

**At run time**

Field: `frmMain.sw_x: bool`

Properties: `caption`, `checked`, `accent`.

## Slider

<div class="ctl"><div class="meta">

Drag to pick a value between min and max. Its value is `frmMain.<name>` (f32).

| | |
|---|---|
| Palette name | Slider |
| Type in the .form file | `Slider` |
| Name prefix | `sld` (`sld1`, `sld2`…) |
| Size when placed | 200 × 28 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [Slider](../bloodcell/c-slider.html) |

</div><div class="pic"><img width="232" height="60" src="assets/controls/Slider.webp" alt="Slider as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `value` | Content | number | `0.5` | The value it starts at |
| `min` | Content | number | `0.0` | Left end |
| `max` | Content | number | `1.0` | Right end |
| `accent` | Appearance | colour | `#0066cc` | Filled part and thumb |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn sld1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn sld1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.sld1` | `f32` | `0.5` |

**At run time**

Field: `frmMain.sld_x: f32`

Properties: `value`, `min`, `max`, `accent`.

## Segmented

<div class="ctl"><div class="meta">

One choice of a few, side by side. The chosen index is `frmMain.<name>` (i64); its items `f.<name>_items`.

| | |
|---|---|
| Palette name | Segmented |
| Type in the .form file | `Segmented` |
| Name prefix | `seg` (`seg1`, `seg2`…) |
| Size when placed | 240 × 32 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [Segmented](../bloodcell/c-segmented.html) |

</div><div class="pic"><img width="272" height="64" src="assets/controls/Segmented.webp" alt="Segmented as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `items` | Content | … list editor | `One ⏎ Two ⏎ Three` | One item a line ("icon:Text" shows Text) |
| `selected` | Content | whole number | `0` | Chosen when the app starts |
| `color` | Appearance | colour | — | Track colour (empty: the theme's) |
| `selected_color` | Appearance | colour | — | Chosen item's colour (empty: the theme's) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn seg1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn seg1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.seg1` | `i64` | `0` |
| `frmMain.seg1_items` | `str` | `"One\nTwo\nThree"` |

**At run time**

Fields: `frmMain.seg_x: i64`, `frmMain.seg_x_items: str`

Properties: `items`, `selected`, `color`, `selected_color`.

## ComboBox

<div class="ctl"><div class="meta">

A drop-down list. The chosen index is `frmMain.<name>` (i64); its items `f.<name>_items` (set them at run time).

| | |
|---|---|
| Palette name | ComboBox |
| Type in the .form file | `Select` |
| Name prefix | `cmb` (`cmb1`, `cmb2`…) |
| Size when placed | 200 × 36 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [ComboBox](../bloodcell/c-select.html) |

</div><div class="pic"><img width="232" height="68" src="assets/controls/Select.webp" alt="ComboBox as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `items` | Content | … list editor | `One ⏎ Two ⏎ Three` | One item a line ("icon:Text" shows Text) |
| `selected` | Content | whole number | `0` | Chosen when the app starts |
| `color` | Appearance | colour | — | Fill colour (empty: the theme's) |
| `font_size` | Appearance | number | `13.0` | Text size in points |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn cmb1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn cmb1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.cmb1` | `i64` | `0` |
| `frmMain.cmb1_items` | `str` | `"One\nTwo\nThree"` |
| `frmMain.cmb1_open` | `bool` | `false` |

**At run time**

Fields: `frmMain.cmb_x: i64`, `cmb_x_items: str`, `cmb_x_open: bool`

Properties: `items`, `selected`, `color`, `font_size`. The designer draws drop-downs last, so the open list floats
over the controls under it.

## Memo

<div class="ctl"><div class="meta">

Several lines of text (Delphi's TMemo). Its text is `frmMain.<name>` (lines joined with \n).

| | |
|---|---|
| Palette name | Memo |
| Type in the .form file | `TextArea` |
| Name prefix | `mem` (`mem1`, `mem2`…) |
| Size when placed | 240 × 100 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [Memo](../bloodcell/c-text-area.html) |

</div><div class="pic"><img width="272" height="132" src="assets/controls/TextArea.webp" alt="Memo as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `value` | Content | … text editor | — | The text it starts with |
| `placeholder` | Content | text | — | Grey hint when empty |
| `color` | Appearance | colour | — | Fill (empty: the theme's) |
| `font_size` | Appearance | number | `13.0` | Text size |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn mem1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn mem1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.mem1` | `str` | `""` |

**At run time**

Field: `frmMain.mem_x: str`

Properties: `value`, `placeholder`, `color`, `font_size`.

## PasswordBox

<div class="ctl"><div class="meta">

A field that shows dots. Its text is `frmMain.<name>`.

| | |
|---|---|
| Palette name | PasswordBox |
| Type in the .form file | `Password` |
| Name prefix | `pwd` (`pwd1`, `pwd2`…) |
| Size when placed | 220 × 36 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [PasswordBox](../bloodcell/c-password.html) |

</div><div class="pic"><img width="252" height="68" src="assets/controls/Password.webp" alt="PasswordBox as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `value` | Content | text | — | The text it starts with |
| `placeholder` | Content | text | `Password` | Grey hint when empty |
| `color` | Appearance | colour | — | Fill (empty: the theme's) |
| `font_size` | Appearance | number | `13.0` | Text size |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn pwd1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn pwd1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.pwd1` | `str` | `""` |

**At run time**

Field: `frmMain.pwd_x: str`

Properties: `value`, `placeholder` (`Password`), `color`, `font_size`.

## SearchBox

<div class="ctl"><div class="meta">

A search field with × to clear it. Its text is `frmMain.<name>`.

| | |
|---|---|
| Palette name | SearchBox |
| Type in the .form file | `SearchBox` |
| Name prefix | `sch` (`sch1`, `sch2`…) |
| Size when placed | 220 × 36 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [SearchBox](../bloodcell/c-search.html) |

</div><div class="pic"><img width="252" height="68" src="assets/controls/SearchBox.webp" alt="SearchBox as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `value` | Content | text | — | The text it starts with |
| `placeholder` | Content | text | `Search` | Grey hint when empty |
| `color` | Appearance | colour | — | Fill (empty: the theme's) |
| `font_size` | Appearance | number | `13.0` | Text size |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn sch1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn sch1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.sch1` | `str` | `""` |

**At run time**

Field: `frmMain.sch_x: str`

Properties: `value`, `placeholder` (`Search`), `color`, `font_size`.

## Rating

<div class="ctl"><div class="meta">

Stars. The stars given are `frmMain.<name>` (i64).

| | |
|---|---|
| Palette name | Rating |
| Type in the .form file | `Rating` |
| Name prefix | `rt` (`rt1`, `rt2`…) |
| Size when placed | 140 × 28 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [Rating](../bloodcell/c-rating.html) |

</div><div class="pic"><img width="172" height="60" src="assets/controls/Rating.webp" alt="Rating as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `value` | Content | whole number | `3` | Stars when the app starts |
| `count` | Content | whole number | `5` | How many stars |
| `accent` | Appearance | colour | `#ffcc00` | Filled star colour |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn rt1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn rt1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.rt1` | `i64` | `3` |
| `frmMain.rt1_count` | `i64` | `5` |

**At run time**

Fields: `frmMain.rt_x: i64`, `frmMain.rt_x_count: i64`

Properties: `value` (3), `count` (5), `accent`.

## ToggleGroup

<div class="ctl"><div class="meta">

Choices that can all be on. `frmMain.<name>` lists the ones on (",0,2,").

| | |
|---|---|
| Palette name | ToggleGroup |
| Type in the .form file | `ToggleGroup` |
| Name prefix | `tg` (`tg1`, `tg2`…) |
| Size when placed | 260 × 34 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [ToggleGroup](../bloodcell/c-toggle-group.html) |

</div><div class="pic"><img width="292" height="66" src="assets/controls/ToggleGroup.webp" alt="ToggleGroup as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `items` | Content | … list editor | `Bold ⏎ Italic ⏎ Underline` | One a line |
| `selected` | Content | text | `,0,` | On, e.g. ,0,2, |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn tg1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn tg1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.tg1` | `str` | `",0,"` |
| `frmMain.tg1_items` | `str` | `"Bold\nItalic\nUnderline"` |

**At run time**

Fields: `frmMain.tg_x: str` (`",0,"`), `frmMain.tg_x_items: str`

## ColorPicker

<div class="ctl"><div class="meta">

Swatches and a code field. The colour is `frmMain.<name>` ("#rrggbb").

| | |
|---|---|
| Palette name | ColorPicker |
| Type in the .form file | `ColorPicker` |
| Name prefix | `clr` (`clr1`, `clr2`…) |
| Size when placed | 300 × 140 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [ColorPicker](../bloodcell/c-color-picker.html) |

</div><div class="pic"><img width="332" height="172" src="assets/controls/ColorPicker.webp" alt="ColorPicker as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `value` | Content | text | `#0a84ff` | The colour it starts with |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn clr1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn clr1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.clr1` | `str` | `"#0a84ff"` |

**At run time**

Field: `frmMain.clr_x: str`

Property: `value` (`#0a84ff`).

## OtpInput

<div class="ctl"><div class="meta">

A one-time code in cells. The code is `frmMain.<name>`.

| | |
|---|---|
| Palette name | OtpInput |
| Type in the .form file | `OtpInput` |
| Name prefix | `otp` (`otp1`, `otp2`…) |
| Size when placed | 240 × 48 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [OtpInput](../bloodcell/c-otp.html) |

</div><div class="pic"><img width="272" height="80" src="assets/controls/OtpInput.webp" alt="OtpInput as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `length` | Content | whole number | `4` | Characters |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn otp1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn otp1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.otp1` | `str` | `""` |
| `frmMain.otp1_length` | `i64` | `4` |

**At run time**

Fields: `frmMain.otp_x: str`, `frmMain.otp_x_length: i64`

Property: `length` (4).

## EmojiPicker

<div class="ctl"><div class="meta">

Category tabs, a search field and a grid of emoji. The emoji picked is `frmMain.<name>`; the category `_category`, the search `_query`.

| | |
|---|---|
| Palette name | EmojiPicker |
| Type in the .form file | `EmojiPicker` |
| Name prefix | `emo` (`emo1`, `emo2`…) |
| Size when placed | 320 × 320 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [EmojiPicker](../bloodcell/c-emoji-picker.html) |

</div><div class="pic"><img width="352" height="352" src="assets/controls/EmojiPicker.webp" alt="EmojiPicker as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `category` | Content | whole number | `0` | Category shown first (0 smileys .. 6 symbols) |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn emo1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn emo1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.emo1` | `str` | `""` |
| `frmMain.emo1_category` | `i64` | `0` |
| `frmMain.emo1_query` | `str` | `""` |

## TriStateCheckBox

<div class="ctl"><div class="meta">

A check box with three states: `frmMain.<name>` 0 off, 1 on, 2 mixed (a press turns mixed / off on, on off).

| | |
|---|---|
| Palette name | TriStateCheckBox |
| Type in the .form file | `CheckBox3` |
| Name prefix | `chk3` (`chk31`, `chk32`…) |
| Size when placed | 180 × 28 |
| Default event | `on_toggle` (double-click the control) |
| Bloodcell page | [TriStateCheckBox](../bloodcell/c-check3.html) |

</div><div class="pic"><img width="212" height="60" src="assets/controls/CheckBox3.webp" alt="TriStateCheckBox as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `caption` | Content | text | `All toppings` | Caption |
| `value` | Content | whole number | `2` | State (0 off, 1 on, 2 mixed) |
| `accent` | Appearance | colour | `#0066cc` | Fill colour |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_toggle` (default) | `fn chk31_toggle(mut frmMain: MainForm)` | The user flipped it (frmMain.&lt;name&gt; already holds the new state). |
| `on_click` | `fn chk31_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.chk31` | `i64` | `2` |

## RangeSlider

<div class="ctl"><div class="meta">

A range as two sliders, From and To. `frmMain.<name>` is "lo..hi" (cell.range_lo / range_hi read it).

| | |
|---|---|
| Palette name | RangeSlider |
| Type in the .form file | `RangeSlider` |
| Name prefix | `rng` (`rng1`, `rng2`…) |
| Size when placed | 260 × 90 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [RangeSlider](../bloodcell/c-range-slider.html) |

</div><div class="pic"><img width="292" height="122" src="assets/controls/RangeSlider.webp" alt="RangeSlider as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `lo` | Content | number | `20.0` | From |
| `hi` | Content | number | `80.0` | To |
| `min` | Content | number | `0.0` | Smallest |
| `max` | Content | number | `100.0` | Largest |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn rng1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn rng1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.rng1` | `str` | `"20..80"` |

## TagEdit

<div class="ctl"><div class="meta">

Tags as chips with × and a field for a new one (+ or a comma adds it). Tags `frmMain.<name>` (one a line).

| | |
|---|---|
| Palette name | TagEdit |
| Type in the .form file | `TagInput` |
| Name prefix | `tag` (`tag1`, `tag2`…) |
| Size when placed | 300 × 80 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [TagEdit](../bloodcell/c-tag-input.html) |

</div><div class="pic"><img width="332" height="112" src="assets/controls/TagInput.webp" alt="TagEdit as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `value` | Content | … text editor | `blood ⏎ ui` | Tags, one a line |
| `placeholder` | Content | text | `Add a tag` | Grey hint |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn tag1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn tag1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.tag1` | `str` | `"blood\nui"` |
| `frmMain.tag1_draft` | `str` | `""` |

## HotKey

<div class="ctl"><div class="meta">

A field that records a key combination: click it and press the keys. `frmMain.<name>` is the combination ("mod+shift+k", as shortcuts are written; "" none).

| | |
|---|---|
| Palette name | HotKey |
| Type in the .form file | `ShortcutInput` |
| Name prefix | `hk` (`hk1`, `hk2`…) |
| Size when placed | 220 × 36 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [HotKey](../bloodcell/c-shortcut-input.html) |

</div><div class="pic"><img width="252" height="68" src="assets/controls/ShortcutInput.webp" alt="HotKey as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `value` | Content | text | `mod+shift+k` | Combination |
| `placeholder` | Content | text | `Click and press keys` | Grey hint |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn hk1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn hk1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.hk1` | `str` | `"mod+shift+k"` |
| `frmMain.hk1_rec` | `bool` | `false` |

## SynEdit

<div class="ctl"><div class="meta">

A code editor: line numbers, monospace, syntax colours (Blood: keywords, types, strings, comments, numbers). The text is `frmMain.<name>`.

| | |
|---|---|
| Palette name | SynEdit |
| Type in the .form file | `CodeEditor` |
| Name prefix | `ce` (`ce1`, `ce2`…) |
| Size when placed | 380 × 220 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [SynEdit](../bloodcell/c-code-editor.html) |

</div><div class="pic"><img width="412" height="252" src="assets/controls/CodeEditor.webp" alt="SynEdit as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `value` | Content | … text editor | `pub fn add(a: i64, b: i64) -> i64 { ⏎     // t…` | Code |
| `lang` | Appearance | choice | `blood` | Syntax — `blood`, `plain` |
| `numbers` | Content | check box | ✓ | Line numbers |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn ce1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn ce1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.ce1` | `str` | `"pub fn add(a: i64, b: i64) -> i64 {\n…"` |

## RichEdit

<div class="ctl"><div class="meta">

A rich text editor over markdown: B, I, heading and list buttons (they change the last line: the editor does not know the selection) and a Preview. The markdown is `frmMain.<name>`.

| | |
|---|---|
| Palette name | RichEdit |
| Type in the .form file | `RichEditor` |
| Name prefix | `re` (`re1`, `re2`…) |
| Size when placed | 360 × 220 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [RichEdit](../bloodcell/c-rich-editor.html) |

</div><div class="pic"><img width="392" height="252" src="assets/controls/RichEditor.webp" alt="RichEdit as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `value` | Content | … text editor | `# Notes ⏎ Some **bold** words. ⏎ - one …` | Markdown |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn re1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn re1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.re1` | `str` | `"# Notes\nSome **bold** words.\n- one\…"` |
| `frmMain.re1_preview` | `bool` | `false` |
