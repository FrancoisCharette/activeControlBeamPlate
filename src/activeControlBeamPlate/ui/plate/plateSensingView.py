"""The Sensing tab under Plate: how the plate's response is measured, in two tabs.

Schematic is Figure 6.3, the plate's two shaped PVDF strips, to look up the
symbols of their equations; Volume Displacement shapes those strips and shows
what they put out (Figure 6.4). Each is a view of its own in this folder.

Plate hands this tab the configured plate and its actuation (`setInputs`),
from the Actuation tab, and it passes them on to Volume Displacement.
"""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

from activeControlBeamPlate.services.plateResponseService import PlateInputs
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

    def setInputs(self, inputs: PlateInputs, problems: list[str]) -> None:
        """The configured plate, or how it is driven, changed: pass it on."""
        self.volumeDisplacementView.setInputs(inputs, problems)
