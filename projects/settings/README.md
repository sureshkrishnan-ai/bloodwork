# Settings

This computer's settings, in a Bloodcell app written in Blood: network, Bluetooth, sound, displays, appearance, date and
time, power, users and about. It reads the real system and changes it with the standard Linux tools.

On platforms without system settings (the web, Android) the app shows its own demo settings instead (account,
appearance, notifications, privacy, language, keyboard, about), with a note that the platform has no system settings.

## Pages

| Page | Reads | Changes (the exact command) |
|---|---|---|
| Network | `nmcli -t … device show`, `nmcli -t radio wifi`, `nmcli -t … device wifi list --rescan no` | `nmcli radio wifi on/off` (off asks first), `nmcli device wifi rescan`, `nmcli --wait 4 device wifi connect SSID [password PW]`, `nmcli device connect/disconnect DEV` (disconnect asks first) |
| Bluetooth | `/sys/class/bluetooth/*`, `systemctl is-active bluetooth`, `bluetoothctl show`, `bluetoothctl devices [Paired/Connected]` | `bluetoothctl power on/off`, `bluetoothctl --timeout 4 scan on`, `bluetoothctl connect/disconnect/pair MAC`, `bluetoothctl remove MAC` (asks first) |
| Sound | `pactl list sinks/sources`, `pactl get-default-sink/source` | `pactl set-default-sink/source NAME`, `pactl set-sink/source-volume NAME N%` (0-150), `pactl set-sink/source-mute NAME 1/0` |
| Displays | `/sys/class/drm/*/{status,enabled,modes}`, `/sys/class/backlight/*`, text scale | read only (the compositor sets modes; DDC/CI brightness not done) |
| Appearance | `gsettings get org.gnome.desktop.interface …` (color-scheme, accent-color, fonts, text-scaling-factor, enable-animations), `dconf read /org/crabos/appearance/preset` | `gsettings set org.gnome.desktop.interface color-scheme prefer-dark/default`, `… accent-color NAME`, `… text-scaling-factor F`, `… enable-animations true/false`, `dconf write /org/crabos/appearance/preset "'NAME'"` |
| Date & time | `timedatectl show`, `timedatectl list-timezones`, `gsettings get … clock-format` | `timedatectl set-ntp true/false`, `timedatectl set-timezone ZONE` (asks first), `gsettings set … clock-format 24h/12h` |
| Power | `/sys/class/power_supply/*/uevent`, `powerprofilesctl get/list` | `powerprofilesctl set PROFILE` |
| Users | `/etc/passwd`, `/etc/group` (sudo/wheel = administrator) | read only |
| About | `/proc/sys/kernel/{hostname,osrelease}`, `/etc/os-release`, `/proc/cpuinfo`, `/proc/meminfo`, `/proc/uptime`, `df -B1 --output=size,used,avail /` | `hostnamectl set-hostname NAME` (asks first) |

The app follows the system's look: light or dark (cell.Theme.system() at start, then gsettings' color-scheme) and GNOME's accent colour (blue by default).

Changing the time zone, the computer name or NTP can make polkit ask for an administrator's password.

## How it works

- `SERVICES.md`: the system layer as services with no UI (names follow CrabOS's system API), for a TSX UI.

- `sysapi.blood`: the system layer. One function per read (`read_*`) and per change (`do_*`) gives the tool's exact
  arguments (no shell); parsers turn the tools' output and the files into values; checks refuse bad names, addresses
  and passwords before anything runs.
- `syspages.blood`: the pages and their events. The view asks for the files of the page shown with `Ui.watch` (the host
  reads them on every tick) and for tool output with `Ui.exec` (Bloodcell runs the command once and sends
  `Event { kind: "exec", text, err, index: exit code }`). A change is an `Act`: the view asks for its command until its
  event comes, then the page reads again (also every 6 s and on every page switch).
- `main.blood`: the state, the shared view (sections, search, dialogs), the demo settings, and `main`, which starts
  `cell.run_sys` (the host that runs programs) with `std.sys.Process` from `std.sys.Host`. The package lists
  `.Process` in its caps.

## Fake mode

`CELL_SETTINGS_FAKE=<dir>`: files are read under `<dir>/root` (a fake /proc, /sys and /etc), and `SettingsFake` (a
`std.sys.Process` layer) answers every command from `<dir>/cmd/<command line>` (a "/" in it is written "%"; an exit code
in `<command line>.exit`) and appends the command line to `<dir>/commands.log`. Nothing on the computer is read with a
tool or changed. `fake/` holds a sample:

```sh
CELL_SETTINGS_FAKE=$PWD/fake .bloodwork/bin/settings
cat fake/commands.log
```

## Tests

`blood test sysapi_tests.blood main.blood` (with `BLOOD_CC`): the parsers on canned tool outputs, the checks, every
change asking for its exact command line, the view asking the host for them, the demo settings without system
settings, and fake mode end to end (commands recorded, answers read from files, a refused change explained).

## Build

```sh
BLOOD_CC=<wgpu-cc> BLOOD_CPU=generic blood build --release -o .bloodwork/bin/settings
```

## Known gaps

- Commands run on the UI thread (at most 5 s each): a slow tool holds the window that long.
- `std.sys.Command` has no standard input, so a Wi-Fi password goes in nmcli's arguments (seen in the process list
  while nmcli runs); CrabOS's Settings sends it on stdin.
- Displays and users are read only; no Wi-Fi forget, VPN, IPv4 editing, Bluetooth pairing codes or DDC/CI brightness.

## Licence

MIT, as the rest of Bloodcell.
