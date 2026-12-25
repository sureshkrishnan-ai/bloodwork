# Media

Pictures one at a time, web pages and video.

<figure class="shot small"><img width="300" height="320" src="assets/shots/palette-media.webp" alt="The Media page of the Tool Palette" loading="lazy"><figcaption>The Media page of the Tool Palette: 3 controls.</figcaption></figure>

<div class="ctl-list">
<a href="#carousel"><img width="64" height="64" src="assets/icons/Carousel.png" alt="">Carousel</a>
<a href="#webbrowser"><img width="64" height="64" src="assets/icons/WebView.png" alt="">WebBrowser</a>
<a href="#mediaplayer"><img width="64" height="64" src="assets/icons/Video.png" alt="">MediaPlayer</a>
</div>

## Carousel

<div class="ctl"><div class="meta">

Pictures one at a time with ‹ › and dots. The one shown is `frmMain.<name>` (i64); pictures `_items`.

| | |
|---|---|
| Palette name | Carousel |
| Type in the .form file | `Carousel` |
| Name prefix | `car` (`car1`, `car2`…) |
| Size when placed | 320 × 200 |
| Default event | `on_change` (double-click the control) |
| Bloodcell page | [Carousel](../bloodcell/c-carousel.html) |

</div><div class="pic"><img width="352" height="232" src="assets/controls/Carousel.webp" alt="Carousel as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `items` | Content | … text editor | `asset:/picture.png` | One file or asset:/ name a line |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_change` (default) | `fn car1_change(mut frmMain: MainForm)` | The user changed the value (frmMain.&lt;name&gt; already holds it). |
| `on_click` | `fn car1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.car1` | `i64` | `0` |
| `frmMain.car1_items` | `str` | `"asset:/picture.png"` |

**At run time**

Fields: `frmMain.car_x: i64`, `frmMain.car_x_items: str`

Property: `items`.

## WebBrowser

<div class="ctl"><div class="meta">

A web page (Android: its own web view; Linux shows the address). The address is `frmMain.<name>`.

| | |
|---|---|
| Palette name | WebBrowser |
| Type in the .form file | `WebView` |
| Name prefix | `web` (`web1`, `web2`…) |
| Size when placed | 320 × 240 |
| Bloodcell page | [WebBrowser](../bloodcell/c-web-view.html) |

</div><div class="pic"><img width="352" height="272" src="assets/controls/WebView.webp" alt="WebBrowser as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `src` | Content | text | `https://example.com` | The address |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn web1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.web1` | `str` | `"https://example.com"` |

**At run time**

Field: `frmMain.web_x: str` (the address)

Property: `src` (`https://example.com`).

## MediaPlayer

<div class="ctl"><div class="meta">

A video with controls (Android: its own player; Linux shows the name). Source `frmMain.<name>`.

| | |
|---|---|
| Palette name | MediaPlayer |
| Type in the .form file | `Video` |
| Name prefix | `vid` (`vid1`, `vid2`…) |
| Size when placed | 320 × 180 |
| Bloodcell page | [MediaPlayer](../bloodcell/c-video.html) |

</div><div class="pic"><img width="352" height="212" src="assets/controls/Video.webp" alt="MediaPlayer as the designer draws it" loading="lazy"></div></div>

| Property | Group | Editor | Default | Is |
|---|---|---|---|---|
| `src` | Content | … file picker | `asset:/clip.mp4` | File, asset:/ name or URL |
| `visible` | Behavior | check box | ✓ | Shown when the app starts (frmMain.&lt;name&gt;_visible) |

| Event | Handler | When |
|---|---|---|
| `on_click` | `fn vid1_click(mut frmMain: MainForm)` | The user clicked the control. |

| Field of the form | Type | Starts as |
|---|---|---|
| `frmMain.vid1` | `str` | `"asset:/clip.mp4"` |

**At run time**

Field: `frmMain.vid_x: str`

Property: `src` (`asset:/clip.mp4`).

The IDE's generator writes this field with a slip in `fields_more2` (the `Video` entry is a list, not a function),
so generating a form with a MediaPlayer fails until that is fixed.
