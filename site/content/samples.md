# Samples

Bloodwork comes with sample projects. Open one with **File › Open Project…**, or copy one under your own name with
**File › New › Application…** › **Samples** (the copy is yours to change; the sample stays as it is).

<figure class="shot"><img width="1040" height="720" src="assets/shots/dlg-new-project-samples.webp" alt="The Samples category of the New Project gallery" loading="lazy"><figcaption>New Project › Samples: Bloodcell's apps and examples, the IDE's form samples (<code>calculator</code>, <code>gallery</code>) and the terminal samples.</figcaption></figure>

## Visual Blood forms

The form samples live in the IDE's `projects` folder.

| Sample | Shows |
|---|---|
| `calculator` | a phone-style calculator: one Label and 19 Buttons with colours, radius and font size; the handlers keep the arithmetic in `frmMain.data` |
| `gallery` | every component of the Tool Palette (all 100 window-form components) on one form, a page per group; each one works and says what it did in the status line |

<figure class="shot"><img width="1200" height="760" src="assets/shots/ide-overview.webp" alt="The calculator sample in Bloodwork" loading="lazy"><figcaption><code>calculator</code> in the designer.</figcaption></figure>

### The gallery

Tabs at the top switch a Notebook (PageStack) that holds the pages; the form's MainMenu has **View › Next page**,
and **Ctrl+K** (an Action) opens a CommandPalette. A Timer ticks the clock on the first page, the ProgressBar
and the BusyBar.

| Page | Components |
|---|---|
| Buttons | Button, ToggleButton, SplitButton, Link, Label, Chip, Badge, StatusBadge, KeyCap, Avatar, AvatarGroup, Divider; Timer and Action (non-visual) |
| Text | TextBox, PasswordBox, SearchBox, NumberInput, Combobox, HotKey, OtpInput, Memo, TagEdit |
| Choices | CheckBox, TriStateCheckBox, Switch, RadioButton, Segmented, ComboBox, Rating, ToggleGroup, Slider, RangeSlider, ColorPicker, EmojiPicker |
| Dates | Calendar, DateRangePicker, DatePicker, TimeField |
| Lists | ListBox, ListView, VirtualListBox (10,000 rows), DragListBox, Pagination |
| Tables | Grid, DataGrid (sorting, check boxes), TreeView, TreeGrid |
| Charts | BarChart, LineChart, AreaChart, ScatterChart, StackedBarChart, PieChart, DonutChart, Timeline, StatCard, Sparkline |
| Layout | Panel (with controls inside), Card, Banner, Notebook, Accordion, SplitView, Splitter, DockPanel |
| Menus | TitleBar, MainMenu (control), Toolbar, NavBar, Breadcrumb, Steps, PopupMenu (button), ContextMenu; MainMenu and PopupMenu (non-visual) |
| Feedback | Alert, ProgressBar, BusyBar, Spinner, Skeleton, EmptyState, Dialog, BottomSheet, Toast, CommandPalette, Popover, Hint, HoverCard |
| Media | Image, Carousel, MediaPlayer, WebBrowser |
| Code | SynEdit, RichEdit (it types into the Markdown view), Markdown, Console (answers `help`), DiffView, PaintBox (tap to draw) |

<figure class="shot"><img width="1200" height="760" src="assets/shots/p-gallery.webp" alt="The gallery in the designer" loading="lazy"><figcaption><code>gallery</code> in the designer: the Choices page.</figcaption></figure>

<div class="shots2">
<figure class="shot"><img width="1200" height="830" src="assets/shots/run-gallery-buttons.webp" alt="The gallery's Buttons page on Linux" loading="lazy"><figcaption>Buttons, running on Linux.</figcaption></figure>
<figure class="shot"><img width="1200" height="830" src="assets/shots/run-gallery-choices.webp" alt="The gallery's Choices page on Linux" loading="lazy"><figcaption>Choices.</figcaption></figure>
<figure class="shot"><img width="1200" height="830" src="assets/shots/run-gallery-tables.webp" alt="The gallery's Tables page on Linux" loading="lazy"><figcaption>Tables.</figcaption></figure>
<figure class="shot"><img width="1200" height="830" src="assets/shots/run-gallery-charts.webp" alt="The gallery's Charts page on Linux" loading="lazy"><figcaption>Charts.</figcaption></figure>
<figure class="shot"><img width="1200" height="830" src="assets/shots/run-gallery-layout.webp" alt="The gallery's Layout page on Linux" loading="lazy"><figcaption>Layout.</figcaption></figure>
<figure class="shot"><img width="1200" height="830" src="assets/shots/run-gallery-code.webp" alt="The gallery's Code page on Linux" loading="lazy"><figcaption>Code.</figcaption></figure>
</div>

## Terminal (TUI) forms

Four terminal samples, also in the `projects` folder. Run one with F9: it opens in the Terminal pane. Each one
also runs in any terminal from `.bloodwork/bin/<name>`, and prints its screen as text with `--dump [WxH] [keys]`.

| Sample | Shows |
|---|---|
| `tui-gallery` | every terminal control (all 53 on the [TUI page](palette-tui.html)) on tab pages: inputs, lists, data, charts, display, layout, dialogs |
| `tui-sysmon` | a system monitor: gauges, sparklines, a chart, a process table, a log |
| `tui-mail` | a mail client: folders tree, message list, a Markdown preview, a compose box |
| `tui-installer` | a step-by-step OS installer on wizard-style tabs |

### tui-gallery

The menu bar, the tabs and a key help line; **Ctrl+P** opens the command palette, **F10** the menu.

<div class="shots2">
<figure class="shot"><img width="367" height="567" src="assets/shots/tui-gallery-design.webp" alt="tui-gallery in the designer" loading="lazy"><figcaption><code>tui-gallery</code> in the designer, the Charts page.</figcaption></figure>
<figure class="shot"><img width="902" height="540" src="assets/shots/tui-gallery-run.webp" alt="tui-gallery running in a terminal" loading="lazy"><figcaption><code>tui-gallery</code> running in a terminal.</figcaption></figure>
</div>

### tui-sysmon

Gauges, sparklines and a chart that a timer updates, a process table you sort, a log.

<div class="shots2">
<figure class="shot"><img width="367" height="567" src="assets/shots/tui-sysmon-design.webp" alt="tui-sysmon in the designer" loading="lazy"><figcaption><code>tui-sysmon</code> in the designer.</figcaption></figure>
<figure class="shot"><img width="902" height="540" src="assets/shots/tui-sysmon-run.webp" alt="tui-sysmon running in a terminal" loading="lazy"><figcaption><code>tui-sysmon</code> running in a terminal.</figcaption></figure>
</div>

### tui-mail

Folders, a message list with read and unread mail, a Markdown preview and a compose box.

<div class="shots2">
<figure class="shot"><img width="367" height="567" src="assets/shots/tui-mail-design.webp" alt="tui-mail in the designer" loading="lazy"><figcaption><code>tui-mail</code> in the designer.</figcaption></figure>
<figure class="shot"><img width="902" height="540" src="assets/shots/tui-mail-run.webp" alt="tui-mail running in a terminal" loading="lazy"><figcaption><code>tui-mail</code> running in a terminal.</figcaption></figure>
</div>

### tui-installer

An OS installer on wizard-style tabs: language, keyboard, network, storage, profile, SSH, a summary, then a progress page a timer drives.

<div class="shots2">
<figure class="shot"><img width="367" height="567" src="assets/shots/tui-installer-design.webp" alt="tui-installer in the designer" loading="lazy"><figcaption><code>tui-installer</code> in the designer.</figcaption></figure>
<figure class="shot"><img width="811" height="504" src="assets/shots/tui-installer-run.webp" alt="tui-installer running in a terminal" loading="lazy"><figcaption><code>tui-installer</code> running in a terminal.</figcaption></figure>
</div>

See [Terminal (TUI) forms](tui-apps.html).

## Apps in code

A package without forms opens as a code project: the editor, Projects, Build, Run and the debugger, without the
designer, the Structure view and the Tool Palette. Bloodcell's examples are code projects:

| Sample | Shows |
|---|---|
| Bloodcell's `counter` | the smallest app: a counter, a list tab (also built for the web) |
| Bloodcell's `gallery` | every component on its own page, with a search ([Bloodcell › Gallery](../bloodcell/gallery.html)) |
| Bloodcell's `showcase`, `showcase3`, `showcase4` | dashboards and editors built from many components |
| Bloodcell's `docshots`, `docsnippets` | the pictures and code of the Bloodcell docs |

**File › New › Application…** › **Bloodcell app in code** makes a new one (see [Create a project](new-project.html)).

<div class="shots2">
<figure class="shot"><img width="1100" height="760" src="assets/shots/run-cell_gallery.webp" alt="Bloodcell's gallery on Linux" loading="lazy"><figcaption>Bloodcell's <code>gallery</code> on Linux.</figcaption></figure>
<figure class="shot"><img width="420" height="820" src="assets/shots/run-showcase.webp" alt="Bloodcell's showcase on Linux" loading="lazy"><figcaption>Bloodcell's <code>showcase</code> on Linux.</figcaption></figure>
<figure class="shot"><img width="600" height="500" src="assets/shots/web-counter.webp" alt="counter in the browser" loading="lazy"><figcaption><code>counter</code> as WebAssembly in the browser.</figcaption></figure>
</div>
