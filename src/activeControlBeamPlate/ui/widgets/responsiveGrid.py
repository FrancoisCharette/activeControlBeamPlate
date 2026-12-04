"""Widgets in reading order, two columns side by side when there is room, else one.

Graphs too narrow to read in half a window go one above another; given the
width, two by two. A last widget alone on its row spans both columns. The
grid follows its own width, so it changes as the window is resized.
"""

from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import QGridLayout, QWidget

# The width, in pixels, from which the widgets go two by two.
twoColumnWidth = 1100


class ResponsiveGrid(QWidget):
    def __init__(self, widgets: Sequence[QWidget], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.widgets = tuple(widgets)
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.columns = 0
        self.arrange(1)

    def arrange(self, columns: int) -> None:
        """The widgets in order, in `columns` columns (1 or 2)."""
        if columns == self.columns:
            return
        self.columns = columns
        for index, widget in enumerate(self.widgets):
            self.grid.removeWidget(widget)
            alone = index == len(self.widgets) - 1 and index % columns == 0
            self.grid.addWidget(widget, index // columns, index % columns,
                                1, columns if alone else 1)
        rows = -(-len(self.widgets) // columns)
        for row in range(len(self.widgets)):
            self.grid.setRowStretch(row, 1 if row < rows else 0)
        for column in (0, 1):
            self.grid.setColumnStretch(column, 1 if column < columns else 0)

    def places(self) -> list[tuple[int, int, int]]:
        """Row, column and columns spanned of each widget, in order."""
        return [tuple(self.grid.getItemPosition(self.grid.indexOf(widget))[i] for i in (0, 1, 3))
                for widget in self.widgets]

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self.arrange(2 if event.size().width() >= twoColumnWidth else 1)
