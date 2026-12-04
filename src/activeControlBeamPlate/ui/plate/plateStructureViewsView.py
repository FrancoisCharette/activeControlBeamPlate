"""The Structure Views tab under Plate > Active Control.

The controlled plate itself - how it moves before and after control - as
Beam > Active Control > Side View shows the beam. Nothing is on it yet, so
it says so; its content, or child tabs of its own, go in __init__.
"""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

from activeControlBeamPlate.ui.widgets.tabbedView import TabbedView

emptyText = "No plate structure views have been added yet."


class PlateStructureViewsView(TabbedView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(emptyText=emptyText, parent=parent)
