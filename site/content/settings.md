# Settings and themes

**Tools › Options…** (Ctrl+,) opens Bloodwork's settings.

<figure class="shot mid"><img width="640" height="720" src="assets/shots/dlg-settings-general.webp" alt="Bloodwork Settings" loading="lazy"><figcaption>Bloodwork Settings, General.</figcaption></figure>

| Setting | Choices | Is |
|---|---|---|
| IDE look | **Blood**, a macOS-style look | the IDE's colours and shapes; Blood is Bloodwork's own: near-black ground, blood-red accent, warm yellow strings |
| IDE theme | **Graphite** (dark), **One Light**, **Follow the system** | dark or light |
| Interface font, size | any font; 7–24 | menus, panes and dialogs |
| Editor font, size | monospaced fonts; 6–40 | the code editor |
| Component Palette | Show control names next to the icons (for beginners) | the Tool Palette's rows |
| | Show classic controls | extra palette pages kept for older projects |

Editor font changes apply at once; Ctrl+=, Ctrl+- and Ctrl+0 zoom the editor. An IDE theme change takes effect after
a restart.

## Themes from the command line

```sh
bloodwork --dark            # Graphite, remembered
bloodwork --light           # One Light, remembered
bloodwork --system-theme    # follow the desktop
```

## Forms keep their own look

The IDE's theme does not change your forms. A form's colours are its own properties: the form's `color` in the
[.form file](form-file.html) and each control's `color`, `text_color` and `accent`. Controls with an empty colour
follow the form: a dark form gets light controls and a light form dark ones. Terminal forms have a `theme`
property (dark or light).

## Where settings are kept

In Bloodwork's own settings folder ([Install and run](install.html)); `bloodwork --reset` deletes it and starts fresh,
`--reset-layout` only puts the panes back. A project's own settings (run arguments) are in its
`.bloodwork/settings.toml`.
