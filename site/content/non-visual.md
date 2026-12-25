# Non-visual components

Some components do their work without a place on the screen. Bloodwork puts them in the **components strip** under
the form, where you select them, set their properties and bind their events like any control.

<figure class="shot"><img width="1200" height="760" src="assets/shots/designer-nonvisual.webp" alt="Three non-visual components under a form" loading="lazy"><figcaption>A Timer (selected), a MainMenu and a PopupMenu in the components strip under the form. The Object Inspector shows the Timer's interval and enabled.</figcaption></figure>

| Component | Page | Prefix | Does |
|---|---|---|---|
| **Timer** | Basic | `tmr` | calls its `on_timer` handler every `interval` milliseconds while `enabled` |
| **MainMenu** | Basic | — (`mainMenu1`) | the form's menu bar; made in the [menu designer](menu-designer.html) |
| **PopupMenu** | Basic | — (`popupMenu1`) | a menu your code opens at a point: `frmMain.<name>_popup(x, y)` |

Place one as any control: pick it in the palette and click the form, or double-click it in the palette. It lands
in the strip, not on the form.

## Timer

| Property | Default | Is |
|---|---|---|
| `interval` | `1000` | milliseconds between `on_timer` calls |
| `enabled` | ✓ | ticking when the app starts |

```blood
/// tmr1.on_timer
fn tmr1_timer(mut frmMain: MainForm) {
    frmMain.data.seconds = frmMain.data.seconds + 1
    frmMain.lbl_clock = "${frmMain.data.seconds} s"
}

/// btn_pause.on_click
fn btn_pause_click(mut frmMain: MainForm) {
    frmMain.tmr1_enabled = !frmMain.tmr1_enabled     // stop or start it
}
```

| Field | Type | Is |
|---|---|---|
| `frmMain.tmr1_enabled` | `bool` | ticking or not |
| `frmMain.tmr1_interval` | `i64` | the interval in milliseconds; change it at run time |

The generated code asks the host for a tick every 100 ms while a timer is enabled and calls your handler when
`interval` has passed, so intervals are kept to the nearest 100 ms. Linux, Windows, macOS and the web tick; Android
does not tick yet.

<div class="shots2">
<figure class="shot"><img width="300" height="567" src="assets/shots/inspector-timer.webp" alt="Timer properties" loading="lazy"><figcaption>A Timer's properties.</figcaption></figure>
<figure class="shot"><img width="300" height="567" src="assets/shots/inspector-timer-events.webp" alt="Timer events" loading="lazy"><figcaption>Its one event, <code>on_timer</code>.</figcaption></figure>
</div>

## MainMenu and PopupMenu

See the [menu designer](menu-designer.html). Their Items row in the Object Inspector is a **Menu editor…** button.

<figure class="shot small"><img width="300" height="567" src="assets/shots/inspector-popupmenu.webp" alt="PopupMenu in the Object Inspector" loading="lazy"><figcaption>A PopupMenu in the Object Inspector.</figcaption></figure>
