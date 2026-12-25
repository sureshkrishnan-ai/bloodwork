"""The IDE theme tokens (Bloodwork's dark look over Graphite), the brand assets and the colourful palette
(category combo, search over name + description, Favourites / Recent / All)."""

from __future__ import annotations

import pytest

from bloodwork_ide import theme as T


def test_graphite_tokens_applied():
    z = T.ZED["dark"]
    g = T.GRAPHITE
    assert (z["accent"], z["canvas"]) == (g["acc"], g["canvas"])
    # QDarkStyle's palette is remapped onto the theme: its main background becomes the base colour
    qss = T.remap_qss("QWidget { background: #19232D; color: #DFE1E2; border: 1px solid #455364 }", "dark")
    assert "#19232D" not in qss and T.color_map("dark")["#19232D"] in qss
    sch = T.EDITOR_SCHEMES[T.scheme_for("dark")]
    assert {"background", "keyword", "string", "comment"} <= set(sch)
    qss = T.ide_qss("dark")
    assert "bw_run_button" in qss and "border-radius: 8px" in qss
    assert T.THEME_NAMES["dark"] == "Bloodwork Dark"


def test_settings_offer_the_default_theme_first():
    from bloodwork_ide.settings_dialog import THEMES
    assert THEMES[0] == ("Bloodwork Dark", "bloodwork_dark") and ("One Light", "one_light") in THEMES
    assert ("Graphite", "graphite") in THEMES


def test_bundled_font_and_brand_assets():
    from bloodwork_ide.branding import ASSETS, SPLASH_GEOMETRY, SPLASH_IMAGE
    assert (T.FONT_DIR / "IBMPlexSans-Regular.ttf").exists() and (T.FONT_DIR / "IBMPlexSans-OFL.txt").exists()
    for s in (16, 32, 48, 64, 128, 256):
        assert (ASSETS / f"bloodwork-{s}.png").exists()
    assert (ASSETS / SPLASH_IMAGE).exists()
    assert not list(ASSETS.glob("rus" + "ty*")), "no art of the earlier IDE left"
    x0, y0, x1, y1 = SPLASH_GEOMETRY["bar"]
    assert x0 < x1 and y0 < y1


@pytest.mark.gui
def test_logo_and_splash():
    from qtpy.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    assert app is not None
    from bloodwork_ide.branding import BwSplash, mascot_pixmap, splash_step
    assert not mascot_pixmap(64).isNull()
    sp = BwSplash()
    sp.show()
    assert (sp.width(), sp.height()) == (768, 512)
    assert sp._message == "Starting Bloodwork…"
    splash_step("Opening project…", 0.8)
    assert sp._message == "Opening project…" and sp._progress >= 0.8
    sp.close()


@pytest.mark.gui
def test_palette_category_search_favourites(palette):
    from qtpy.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    assert app is not None
    from bloodwork_ide.plugins.palette import (CATEGORY_COLOURS, PaletteWidget, category_colour, group_of,
                                              tinted_icon)
    store = {}

    class Store:
        def get(self, k, d=None):
            return store.get(k, d)

        def set(self, k, v):
            store[k] = v

    w = PaletteWidget(store=Store())
    w._palette = palette
    w.rebuild()
    assert len(w._classes) >= 90
    # category combo: every page with its count
    assert w.category.count() == len(w.page_names())
    assert w.category.itemText(0).startswith("Basic  (")
    assert w.select_page("Data") and set(w.visible_types()) == {t for p, t in w._classes if p == "Data"}
    # search runs over every page, by name first, then by description (properties / events)
    w.search.setText("date picker")
    assert "DatePicker" in w.visible_types()
    w.search.setText("on_click")
    assert "Button" in w.visible_types()
    w.search.setText("")
    # favourites and recent (stored through the store = IDE config)
    assert w.toggle_favourite("Button") and store["palette_favourites"] == ["Button"]
    w.set_mode("fav")
    assert w.visible_types() == ["Button"]
    picked = []
    w.sig_pick.connect(picked.append)
    w.pick("Label")
    w.pick("Input")
    assert store["palette_recent"][:2] == ["Input", "Label"] and picked == ["Label", "Input"]
    w.set_mode("recent")
    assert w.visible_types()[:2] == ["Input", "Label"]
    assert not w.toggle_favourite("Button")
    w.set_mode("all")
    # double-click places at once
    placed = []
    w.sig_place.connect(placed.append)
    w._double("Button")
    assert placed == ["Button"]
    # drag carries the control type
    from bloodwork_ide.designer_canvas import PALETTE_MIME
    md = w.model.mimeData([w.model.index(0)])
    assert bytes(md.data(PALETTE_MIME)).decode() == w.visible_types()[0]
    # colours: one table, distinct per group, readable in both themes
    assert len({v for v in CATEGORY_COLOURS.values()}) == len(CATEGORY_COLOURS)
    assert category_colour("Inputs", "dark").name() != category_colour("Inputs", "light").name()
    pm = tinted_icon(palette.meta("Button")["icon"], "Basic", "dark")
    assert not pm.isNull()
    assert w.model.data(w.model.index(0), 3) is not None    # tooltip role has the description
