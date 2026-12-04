"""The Side View tab under Beam > Active Control: the beam at one frequency (Figures 4.17-4.22).

Popups choose the beam - Table 3.4's clamped-free one, the beam of the
thesis's section 4.5, or Table 3.2's simply supported one - and the
frequency; Thesis Example jumps to one of Figures 4.17 to 4.22. The group
below (BeamSideViewBox) shows the levels, the pressure over a quarter circle
and the deflection, before and after control.

It is handed the beam and its actuation by Active Control (`setInputs`);
only the polynomial terms are used. Nothing is worked out until the tab is
shown.
"""

from __future__ import annotations

from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from activeControlBeamPlate.models.activeControl import ControlBeam
from activeControlBeamPlate.models.sideView import (
    SideViewChoice,
    exampleAt,
    exampleBeam,
    thesisExamples,
)
from activeControlBeamPlate.services import sideViewService
from activeControlBeamPlate.services.beamResponseService import BeamInputs
from activeControlBeamPlate.ui.beam.beamSideViewBox import BeamSideViewBox
from activeControlBeamPlate.ui.widgets.reportingView import ReportingView

noExample = "None"


class BeamSideView(ReportingView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.choice = sideViewService.loadChoice()
        self.inputs: BeamInputs | None = None
        self.pending = False  # something changed while the tab was hidden

        content = QWidget()
        layout = QVBoxLayout(content)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)
        self.beamBox = QComboBox()
        self.beamBox.setObjectName("sideViewBeamBox")
        for beam in (ControlBeam.table34, ControlBeam.table32):
            self.beamBox.addItem(beam.label, beam)
        self.frequencyBox = QDoubleSpinBox()
        self.frequencyBox.setObjectName("sideViewFrequencyBox")
        self.frequencyBox.setRange(sideViewService.lowestFrequency,
                                   sideViewService.highestFrequency)
        self.frequencyBox.setDecimals(1)
        self.frequencyBox.setSuffix(" Hz")
        self.frequencyBox.setKeyboardTracking(False)  # 988 typed is not 9, then 98
        self.exampleBox = QComboBox()
        self.exampleBox.setObjectName("sideViewExampleBox")
        self.exampleBox.addItem(noExample, None)
        for example in thesisExamples:
            self.exampleBox.addItem(example.label, example)
        form.addRow("Beam", self.beamBox)
        form.addRow("Frequency", self.frequencyBox)
        form.addRow("Thesis Example", self.exampleBox)
        layout.addLayout(form)
        self.sideBox = BeamSideViewBox(self.choice.beam, self.choice.frequency)
        layout.addWidget(self.sideBox, 1)
        self.showChoice()
        self.beamBox.currentIndexChanged.connect(self.onChanged)
        self.frequencyBox.valueChanged.connect(self.onChanged)
        self.exampleBox.activated.connect(self.onExampleChosen)

        scrollArea = QScrollArea()
        scrollArea.setWidgetResizable(True)
        scrollArea.setFrameShape(QFrame.Shape.NoFrame)
        scrollArea.setWidget(content)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scrollArea)

    def showChoice(self) -> None:
        """Set the popups to the choice, without taking it as a new one."""
        for box in (self.beamBox, self.frequencyBox, self.exampleBox):
            box.blockSignals(True)
        self.beamBox.setCurrentIndex(self.beamBox.findData(self.choice.beam))
        self.frequencyBox.setValue(self.choice.frequency)
        example = exampleAt(self.choice.beam, self.choice.frequency)
        self.exampleBox.setCurrentIndex(self.exampleBox.findText(example.label) if example else 0)
        for box in (self.beamBox, self.frequencyBox, self.exampleBox):
            box.blockSignals(False)

    def choose(self, choice: SideViewChoice) -> None:
        self.choice = choice
        sideViewService.saveChoice(choice)
        self.showChoice()
        self.sideBox.setChoice(choice.beam, choice.frequency)
        self.sideBox.clearGraph()
        self.request()

    def onChanged(self, *_args: object) -> None:
        self.choose(SideViewChoice(self.beamBox.currentData(), self.frequencyBox.value()))

    def onExampleChosen(self, index: int) -> None:
        example = self.exampleBox.itemData(index)
        if example is not None:
            self.choose(SideViewChoice(exampleBeam, example.frequency))

    def setInputs(self, inputs: BeamInputs, _problems: list[str] | None = None) -> None:
        """The actuation changed: work it out again if the terms did."""
        old = self.inputs
        self.inputs = inputs
        if old is not None and sameTerms(old, inputs):
            return
        self.request()

    def request(self) -> None:
        if self.inputs is None:
            return
        if not self.isVisible():
            self.pending = True
            return
        self.pending = False
        self.sideBox.request(self.inputs, sideViewService.problemsWith(self.inputs))

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        if self.pending:
            self.request()


def sameTerms(old: BeamInputs, new: BeamInputs) -> bool:
    """Whether nothing this tab uses changed: the thesis's beams are its own."""
    return all(getattr(old.actuation, field) == getattr(new.actuation, field)
               for field in ("axialTerms", "transverseTerms"))
