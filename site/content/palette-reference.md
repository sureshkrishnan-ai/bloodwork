# All controls at a glance

Every control of the Tool Palette in one table: its palette name, its type in the `.form` file, the prefix of its names, its size when placed, its default event and its fields. Click a name for its section with the picture and every property.

## Basic

| Control | Type | Prefix | Size | Default event | Fields |
|---|---|---|---|---|---|
| [Label](palette-basic.html#label) | `Label` | `lbl` | 120 × 24 |  | `lbl1`, `lbl1_color` |
| [Button](palette-basic.html#button) | `Button` | `btn` | 96 × 36 | `on_click` | `btn1` |
| [ToggleButton](palette-basic.html#togglebutton) | `Toggle` | `tgl` | 120 × 36 | `on_toggle` | `tgl1`, `tgl1_caption` |
| [Panel](palette-basic.html#panel) | `Panel` | `pnl` | 160 × 100 | `on_click` | `pnl1_color` |
| [Divider](palette-basic.html#divider) | `Divider` | `div` | 200 × 1 |  |  |
| [Badge](palette-basic.html#badge) | `Badge` | `bdg` | 44 × 20 |  | `bdg1` |
| [Image](palette-basic.html#image) | `Image` | `img` | 120 × 90 |  | `img1` |
| [Link](palette-basic.html#link) | `Link` | `lnk` | 120 × 24 | `on_click` | `lnk1` |
| [Avatar](palette-basic.html#avatar) | `Avatar` | `av` | 40 × 40 |  | `av1` |
| [Chip](palette-basic.html#chip) | `Chip` | `chp` | 90 × 30 | `on_toggle` | `chp1` |
| [Timer](palette-basic.html#timer) | `Timer` | `tmr` | non-visual | `on_timer` | `tmr1_enabled`, `tmr1_interval`, `tmr1_elapsed` |
| [Action](palette-basic.html#action) | `Action` | `act` | non-visual | `on_execute` | `act1_enabled` |
| [MainMenu](palette-basic.html#mainmenu) | `MainMenu` | `mainMenu` | non-visual |  | `mainMenu1`, `mainMenu1_items`, `mainMenu1_open`, `mainMenu1_sub` |
| [PopupMenu](palette-basic.html#popupmenu) | `PopupMenu` | `popupMenu` | non-visual |  | `popupMenu1`, `popupMenu1_items`, `popupMenu1_x`, `popupMenu1_y` |

## Lists

| Control | Type | Prefix | Size | Default event | Fields |
|---|---|---|---|---|---|
| [ListBox](palette-lists.html#listbox) | `ListBox` | `lst` | 200 × 140 | `on_change` | `lst1`, `lst1_items` |
| [Tabs](palette-lists.html#tabs) | `Tabs` | `tab` | 300 × 38 | `on_change` | `tab1`, `tab1_items` |
| [PopupMenu](palette-lists.html#popupmenu) | `Menu` | `mnu` | 110 × 36 | `on_choose` | `mnu1`, `mnu1_items`, `mnu1_open` |
| [Breadcrumb](palette-lists.html#breadcrumb) | `Breadcrumb` | `bc` | 260 × 24 | `on_choose` | `bc1`, `bc1_items` |
| [Accordion](palette-lists.html#accordion) | `Accordion` | `acc` | 300 × 140 | `on_change` | `acc1`, `acc1_items` |
| [Toolbar](palette-lists.html#toolbar) | `Toolbar` | `tb` | 300 × 40 | `on_choose` | `tb1`, `tb1_items` |
| [NavBar](palette-lists.html#navbar) | `NavBar` | `nav` | 400 × 48 | `on_choose` | `nav1`, `nav1_back`, `nav1_items`, `nav1_choice` |
| [Combobox](palette-lists.html#combobox) | `Combobox` | `cbo` | 220 × 36 | `on_change` | `cbo1`, `cbo1_items`, `cbo1_open` |
| [ListView](palette-lists.html#listview) | `ListView` | `lv` | 320 × 230 | `on_choose` | `lv1`, `lv1_items` |
| [DragListBox](palette-lists.html#draglistbox) | `DragList` | `dl` | 300 × 280 | `on_drop` | `dl1`, `dl1_drag`, `dl1_from`, `dl1_to` |
| [VirtualListBox](palette-lists.html#virtuallistbox) | `VirtualList` | `vl` | 280 × 300 | `on_choose` | `vl1`, `vl1_items`, `vl1_offset` |

## Inputs

| Control | Type | Prefix | Size | Default event | Fields |
|---|---|---|---|---|---|
| [TextBox](palette-inputs.html#textbox) | `Input` | `txt` | 220 × 36 | `on_change` | `txt1` |
| [NumberInput](palette-inputs.html#numberinput) | `NumberInput` | `num` | 160 × 36 | `on_change` | `num1` |
| [CheckBox](palette-inputs.html#checkbox) | `CheckBox` | `chk` | 180 × 28 | `on_toggle` | `chk1` |
| [RadioButton](palette-inputs.html#radiobutton) | `Radio` | `rb` | 160 × 28 | `on_change` | `rb1` |
| [Switch](palette-inputs.html#switch) | `Switch` | `sw` | 180 × 32 | `on_toggle` | `sw1` |
| [Slider](palette-inputs.html#slider) | `Slider` | `sld` | 200 × 28 | `on_change` | `sld1` |
| [Segmented](palette-inputs.html#segmented) | `Segmented` | `seg` | 240 × 32 | `on_change` | `seg1`, `seg1_items` |
| [ComboBox](palette-inputs.html#combobox) | `Select` | `cmb` | 200 × 36 | `on_change` | `cmb1`, `cmb1_items`, `cmb1_open` |
| [Memo](palette-inputs.html#memo) | `TextArea` | `mem` | 240 × 100 | `on_change` | `mem1` |
| [PasswordBox](palette-inputs.html#passwordbox) | `Password` | `pwd` | 220 × 36 | `on_change` | `pwd1` |
| [SearchBox](palette-inputs.html#searchbox) | `SearchBox` | `sch` | 220 × 36 | `on_change` | `sch1` |
| [Rating](palette-inputs.html#rating) | `Rating` | `rt` | 140 × 28 | `on_change` | `rt1`, `rt1_count` |
| [ToggleGroup](palette-inputs.html#togglegroup) | `ToggleGroup` | `tg` | 260 × 34 | `on_change` | `tg1`, `tg1_items` |
| [ColorPicker](palette-inputs.html#colorpicker) | `ColorPicker` | `clr` | 300 × 140 | `on_change` | `clr1` |
| [OtpInput](palette-inputs.html#otpinput) | `OtpInput` | `otp` | 240 × 48 | `on_change` | `otp1`, `otp1_length` |
| [EmojiPicker](palette-inputs.html#emojipicker) | `EmojiPicker` | `emo` | 320 × 320 | `on_change` | `emo1`, `emo1_category`, `emo1_query` |
| [TriStateCheckBox](palette-inputs.html#tristatecheckbox) | `CheckBox3` | `chk3` | 180 × 28 | `on_toggle` | `chk31` |
| [RangeSlider](palette-inputs.html#rangeslider) | `RangeSlider` | `rng` | 260 × 90 | `on_change` | `rng1` |
| [TagEdit](palette-inputs.html#tagedit) | `TagInput` | `tag` | 300 × 80 | `on_change` | `tag1`, `tag1_draft` |
| [HotKey](palette-inputs.html#hotkey) | `ShortcutInput` | `hk` | 220 × 36 | `on_change` | `hk1`, `hk1_rec` |
| [SynEdit](palette-inputs.html#synedit) | `CodeEditor` | `ce` | 380 × 220 | `on_change` | `ce1` |
| [RichEdit](palette-inputs.html#richedit) | `RichEditor` | `re` | 360 × 220 | `on_change` | `re1`, `re1_preview` |

## Dates

| Control | Type | Prefix | Size | Default event | Fields |
|---|---|---|---|---|---|
| [Calendar](palette-dates.html#calendar) | `Calendar` | `cal` | 280 × 260 | `on_change` | `cal1`, `cal1_month` |
| [DatePicker](palette-dates.html#datepicker) | `DatePicker` | `dt` | 180 × 36 | `on_change` | `dt1`, `dt1_month`, `dt1_open` |
| [TimeField](palette-dates.html#timefield) | `TimeField` | `tm` | 240 × 36 | `on_change` | `tm1` |
| [DateRangePicker](palette-dates.html#daterangepicker) | `DateRange` | `dr` | 280 × 300 | `on_change` | `dr1`, `dr1_month` |

## Data

| Control | Type | Prefix | Size | Default event | Fields |
|---|---|---|---|---|---|
| [Grid](palette-data.html#grid) | `Table` | `grd` | 320 × 180 | `on_choose` | `grd1`, `grd1_columns`, `grd1_rows` |
| [TreeView](palette-data.html#treeview) | `TreeView` | `tv` | 220 × 200 | `on_choose` | `tv1`, `tv1_items`, `tv1_expanded` |
| [BarChart](palette-data.html#barchart) | `BarChart` | `chr` | 280 × 160 |  | `chr1`, `chr1_labels` |
| [Pagination](palette-data.html#pagination) | `Pagination` | `pg` | 300 × 32 | `on_change` | `pg1`, `pg1_pages` |
| [LineChart](palette-data.html#linechart) | `LineChart` | `lc` | 300 × 180 |  | `lc1`, `lc1_labels` |
| [DonutChart](palette-data.html#donutchart) | `DonutChart` | `dc` | 300 × 130 |  | `dc1`, `dc1_labels` |
| [StatCard](palette-data.html#statcard) | `Stat` | `kpi` | 140 × 90 |  | `kpi1`, `kpi1_caption`, `kpi1_change` |
| [Timeline](palette-data.html#timeline) | `Timeline` | `tl` | 280 × 160 |  | `tl1` |
| [DiffView](palette-data.html#diffview) | `DiffView` | `dif` | 320 × 160 |  | `dif1_old`, `dif1_new` |
| [Markdown](palette-data.html#markdown) | `Markdown` | `md` | 320 × 200 |  | `md1` |
| [DataGrid](palette-data.html#datagrid) | `DataTable` | `dg` | 360 × 250 | `on_choose` | `dg1`, `dg1_columns`, `dg1_rows`, `dg1_sort` |
| [TreeGrid](palette-data.html#treegrid) | `TreeTable` | `tt` | 340 × 220 | `on_choose` | `tt1`, `tt1_columns`, `tt1_items`, `tt1_expanded` |
| [AreaChart](palette-data.html#areachart) | `AreaChart` | `ac` | 300 × 180 |  | `ac1`, `ac1_labels` |
| [ScatterChart](palette-data.html#scatterchart) | `ScatterChart` | `sc` | 300 × 200 |  | `sc1`, `sc1_names` |
| [PieChart](palette-data.html#piechart) | `PieChart` | `pc` | 300 × 130 |  | `pc1`, `pc1_labels` |
| [StackedBarChart](palette-data.html#stackedbarchart) | `MultiBarChart` | `mb` | 300 × 200 |  | `mb1`, `mb1_labels`, `mb1_names` |
| [Sparkline](palette-data.html#sparkline) | `Sparkline` | `spk` | 110 × 30 |  | `spk1`, `spk1_color` |
| [PaintBox](palette-data.html#paintbox) | `Canvas` | `cv` | 300 × 200 | `on_tap` | `cv1`, `cv1_x`, `cv1_y` |
| [Console](palette-data.html#console) | `Terminal` | `con` | 380 × 220 | `on_submit` | `con1`, `con1_input`, `con1_command` |

## Feedback

| Control | Type | Prefix | Size | Default event | Fields |
|---|---|---|---|---|---|
| [ProgressBar](palette-feedback.html#progressbar) | `ProgressBar` | `pb` | 200 × 8 |  | `pb1` |
| [Alert](palette-feedback.html#alert) | `Alert` | `alr` | 300 × 64 |  | `alr1`, `alr1_message`, `alr1_kind` |
| [Steps](palette-feedback.html#steps) | `Steps` | `stp` | 320 × 28 |  | `stp1`, `stp1_items` |
| [Spinner](palette-feedback.html#spinner) | `Spinner` | `spn` | 24 × 24 |  | `spn1` |
| [Toast](palette-feedback.html#toast) | `Toast` | `tst` | 200 × 36 |  | `tst1`, `tst1_shown` |
| [Hint](palette-feedback.html#hint) | `Tooltip` | `hnt` | 140 × 26 |  | `hnt1`, `hnt1_shown` |
| [Dialog](palette-feedback.html#dialog) | `Dialog` | `dlg` | 300 × 160 | `on_choose` | `dlg1`, `dlg1_title`, `dlg1_message`, `dlg1_items` |
| [Popover](palette-feedback.html#popover) | `Popover` | `pop` | 260 × 90 |  | `pop1`, `pop1_title`, `pop1_text` |
| [BottomSheet](palette-feedback.html#bottomsheet) | `Sheet` | `sht` | 400 × 220 | `on_choose` | `sht1`, `sht1_title`, `sht1_text`, `sht1_items` |
| [CommandPalette](palette-feedback.html#commandpalette) | `CommandPalette` | `cmdp` | 360 × 300 | `on_choose` | `cmdp1`, `cmdp1_query`, `cmdp1_items`, `cmdp1_choice` |
| [EmptyState](palette-feedback.html#emptystate) | `EmptyState` | `emp` | 300 × 200 | `on_click` | `emp1`, `emp1_text` |
| [Skeleton](palette-feedback.html#skeleton) | `Skeleton` | `skl` | 260 × 60 |  | `skl1` |
| [KeyCap](palette-feedback.html#keycap) | `Kbd` | `kbd` | 44 × 22 |  | `kbd1` |
| [AvatarGroup](palette-feedback.html#avatargroup) | `AvatarGroup` | `avg` | 140 × 36 |  | `avg1` |
| [BusyBar](palette-feedback.html#busybar) | `BusyBar` | `bsy` | 220 × 6 |  | `bsy1` |
| [StatusBadge](palette-feedback.html#statusbadge) | `StatusBadge` | `sbg` | 80 × 22 |  | `sbg1`, `sbg1_kind`, `sbg1_variant` |
| [HoverCard](palette-feedback.html#hovercard) | `HoverCard` | `hc` | 120 × 28 |  | `hc1`, `hc1_x`, `hc1_y` |

## Media

| Control | Type | Prefix | Size | Default event | Fields |
|---|---|---|---|---|---|
| [Carousel](palette-media.html#carousel) | `Carousel` | `car` | 320 × 200 | `on_change` | `car1`, `car1_items` |
| [WebBrowser](palette-media.html#webbrowser) | `WebView` | `web` | 320 × 240 |  | `web1` |
| [MediaPlayer](palette-media.html#mediaplayer) | `Video` | `vid` | 320 × 180 |  | `vid1` |

## Layout

| Control | Type | Prefix | Size | Default event | Fields |
|---|---|---|---|---|---|
| [Notebook](palette-layout.html#notebook) | `PageStack` | `nb` | 300 × 200 |  | `nb1` |
| [SplitView](palette-layout.html#splitview) | `SplitView` | `spv` | 400 × 240 |  | `spv1` |
| [Card](palette-layout.html#card) | `Card` | `crd` | 300 × 290 | `on_choose` | `crd1`, `crd1_subtitle`, `crd1_media`, `crd1_text` |
| [Banner](palette-layout.html#banner) | `Hero` | `hro` | 380 × 200 | `on_click` | `hro1`, `hro1_text` |
| [Splitter](palette-layout.html#splitter) | `Splitter` | `spl` | 360 × 160 | `on_change` | `spl1`, `spl1_start`, `spl1_drag` |
| [DockPanel](palette-layout.html#dockpanel) | `Dock` | `dk` | 420 × 240 | `on_change` | `dk1`, `dk1_drag` |

## Menus

| Control | Type | Prefix | Size | Default event | Fields |
|---|---|---|---|---|---|
| [TitleBar](palette-menus.html#titlebar) | `TitleBar` | `ttl` | 400 × 38 | `on_choose` | `ttl1`, `ttl1_choice` |
| [MainMenu](palette-menus.html#mainmenu) | `MenuBar` | `mm` | 400 × 34 | `on_choose` | `mm1`, `mm1_items`, `mm1_open`, `mm1_sub` |
| [ContextMenu](palette-menus.html#contextmenu) | `ContextMenu` | `ctx` | 180 × 160 | `on_choose` | `ctx1`, `ctx1_items`, `ctx1_x`, `ctx1_y` |
| [SplitButton](palette-menus.html#splitbutton) | `SplitButton` | `sb` | 140 × 36 | `on_click` | `sb1`, `sb1_items`, `sb1_open` |

## TUI

| Control | Type | Prefix | Size | Default event | Fields |
|---|---|---|---|---|---|
| [Label](palette-tui.html#label) | `TuiLabel` | `lbl` | 120 × 20 |  | in `frmMain.ui` |
| [Button](palette-tui.html#button) | `TuiButton` | `btn` | 100 × 20 | `on_click` | in `frmMain.ui` |
| [Edit](palette-tui.html#edit) | `TuiEdit` | `edt` | 200 × 20 | `on_change` | in `frmMain.ui` |
| [Memo](palette-tui.html#memo) | `TuiMemo` | `mmo` | 300 × 120 | `on_change` | in `frmMain.ui` |
| [MaskedEdit](palette-tui.html#maskededit) | `TuiMaskedEdit` | `msk` | 180 × 20 | `on_change` | in `frmMain.ui` |
| [NumberEdit](palette-tui.html#numberedit) | `TuiNumberEdit` | `num` | 120 × 20 | `on_change` | in `frmMain.ui` |
| [DateEdit](palette-tui.html#dateedit) | `TuiDateEdit` | `dte` | 140 × 20 | `on_change` | in `frmMain.ui` |
| [CheckBox](palette-tui.html#checkbox) | `TuiCheckBox` | `chk` | 160 × 20 | `on_change` | in `frmMain.ui` |
| [Switch](palette-tui.html#switch) | `TuiSwitch` | `sw` | 160 × 20 | `on_change` | in `frmMain.ui` |
| [RadioGroup](palette-tui.html#radiogroup) | `TuiRadioGroup` | `rg` | 200 × 100 | `on_change` | in `frmMain.ui` |
| [ComboBox](palette-tui.html#combobox) | `TuiComboBox` | `cb` | 160 × 20 | `on_change` | in `frmMain.ui` |
| [ListBox](palette-tui.html#listbox) | `TuiListBox` | `lb` | 200 × 160 | `on_select` | in `frmMain.ui` |
| [Table](palette-tui.html#table) | `TuiTable` | `tbl` | 400 × 160 | `on_select` | in `frmMain.ui` |
| [DataGrid](palette-tui.html#datagrid) | `TuiDataGrid` | `dg` | 440 × 180 | `on_select` | in `frmMain.ui` |
| [Tree](palette-tui.html#tree) | `TuiTree` | `tv` | 240 × 200 | `on_select` | in `frmMain.ui` |
| [Tabs](palette-tui.html#tabs) | `TuiTabs` | `tabs` | 500 × 280 | `on_change` | in `frmMain.ui` |
| [Panel](palette-tui.html#panel) | `TuiPanel` | `pnl` | 300 × 160 |  | in `frmMain.ui` |
| [ScrollBox](palette-tui.html#scrollbox) | `TuiScrollBox` | `sb` | 300 × 160 |  | in `frmMain.ui` |
| [SplitPane](palette-tui.html#splitpane) | `TuiSplitPane` | `split` | 400 × 200 |  | in `frmMain.ui` |
| [Collapsible](palette-tui.html#collapsible) | `TuiCollapsible` | `col` | 300 × 120 | `on_change` | in `frmMain.ui` |
| [MenuBar](palette-tui.html#menubar) | `TuiMenuBar` | `menu` | 800 × 20 | `on_item` | in `frmMain.ui` |
| [PopupMenu](palette-tui.html#popupmenu) | `TuiPopupMenu` | `pm` | non-visual | `on_item` | in `frmMain.ui` |
| [StatusBar](palette-tui.html#statusbar) | `TuiStatusBar` | `status` | 800 × 20 |  | in `frmMain.ui` |
| [KeyHelp](palette-tui.html#keyhelp) | `TuiKeyHelp` | `keys` | 400 × 20 |  | in `frmMain.ui` |
| [Shortcuts](palette-tui.html#shortcuts) | `TuiShortcuts` | `sc` | non-visual | `on_item` | in `frmMain.ui` |
| [Gauge](palette-tui.html#gauge) | `TuiGauge` | `gauge` | 300 × 20 |  | in `frmMain.ui` |
| [LineGauge](palette-tui.html#linegauge) | `TuiLineGauge` | `lg` | 300 × 20 |  | in `frmMain.ui` |
| [Sparkline](palette-tui.html#sparkline) | `TuiSparkline` | `spark` | 300 × 60 |  | in `frmMain.ui` |
| [BarChart](palette-tui.html#barchart) | `TuiBarChart` | `bars` | 360 × 200 |  | in `frmMain.ui` |
| [Chart](palette-tui.html#chart) | `TuiChart` | `chart` | 400 × 240 |  | in `frmMain.ui` |
| [PieChart](palette-tui.html#piechart) | `TuiPieChart` | `pie` | 360 × 200 |  | in `frmMain.ui` |
| [Canvas](palette-tui.html#canvas) | `TuiCanvas` | `cnv` | 300 × 200 |  | in `frmMain.ui` |
| [Calendar](palette-tui.html#calendar) | `TuiCalendar` | `cal` | 240 × 200 | `on_change` | in `frmMain.ui` |
| [Spinner](palette-tui.html#spinner) | `TuiSpinner` | `spin` | 200 × 20 |  | in `frmMain.ui` |
| [Slider](palette-tui.html#slider) | `TuiSlider` | `sld` | 240 × 20 | `on_change` | in `frmMain.ui` |
| [Scrollbar](palette-tui.html#scrollbar) | `TuiScrollbar` | `scr` | 10 × 160 |  | in `frmMain.ui` |
| [Log](palette-tui.html#log) | `TuiLog` | `log` | 400 × 160 |  | in `frmMain.ui` |
| [MessageList](palette-tui.html#messagelist) | `TuiMessageList` | `msgs` | 500 × 160 | `on_select` | in `frmMain.ui` |
| [Markdown](palette-tui.html#markdown) | `TuiMarkdown` | `md` | 400 × 200 |  | in `frmMain.ui` |
| [BigText](palette-tui.html#bigtext) | `TuiBigText` | `big` | 200 × 60 |  | in `frmMain.ui` |
| [QrCode](palette-tui.html#qrcode) | `TuiQrCode` | `qr` | 330 × 340 |  | in `frmMain.ui` |
| [Image](palette-tui.html#image) | `TuiImage` | `img` | 200 × 160 |  | in `frmMain.ui` |
| [Link](palette-tui.html#link) | `TuiLink` | `lnk` | 200 × 20 | `on_click` | in `frmMain.ui` |
| [StatusDot](palette-tui.html#statusdot) | `TuiStatusDot` | `dot` | 160 × 20 |  | in `frmMain.ui` |
| [AlarmBanner](palette-tui.html#alarmbanner) | `TuiAlarmBanner` | `alarm` | 500 × 20 | `on_click` | in `frmMain.ui` |
| [Toast](palette-tui.html#toast) | `TuiToast` | `toast` | non-visual |  | in `frmMain.ui` |
| [ConfirmDialog](palette-tui.html#confirmdialog) | `TuiConfirmDialog` | `dlg` | non-visual | `on_close` | in `frmMain.ui` |
| [InputDialog](palette-tui.html#inputdialog) | `TuiInputDialog` | `inp` | non-visual | `on_close` | in `frmMain.ui` |
| [FilePicker](palette-tui.html#filepicker) | `TuiFilePicker` | `fp` | 300 × 240 | `on_open` | in `frmMain.ui` |
| [CommandPalette](palette-tui.html#commandpalette) | `TuiCommandPalette` | `cmd` | non-visual | `on_item` | in `frmMain.ui` |
| [Terminal](palette-tui.html#terminal) | `TuiTerminal` | `term` | 400 × 160 |  | in `frmMain.ui` |
| [Timer](palette-tui.html#timer) | `TuiTimer` | `tmr` | non-visual | `on_timer` | in `frmMain.ui` |
| [TabSheet](palette-tui.html#tabsheet) | `TuiTabSheet` | `tab` | 480 × 220 |  | in `frmMain.ui` |
