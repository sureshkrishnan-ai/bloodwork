# Object Inspector

The Object Inspector sits under the Structure view on the left. It shows the selected control, or the form when
nothing is selected. It has a picker and two tabs: **Properties** and **Events**.

<div class="shots2">
<figure class="shot"><img width="300" height="567" src="assets/shots/pane-inspector.webp" alt="Properties of a Button: Bounds, Content, Appearance, Behavior. Bold names differ from the default." loading="lazy"><figcaption>Properties of a Button: Bounds, Content, Appearance, Behavior. Bold names differ from the default.</figcaption></figure>
<figure class="shot"><img width="300" height="567" src="assets/shots/pane-inspector-events.webp" alt="Events of the same Button: on_click is bound to btn_7_click." loading="lazy"><figcaption>Events of the same Button: on_click is bound to btn_7_click.</figcaption></figure>
</div>

## The picker

The box at the top lists the form (`MainForm: form`) and every control (`btn_add: Button`). Pick one to select it
on the form.

## Properties of a control

| Row | Is |
|---|---|
| Name | the control's name: the field in the form struct (`frmMain.btn_add`) |
| Type | the palette name (Button, TextBox, Memo); read-only. Its tooltip gives the type in the `.form` file |
| **Bounds** | |
| Left, Top | the position in the form, in points |
| Width, Height | the size, at least 8 points |
| Anchors | L T R B check boxes; stored in the form, not used by the generated code yet |
| **Content** | what the control shows: `caption`, `value`, `items`, `checked`, `selected`, `placeholder`… |
| **Appearance** | how it looks: `color`, `text_color`, `accent`, `font_size`, `radius`, `bold`, `align`… |

Every control's properties, with their defaults: [Tool Palette](palette.html) and
[Designer palette](palette-reference.html).

### Reading the rows

| You see | Means |
|---|---|
| a **bold** property name | the value differs from the palette default; it is written to the form |
| a plain name | the default; it is not written to the form |
| right-click › **Reset to default** | removes the value; the default applies again |
| a tooltip on a row | what the property does |

### Editors

| Property type | Editor | Example |
|---|---|---|
| text | a line | `caption`, `placeholder` |
| number | a spin box (3 decimals) | `font_size`, `radius`, `value`, `step`, `min`, `max` |
| whole number | a spin box | `selected`, `count`, `pages` |
| yes / no | a check box | `checked`, `bold` |
| choice | a drop-down | `align` (Left, Center, Right), `fit`, `kind` |
| colour | a swatch and a code | `#DC1F3A`; click the swatch for a colour dialog; `#RRGGBBAA` adds transparency |

A colour must be `#RRGGBB` or `#RRGGBBAA`; anything else is refused and the old value comes back. Some colours
default to empty, which means "follow the form": a dark form gets light controls and a light form dark ones. To get
that back after setting a colour, right-click › **Reset to default**.

Structured properties — lists (`items`), tables (`rows`), trees, long text (a Memo's `value`, Markdown), dates,
times, shortcuts and file paths — show a short summary (`3 rows × 3 columns`) and a **…** button. The button opens
the matching editor; see [Property editors](property-editors.html). You can also set them from code
(`frmMain.lst_people_items = "Ann\nBob\nCleo"`).

<figure class="shot small"><img width="300" height="567" src="assets/shots/inspector-table.webp" alt="A Grid's columns and rows: a summary and a … button each." loading="lazy"><figcaption>A Grid's columns and rows: a summary and a … button each.</figcaption></figure>

### Renaming

Type a new name and press Enter. A name is an identifier: letters, digits and `_`, not starting with a digit, not a
keyword, and not used by another control of the form. Rename before you bind events: the default handler name is
built from the control's name, and an existing handler keeps its old name. Code that uses the old field
(`frmMain.btn1`) is not changed for you; the next build points at it.

## Properties of the form

| Row | Is |
|---|---|
| Name | the form's type name (`MainForm`); read-only |
| Caption | the window title |
| Width, Height | the form's size in points (at least 64 × 48) |
| Kind | the form's kind, read-only: a window form shows `Bloodcell form (.form)`, a terminal form `TUI form (.tui)` |
| Presentation | Window, Page, Sheet or Dialog |
| Right to left | mirror the form for Arabic, Hebrew… |
| **Window** | Border style, Window state, Position, Stay on top, Movable, Icon |
| **Border icons** | Minimize, Maximize, Close |
| **Constraints** | Min width, Min height, Max width, Max height |

The generated code uses Caption, Width and Height. Presentation, Right to left and the Window, Border icons and
Constraints rows are saved in the form but not used yet: every Visual Blood form opens as a plain window of its size.

The form's colour is `props.color` in the [.form file](form-file.html); it is not in the Inspector yet. Light text
or dark text follows from it.

## Events

The Events tab lists the selected control's events, with the handler bound to each.

| Column | Is |
|---|---|
| Event | `on_click`, `on_toggle`, `on_change` or `on_choose`; the default event is **bold** |
| Handler | the function it calls; empty when none |

| Do | Does |
|---|---|
| double-click an event, or its empty handler box | binds the default name (`btn_add_click`), saves, opens the unit at the new stub |
| the → button | the same |
| type a name and press Enter | binds that name (one function can serve several events) |
| empty the box | unbinds; on save an empty stub no event uses is removed |
| a handler name in red | the function is not in the unit yet; saving adds the stub |
| hover an event | what it means and the handler's signature |

The form has two events:

| Event | Handler | When |
|---|---|---|
| `on_create` (default) | `fn form_create(mut frmMain: MainForm)` | the form was made, before it shows: set up your data here |
| `on_key` | `fn form_key(mut frmMain: MainForm, arg: str)` | terminal forms: a key no control used; `arg` is its name (`q`, `F5`, `Ctrl+S`, `Up`) |

Select the form (click an empty part of it) and double-click `on_create` in the Events tab. Most display controls —
Divider, Badge, Image, Avatar, the charts — have no events; a Label has `on_click`.

Non-visual components show their own rows: a Timer its `interval` and `enabled`, a MainMenu or PopupMenu a
**Menu editor…** button ([Non-visual components](non-visual.html)).

<div class="shots2">
<figure class="shot"><img width="300" height="567" src="assets/shots/inspector-timer.webp" alt="A Timer: interval and enabled." loading="lazy"><figcaption>A Timer: interval and enabled.</figcaption></figure>
<figure class="shot"><img width="300" height="567" src="assets/shots/inspector-mainmenu.webp" alt="A MainMenu: its Items open the menu editor." loading="lazy"><figcaption>A MainMenu: its Items open the menu editor.</figcaption></figure>
</div>

See [Events and handlers](events.html).
