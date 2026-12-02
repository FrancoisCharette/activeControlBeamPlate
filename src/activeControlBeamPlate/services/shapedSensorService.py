"""The PVDF sensor shaped to measure the beam's volume displacement (section 3.2).

A PVDF film's voltage is the integral of the strain under it (eq. 3.10). Cut
to a shape F(x) - its half-width at x - it weights the strain as it
integrates: it is a spatial filter. Writing F as a sum of the modes' strains,
F = Σ α_n Ψ̂_n'' (eq. 3.12), the orthogonality of those strains (eq. 3.2b)
lets each α_n be chosen so mode n is sensed in proportion to its volume
displacement (eq. 3.15):

    α_n ∝ -∫ Ψ̂_n dx / ∫ (Ψ̂_n'')² dx.

Eq. 3.16 prints the denominator as ∫ Ψ̂_n'' dx; it is the square, as eq. 3.15
gives it - without, the simply supported beam's sensor is not the parabola of
Figure 3.2. The constants in front of α_n cancel when F is scaled so its widest
point is the beam's half-width (eqs. 3.17-3.18).

Figures 3.3 to 3.6 draw, for the odd modes 1 to 7 of a homogeneous, simply
supported beam, the mode's strain, the filter F̂ and their product - what the
sensor integrates. They draw the strain in the polynomials' own variable
ξ = 2x/L (eq. 3.6), which is (L/2)² times the derivative in x; so does this.

A beam that can move as a rigid body - free at both ends, say - has bending
modes with no volume displacement and rigid motions with no strain: no strain
sensor can measure its volume displacement, and none is worked out.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, replace

import numpy as np

from activeControlBeamPlate.models.beamActuation import BeamActuation
from activeControlBeamPlate.models.beamGeometry import BeamGeometry
from activeControlBeamPlate.models.beamMaterials import BeamMaterials
from activeControlBeamPlate.models.beamSupports import BeamSupports
from activeControlBeamPlate.models.shapedSensor import SensorBeam, ShapedSensorChoice
from activeControlBeamPlate.services import settingsService
from activeControlBeamPlate.services.acpaModel import AcpaModel, millimetre
from activeControlBeamPlate.services.beamEndConditions import EndCondition, withCondition

logger = logging.getLogger(__name__)
settingsGroup = "beam/shapedSensor"
# Points along the beam the curves are drawn with.
pointCount = 301


class ShapedSensorError(ValueError):
    """The sensor cannot be worked out for this beam; the message says why."""


@dataclass(frozen=True)
class ShapedSensor:
    position: np.ndarray  # mm along the beam, from -L/2 to L/2
    shape: np.ndarray  # F̂(x) in m: the sensor's half-width, signed (eq. 3.18)
    frequencies: np.ndarray  # Hz, of the bending modes, ascending
    strains: np.ndarray  # d²Ψ̂_n/dξ² along the beam, one row per mode
    reliableModes: int  # how many of the modes the polynomials describe well

    def oddModes(self) -> list[int]:
        """The odd modes, counted from 1, that can be shown."""
        return list(range(1, self.reliableModes + 1, 2))

    def strainOf(self, mode: int) -> np.ndarray:
        return self.strains[mode - 1]

    def filteredStrainOf(self, mode: int) -> np.ndarray:
        """The strain as the sensor weights it, before integrating: Figures 3.3-3.6's last."""
        return self.strainOf(mode) * self.shape


def sensorBeam(
    choice: SensorBeam, geometry: BeamGeometry, materials: BeamMaterials,
    supports: BeamSupports,
) -> tuple[BeamGeometry, BeamSupports]:
    """The beam to shape the sensor for: as configured, or alone and simply supported."""
    if choice is SensorBeam.configured:
        return geometry, supports
    bare = replace(geometry, actuatorLength=0.0, sensorLength=0.0)
    for end in ("left", "right"):
        # Held transversely, free axially and in rotation: the thesis's simply supported end.
        supports = withCondition(supports, end, EndCondition.roller, bare, materials)
    return bare, supports


@dataclass(frozen=True)
class SensorShape:
    """A volume displacement sensor designed for one beam: its α̂_n and the modes behind them."""

    frequencies: np.ndarray  # Hz, of the beam's bending modes
    modes: np.ndarray  # B̂_{q,n}: one column per mode (eq. 3.6)
    weights: np.ndarray  # α̂_n, scaled so the film is as wide as the beam (eq. 3.17)
    strainGram: np.ndarray  # ∫ of each pair of trial functions' second derivatives in x
    area: float  # m², the film's: ∫ 2|F̂| dx
    # m⁴: what eq. 3.17 multiplied eq. 3.16's α_n by (constants left out) to widen the film.
    scale: float

    def coefficients(self) -> np.ndarray:
        """F̂(x) as a sum of the trial functions' second derivatives in x (eq. 3.18)."""
        return self.modes @ self.weights


def designShape(model: AcpaModel, halfWidth: float | None = None) -> SensorShape:
    """Eqs. 3.15-3.18 for this beam's modes; ShapedSensorError if it has none to design for.

    The film is widened until its widest point is `halfWidth` either side of the
    centre line - half the beam's width unless said otherwise (eq. 3.17).
    """
    frequencies, modes, rigid = model.transverseModes()
    if rigid:
        raise ShapedSensorError(
            f"The beam can move as a rigid body ({rigid} way{'s' if rigid > 1 else ''}), "
            "which no strain sensor feels, so no shape makes one measure its volume "
            "displacement. Hold it at its ends on Configuration > Parameters - Figure 3.2's "
            "beams are simply supported, clamped or guided - or choose another beam above."
        )
    half = model.length / 2
    strainGram = model.integrate(lambda at: model.transverse(at, 2),
                                 lambda at: model.transverse(at, 2), -half, half)
    volumes = model.transverseIntegral() @ modes
    weights = -volumes / np.einsum("in,ij,jn->n", modes, strainGram, modes)  # eq. 3.15
    x = np.linspace(-half, half, 2001)
    shape = (modes @ weights) @ model.transverse(x, 2)
    widest = float(np.max(np.abs(shape))) if shape.size else 0.0
    if not np.isfinite(widest) or widest == 0.0:
        raise ShapedSensorError(
            "None of this beam's modes has a volume displacement, so there is no shape "
            "to give the sensor."
        )
    scale = (model.width / 2 if halfWidth is None else halfWidth) / widest  # eq. 3.17
    area = float(np.trapezoid(2 * np.abs(shape * scale), x))
    return SensorShape(frequencies, modes, weights * scale, strainGram, area, scale)


def computeShapedSensor(
    geometry: BeamGeometry, materials: BeamMaterials, supports: BeamSupports,
    axialTerms: int, transverseTerms: int,
) -> ShapedSensor:
    """The volume displacement sensor's shape, and each bending mode's strain along the beam."""
    model = AcpaModel(geometry, materials, supports, BeamActuation(), axialTerms,
                      transverseTerms)
    design = designShape(model)
    x = np.linspace(-model.length / 2, model.length / 2, pointCount)
    strains = design.modes.T @ model.transverse(x, 2)
    return ShapedSensor(
        position=x / millimetre,
        shape=design.coefficients() @ model.transverse(x, 2),
        frequencies=design.frequencies,
        strains=strains * (model.length / 2) ** 2,
        # Past about half the terms the polynomials' higher modes drift off.
        reliableModes=min(len(design.frequencies), transverseTerms // 2),
    )


def loadChoice() -> ShapedSensorChoice:
    """The beam and mode last shown, with the default for anything missing or unreadable."""
    settings = settingsService.openSettings()
    choice = ShapedSensorChoice()
    name = settings.value(f"{settingsGroup}/beam")
    if name is not None:
        try:
            choice = replace(choice, beam=SensorBeam(str(name)))
        except ValueError:
            logger.warning("Ignoring unknown saved sensor beam: %r", name)
    mode = settings.value(f"{settingsGroup}/mode")
    if mode is not None:
        try:
            choice = replace(choice, mode=max(1, int(mode)))
        except (TypeError, ValueError):
            logger.warning("Ignoring unreadable saved sensor mode: %r", mode)
    return choice


def saveChoice(choice: ShapedSensorChoice) -> None:
    settingsService.writeValues({
        f"{settingsGroup}/beam": choice.beam.value,
        f"{settingsGroup}/mode": choice.mode,
    })
