"""The Sensing tab under Beam: what the beam's sensors put out, in two tabs.

Voltage Output is the voltage of the sensor of Figure 2.1, and its axial and
transverse parts (Figure 2.12); Volume Displacement Output holds a shaped PVDF
sensor (Figures 3.3 to 3.6) and its output. Each is a view of its own in this
folder.

Beam hands this tab the beam and its actuation (`setInputs`), from the
Actuation tab, and it passes them on to the tabs that need them.
"""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

from activeControlBeamPlate.services.beamResponseService import BeamInputs
from activeControlBeamPlate.ui.beam.beamVoltageOutputView import BeamVoltageOutputView
from activeControlBeamPlate.ui.beam.beamVolumeDisplacementView import (
    BeamVolumeDisplacementView,
)
from activeControlBeamPlate.ui.widgets.tabbedView import TabbedView


class BeamSensingView(TabbedView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent=parent)
        self.voltageOutputView = BeamVoltageOutputView()
        self.volumeDisplacementView = BeamVolumeDisplacementView()
        self.addPage("Voltage Output", self.voltageOutputView)
        self.addPage("Volume Displacement Output", self.volumeDisplacementView)

    def setInputs(self, inputs: BeamInputs, problems: list[str]) -> None:
        """The beam, or its actuation, changed: pass it on to the tabs that graph it."""
        self.voltageOutputView.setInputs(inputs, problems)
        self.volumeDisplacementView.setInputs(inputs, problems)
