Fields: `frmMain.hnt_x: str`, `frmMain.hnt_x_shown: bool`

Properties: `caption` (`Saved 2 min ago`), `checked` (shown at start).

```blood
/// lnk_help.on_click
fn lnk_help_click(mut frmMain: MainForm) {
    frmMain.hnt_cal_shown = !frmMain.hnt_cal_shown
}
```

The hint sits where you put it in the form and floats over the controls under it.
