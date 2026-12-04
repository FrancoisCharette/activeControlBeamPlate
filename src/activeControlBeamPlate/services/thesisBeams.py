"""The beams of the thesis's chapters 3 and 4, layer by layer, with both their actuators.

Table 3.2's simply supported beam (Figure 3.7) and Table 3.4's clamped-free one
(Figure 3.11) each carry a primary actuator, which excites the beam, and a
secondary one, which controls it (chapter 4); the PVDF film they are measured
with is too thin to change them. Each beam can be built driven by either
actuator, at 1 V, or with neither and no actuators at all - the beam alone.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from activeControlBeamPlate.models.beamGeometry import BeamGeometry
from activeControlBeamPlate.models.beamMaterials import BeamMaterials
from activeControlBeamPlate.models.beamSupports import BeamSupports
from activeControlBeamPlate.models.pvdfOutput import Table32, Table34
from activeControlBeamPlate.services.acpaModel import AcpaModel, Drive, Layer, millimetre
from activeControlBeamPlate.services.beamEndConditions import EndCondition, withCondition


@dataclass(frozen=True)
class Film:
    """The PVDF film the sensors are cut from."""

    thickness: float  # m
    ezx: float  # N/(V·m)
    permittivity: float  # F/m
    halfWidth: float | None = None  # m, where widest; half the beam's width when None


@dataclass(frozen=True)
class ThesisBeam:
    length: float  # m
    width: float  # m
    layers: tuple[Layer, ...]  # the beam first, then the actuators' elements
    primary: tuple[Drive, ...]  # the excitation, at 1 V
    secondary: tuple[Drive, ...]  # the control, at 1 V
    supports: BeamSupports
    film: Film

    def drivenBy(self, drives: tuple[Drive, ...], axialTerms: int,
                 transverseTerms: int) -> AcpaModel:
        """The beam with its actuators, `drives` the ones with a voltage on them."""
        return AcpaModel.fromParts(self.length, self.width, list(self.layers), list(drives),
                                   self.supports, axialTerms, transverseTerms)

    def alone(self, axialTerms: int, transverseTerms: int) -> AcpaModel:
        """The same beam with no actuators on it."""
        return AcpaModel.fromParts(self.length, self.width, [self.layers[0]], [],
                                   self.supports, axialTerms, transverseTerms)


def table32Beam() -> ThesisBeam:
    """Table 3.2: pinned at x = -L/2, on a roller at L/2, two actuators on top (Figure 3.7)."""
    table = Table32()
    mm = millimetre
    length, width, thickness = table.beamLength * mm, table.width * mm, table.beamThickness * mm
    offset = (thickness + table.actuatorThickness * mm) / 2
    half = table.actuatorLength / 2

    def actuator(position: float) -> Layer:
        return Layer((position - half) * mm, (position + half) * mm,
                     table.actuatorThickness * mm, offset, table.actuatorDensity,
                     table.actuatorYoungsModulus)

    def drive(layer: Layer) -> tuple[Drive, ...]:
        return (Drive(layer.start, layer.end, offset, table.actuatorEzx, 1.0 + 0.0j),)

    primary, secondary = actuator(table.primaryPosition), actuator(table.secondaryPosition)
    beam = Layer(-length / 2, length / 2, thickness, 0.0, table.beamDensity,
                 table.beamYoungsModulus)
    return ThesisBeam(
        length, width, (beam, primary, secondary), drive(primary), drive(secondary),
        heldBy(table, EndCondition.pinned, EndCondition.roller),
        Film(table.filmThickness * mm, table.filmEzx, table.filmPermittivity),
    )


def table34Beam() -> ThesisBeam:
    """Table 3.4: clamped at x = -L/2, actuators on both faces driven 180° apart (Figure 3.11)."""
    table = Table34()
    mm = millimetre
    length, width, thickness = table.beamLength * mm, table.width * mm, table.beamThickness * mm
    offset = (thickness + table.actuatorThickness * mm) / 2
    elements = 2 * table.elementWidth * mm  # side by side on each face
    half = table.actuatorLength / 2

    def actuator(position: float) -> tuple[Layer, ...]:
        """Its elements on the upper face and, facing them, on the lower one."""
        return tuple(
            Layer((position - half) * mm, (position + half) * mm, table.actuatorThickness * mm,
                  side * offset, table.actuatorDensity, table.actuatorYoungsModulus, elements)
            for side in (1, -1)
        )

    def drive(layers: tuple[Layer, ...]) -> tuple[Drive, ...]:
        # The faces 180° apart: their axial pushes cancel and their bending adds.
        return tuple(Drive(layer.start, layer.end, layer.offset, table.actuatorEzx, voltage,
                           elements)
                     for layer, voltage in zip(layers, (1.0 + 0.0j, -1.0 + 0.0j), strict=True))

    primary, secondary = actuator(table.primaryPosition), actuator(table.secondaryPosition)
    beam = Layer(-length / 2, length / 2, thickness, 0.0, table.beamDensity,
                 table.beamYoungsModulus)
    return ThesisBeam(
        length, width, (beam, *primary, *secondary), drive(primary), drive(secondary),
        heldBy(table, EndCondition.clamped, EndCondition.free),
        # A quarter of the beam wide, to leave the actuators room (Figure 3.11).
        Film(table.filmThickness * mm, table.filmEzx, table.filmPermittivity, width / 4),
    )


def heldBy(table: Table32 | Table34, left: EndCondition, right: EndCondition) -> BeamSupports:
    """The recommended end springs, reckoned for a beam like the table's."""
    geometry = replace(BeamGeometry(), beamLength=table.beamLength, width=table.width,
                       beamThickness=table.beamThickness)
    materials = replace(BeamMaterials(), beamDensity=table.beamDensity,
                        beamYoungsModulus=table.beamYoungsModulus)
    supports = withCondition(BeamSupports(), "left", left, geometry, materials)
    return withCondition(supports, "right", right, geometry, materials)
