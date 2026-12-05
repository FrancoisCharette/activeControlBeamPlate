"""The Active Control tab under Plate: how the plate's sound is controlled, in two tabs.

Acoustic Radiation is the sound the plate radiates before and after control,
over a band (Figures 7.1 and 7.2); Structure Views, the plate and the sound
over it at one frequency (Figures 7.16 to 7.31) - as Beam > Active Control
has Acoustic Radiation and Side View. Each is a view of its own in this
folder.

Plate hands this tab the configured plate and its actuation (`setInputs`),
from the Actuation tab, and it passes them on to both.
"""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

from activeControlBeamPlate.services.plateResponseService import PlateInputs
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

    def setInputs(self, inputs: PlateInputs, problems: list[str]) -> None:
        """The configured plate, or how it is driven, changed: pass it on."""
        self.acousticRadiationView.setInputs(inputs, problems)
        self.structureViewsView.setInputs(inputs, problems)
