Field: `frmMain.vid_x: str`

Property: `src` (`asset:/clip.mp4`).

The IDE's generator writes this field with a slip in `fields_more2` (the `Video` entry is a list, not a function),
so generating a form with a MediaPlayer fails until that is fixed.
