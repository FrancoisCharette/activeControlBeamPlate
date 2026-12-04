"""The Beam tab: a second-level tab control with the four parts of a beam study.

Configuration describes the beam itself, in a Parameters tab and a Schematic
tab; Actuation is how it is driven, Sensing how its response is measured, and
Active Control how its vibration is controlled. Each is a view of its own in
this folder.
"""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

from activeControlBeamPlate.ui.beam.beamActiveControlView import BeamActiveControlView
from activeControlBeamPlate.ui.beam.beamActuationView import BeamActuationView
from activeControlBeamPlate.ui.beam.beamConfigurationView import BeamConfigurationView
from activeControlBeamPlate.ui.beam.beamSensingView import BeamSensingView
from activeControlBeamPlate.ui.widgets.tabbedView import TabbedView


class BeamView(TabbedView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent=parent)
        self.configurationView = BeamConfigurationView()
        self.actuationView = BeamActuationView()
        self.sensingView = BeamSensingView()
        self.activeControlView = BeamActiveControlView()
        self.addPage("Configuration", self.configurationView)
        self.addPage("Actuation", self.actuationView)
        self.addPage("Sensing", self.sensingView)
        self.addPage("Active Control", self.activeControlView)
        # Actuation checks a symmetric excitation's lower actuator against the
        # sensor, and works out the response of the beam as Configuration >
        # Parameters describes it, so it follows that tab as it is typed.
        # Sensing shows the sensor's response to the same beam and actuation.
        self.actuationView.inputsChanged.connect(self.sensingView.setInputs)
        # Active Control works its beams out over the band and terms set on Actuation.
        self.actuationView.inputsChanged.connect(self.activeControlView.setInputs)
        parameters = self.configurationView.parametersView
        self.actuationView.setGeometry(parameters.geometry())
        self.actuationView.setMaterials(parameters.materials())
        self.actuationView.setSupports(parameters.supports())
        parameters.geometryChanged.connect(self.actuationView.setGeometry)
        parameters.materialsChanged.connect(self.actuationView.setMaterials)
        parameters.supportsChanged.connect(self.actuationView.setSupports)
