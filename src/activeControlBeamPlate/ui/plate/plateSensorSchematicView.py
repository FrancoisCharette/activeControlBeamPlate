"""The Schematic tab under Plate > Sensing: Figure 6.3 of the thesis.

The figure is the plate's two PVDF strips, shaped to measure its volume
displacement (chapter 6): one along x, centred on y = y_ct, and one along y,
centred on x = x_ct, each as wide as 2μ times its shape F̂. It is here so the
symbols of the strips' equations (6.11 to 6.17) can be looked up beside the
tab that uses them; a key under the caption says what each stands for. How
the figure is shown is in FigureView.
"""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

from activeControlBeamPlate import appConfig
from activeControlBeamPlate.ui.widgets.figureView import FigureView

caption = "Figure 6.3: Typical configuration of the PVDF strips"
symbolKey = (
    "x, y: from the plate's corner, along its length L<sub>x</sub> and its width L<sub>y</sub>"
    "<br>y<sub>ct</sub>, x<sub>ct</sub>: the axis of symmetry of the strip along x, and of the"
    " strip along y"
    "<br>2μ<sub>x</sub>, 2μ<sub>y</sub>: the widest each strip may be"
    "<br>F̂(x), F̂(y): each strip's shape, between −1 and 1 - the strip along x is"
    " 2μ<sub>x</sub>F̂(x) wide at x (eq. 6.11), the strip along y 2μ<sub>y</sub>F̂(y) at y"
    " (eq. 6.17)"
)
# The figure is the original drawing, so its labels are in French.
labelKey = "Plaque: plate  ·  Bandes de film PVDF: PVDF film strips"


class PlateSensorSchematicView(FigureView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(appConfig.plateSensorSchematicImage, caption, labelKey, parent,
                         symbolKey=symbolKey)
