"""Every app gets its own Android package id (else installing one app replaces another on the phone)."""
from bloodwork_ide import targets as T


def test_default_ids_follow_the_package_name():
    assert T.default_package_id("calculator") == "dev.bloodcell.calculator"
    assert T.default_package_id("weather") == "dev.bloodcell.weather"
    assert T.default_package_id("tip_calc") == "dev.bloodcell.tipcalc"
    assert T.default_package_id("9lives") == "dev.bloodcell.app9lives"
    assert T.PACKAGE_ID.match(T.default_package_id("My-App"))


def test_a_project_without_settings_gets_its_own_id(tmp_path):
    ids = set()
    for name in ("calculator", "weather", "gym"):
        root = tmp_path / name
        root.mkdir()
        (root / "package.blood").write_text(f'Package {{\n    name: "{name}"\n    version: "0.1.0"\n}}\n', encoding="utf-8")
        ids.add(T.load(root).android.package_id)
    assert ids == {"dev.bloodcell.calculator", "dev.bloodcell.weather", "dev.bloodcell.gym"}
