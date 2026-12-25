Field: `frmMain.rb_x: bool`

Properties: `caption`, `group` (`group1`), `checked`, `accent`. Radio buttons with the same `group` turn each
other off: the generated code sets the others to `false` and this one to `true` before your handler.
