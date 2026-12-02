"""The Shaped PVDF Sensor tab under Beam > Sensing > Volume Displacement Output.

The PVDF sensor whose shape makes its output follow the beam's volume
displacement. Nothing has been added yet, so the page says so instead of
showing an empty tab; its content goes in __init__, as README.md describes.
"""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

from activeControlBeamPlate.ui.widgets.tabbedView import TabbedView


class BeamShapedPvdfSensorView(TabbedView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(emptyText="No shaped PVDF sensor has been added yet.", parent=parent)
