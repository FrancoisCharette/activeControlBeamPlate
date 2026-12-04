"""The Volume Displacement tab under Plate > Sensing.

What the PVDF strips of Figure 6.3 put out, as a measure of the plate's
volume displacement (chapter 6). Nothing is on it yet, so it says so rather
than showing an empty page.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from activeControlBeamPlate.ui.widgets.reportingView import ReportingView

emptyText = "No plate volume displacement sensing has been added yet."


class PlateVolumeDisplacementView(ReportingView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.emptyLabel = QLabel(emptyText)
        self.emptyLabel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.emptyLabel.setWordWrap(True)
        self.emptyLabel.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        layout = QVBoxLayout(self)
        layout.addWidget(self.emptyLabel)
