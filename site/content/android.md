# Android from the IDE

The same form and the same handlers run on an Android phone. Bloodwork builds an APK with Bloodcell's own
Android build (no Gradle) and can install it on a phone over USB.

## What you need

| Tool | For |
|---|---|
| Android SDK (build-tools, platform 35) and NDK 28 | building the APK |
| a JDK with `javac` | the Java side |
| `adb` | installing and starting the app |
| a phone | arm64, Android 9 (API 28) or newer, USB debugging on |
| or the emulator | `./install.sh --with-android` installs it (below) |

Setup details: [Building for Android](../bloodcell/g-android.html).

## Two commands

| Command | Where | Does |
|---|---|---|
| **Project › Deploy › Android APK** | the Project menu | builds the APK and copies it to `dist/<name>.apk` |
| **Run › Run on Android**, or Target **Android** and F9 | the Run menu, the toolbar | builds the APK, installs it on the phone, starts it and shows its log |
| Target **Android emulator** and F9 | the toolbar | starts the emulator if none runs, builds the x86_64 APK, installs and starts it there, shows its log |

Both save every changed form and file first. Their output goes to the Output pane.

<div class="shots2">
<figure class="shot"><img width="450" height="819" src="assets/shots/calculator-android.webp" alt="The calculator on Android" loading="lazy"><figcaption>The <code>calculator</code> form on a phone: real Android views.</figcaption></figure>
</div>

## What the build does

1. Writes an Android package in `.bloodwork/android/blood/` (below).
2. Runs `blood pkg lock` there, then Bloodcell's `tools/android/build-apk.sh`.
3. Puts the APK in `.bloodwork/android/apk/bloodcell.apk`, with your `assets/` folder inside.

| In the Android package | Is |
|---|---|
| `main_form.gen.blood` | the form's generated file, written again from the form |
| `bridge.blood` | the entry Java calls, and `app_step` |
| `cell_form.blood`, `cell_more*.blood`, `cell_core_*.blood` | Bloodcell's form recipes and core |
| `jni.blood` | the Java bridge library |
| your `.blood` files | every file of the package folder without `ui.` in it |
| `package.blood` | `<name>_android`, built as a shared library |

| APK setting | Value |
|---|---|
| package id | **Project › Options… › Targets** (default `dev.bloodcell.<name>`: the package name, lowercase letters and digits only; every app gets its own, so installing one never replaces another) |
| label | **Project › Options… › Targets** (default: the package name with `_` as spaces, in title case: `tip_calc` → `Tip Calc`) |
| minimum Android | API 28 |
| signed | with a debug key |

## Run on Android

After the build:

1. Bloodwork looks for a phone with `adb devices`. With none ready it says so and stops. With several it asks which.
2. `adb install` the APK, stop the old copy, start the app.
3. The app's log (`adb logcat`, its own tag) follows in the Output pane.

**Program Reset** (Ctrl+F2) stops the app on the phone.

The phone target uses phones only: a running emulator is left out of the list.

## Run on the Android emulator

No phone needed: pick the target **Android emulator** in the toolbar and press F9.

1. If no emulator runs, Bloodwork starts the `Bloodwork_Phone` emulator (made by `./install.sh --with-android`;
   another name: `BLOODWORK_AVD` in `~/.config/bloodwork/env`) with its window, and waits until Android has booted.
   A cold boot takes one to three minutes; later starts are quicker. Its messages go to
   `.bloodwork/android/emulator.log`.
2. Builds the APK for the emulator's processor (x86_64) in `.bloodwork/android/apk-x86_64/`.
3. Installs and starts it with `adb -s emulator-5554` (always the emulator's own serial, so a phone on USB at the
   same time is never touched) and shows the app's log in the Output pane.

**Program Reset** (Ctrl+F2) stops the app. The emulator stays up for the next run; close its window to end it.
The emulator needs `/dev/kvm` (hardware virtualisation; on Linux, be in the `kvm` group).

## How a form runs on the phone

The phone runs the same `MainForm` code. Only the host is different.

| Step | Linux | Android |
|---|---|---|
| the screen | `cell.run` draws `ops()` on the GPU | Java calls `app_step`; it returns `ops()` and the laid-out boxes; real Android views are placed |
| a press | `cell.App.on` → `press` | `app_step("press <id>")` → `press` |
| typing | `cell.App.on` → `edit` | `app_step("edit <id> <text>")` → `edit` |
| the form between events | in memory | JSON, kept by Java |
| `frmMain.close()` | the window closes | the screen finishes |

That is why the form struct and your data derive `std.Json`, and why `main.blood` (which uses `ui.`) is left out.

A form larger than the screen is scaled down to fit. Use the designer's phone frames and **Fit form to phone** to
design at the phone's size ([The form designer](designer.html)).

## What your code must allow

| Rule | Why |
|---|---|
| keep `ui.` calls in `main.blood` only | files that use `ui.` are left out of the phone build |
| your data types must become JSON | the form travels as JSON between steps |
| the form file is `main_form.form` | the Android build looks for that name |
| pictures as `asset:/name.png` from `assets/` | file paths of your computer do not exist on the phone |

## Without a form

A package with no `main_form.form` but an `impl cell.App for T` (an app written with `cell.Ui`) builds the same way;
the bridge runs `T`'s `view` and `on`. See [Building for Android](../bloodcell/g-android.html).
