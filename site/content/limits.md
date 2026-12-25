# Limits

What Bloodwork does not do yet, in one place. Each limit is on its page too.

## Forms

| Limit | Means |
|---|---|
| fixed positions | controls sit where you drew them; a form does not reflow when the window grows |
| anchors, tab order, window style, constraints | stored in the form; the generated code does not use them yet |
| one form per package | a second form in the same package does not build today ([Several forms](forms-namespaces.html)) |
| no panels as containers | a control dropped on a Panel sits on the form, in front of the panel |
| phone frames not remembered | the designer's preview frame of a Blood package is not saved between sessions |
| Timer on Android | Android does not tick yet |
| very big forms on Android | a form with more than about 400 run-time fields does not build for Android (Blood's `@derive(std.Json)` depth limit); the `gallery` sample, 429 fields, runs on Linux |

## Code and debugging

| Limit | Means |
|---|---|
| no local variables in the debugger | Blood writes line tables only: breakpoints, steps and the call stack work; Variables stays empty |
| breakpoints in `gen/` | not sent to gdb; put them in your unit |
| completion | Bloodwork's own, from the generated files and Bloodcell's sources; Blood's server has none yet |

## Targets

| Limit | Means |
|---|---|
| Windows and macOS | a bundle built here, finished on that machine |
| iOS | built on a Mac with Xcode; greyed in the Target list |
| Linux .deb and AppImage | listed under Project › Deploy; not made for Blood packages |

