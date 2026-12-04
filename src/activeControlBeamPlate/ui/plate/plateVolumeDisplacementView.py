"""The Volume Displacement tab under Plate > Sensing: Figure 6.4.

Two PVDF strips, shaped so that together they measure the plate's volume
displacement (chapter 6, Figure 6.3 on the Schematic tab). A popup chooses
the plate - Table 5.3's, clamped, as for Figure 6.4, or the one on
Configuration > Parameters driven as on Actuation - and a group places the
strips and sets their terms and width. Below, the strips' shapes and their
signal beside the plate's volume displacement (PlateVolumeSensorBox).

It is handed the configured plate and its actuation by Sensing (`setInputs`);
for Table 5.3's plate they are not used. What is typed is kept.
"""

from __future__ import annotations

from dataclasses import replace

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from activeControlBeamPlate.models.plateVolumeSensor import PlateVolumeSensor, SensorPlate
from activeControlBeamPlate.services import plateVolumeSensorService
from activeControlBeamPlate.services.plateResponseService import PlateInputs
from activeControlBeamPlate.ui.plate.plateVolumeSensorBox import PlateVolumeSensorBox
from activeControlBeamPlate.ui.widgets.reportingView import ReportingView
from activeControlBeamPlate.ui.widgets.workBox import problemColour

# (field, label, unit, tooltip): positions from the plate's corner, as Figure 6.3.
lengthFields = (
    ("yCentre", "Strip Along x, at y<sub>ct</sub>", " mm",
     "The axis of symmetry of the strip along x, from the plate's edge y = 0."),
    ("xCentre", "Strip Along y, at x<sub>ct</sub>", " mm",
     "The axis of symmetry of the strip along y, from the plate's edge x = 0."),
    ("halfWidth", "Widest Half-Width, μ", " mm",
     "μ<sub>x</sub> = μ<sub>y</sub>: the strips are 2μ wide where |F̂| is 1. The thesis's "
     "were 1 cm (section 6.4); eq. 6.14 wants them narrow beside y<sub>ct</sub> and "
     "x<sub>ct</sub>."),
)
termFields = (
    ("xShapeTerms", "Terms of F̂(x), R", "The powers of x/L<sub>x</sub> in F̂(x), eq. 6.11."),
    ("yShapeTerms", "Terms of F̂(y), S", "The powers of y/L<sub>y</sub> in F̂(y), eq. 6.17."),
)


class PlateVolumeDisplacementView(ReportingView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.sensor = plateVolumeSensorService.loadSensor()
        self.plateInputs: PlateInputs | None = None
        self.plateProblems: list[str] = []
        self.inputs: dict[str, QAbstractSpinBox] = {}

        content = QWidget()
        layout = QVBoxLayout(content)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)
        self.plateBox = QComboBox()
        self.plateBox.setObjectName("sensorPlateBox")
        for index, plate in enumerate(SensorPlate):
            self.plateBox.addItem(plate.label, plate)
            self.plateBox.setItemData(index, plate.help, Qt.ItemDataRole.ToolTipRole)
        form.addRow("Plate", self.plateBox)
        layout.addLayout(form)
        layout.addWidget(self.buildStripGroup())
        self.problemLabel = QLabel()
        self.problemLabel.setWordWrap(True)
        self.problemLabel.setStyleSheet(f"color: {problemColour};")
        layout.addWidget(self.problemLabel)
        layout.addLayout(self.buildButtonRow())
        self.sensorBox = PlateVolumeSensorBox()
        layout.addWidget(self.sensorBox, 1)

        scrollArea = QScrollArea()
        scrollArea.setWidgetResizable(True)
        scrollArea.setFrameShape(QFrame.Shape.NoFrame)
        scrollArea.setWidget(content)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scrollArea)

        self.showSensor(self.sensor)
        self.plateBox.currentIndexChanged.connect(self.onEdited)
        for spinBox in self.inputs.values():
            spinBox.valueChanged.connect(self.onEdited)

    def buildStripGroup(self) -> QGroupBox:
        box = QGroupBox("PVDF Strips")
        form = QFormLayout(box)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)
        for field, label, unit, tip in lengthFields:
            spinBox = QDoubleSpinBox()
            spinBox.setDecimals(1)
            spinBox.setRange(0.0, 1e5)
            spinBox.setSuffix(unit)
            self.addInput(form, field, label, spinBox, tip)
        for field, label, tip in termFields:
            spinBox = QSpinBox()
            spinBox.setRange(0, 99)
            self.addInput(form, field, label, spinBox, tip)
        self.modesLabel = QLabel()
        self.modesLabel.setWordWrap(True)
        form.addRow(self.modesLabel)
        return box

    def addInput(self, form: QFormLayout, field: str, label: str, spinBox: QAbstractSpinBox,
                 tip: str) -> None:
        spinBox.setObjectName(f"{field}Input")
        spinBox.setMinimumWidth(140)
        spinBox.setAlignment(Qt.AlignmentFlag.AlignRight)
        spinBox.setKeyboardTracking(False)  # one change when the typing is done
        spinBox.setToolTip(tip)
        name = QLabel(label)
        name.setBuddy(spinBox)
        name.setToolTip(tip)
        form.addRow(name, spinBox)
        self.inputs[field] = spinBox

    def buildButtonRow(self) -> QHBoxLayout:
        self.restoreButton = QPushButton("Restore Figure 6.4 Values")
        self.restoreButton.setToolTip(
            "Table 5.3's clamped plate, x_ct = 240 mm, y_ct = 180 mm, μ = 10 mm, R = 4, S = 3"
        )
        self.restoreButton.clicked.connect(self.onRestoreClicked)
        row = QHBoxLayout()
        row.addWidget(self.restoreButton)
        row.addStretch()
        return row

    def currentSensor(self) -> PlateVolumeSensor:
        """The strips the inputs now hold."""
        values = {field: spinBox.value() for field, spinBox in self.inputs.items()}
        for field, *_ in termFields:
            values[field] = int(values[field])
        return replace(PlateVolumeSensor(plate=self.plateBox.currentData()), **values)

    def showSensor(self, sensor: PlateVolumeSensor) -> None:
        """Put `sensor` in the inputs without each one counting as a change."""
        widgets = [self.plateBox, *self.inputs.values()]
        for widget in widgets:
            widget.blockSignals(True)
        self.plateBox.setCurrentIndex(list(SensorPlate).index(sensor.plate))
        for field, spinBox in self.inputs.items():
            spinBox.setValue(getattr(sensor, field))
        for widget in widgets:
            widget.blockSignals(False)
        self.sensor = sensor
        self.request()

    def setInputs(self, inputs: PlateInputs, problems: list[str]) -> None:
        """The configured plate, or how it is driven, changed."""
        self.plateInputs, self.plateProblems = inputs, problems
        if self.sensor.plate is SensorPlate.configured:
            self.request()

    def request(self) -> None:
        sensor = self.sensor
        self.modesLabel.setText(
            f"Shaped for the first R + S = {sensor.modeCount} modes of the plate (eq. 6.22).")
        configured = sensor.plate is SensorPlate.configured
        if configured and self.plateInputs is None:
            return  # handed over by Sensing in a moment
        configuration = self.plateInputs.configuration if self.plateInputs else None
        plate = plateVolumeSensorService.plateOf(sensor, configuration)
        problems = plateVolumeSensorService.problemsWith(sensor, plate)
        self.problemLabel.setText("\n".join(problems))
        self.problemLabel.setVisible(bool(problems))
        others = self.plateProblems if configured else []
        self.sensorBox.request(plateVolumeSensorService.SensorInputs(sensor, self.plateInputs),
                               problems + others)

    def onEdited(self, *_args: object) -> None:
        self.applySensor(self.currentSensor())

    def onRestoreClicked(self) -> None:
        sensor = PlateVolumeSensor()
        plateVolumeSensorService.saveSensor(sensor)
        self.showSensor(sensor)
        self.reportStatus("PVDF strips set to Figure 6.4's values.")

    def applySensor(self, sensor: PlateVolumeSensor) -> None:
        """Keep it, and work the graphs out again."""
        plateVolumeSensorService.saveSensor(sensor)
        self.sensor = sensor
        self.request()
