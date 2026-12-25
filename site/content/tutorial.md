# Tutorial: a tip calculator

A small Visual Blood app from an empty form to a running window: type the bill, slide the tip, set the number of
people, and read what each person pays.

```text
┌ Tip calculator ──────────────────┐
│ Bill                             │
│ [ −   42   + ]                   │
│ Tip 15%                          │
│ ━━━━━━━━━●━━━━━━━━━━━━━━━━━      │
│ People                           │
│ [ −    2   + ]        [ Clear ]  │
│                                  │
│ Each pays 24.15                  │
└──────────────────────────────────┘
```

The code on this page builds with `blood check` as written.

## 1. Make the project

1. **File › New › Application…**, the **Visual Blood app** tile, Name `tip-calc`, **Create**.
2. The designer opens `MainForm`. Click an empty part of the form to select it.
3. In the Object Inspector set:

| Property | Value |
|---|---|
| Caption | `Tip calculator` |
| Width | `320` |
| Height | `300` |

<figure class="shot"><img width="1200" height="760" src="assets/shots/tut-2-form.webp" alt="The empty form after setting Caption, Width and Height." loading="lazy"><figcaption>The empty form after setting Caption, Width and Height.</figcaption></figure>

## 2. Place the controls

For each row: click the control in the Tool Palette, click on the form, then set the rows in the Object Inspector.
Set the **Name** first, then press Enter.

| Palette | Name | Left | Top | Width | Height | Properties |
|---|---|---|---|---|---|---|
| Label | `lbl_bill` | 16 | 16 | 120 | 24 | caption `Bill` |
| NumberInput | `num_bill` | 16 | 40 | 160 | 36 | step `5` |
| Label | `lbl_tip` | 16 | 88 | 200 | 24 | caption `Tip 15%` |
| Slider | `sld_tip` | 16 | 112 | 288 | 28 | value `0.15`, max `0.3` |
| Label | `lbl_people` | 16 | 152 | 120 | 24 | caption `People` |
| NumberInput | `num_people` | 16 | 176 | 160 | 36 | value `1` |
| Button | `btn_clear` | 208 | 176 | 96 | 36 | caption `Clear` |
| Label | `lbl_result` | 16 | 240 | 288 | 32 | caption `Each pays 0.00`, font_size `20`, bold ✓ |

Left, Top, Width and Height are in the **Bounds** group. The NumberInput's `value` and `step`, the Slider's `value`
and `max`, and the captions are in **Content**; `font_size` and `bold` are in **Appearance**. Changed values turn
bold.

You can also drag the controls into place: they snap to the 8-point grid, and all the numbers above are on it.

<figure class="shot"><img width="1200" height="760" src="assets/shots/tut-3-slider.webp" alt="The slider placed: its value and max are bold in the Object Inspector because they differ from the defaults." loading="lazy"><figcaption>The slider placed: its value and max are bold in the Object Inspector because they differ from the defaults.</figcaption></figure>

<figure class="shot"><img width="1200" height="760" src="assets/shots/tut-4-placed.webp" alt="All eight controls; lbl_result is selected (font_size 20, bold)." loading="lazy"><figcaption>All eight controls; lbl_result is selected (font_size 20, bold).</figcaption></figure>

## 3. Bind the events

Select each control and double-click its event in the **Events** tab (or double-click the control on the form):

| Control | Event | Handler made |
|---|---|---|
| `num_bill` | `on_change` | `num_bill_change` |
| `sld_tip` | `on_change` | `sld_tip_change` |
| `num_people` | `on_change` | `num_people_change` |
| `btn_clear` | `on_click` | `btn_clear_click` |

Each double-click saves the form and opens `main_form.blood` at a new empty stub.

<figure class="shot"><img width="1200" height="760" src="assets/shots/tut-5-events.webp" alt="The Events tab of btn_clear: on_click is bound to btn_clear_click. The designer's status line lists the stubs it added." loading="lazy"><figcaption>The Events tab of btn_clear: on_click is bound to btn_clear_click. The designer's status line lists the stubs it added.</figcaption></figure>

## 4. Write the handlers

Fill `main_form.blood` so it reads:

```blood
namespace tip_calc

/// Your own data for MainForm: add fields here; the form keeps it in `frmMain.data`.
@derive(std.Json) pub struct MainFormData {
}

/// num_bill.on_change
fn num_bill_change(mut frmMain: MainForm) {
    if frmMain.num_bill < 0.0 { frmMain.num_bill = 0.0 }
    update(mut frmMain)
}

/// sld_tip.on_change
fn sld_tip_change(mut frmMain: MainForm) {
    update(mut frmMain)
}

/// num_people.on_change
fn num_people_change(mut frmMain: MainForm) {
    if frmMain.num_people < 1.0 { frmMain.num_people = 1.0 }
    update(mut frmMain)
}

/// btn_clear.on_click
fn btn_clear_click(mut frmMain: MainForm) {
    frmMain = MainForm {}
}

/// The tip line and the result, from the three inputs.
fn update(mut frmMain: MainForm) {
    let tip = frmMain.sld_tip.to_f64()
    frmMain.lbl_tip = "Tip ${(tip * 100.0 + 0.5).to_i64()}%"
    let each = frmMain.num_bill * (1.0 + tip) / frmMain.num_people
    frmMain.lbl_result = "Each pays ${money(each)}"
}

/// 12.5 -> "12.50"
fn money(x: f64) -> str {
    let cents = (x * 100.0 + 0.5).to_i64()
    let c = cents % 100
    let pad = if c < 10 { "0" } else { "" }
    "${cents / 100}.${pad}${c}"
}
```

| Line | Why |
|---|---|
| `frmMain.num_bill` | a NumberInput's field is an `f64`; when the handler runs it already holds the new number |
| `frmMain.sld_tip.to_f64()` | a Slider's field is an `f32` |
| `if frmMain.num_people < 1.0 { … = 1.0 }` | the − button can go below 1; setting the field puts the box back |
| `frmMain = MainForm {}` | every control back to its designed value |
| `update`, `money` | your own functions; they take the form like a handler |

<figure class="shot"><img width="1200" height="760" src="assets/shots/tut-6-code.webp" alt="main_form.blood with the handlers, in the Editor tab." loading="lazy"><figcaption>main_form.blood with the handlers, in the Editor tab.</figcaption></figure>

## 5. Run

Press **F9**. Bloodwork saves, builds with `blood build` and opens a 320 × 300 window titled **Tip calculator**.

| Do | See |
|---|---|
| type `42` in Bill, press Enter | Each pays 48.30 |
| press + in People | Each pays 24.15 |
| drag the slider to the right end | Tip 30%, Each pays 27.30 |
| press Clear | everything as designed |

Build errors show in the Output pane with the file and line.

## 6. Debug it

Click on the line `let each = …` in `update` and press **F5**: a breakpoint. Press **F9**. Change the bill: the
program stops there. **F8** steps to the next line, **F9** goes on. See [Running and debugging](debugging.html).

## 7. On a phone

With a phone on USB, open the command palette (Ctrl+Shift+P), type `android` and pick **Run on Android**. The same
form opens on the phone with real Android views. See [Android from the IDE](android.html).

## What was generated

Open `gen/main_form.gen.blood` to see the form as code: the `MainForm` struct with `num_bill: f64 = 0.0` and
`sld_tip: f32 = 0.15`, the screen in `ops()`, and `press` and `edit` calling your four handlers. Never edit it:
the next save writes it again. See [Generated files](generated.html).

<figure class="shot"><img width="1200" height="760" src="assets/shots/code-generated.webp" alt="gen/main_form.gen.blood: the form struct with one field per value the program can change." loading="lazy"><figcaption>gen/main_form.gen.blood: the form struct with one field per value the program can change.</figcaption></figure>


## Try next

- Add a [Segmented](../bloodcell/c-segmented.html) control with `10%`, `15%`, `20%` and set `sld_tip` from it.
- Show the tip amount in its own Label.
- Add a **Close** button with `frmMain.close()` ([Events and handlers](events.html)).
