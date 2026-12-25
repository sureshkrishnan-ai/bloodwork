Fields: `frmMain.dlg_x: bool` (open), `_title`, `_message`, `_items`, `_choice: i64`

Properties: `caption` (title), `message`, `items` (`Cancel\nDelete`), `checked` (open at start). The generated
code closes the dialog and sets `_choice` before your handler runs.

```blood
/// dlg_confirm.on_choose
fn dlg_confirm_choose(mut frmMain: MainForm) {
    frmMain.tst_done = if frmMain.dlg_confirm_choice == 1 { "Deleted" } else { "Kept" }
    frmMain.tst_done_shown = true
}
```
