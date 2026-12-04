"""The Plate tab: a second-level tab control with the four parts of a plate study.

Configuration describes the plate itself, in a Parameters tab and a Schematic
tab; Actuation is how it is driven, Sensing how its response is measured,
and Active Control how its sound is controlled. Each is a view of its own in
this folder.
"""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

from activeControlBeamPlate.ui.plate.plateActiveControlView import PlateActiveControlView
from activeControlBeamPlate.ui.plate.plateActuationView import PlateActuationView
from activeControlBeamPlate.ui.plate.plateConfigurationView import PlateConfigurationView
from activeControlBeamPlate.ui.plate.plateSensingView import PlateSensingView
from activeControlBeamPlate.ui.widgets.tabbedView import TabbedView


class PlateView(TabbedView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent=parent)
        self.configurationView = PlateConfigurationView()
        self.actuationView = PlateActuationView()
        self.sensingView = PlateSensingView()
        self.activeControlView = PlateActiveControlView()
        self.addPage("Configuration", self.configurationView)
        self.addPage("Actuation", self.actuationView)
        self.addPage("Sensing", self.sensingView)
        self.addPage("Active Control", self.activeControlView)
        # Actuation works out the response of the plate as Configuration >
        # Parameters describes it, so it follows that tab as it is typed.
        parameters = self.configurationView.parametersView
        self.actuationView.setConfiguration(parameters.configuration())
        parameters.configurationChanged.connect(self.actuationView.setConfiguration)
        # Sensing > Volume Displacement and Active Control > Acoustic Radiation can use
        # that plate, driven as Actuation says.
        for view in (self.sensingView, self.activeControlView):
            self.actuationView.inputsChanged.connect(view.setInputs)
            view.setInputs(*self.actuationView.currentInputs())
