"""The Sensing tab under Plate: how the plate's response is measured, in two tabs.

Schematic is Figure 6.3, the plate's two shaped PVDF strips, to look up the
symbols of their equations; Volume Displacement is what those strips put out.
Each is a view of its own in this folder.
"""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

from activeControlBeamPlate.ui.plate.plateSensorSchematicView import PlateSensorSchematicView
from activeControlBeamPlate.ui.plate.plateVolumeDisplacementView import (
    PlateVolumeDisplacementView,
)
from activeControlBeamPlate.ui.widgets.tabbedView import TabbedView


class PlateSensingView(TabbedView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent=parent)
        self.schematicView = PlateSensorSchematicView()
        self.volumeDisplacementView = PlateVolumeDisplacementView()
        self.addPage("Schematic", self.schematicView)
        self.addPage("Volume Displacement", self.volumeDisplacementView)
