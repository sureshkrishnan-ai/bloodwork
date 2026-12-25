# Messages, Terminal and Find

Under the designer and the editor are four panes, one tab each: **Output**, **Debug**, **Terminal** and **Find**.
Ctrl+J shows or hides them.

## Output

<figure class="shot"><img width="1354" height="797" src="assets/shots/pane-output.webp" alt="The Output pane" loading="lazy"><figcaption>The Output pane under the designer: its toolbar (Run, Build, Check, Stop, Clear) and the messages.</figcaption></figure>

Build, check, test, package and run messages, and what your program prints. A build error shows the file and the
line. **View › Messages** brings it to the front.

| Button | Does |
|---|---|
| ▶ | Run (F9) |
| hammer | Build (Ctrl+F9) |
| ✓✓ | Check (`blood check`) |
| ■ | Stop (Ctrl+F2) |
| clear | clears the messages |

Before a build Bloodwork checks the free disk space and warns under 15 GB.

## Debug

The call stack, variables, watches, breakpoints and the gdb console. See [Debugging](debugging.html).

## Terminal

<figure class="shot"><img width="1354" height="760" src="assets/shots/pane-terminal.webp" alt="The Terminal pane" loading="lazy"><figcaption>The Terminal pane: Copy, Shell, Restart, Stop.</figcaption></figure>

A terminal in the project folder. Terminal (TUI) apps and console apps run here when you press F9, because they
need a real terminal ([Terminal forms](tui-apps.html)).

| Button | Does |
|---|---|
| Copy | copies the screen text (Ctrl+Shift+C) |
| $ Shell | opens a shell in the project folder |
| ↻ Restart | runs the last program again |
| ■ Stop | stops the program (its whole process group) |

## Find

<figure class="shot"><img width="1354" height="797" src="assets/shots/pane-find.webp" alt="The Find pane" loading="lazy"><figcaption>Find in files.</figcaption></figure>

Searches the project's files for text or a regular expression and lists every match; click one to open the file at
that line.
