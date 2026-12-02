"""The PVDF Sensor Output tab under Beam > Sensing > Volume Displacement Output.

What two volume displacement sensors put out on one beam, as Figure 3.9
compares them (BeamPvdfOutputBox). A popup above the graph chooses the beam -
Table 3.2's, with its two actuators, or the one on Configuration > Parameters
driven as on Actuation - and another how the voltage is worked out: eq. 3.14,
as the thesis did, or eq. 3.10, the film's own integral.

It is handed the beam and its actuation by Volume Displacement Output
(`setInputs`); for the thesis's beams only the band and terms are used.
"""

from __future__ import annotations

from dataclasses import replace

from PySide6.QtWidgets import QComboBox, QFormLayout, QFrame, QScrollArea, QVBoxLayout, QWidget

from activeControlBeamPlate.models.pvdfOutput import OutputBeam, SignalMethod
from activeControlBeamPlate.services import pvdfOutputService
from activeControlBeamPlate.services.beamResponseService import BeamInputs
from activeControlBeamPlate.ui.beam.beamPvdfOutputBox import BeamPvdfOutputBox
from activeControlBeamPlate.ui.widgets.reportingView import ReportingView


class BeamPvdfSensorOutputView(ReportingView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.choice = pvdfOutputService.loadChoice()
        self.inputs: BeamInputs | None = None
        self.problems: list[str] = []

        content = QWidget()
        layout = QVBoxLayout(content)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)
        self.beamBox = choiceBox("outputBeamBox", OutputBeam, self.choice.beam)
        self.methodBox = choiceBox("signalMethodBox", SignalMethod, self.choice.method)
        form.addRow("Beam", self.beamBox)
        form.addRow("Signal", self.methodBox)
        layout.addLayout(form)
        self.outputBox = BeamPvdfOutputBox(self.choice.beam, self.choice.method)
        layout.addWidget(self.outputBox, 1)
        self.beamBox.currentIndexChanged.connect(self.onBeamChosen)
        self.methodBox.currentIndexChanged.connect(self.onMethodChosen)

        scrollArea = QScrollArea()
        scrollArea.setWidgetResizable(True)
        scrollArea.setFrameShape(QFrame.Shape.NoFrame)
        scrollArea.setWidget(content)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scrollArea)

    def setInputs(self, inputs: BeamInputs, problems: list[str]) -> None:
        """The beam, or its actuation, changed: work the curves out again."""
        self.inputs, self.problems = inputs, problems
        self.request()

    def request(self) -> None:
        if self.inputs is None:
            return
        self.outputBox.request(
            self.inputs,
            pvdfOutputService.problemsWith(self.choice.beam, self.inputs, self.problems),
        )

    def onBeamChosen(self, index: int) -> None:
        self.choice = replace(self.choice, beam=self.beamBox.itemData(index))
        pvdfOutputService.saveChoice(self.choice)
        self.outputBox.setBeam(self.choice.beam)
        self.outputBox.clearGraph()
        self.request()

    def onMethodChosen(self, index: int) -> None:
        self.choice = replace(self.choice, method=self.methodBox.itemData(index))
        pvdfOutputService.saveChoice(self.choice)
        self.outputBox.setMethod(self.choice.method)


def choiceBox(name: str, kind: type, chosen: object) -> QComboBox:
    """A popup listing an enum's members by label, `chosen` showing."""
    box = QComboBox()
    box.setObjectName(name)
    for member in kind:
        box.addItem(member.label, member)
    box.setCurrentIndex(list(kind).index(chosen))
    return box
