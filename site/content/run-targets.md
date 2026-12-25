# Run targets

One project, one set of forms, several targets. The **Target** box on the toolbar says what Run (F9) and Build
(Ctrl+F9) build for.

<figure class="shot small"><img width="273" height="194" src="assets/shots/target-list.webp" alt="The Target list" loading="lazy"><figcaption>The targets of a Blood package.</figcaption></figure>

| Target | F9 does | Needs | Page |
|---|---|---|---|
| **Desktop · Linux** | `blood build`, then starts the program (under gdb when gdb 14+ is installed) | Blood, clang (`BLOOD_CC`) | below |
| **Android** | builds an APK, installs it over USB, starts it and streams its log | Android SDK and NDK, a JDK, `adb`, a phone | [Android](android.html) |
| **Web (WebAssembly)** | builds the app for the browser, serves it on 127.0.0.1 and opens it | `wasm-ld` | [Web](run-web.html) |
| **Windows (bundle: finish on Windows)** | compiles the app here to a bundle that a Windows PC turns into a program | on that PC: LLVM (clang) and the Windows SDK | below |
| **macOS (bundle: finish on a Mac)** | the same for a Mac | on the Mac: Xcode command line tools | below |
| **iOS · needs a Mac** | greyed | Xcode's iPhone SDK | below |

Terminal (TUI) forms have no target of their own: F9 builds them for the desktop and runs them in the Terminal pane
([Terminal forms](tui-apps.html)).

The forms are shared by every target: there is one `.form` and one unit, no per-target copies. Each target has its
own host that draws the same Bloodcell components ([Bloodcell › Platforms](../bloodcell/p-matrix.html)).

## Desktop · Linux

| Step | Command | Output |
|---|---|---|
| save | every changed form and file; a form save writes its generated code | |
| build | `blood build -o .bloodwork/bin/<name>` in the package folder | the Output pane |
| start | `.bloodwork/bin/<name>` | the Output pane: what the program prints |

A debug run builds with `blood build --dev --symbols` instead (line tables for your `.blood` files) and starts the
program under `gdb -i=dap`: see [Debugging](debugging.html).

<div class="shots2">
<figure class="shot"><img width="1200" height="830" src="assets/shots/run-gallery-buttons.webp" alt="A form running on Linux" loading="lazy"><figcaption>The <code>gallery</code> form running on Linux.</figcaption></figure>
<figure class="shot"><img width="1200" height="830" src="assets/shots/run-gallery-charts.webp" alt="The gallery's charts running on Linux" loading="lazy"><figcaption><code>gallery</code>, the Charts page.</figcaption></figure>
</div>

The program is an ordinary executable: copy it with the `assets` folder beside it. **Project › Deploy** lists a
Debian package and an AppImage; for Blood packages they are not made yet.

## Windows and macOS

Blood compiles the app on Linux to a **bundle**: the program as LLVM IR, plus the app's `assets`, a `README.txt`
and a bootstrap script. On the target machine the bootstrap links it with clang into a native program that draws
with Direct3D 12 (Windows) or Metal (macOS).

| | Windows | macOS |
|---|---|---|
| Target | Windows (bundle: finish on Windows) | macOS (bundle: finish on a Mac) |
| Blood target | `windows-x64` | `macos-arm64` |
| the bundle | `.bloodwork/dist/<name>-windows-x64/` | `.bloodwork/dist/<name>-macos-arm64/` |
| on that machine | install LLVM (clang) and Visual Studio Build Tools, then `powershell -ExecutionPolicy Bypass -File bootstrap.ps1` | install the Xcode command line tools, then `sh bootstrap.sh` |

The command line equivalent is Bloodcell's `tools/desktop/build-bundle.sh <package> <target>`, which runs
`blood build --release --target <target> --emit ir`. The Output pane says where the bundle is when it is ready.

## iOS

`blood build --target ios-arm64` exists, but it needs Xcode's iPhone SDK even to emit IR, so an iOS build is made
on a Mac. Bloodcell has an iOS surface (a `BloodViewController`) like its web surface. The target is listed and
greyed until Bloodwork runs on a Mac with Xcode ([Bloodcell › iOS](../bloodcell/ios.html)).

## Run arguments

Put them in `.bloodwork/settings.toml` in the package; Run and the debugger use them:

```toml
[run]
args = ["--verbose"]
env = { MY_APP_DATA = "/tmp/shop" }
```
