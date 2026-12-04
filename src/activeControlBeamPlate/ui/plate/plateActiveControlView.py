"""The Active Control tab under Plate: how the plate's sound is controlled, in two tabs.

Acoustic Radiation is the sound the plate radiates before and after control;
Structure Views, the controlled plate itself - as Beam > Active Control has
Acoustic Radiation and Side View. Each is a view of its own in this folder,
and each says so while it has nothing on it yet.
"""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

from activeControlBeamPlate.ui.plate.plateAcousticRadiationView import (
    PlateAcousticRadiationView,
)
from activeControlBeamPlate.ui.plate.plateStructureViewsView import PlateStructureViewsView
from activeControlBeamPlate.ui.widgets.tabbedView import TabbedView


class PlateActiveControlView(TabbedView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent=parent)
        self.acousticRadiationView = PlateAcousticRadiationView()
        self.structureViewsView = PlateStructureViewsView()
        self.addPage("Acoustic Radiation", self.acousticRadiationView)
        self.addPage("Structure Views", self.structureViewsView)
