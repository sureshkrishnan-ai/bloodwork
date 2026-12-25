# Running and debugging

Bloodwork builds with the `blood` command and debugs with gdb. Everything shows in the panes under the designer.

## Run

<figure class="shot small"><img width="324" height="262" src="assets/shots/menu-run.webp" alt="The Run menu" loading="lazy"><figcaption>The Run menu.</figcaption></figure>

| Key | Command | Does |
|---|---|---|
| F9 | Run | under the debugger when gdb 14 or newer is installed, else a plain run; while stopped, continues |
| Ctrl+Shift+F9 | Run Without Debugging | builds, then starts the program |
| Ctrl+F9 | Build | builds only |
| | Check (Project menu) | `blood check`: types and names, no program |
| | Run Tests (Project menu) | `blood test` |
| Ctrl+F2 | Program Reset | ends the program, the build or the debug session |

Each of them first saves every changed form and file. A form save writes its generated code, so the build always
sees the forms as they are on screen.

| Step | Command | Output |
|---|---|---|
| build | `blood build -o .bloodwork/bin/<name>` in the package folder | the Output pane |
| start | `.bloodwork/bin/<name>` in the package folder | the Output pane: what the program prints |

The program is your package's `main`. For a form project it opens the main form's window.

`blood` is found as `$BLOOD`, else in the usual install places, else on `PATH`.

### Arguments and environment

Put them in `.bloodwork/settings.toml` in the package. Run and the debugger use them.

```toml
[run]
args = ["--verbose"]
env = { MY_APP_DATA = "/tmp/shop" }
```

Nothing in this file is needed to build.

## Debug

<figure class="shot"><img width="1354" height="760" src="assets/shots/pane-debug.webp" alt="The Debug pane" loading="lazy"><figcaption>The Debug pane before a run: the debug toolbar, Call stack, Variables, Watch and Breakpoints, and the debug console.</figcaption></figure>

F9 with gdb installed:

1. builds without optimisation and with line tables: `blood build --dev --symbols -o .bloodwork/bin/<name>`;
2. starts `gdb -i=dap` and runs the program under it with your breakpoints;
3. shows the Debug pane.

### Breakpoints

| Do | Does |
|---|---|
| F5 in the editor | sets or clears a breakpoint on the line |
| **Run › Set/Clear Breakpoint** | the same |
| Debug pane › Breakpoints | every breakpoint; the tab shows how many |

Set breakpoints in `.blood` files you write: your unit and your own files. Breakpoints in `gen/*.gen.blood` are not
sent to gdb. Put one in a handler (`fn btn_add_click`) to stop when the user presses the button.

### Stopped

The editor opens the file at the line, with an arrow in the margin.

| Key | Command | Does |
|---|---|---|
| F9 | Run | continue to the next breakpoint |
| F8 | Step Over | the next line in this function |
| F7 | Trace Into | into the function called on this line |
| Shift+F8 | Run Until Return | finish this function, stop in its caller |
| | Pause | stop a running program where it is |
| Ctrl+F2 | Program Reset | end it |

The toolbar has the same buttons: Run, Run Without Debugging, Pause, Program Reset, Trace Into, Step Over, Run Until
Return.

### The Debug pane

| Part | Shows |
|---|---|
| the status line | what the debugger is doing: building, running, stopped and why |
| the buttons | continue, pause, step over, step into, step out, restart, stop |
| Call stack | threads and the functions from `main` down to where it stopped; click one to open it |
| Variables | local values (empty for Blood today) |
| Watch | expressions you add |
| Breakpoints | every breakpoint |
| console | gdb commands, for what the buttons do not cover |

Blood writes line tables but no variable locations yet, so Variables and Watch stay empty. Use the call stack, steps
and printed output (`std.sys.Stdio.eprintln`) to see what happens.

### Without gdb

When gdb 14 or newer is missing, F9 runs the program without the debugger and breakpoints do nothing. Install gdb
with your system's package manager (on Debian and Ubuntu: `sudo apt install gdb`).

## Reading errors

Build errors show in the Output pane with the file and line. A build error in `gen/` usually means a handler or a
field your code names no longer exists: a control was renamed or deleted. Fix it in your unit, not in `gen/`.

## See also

- [Debugging](../bloodcell/g-debugging.html): logs, operations and common mistakes in Bloodcell apps.
- [Android from the IDE](android.html): running on a phone.
