"""The Volume Displacement Output tab under Beam > Sensing.

What a sensor shaped to measure the beam's volume displacement puts out.
Nothing has been added yet, so the page says so instead of showing an empty
tab; its content goes in __init__, as README.md describes.
"""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

from activeControlBeamPlate.ui.widgets.tabbedView import TabbedView


class BeamVolumeDisplacementView(TabbedView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(
            emptyText="No beam volume displacement output has been added yet.", parent=parent
        )
