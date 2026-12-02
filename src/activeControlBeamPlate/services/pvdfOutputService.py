"""Two volume displacement sensors on one beam, compared over the band (section 3.3.2).

Figure 3.9 puts two PVDF films, shaped as section 3.2 prescribes, on the same
simply supported beam with its two actuators (Table 3.2, Figure 3.7), the
primary one driven: one film shaped for the beam with its actuators, the
other for the beam alone, which is the shape one would cut not knowing the
actuators change the modes. Their voltages differ most where both are small.

The beam is bent only (pure bending): the film reads w'' alone, as eq. 3.10
writes it; the strain of the axial displacement is section 3.3.3's subject.
The film itself is taken as too thin to change the beam.

A film's voltage is worked out either way the thesis writes it:

- eq. 3.14, the modal sum Σ α̂_n Ŵ_n ∫ (Ψ̂_n'')² dx, with the modal amplitudes
  Ŵ_n of eq. 3.8 - how Figure 3.9 was computed. It holds the modes' strains
  orthogonal (eq. 3.2b), which is exact for a homogeneous beam only, so on
  this one it reads the film shaped for the actuators as the exact volume
  displacement, and pairs the other film's α̂_n with the beam's own modes;
- eq. 3.10, the film's strain times its width integrated along the beam,
  ∫ 2F̂ w'' dx, which needs no such assumption: what the film would read.

Both are scaled to volts by e_zx (L_z^pt + L_z^c) / c_c, c_c being the film's
capacitance, ξ times its area over its thickness.

Figure 3.12 sets a film's signal against the beam's volume displacement,
D = L_y ∫ w dx (eq. 3.9), on Table 3.4's clamped-free beam driven in pure
bending (Figure 3.11). To lay them on one scale, each film's voltage is
divided by its own sensitivity - the volts per m³ it was designed to give,
e_zx (L_z^pt + L_z^c) s / (c_c L_y), s being eq. 3.17's widening - so a perfect
volume displacement sensor's curve lies on D's.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, replace

import numpy as np

from activeControlBeamPlate.models.beamActuation import BeamActuation
from activeControlBeamPlate.models.beamGeometry import BeamGeometry
from activeControlBeamPlate.models.beamMaterials import BeamMaterials
from activeControlBeamPlate.models.beamSupports import BeamSupports
from activeControlBeamPlate.models.pvdfOutput import (
    OutputBeam,
    PvdfOutputChoice,
    SignalMethod,
    Table32,
    Table34,
)
from activeControlBeamPlate.services import beamActuationService, settingsService
from activeControlBeamPlate.services.acpaModel import AcpaModel, Drive, Layer, millimetre
from activeControlBeamPlate.services.beamEndConditions import EndCondition, withCondition
from activeControlBeamPlate.services.beamResponseService import BeamInputs, bandFrequencies
from activeControlBeamPlate.services.shapedSensorService import SensorShape, designShape

logger = logging.getLogger(__name__)
settingsGroup = "beam/pvdfOutput"


@dataclass(frozen=True)
class Film:
    """The PVDF film the sensors are cut from."""

    thickness: float  # m
    ezx: float  # N/(V·m)
    permittivity: float  # F/m
    halfWidth: float | None = None  # m, where widest; half the beam's width when None


@dataclass(frozen=True)
class PvdfOutput:
    frequencies: np.ndarray  # Hz
    # |Δφ^c| in V, for the voltage driving the beam, each way of working it out.
    modalWith: np.ndarray  # the film shaped for the beam with its actuators, eq. 3.14
    modalWithout: np.ndarray  # the film shaped for the beam alone, eq. 3.14
    filmWith: np.ndarray  # the same two, eq. 3.10
    filmWithout: np.ndarray
    volumeDisplacement: np.ndarray  # |D| in m³, eq. 3.9, for the voltage driving the beam
    sensitivityWith: float  # V/m³ each film was designed to give
    sensitivityWithout: float
    seconds: float
    leftOutZero: bool

    def curves(self, method: SignalMethod) -> tuple[np.ndarray, np.ndarray]:
        """(shaped with actuators, shaped without), as `method` works them out."""
        if method is SignalMethod.modal:
            return self.modalWith, self.modalWithout
        return self.filmWith, self.filmWithout

    def readVolumes(self, method: SignalMethod) -> tuple[np.ndarray, np.ndarray]:
        """The volume displacement each film reports, in m³: its voltage over its sensitivity."""
        shapedWith, shapedWithout = self.curves(method)
        return shapedWith / self.sensitivityWith, shapedWithout / self.sensitivityWithout

    def isFinite(self) -> bool:
        return all(np.all(np.isfinite(values)) for values in (
            self.modalWith, self.modalWithout, self.filmWith, self.filmWithout,
            self.volumeDisplacement))


def table32Models(axialTerms: int, transverseTerms: int) -> tuple[AcpaModel, AcpaModel, Film]:
    """Table 3.2's beam with its actuators and without, pinned and on a roller (Figure 3.7)."""
    table = Table32()
    mm = millimetre
    length, width, thickness = table.beamLength * mm, table.width * mm, table.beamThickness * mm
    supports = heldBy(table, EndCondition.pinned, EndCondition.roller)
    offset = (thickness + table.actuatorThickness * mm) / 2
    beam = Layer(-length / 2, length / 2, thickness, 0.0, table.beamDensity,
                 table.beamYoungsModulus)

    def actuator(position: float) -> Layer:
        half = table.actuatorLength / 2
        return Layer((position - half) * mm, (position + half) * mm,
                     table.actuatorThickness * mm, offset, table.actuatorDensity,
                     table.actuatorYoungsModulus)

    primary = actuator(table.primaryPosition)
    drive = Drive(primary.start, primary.end, offset, table.actuatorEzx, 1.0 + 0.0j)
    withActuators = AcpaModel.fromParts(
        length, width, [beam, primary, actuator(table.secondaryPosition)], [drive], supports,
        axialTerms, transverseTerms,
    )
    alone = AcpaModel.fromParts(length, width, [beam], [], supports, axialTerms,
                                transverseTerms)
    film = Film(table.filmThickness * mm, table.filmEzx, table.filmPermittivity)
    return withActuators, alone, film


def table34Models(axialTerms: int, transverseTerms: int) -> tuple[AcpaModel, AcpaModel, Film]:
    """Table 3.4's beam with its actuators and without, clamped at x = -L/2 (Figure 3.11)."""
    table = Table34()
    mm = millimetre
    length, width, thickness = table.beamLength * mm, table.width * mm, table.beamThickness * mm
    supports = heldBy(table, EndCondition.clamped, EndCondition.free)
    offset = (thickness + table.actuatorThickness * mm) / 2
    elements = 2 * table.elementWidth * mm  # side by side on each face
    beam = Layer(-length / 2, length / 2, thickness, 0.0, table.beamDensity,
                 table.beamYoungsModulus)

    def actuator(position: float) -> list[Layer]:
        """Its elements on the upper face and, facing them, on the lower one."""
        half = table.actuatorLength / 2
        return [Layer((position - half) * mm, (position + half) * mm, table.actuatorThickness * mm,
                      side * offset, table.actuatorDensity, table.actuatorYoungsModulus, elements)
                for side in (1, -1)]

    primary = actuator(table.primaryPosition)
    # The faces driven 180° apart: their axial pushes cancel and their bending adds.
    drives = [Drive(layer.start, layer.end, layer.offset, table.actuatorEzx, voltage, elements)
              for layer, voltage in zip(primary, (1.0 + 0.0j, -1.0 + 0.0j), strict=True)]
    withActuators = AcpaModel.fromParts(
        length, width, [beam, *primary, *actuator(table.secondaryPosition)], drives, supports,
        axialTerms, transverseTerms,
    )
    alone = AcpaModel.fromParts(length, width, [beam], [], supports, axialTerms,
                                transverseTerms)
    film = Film(table.filmThickness * mm, table.filmEzx, table.filmPermittivity, width / 4)
    return withActuators, alone, film


def heldBy(table: Table32 | Table34, left: EndCondition, right: EndCondition) -> BeamSupports:
    """The recommended end springs, reckoned for a beam like the table's."""
    geometry = replace(BeamGeometry(), beamLength=table.beamLength, width=table.width,
                       beamThickness=table.beamThickness)
    materials = replace(BeamMaterials(), beamDensity=table.beamDensity,
                        beamYoungsModulus=table.beamYoungsModulus)
    supports = withCondition(BeamSupports(), "left", left, geometry, materials)
    return withCondition(supports, "right", right, geometry, materials)


def configuredModels(inputs: BeamInputs) -> tuple[AcpaModel, AcpaModel, Film]:
    """The beam as the tabs hold it, and the same beam with no actuator or sensor on it."""
    actuation = inputs.actuation
    terms = (actuation.axialTerms, actuation.transverseTerms)
    withActuators = AcpaModel(inputs.geometry, inputs.materials, inputs.supports, actuation,
                              *terms)
    bare = replace(inputs.geometry, actuatorLength=0.0, sensorLength=0.0)
    alone = AcpaModel(bare, inputs.materials, inputs.supports, BeamActuation(), *terms)
    film = Film(inputs.geometry.sensorThickness * millimetre, inputs.materials.sensorEzx,
                inputs.materials.sensorPermittivity)
    return withActuators, alone, film


def computePvdfOutput(beam: OutputBeam, inputs: BeamInputs) -> PvdfOutput:
    """Both films' voltages at every frequency of the band, both ways of working them out."""
    started = time.perf_counter()
    actuation = inputs.actuation
    if beam is OutputBeam.table32:
        actual, alone, film = table32Models(actuation.axialTerms, actuation.transverseTerms)
    elif beam is OutputBeam.table34:
        actual, alone, film = table34Models(actuation.axialTerms, actuation.transverseTerms)
    else:
        actual, alone, film = configuredModels(inputs)
    designedWith = designShape(actual, film.halfWidth)
    designedWithout = designShape(alone, film.halfWidth)
    frequencies = bandFrequencies(actuation)
    leftOutZero = bool(frequencies.size and frequencies[0] <= 0)
    frequencies = frequencies[frequencies > 0]
    bending = actual.coefficients(frequencies)[:, actual.axialTerms:]
    # Eq. 3.8: the modal amplitudes Ŵ_n of the beam's own modes.
    amplitudes = np.linalg.lstsq(designedWith.modes, bending.T, rcond=None)[0].T
    thickness = actual.layers[0].thickness
    modal, integral, sensitivities = [], [], []
    for design in (designedWith, designedWithout):
        volts = film.ezx * (thickness + film.thickness) / capacitance(design, film)
        modal.append(np.abs(volts * modalSum(design, designedWith, amplitudes)))
        integral.append(np.abs(volts * bending @ (design.strainGram @ design.coefficients())))
        sensitivities.append(volts * design.scale / actual.width)
    volume = np.abs(actual.width * bending @ actual.transverseIntegral())  # eq. 3.9
    return PvdfOutput(frequencies, modal[0], modal[1], integral[0], integral[1], volume,
                      sensitivities[0], sensitivities[1], time.perf_counter() - started,
                      leftOutZero)


def capacitance(design: SensorShape, film: Film) -> float:
    """c_c: the film's capacitance, its permittivity times its area over its thickness."""
    return film.permittivity * design.area / film.thickness


def modalSum(design: SensorShape, beamModes: SensorShape, amplitudes: np.ndarray) -> np.ndarray:
    """Eq. 3.14: Σ α̂_n Ŵ_n ∫ (Ψ̂_n'')² dx, the n-th α̂ paired with the beam's n-th mode."""
    count = min(design.weights.size, beamModes.weights.size)
    energies = np.einsum("in,ij,jn->n", beamModes.modes, beamModes.strainGram,
                         beamModes.modes)[:count]
    return amplitudes[:, :count] @ (design.weights[:count] * energies)


def problemsWith(beam: OutputBeam, inputs: BeamInputs, problems: list[str]) -> list[str]:
    """What stops the curves: for the thesis's beams, only the band and terms on Actuation."""
    if beam is OutputBeam.configured:
        return problems
    driven = replace(inputs.actuation, voltageAmplitude=1.0)
    return [problem for problem in beamActuationService.problemsWith(driven, inputs.geometry)
            if "symmetric" not in problem.lower()]


def loadChoice() -> PvdfOutputChoice:
    """The beam and method last shown, with the default for anything missing or unreadable."""
    settings = settingsService.openSettings()
    choice = PvdfOutputChoice()
    for field, kind in (("beam", OutputBeam), ("method", SignalMethod)):
        value = settings.value(f"{settingsGroup}/{field}")
        if value is None:
            continue
        try:
            choice = replace(choice, **{field: kind(str(value))})
        except ValueError:
            logger.warning("Ignoring unknown saved PVDF output %s: %r", field, value)
    return choice


def saveChoice(choice: PvdfOutputChoice) -> None:
    settingsService.writeValues({
        f"{settingsGroup}/beam": choice.beam.value,
        f"{settingsGroup}/method": choice.method.value,
    })
