"""Android devices over adb: find them, install an APK, start, stop and follow its log. No Qt here.

The APK itself is built by blood_android (Bloodcell's tools/android/build-apk.sh); ``w`` below is the wrapper
blood_android.prepare returns (``apk``, ``activity``, ``options.package_id``, ``options.log_tag``).
"""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


def android_home() -> Path:
    return Path(os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT") or Path.home() / "Android" / "Sdk")


def adb_path() -> str | None:
    """$BLOODWORK_ADB (tests: a fake adb), then the SDK's platform-tools, then PATH."""
    env = os.environ.get("BLOODWORK_ADB")
    if env:
        return env
    sdk = android_home() / "platform-tools" / "adb"
    if sdk.is_file():
        return str(sdk)
    return shutil.which("adb")


# ---------------------------------------------------------------------------- adb
@dataclass
class Device:
    serial: str
    state: str          # device | unauthorized | offline | no permissions | ...
    model: str = ""

    @property
    def ready(self) -> bool:
        return self.state == "device"

    def label(self) -> str:
        return f"{self.model or 'Android device'} ({self.serial})" + ("" if self.ready else f": {self.state}")


def parse_devices(text: str) -> list[Device]:
    """``adb devices -l`` output -> devices (any state)."""
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(("List of devices", "*", "adb server", "daemon")):
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        serial, rest = parts[0], parts[1:]
        state = rest[0]
        if state == "no" and len(rest) > 1 and rest[1].startswith("permissions"):
            state = "no permissions"
        model = next((x.split(":", 1)[1] for x in rest if x.startswith("model:")), "")
        out.append(Device(serial, state, model.replace("_", " ")))
    return out


def devices(timeout: float = 15) -> list[Device]:
    adb = adb_path()
    if adb is None:
        raise RuntimeError("adb not found: install the Android SDK platform-tools (or set ANDROID_HOME).")
    r = subprocess.run([adb, "devices", "-l"], capture_output=True, text=True, timeout=timeout)
    return parse_devices(r.stdout)


def no_device_message(devs: list[Device]) -> str:
    """Why nothing can be installed, in words a user can act on."""
    if not devs:
        return ("No Android phone found. Connect it with a USB cable, turn on Developer options > USB debugging, "
                "and accept \"Allow USB debugging?\" on the phone. (`adb devices` lists nothing.)")
    lines = ["No phone is ready:"]
    for d in devs:
        why = {
            "unauthorized": "unlock the phone and accept \"Allow USB debugging?\" (tick \"Always allow from this computer\")",
            "offline": "reconnect the cable or restart adb (adb kill-server)",
            "no permissions": "this computer's udev rules do not let you use the device (see the Android "
                              "\"Run apps on a hardware device\" page)",
        }.get(d.state, f"state \"{d.state}\"")
        lines.append(f"  {d.label()} — {why}")
    return "\n".join(lines)


def install_args(serial: str, w) -> list[str]:
    return ["-s", serial, "install", "-r", str(w.apk)]


def stop_args(serial: str, w) -> list[str]:
    return ["-s", serial, "shell", "am", "force-stop", w.options.package_id]


def start_args(serial: str, w) -> list[str]:
    return ["-s", serial, "shell", "am", "start", "-W", "-n", w.activity]


def logcat_args(serial: str, w) -> list[str]:
    """The app's own lines only (its log tag), from now on."""
    return ["-s", serial, "logcat", "-v", "time", "-T", "1", "-s", f"{w.options.log_tag}:V"]


# ---------------------------------------------------------------------------- emulator
#: The emulator Bloodwork starts for the "Android emulator" target (install.sh --with-android creates it).
DEFAULT_AVD = "Bloodwork_Phone"


def avd_name() -> str:
    return os.environ.get("BLOODWORK_AVD") or DEFAULT_AVD


def emulator_path() -> str | None:
    """$BLOODWORK_EMULATOR (tests: a fake), then the SDK's emulator/emulator, then PATH."""
    env = os.environ.get("BLOODWORK_EMULATOR")
    if env:
        return env
    exe = android_home() / "emulator" / "emulator"
    if exe.is_file():
        return str(exe)
    return shutil.which("emulator")


def is_emulator(serial: str) -> bool:
    return serial.startswith("emulator-")


def list_avds(timeout: float = 20) -> list[str]:
    emu = emulator_path()
    if emu is None:
        return []
    r = subprocess.run([emu, "-list-avds"], capture_output=True, text=True, timeout=timeout)
    return [x.strip() for x in r.stdout.splitlines() if x.strip() and not x.startswith(("INFO", "WARNING", "ERROR"))]


def free_emulator_port(devs: list[Device]) -> int:
    """The console port for a new emulator: its adb serial is ``emulator-<port>``."""
    used = {d.serial for d in devs}
    for port in range(5554, 5586, 2):
        if f"emulator-{port}" not in used:
            return port
    return 5584


def emulator_args(avd: str, port: int) -> list[str]:
    """With a window (the person watches and taps it). Quick boot from the AVD's snapshot when there is one;
    $BLOODWORK_EMULATOR_GPU picks the renderer (default: auto)."""
    return ["-avd", avd, "-port", str(port), "-gpu", os.environ.get("BLOODWORK_EMULATOR_GPU", "auto"),
            "-no-boot-anim"]


def getprop(serial: str, name: str, timeout: float = 10) -> str:
    adb = adb_path()
    if adb is None:
        return ""
    try:
        r = subprocess.run([adb, "-s", serial, "shell", "getprop", name], capture_output=True, text=True,
                           timeout=timeout)
    except Exception:  # noqa: BLE001
        return ""
    return r.stdout.strip()


def boot_completed(serial: str) -> bool:
    return getprop(serial, "sys.boot_completed", timeout=5) == "1"


def device_abi(serial: str) -> str:
    """The APK ABI to build for this device: "x86_64" (emulator on a PC) or "arm64-v8a"."""
    abis = getprop(serial, "ro.product.cpu.abilist") or getprop(serial, "ro.product.cpu.abi")
    return "x86_64" if abis.split(",")[0].strip() == "x86_64" else "arm64-v8a"
