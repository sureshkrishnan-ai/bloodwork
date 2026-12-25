"""Bloodwork's Spyder plugins (registered through the ``spyder.plugins`` entry point group)."""

from qtpy.QtGui import QIcon


def icon(name: str, color: str | None = None) -> QIcon:
    """A qtawesome icon tinted like Spyder's own icons."""
    try:
        import qtawesome as qta
        from spyder.utils.palette import SpyderPalette
        return qta.icon(name, color=color or SpyderPalette.ICON_1)
    except Exception:
        return QIcon()
