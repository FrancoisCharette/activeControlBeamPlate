"""The Acoustic Radiation tab under Plate > Active Control.

The sound the plate radiates before and after control, as Beam > Active
Control > Acoustic Radiation shows it for the beam. Nothing is on it yet, so
it says so; its content, or child tabs of its own, go in __init__.
"""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

from activeControlBeamPlate.ui.widgets.tabbedView import TabbedView

emptyText = "No plate acoustic radiation has been added yet."


class PlateAcousticRadiationView(TabbedView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(emptyText=emptyText, parent=parent)
