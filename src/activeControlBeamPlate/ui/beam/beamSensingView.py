"""The Sensing tab under Beam: what the beam's sensors put out, in three tabs.

Shaped PVDF Sensor is the sensor shaped to measure the beam's volume
displacement, and how it filters each mode's strain (Figures 3.3 to 3.6);
Surface Strains, the voltage of the sensor of Figure 2.1 and its axial and
transverse parts (Figure 2.12); PVDF Sensor Output, what two shaped sensors
put out on one beam (Figures 3.9 and 3.12). Each is a view of its own in this
folder.

Beam hands this tab the beam and its actuation (`setInputs`), from the
Actuation tab, and it passes them on to all three.
"""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

from activeControlBeamPlate.services.beamResponseService import BeamInputs
from activeControlBeamPlate.ui.beam.beamPvdfSensorOutputView import BeamPvdfSensorOutputView
from activeControlBeamPlate.ui.beam.beamShapedPvdfSensorView import BeamShapedPvdfSensorView
from activeControlBeamPlate.ui.beam.beamSurfaceStrainsView import BeamSurfaceStrainsView
from activeControlBeamPlate.ui.widgets.tabbedView import TabbedView


class BeamSensingView(TabbedView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent=parent)
        self.shapedSensorView = BeamShapedPvdfSensorView()
        self.surfaceStrainsView = BeamSurfaceStrainsView()
        self.sensorOutputView = BeamPvdfSensorOutputView()
        self.addPage("Shaped PVDF Sensor", self.shapedSensorView)
        self.addPage("Surface Strains", self.surfaceStrainsView)
        self.addPage("PVDF Sensor Output", self.sensorOutputView)

    def setInputs(self, inputs: BeamInputs, problems: list[str]) -> None:
        """The beam, or its actuation, changed: pass it on to the tabs that use it."""
        self.shapedSensorView.setInputs(inputs, problems)
        self.surfaceStrainsView.setInputs(inputs, problems)
        self.sensorOutputView.setInputs(inputs, problems)
