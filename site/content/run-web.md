# Web

Set the **Target** to **Web (WebAssembly)** and press F9. Bloodwork builds the app for the browser, serves it on
`127.0.0.1` and opens it in your browser.

<div class="shots2">
<figure class="shot"><img width="600" height="500" src="assets/shots/web-counter.webp" alt="counter in the browser" loading="lazy"><figcaption>The <code>counter</code> example as WebAssembly in a browser.</figcaption></figure>
<figure class="shot"><img width="1100" height="800" src="assets/shots/web-gallery.webp" alt="The gallery in the browser" loading="lazy"><figcaption>Bloodcell's gallery as WebAssembly.</figcaption></figure>
</div>

## What F9 does

1. Saves every form and file.
2. Writes a web package in `.bloodwork/web/blood/`: for a form project, the form's generated code with the web host;
   for a code app, your `App` with the web host.
3. Runs Bloodcell's `tools/web/build-web.sh`: Blood builds `surface.wasm`, and the page, its scripts and your
   `assets/` go to `.bloodwork/web/site/`.
4. Serves `.bloodwork/web/site/` on `http://127.0.0.1:8765/` and opens `index.html`.

The Output pane shows the build and the address. **Program Reset** (Ctrl+F2) stops the build.

## Hosting the result

`.bloodwork/web/site/` is a static site: copy it to any web server or to GitHub Pages. It needs no server code. The
app draws with Blood ui's browser host (WebGPU or WebGL2); see [Bloodcell › Web](../bloodcell/web.html) for what
works in the browser.

## Needs

`wasm-ld` (on Debian and Ubuntu: `apt install lld-19`). Blood builds `surface.wasm` with `--release` for
`wasm32-unknown-unknown`.
