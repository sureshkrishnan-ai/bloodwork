# Settings services (Blood, for a TSX UI)

`sysapi.blood` is Settings' system layer with no UI: one public Blood function per read and per change, plain data in
and out (`@derive(std.Json)` structs), errors as data (`error` fields, `Done.ok` false), never a failure. A TSX UI
calls these through the TSX↔Blood services bridge (bloodcell `docs/TSX.md`); the `cell.Ui` screens in
`syspages.blood` / `main.blood` are the Blood reference UI and call the same `read_*` / `do_*` building blocks.

Names follow CrabOS's system API (`CrabOS/docs/CRAB-API.md`, as `apps/settings/api.ts` calls it) so a TSX UI can be
shared with CrabOS: the CrabOS call `network.joinWifi` is `network_join_wifi` here, its answer type `Wifi` is the
struct `Wifi`. Field names are snake_case (CrabOS: camelCase), so a bridge that maps `text_scale` ↔ `textScale` gives
the same shapes; the extra fields here (`error`, `running`, `ip`, ...) are additions, and some CrabOS fields are not
there (listed under Differences).

## How to call them

- Every service `needs { std.sys.Process }` (the tools) and the file readers `std.sys.Fs`. The package's caps list
  `.Process`. `main` provides `std.sys.Host`.
- `root: str` is put in front of every file path: `""` on the machine, `"<dir>/root"` in fake mode.
- **Fake mode** (`CELL_SETTINGS_FAKE=<dir>`): provide `SettingsFake(move dir)` as the `std.sys.Process` layer and pass
  `root = "<dir>/root"`. Every command is appended to `<dir>/commands.log` and answered from
  `<dir>/cmd/<command line>` (a `/` written `%`; exit code in `<command line>.exit`); nothing on the machine is read
  with a tool or changed. `fake/` is a sample.
- **Slow / async**: every function runs tools synchronously, each at most 5 s (`run_tool`). The bridge should call
  them off the UI thread (async in TSX). Rough costs on a desktop: one tool call 5–50 ms; marked below **slow** when a
  call runs 3 or more tools or one that can wait (nmcli connect up to 4 s, bluetoothctl scan 4 s, polkit prompts).
- **Privileged**: marked **admin** — polkit may ask for an administrator's password (a desktop prompt). CrabOS runs
  its root-only work through helper programs behind polkit (`apps/settings/backend/src/bin/*`: security, sharing,
  USB prompt); none of the calls here needs such a helper, because each tool asks polkit itself. Over SSH or with no
  polkit agent they fail with "Access denied" in `Done.message`.

## Results

```
Done        { ok: bool, command: str, message: str }   // command: the line run ("" when a check refused it first)
```

## Reads

| Service | Args | Answer | CrabOS call | Notes |
|---|---|---|---|---|
| `network_wifi()` | | `Wifi { hardware, enabled, device, networks: WifiNetwork[], error }` | `network.wifi` | slow (3 nmcli) |
| | | `WifiNetwork { ssid, signal, secured, security, active }` | | |
| `network_devices()` | | `NetDevice[] { device, kind, state, connection, ip, gateway, dns }` | `network.devices` | |
| `bluetooth(root)` | | `Bluetooth { adapter, running, name, powered, discoverable, devices: BluetoothDevice[], error }` | `bluetooth` | slow (up to 5); no bluetoothctl when no adapter or service |
| | | `BluetoothDevice { address, name, paired, connected }` | | |
| `sound_devices()` | | `SoundDevices { outputs, inputs: SoundDevice[], error }` | `sound.devices` | 4 pactl |
| | | `SoundDevice { name, description, volume (0–150), muted, is_default }` | | CrabOS: `default` |
| `hardware_displays(root)` | | `Displays { screens: Screen[], backlights: Backlight[], error }` | `hardware.displays` | files only |
| | | `Screen { name, connected, enabled, mode, modes }`, `Backlight { name, level, max }` | | |
| `appearance()` | | `Appearance { dark, accent, accent_color, animations, font, monospace, text_scale, preset, error }` | `appearance` | slow (7 calls) |
| `settings_get(schema, key)` | | `str` (GVariant text, "" when unknown) | `settings.get` | `org.crabos.appearance` → dconf |
| `datetime()` | | `DateTime { timezone, ntp, can_ntp, synced, rtc_local, clock24, error }` | `datetime` | the time itself: the UI's clock |
| `datetime_timezones()` | | `str[]` (~600) | `datetime.timezones` | |
| `power(root)` | | `Power { battery, percent, charging, plugged, batteries: Battery[] }` | `power` | files only |
| | | `Battery { name, capacity, status }` | | |
| `power_profile()` | | `PowerProfile { current, profiles, error }` | (games: performance) | |
| `users(root, me)` | `me`: the login name ($USER) | `User[] { name, full_name, uid, home, shell, admin, me }` | `users` | files only, `me` first |
| `system(root)` | | `SystemInfo { base, kernel, cpu, cores, memory_gb, memory_free_gb, disk_gb, disk_free_gb, hostname, uptime }` | `system` (+ `hardware.memory`, `hardware.storage`) | |
| `computer_name(root)` | | `ComputerName { name, hostname }` | `computer.name` | files only |

## Changes (each answers `Done`)

| Service | Args | Command | CrabOS call | Notes |
|---|---|---|---|---|
| `network_set_wifi(on)` | bool | `nmcli radio wifi on/off` | `network.setWifi` | |
| `network_rescan()` | | `nmcli device wifi rescan` | `network.wifi { rescan }` | |
| `network_join_wifi(ssid, password)` | "" = open | `nmcli --wait 4 device wifi connect SSID [password PW]` | `network.joinWifi` | slow (≤4 s); password in argv (no stdin in Blood's `std.sys.Command`) |
| `network_set_card(device, on)` | | `nmcli device connect/disconnect DEV` | `network.setCard` | |
| `bluetooth_set_power(on)` | | `bluetoothctl power on/off` | `bluetooth.setPower` | |
| `bluetooth_scan()` | | `bluetoothctl --timeout 4 scan on` | `bluetooth.scan` | slow (4 s) |
| `bluetooth_pair/connect/disconnect/remove(address)` | `AA:BB:..` | `bluetoothctl pair/connect/disconnect/remove MAC` | `bluetooth.*` | pair: no agent for codes |
| `sound_set_default(kind, name)` | `output`/`input` | `pactl set-default-sink/source NAME` | `sound.setDefault` | |
| `sound_set_volume(kind, name, volume)` | 0–150 | `pactl set-sink/source-volume NAME N%` | `sound.setLevel { volume }` | |
| `sound_set_muted(kind, name, muted)` | | `pactl set-sink/source-mute NAME 1/0` | `sound.setLevel { muted }` | |
| `settings_set(schema, key, value)` | GVariant text | `gsettings set …` / `dconf write /org/crabos/appearance/KEY` | `settings.set` | |
| `appearance_set_dark(on)` | | `gsettings set org.gnome.desktop.interface color-scheme prefer-dark/default` | `appearance.set { dark }` | |
| `appearance_set_accent(name)` | GNOME accent name | `… accent-color NAME` | `appearance.set { accent }` | |
| `appearance_set_text_scale(f)` | 0.5–3.0 | `… text-scaling-factor F` | `appearance.set { textScale }` | |
| `appearance_set_animations(on)` | | `… enable-animations true/false` | `appearance.set { animations }` | |
| `appearance_set_preset(name)` | CrabOS theme | `dconf write /org/crabos/appearance/preset "'NAME'"` | `settings.set org.crabos.appearance preset` | |
| `datetime_set_ntp(on)` | | `timedatectl set-ntp true/false` | `datetime.setNtp` | admin |
| `datetime_set_timezone(zone)` | | `timedatectl set-timezone ZONE` | `datetime.setTimezone` | admin; checked against the list |
| `datetime_set_clock24(on)` | | `gsettings set … clock-format 24h/12h` | `datetime.setClock24` | |
| `power_set_profile(name)` | | `powerprofilesctl set NAME` | (games.set performance) | checked against the list |
| `computer_set_name(name)` | a-z 0-9 - | `hostnamectl set-hostname NAME` | `computer.setName` | admin |

Checks run before any command: SSIDs 1–32 bytes, Wi-Fi passwords 8–63, Bluetooth addresses, host names, known
accents / presets / zones / profiles, and no value starting with `-` (never taken as an option). No shell is used.

## Differences from CrabOS (not here yet)

- Network: no saved connections, VPNs, IPv4 editing, forget (`network.connections/details/setIpv4/vpns/up/down/forget`).
- Bluetooth: no pairing agent (codes), discoverable, rename, trust, audio profiles, file transfer; no `icon`, `battery`, `rssi`.
- Sound: no alert sounds.
- Displays: read only (CrabOS talks to its compositor's socket: `displays.setMode/setScale/...`); no DDC/CI brightness.
- Users: read only (CrabOS adds/changes accounts with pkexec helpers: `users.*`).
- DateTime: no `time` field (the UI has the clock).

## Building blocks

The UI-free pieces the services are made of, also used by the Blood reference UI: `run_tool`, `change`,
`read_file`, `read_records`, the parsers (`parse_devices`, `parse_wifi`, `parse_pactl`, `parse_bt_show`,
`parse_bt_devices`, `parse_profiles`, `parse_screens`, `parse_power`, `parse_people`, `parse_cpu`, `parse_df`, `kv`,
`unquote`), the argument builders (`read_*`, `do_*`), the checks, and `command_line` / `run_fake` for fake mode.

Tests: `sysapi_tests.blood` (`blood test sysapi_tests.blood`).
