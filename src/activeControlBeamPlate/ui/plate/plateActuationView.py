"""The Actuation tab under Plate: which actuator drives the plate, and its response (section 5.4).

Three groups: the Driven Actuator - the primary or the secondary of
Configuration > Parameters, each a pair of piezoceramics driven 180° apart;
the Applied Voltage; and the Frequency Band. At the bottom, the response
over the band by the two models Figures 5.2 and 5.3 compare
(PlateResponseBox).

The actuators themselves - their size, place and material - and the plate
and its edges are on Configuration > Parameters, followed here
(`setConfiguration`).

Every change is kept at once (plateActuationService), and a line under the
inputs says what is wrong while the values cannot be used.
"""

from __future__ import annotations

from dataclasses import replace

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from activeControlBeamPlate.models.plateActuation import DrivenActuator, PlateActuation
from activeControlBeamPlate.models.plateConfiguration import PlateConfiguration
from activeControlBeamPlate.services import plateActuationService, plateConfigurationService
from activeControlBeamPlate.services.plateResponseService import PlateInputs
from activeControlBeamPlate.ui.plate.plateResponseBox import PlateResponseBox
from activeControlBeamPlate.ui.widgets.reportingView import ReportingView
from activeControlBeamPlate.ui.widgets.workBox import problemColour

actuatorHelp = {
    DrivenActuator.primary: "The primary actuator of Table 5.1 - the one Figures 5.2 and 5.3 "
                            "drive.",
    DrivenActuator.secondary: "The secondary actuator of Table 5.1, the primary left on the "
                              "plate undriven.",
}
voltageNote = (
    "Across each piezoceramic of the pair, 180° apart so the plate only bends. The thesis's "
    "figures are per volt: 1 V reads as they do."
)
# (field, label, unit, decimals, minimum, maximum)
voltageFields = (("voltageAmplitude", "Amplitude, V", " V", 3, 0.0, 10_000.0),)
frequencyFields = (
    ("frequencyStart", "Start", " Hz", 2, 0.0, 1e6),
    ("frequencyEnd", "End", " Hz", 2, 0.0, 1e6),
    ("frequencyStep", "Step", " Hz", 3, 0.0, 1e6),
)


class PlateActuationView(ReportingView):
    # The plate and how it is driven, and what stops them being used, each time either
    # changes: Plate > Sensing > Volume Displacement works on them too.
    inputsChanged = Signal(object, list)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.configuration: PlateConfiguration = plateConfigurationService.loadConfiguration()
        self.inputs: dict[str, QDoubleSpinBox] = {}
        self.actuatorButtons: dict[DrivenActuator, QRadioButton] = {}

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.addWidget(self.buildActuatorGroup())
        layout.addWidget(self.buildNumberGroup("Applied Voltage", voltageFields, voltageNote))
        layout.addWidget(self.buildNumberGroup("Frequency Band", frequencyFields, None))
        self.problemLabel = QLabel()
        self.problemLabel.setWordWrap(True)
        self.problemLabel.setStyleSheet(f"color: {problemColour};")
        layout.addWidget(self.problemLabel)
        layout.addLayout(self.buildButtonRow())
        self.responseBox = PlateResponseBox()
        self.inputs.update(self.responseBox.termInputs)
        layout.addWidget(self.responseBox, 1)

        scrollArea = QScrollArea()
        scrollArea.setWidgetResizable(True)
        scrollArea.setFrameShape(QFrame.Shape.NoFrame)
        scrollArea.setWidget(content)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scrollArea)

        self.showActuation(plateActuationService.loadActuation())
        for spinBox in self.inputs.values():
            spinBox.valueChanged.connect(self.onEdited)
        self.actuatorGroup.idToggled.connect(self.onActuatorToggled)

    def buildActuatorGroup(self) -> QGroupBox:
        box = QGroupBox("Driven Actuator")
        layout = QVBoxLayout(box)
        self.actuatorGroup = QButtonGroup(box)
        for index, actuator in enumerate(DrivenActuator):
            button = QRadioButton(actuator.label)
            button.setObjectName(f"{actuator.name}ActuatorButton")
            description = QLabel(actuatorHelp[actuator])
            description.setWordWrap(True)
            description.setIndent(24)  # under the label, past the radio button
            layout.addWidget(button)
            layout.addWidget(description)
            self.actuatorGroup.addButton(button, index)
            self.actuatorButtons[actuator] = button
        return box

    def buildNumberGroup(self, title: str, fields: tuple, note: str | None) -> QGroupBox:
        box = QGroupBox(title)
        form = QFormLayout(box)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)
        for field, label, unit, decimals, minimum, maximum in fields:
            spinBox = QDoubleSpinBox()
            spinBox.setObjectName(f"{field}Input")
            spinBox.setDecimals(decimals)
            spinBox.setRange(minimum, maximum)
            spinBox.setSuffix(unit)
            spinBox.setMinimumWidth(140)
            spinBox.setAlignment(Qt.AlignmentFlag.AlignRight)
            # One change when the typing is done, not one per keystroke.
            spinBox.setKeyboardTracking(False)
            form.addRow(label, spinBox)
            self.inputs[field] = spinBox
        if note:
            noteLabel = QLabel(note)
            noteLabel.setWordWrap(True)
            form.addRow(noteLabel)
        if fields is frequencyFields:
            self.countLabel = QLabel()
            form.addRow(self.countLabel)
        return box

    def buildButtonRow(self) -> QHBoxLayout:
        self.restoreButton = QPushButton("Restore Default Values")
        self.restoreButton.setToolTip(
            "The primary actuator at 1 V, 1 to 800 Hz in steps of 1 Hz, P = Q = 12: "
            "Figures 5.2 and 5.3"
        )
        self.restoreButton.clicked.connect(self.onRestoreClicked)
        row = QHBoxLayout()
        row.addWidget(self.restoreButton)
        row.addStretch()
        return row

    def actuation(self) -> PlateActuation:
        """The actuation the inputs now hold."""
        checked = self.actuatorGroup.checkedId()
        actuator = list(DrivenActuator)[checked] if checked >= 0 else DrivenActuator.primary
        values = {field: spinBox.value() for field, spinBox in self.inputs.items()}
        for field in plateActuationService.termFields:
            values[field] = int(values[field])
        return replace(PlateActuation(actuator=actuator), **values)

    def showActuation(self, actuation: PlateActuation) -> None:
        """Put `actuation` in the inputs without each one counting as a change."""
        self.actuatorGroup.blockSignals(True)
        self.actuatorButtons[actuation.actuator].setChecked(True)
        self.actuatorGroup.blockSignals(False)
        for field, spinBox in self.inputs.items():
            spinBox.blockSignals(True)
            spinBox.setValue(getattr(actuation, field))
            spinBox.blockSignals(False)
        self.showState(actuation)

    def setConfiguration(self, configuration: PlateConfiguration) -> None:
        """The plate, its actuators or its edges changed on the Parameters tab."""
        self.configuration = configuration
        self.showState(self.actuation())

    def showState(self, actuation: PlateActuation) -> None:
        count = plateActuationService.frequencyCount(actuation)
        self.countLabel.setText(
            f"{count:,} frequencies, from {actuation.frequencyStart:g} Hz."
            if count else "No frequencies in this band."
        )
        problems = plateActuationService.problemsWith(actuation)
        self.problemLabel.setText("\n".join(problems))
        self.problemLabel.setVisible(bool(problems))
        # The response is of the whole plate, so the Parameters tab's problems stop it too.
        plateProblems = plateConfigurationService.problemsWith(self.configuration)
        inputs = PlateInputs(self.configuration, actuation)
        self.responseBox.request(inputs, problems + plateProblems)
        self.inputsChanged.emit(inputs, problems + plateProblems)

    def currentInputs(self) -> tuple[PlateInputs, list[str]]:
        """The plate and its actuation as the tabs hold them, and their problems."""
        actuation = self.actuation()
        problems = (plateActuationService.problemsWith(actuation)
                    + plateConfigurationService.problemsWith(self.configuration))
        return PlateInputs(self.configuration, actuation), problems

    def onEdited(self, *_args: object) -> None:
        self.applyActuation(self.actuation())

    def onActuatorToggled(self, _id: int, checked: bool) -> None:
        if checked:  # the button turned off says nothing new
            self.applyActuation(self.actuation())

    def onRestoreClicked(self) -> None:
        actuation = PlateActuation()
        self.showActuation(actuation)
        self.applyActuation(actuation)
        self.reportStatus("Plate actuation set to the default values.")

    def applyActuation(self, actuation: PlateActuation) -> None:
        """Keep it, and say what is wrong with it if anything."""
        plateActuationService.saveActuation(actuation)
        self.showState(actuation)
