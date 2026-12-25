# Project options

A Blood project's settings are the package's own `package.blood` and a small optional `.bloodwork/settings.toml`
that **Project › Options…** writes. Bloodwork does not add a project file of its own, and nothing in
`.bloodwork/settings.toml` is needed to build.

| Setting | Where |
|---|---|
| name, version, entry, capabilities (`caps`), dependencies | `package.blood` (Blood's own) |
| run arguments, working folder and environment | `.bloodwork/settings.toml`, `[run]` |
| title, icon, application id, version details | `.bloodwork/settings.toml`, `[application]`, `[version]` |
| the designer's preview frame of each form | `.bloodwork/settings.toml`, `[designer.preview]` |
| the active target | the toolbar's **Target** box |
| Android app name and package id | `.bloodwork/settings.toml`, `[targets.android]`; by default from the package name: `tip_calc` → "Tip Calc", `dev.bloodcell.tipcalc` (each app its own id, so apps install side by side) |
| the forms | every `*.form` in the package folder and its `src` folder |
| the main form | the first `<form>_run()` called by the file with `fn main` |

```toml
# .bloodwork/settings.toml
[run]
args = ["--verbose"]
env = { MY_APP_DATA = "/tmp/shop" }

[targets.android]
app_name = "Tip Calc"
package_id = "dev.bloodcell.tipcalc"

[designer.preview]
MainForm = "390x844"
```

## Project › Options…

**Project › Options…** (Ctrl+Shift+F11) has four pages:

| Page | Sets |
|---|---|
| Application | title, icon, application id, menu category, home page, licence; the main form is shown (the code decides it) |
| Version info | major.minor.release (written to `package.blood`), the build number, company, description, copyright |
| Run | the parameters, working folder and environment Run (F9) and the debugger use |
| Targets | the Android app name, package id, minimum SDK, orientation and log tag; the phone the forms are sized for |

<div class="shots2">
<figure class="shot"><img width="691" height="859" src="assets/shots/dlg-project-options-application.webp" alt="Project Options, Application" loading="lazy"><figcaption>Application.</figcaption></figure>
<figure class="shot"><img width="691" height="859" src="assets/shots/dlg-project-options-targets.webp" alt="Project Options, Targets" loading="lazy"><figcaption>Targets.</figcaption></figure>
</div>

<figure class="shot small"><img width="235" height="193" src="assets/shots/menu-project.webp" alt="The Project menu" loading="lazy"><figcaption>The Project menu of a Blood package.</figcaption></figure>

## Capabilities

A Visual Blood project starts with `caps: [.Fs]` (pictures are read from files). Add what your handlers use, such
as `.Net` or `.Clock`; Blood refuses a call the package has not declared. See
[Bloodcell › Sandbox and capabilities](../bloodcell/sandbox-and-capabilities.html).
