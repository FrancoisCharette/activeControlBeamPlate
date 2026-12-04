"""Tests for volume displacement control and the sound it changes (Figures 4.2-4.6, 4.7-4.11)."""

from __future__ import annotations

import numpy as np
import pytest

from activeControlBeamPlate.models.activeControl import ActiveControlChoice, ControlBeam
from activeControlBeamPlate.models.beamActuation import BeamActuation
from activeControlBeamPlate.models.beamGeometry import BeamGeometry
from activeControlBeamPlate.models.beamMaterials import BeamMaterials
from activeControlBeamPlate.models.beamSupports import BeamSupports
from activeControlBeamPlate.services import activeControlService
from activeControlBeamPlate.services.activeControlService import computeActiveControl
from activeControlBeamPlate.services.beamResponseService import BeamInputs
from activeControlBeamPlate.services.radiationService import Air, Radiator
from activeControlBeamPlate.services.thesisBeams import table32Beam


def inputs(**actuation: float) -> BeamInputs:
    return BeamInputs(BeamGeometry(), BeamMaterials(), BeamSupports(), BeamActuation(**actuation))


@pytest.fixture(scope="module")
def simplySupported():
    return computeActiveControl(ControlBeam.table32, inputs())


@pytest.fixture(scope="module")
def clampedFree():
    return computeActiveControl(ControlBeam.table34, inputs(frequencyEnd=1600.0))


def efficienciesAt(control, nondimensional: float) -> np.ndarray:
    return np.array([np.interp(np.log(nondimensional), np.log(control.nondimensional), row)
                     for row in control.modalEfficiencies])


def testTheModalEfficienciesAreThoseOfFigure42(simplySupported) -> None:
    """Read off Figure 4.2, modes 1 to 5, at the left end and the right end of the curves."""
    assert efficienciesAt(simplySupported, 0.17) == pytest.approx(
        [1.6e-4, 1.3e-7, 2.0e-5, 4.5e-8, 6.5e-6], rel=0.15)
    assert efficienciesAt(simplySupported, 8.5) == pytest.approx(
        [0.19, 0.17, 0.09, 0.016, 0.013], rel=0.15)


def testMonopoleModesRiseAsTheSquareOfFrequencyAndDipolesAsTheFourthPower(simplySupported):
    """Section 4.2.2: 6 dB/oct. for the odd modes of the simply supported beam, 12 for the even.

    Over k₀L_x = 0.2 to 1, as Figure 4.2 shows them. The actuators leave the even modes
    a little volume displacement, so far enough down they too end as monopoles.
    """
    low, high = efficienciesAt(simplySupported, 0.2), efficienciesAt(simplySupported, 1.0)

    slopes = np.log(high / low) / np.log(5.0)

    assert slopes == pytest.approx([2, 3.85, 2, 3.75, 2], abs=0.1)


def testThePowerBeforeAndAfterControlIsThatOfFigure43(simplySupported) -> None:
    """In W for 1 V on the primary actuator, read off Figure 4.3 between the peaks."""
    at = [499, 999, 2399]  # 500, 1000 and 2400 Hz

    assert simplySupported.powerBefore[at] == pytest.approx([2e-11, 8e-11, 9e-10], rel=0.2)
    assert simplySupported.powerAfter[at] == pytest.approx([1.5e-11, 1.2e-11, 5e-10], rel=0.25)


def testControlRemovesTheMonopoleResonancesAndRevealsMode4(simplySupported) -> None:
    """The odd modes' peaks go; mode 4 at 1340 Hz, barely excited before, stands out after."""
    before, after = simplySupported.powerBefore, simplySupported.powerAfter

    for peak in (84, 760, 2111):
        assert after[peak] < before[peak] / 100
    assert after[1349] > before[1349] * 30


def testTheSecondaryCancelsTheVolumeDisplacement() -> None:
    """Eq. 4.19 with the film shaped for the beam with its actuators: D = 0 after control."""
    beam = table32Beam()
    primary, secondary = beam.drivenBy(beam.primary, 6, 18), beam.drivenBy(beam.secondary, 6, 18)
    frequencies = np.array([200.0, 1000.0])
    control = computeActiveControl(ControlBeam.table32, inputs(frequencyStart=200.0,
                                                               frequencyEnd=1000.0,
                                                               frequencyStep=800.0))

    bending = (primary.coefficients(frequencies)[:, 6:]
               + control.secondaryVoltage[:, None] * secondary.coefficients(frequencies)[:, 6:])

    assert np.abs(bending @ primary.transverseIntegral()) == pytest.approx(0.0, abs=1e-18)


def testTheClampedFreeModesAreAllMonopolesAsInFigure47(clampedFree) -> None:
    assert efficienciesAt(clampedFree, 0.17) == pytest.approx(
        [2.5e-4, 7.5e-5, 3.2e-5, 1.5e-5, 9e-6], rel=0.15)
    slopes = np.log(efficienciesAt(clampedFree, 0.2) / efficienciesAt(clampedFree, 0.1)) / np.log(2)
    assert slopes == pytest.approx(np.full(5, 2.0), abs=0.1)


def testOnTheClampedFreeBeamControlFailsOnlyNear600Hz(clampedFree) -> None:
    """Figure 4.8: the secondary loses its authority there, and its voltage soars."""
    voltage = np.abs(clampedFree.secondaryVoltage)

    assert 580 < clampedFree.frequencies[np.argmax(voltage)] < 620
    assert clampedFree.powerAfter[99] < clampedFree.powerBefore[99] / 1000  # 100 Hz


def testTheRadiatorsGridHasConverged() -> None:
    """A hemisphere grid four times as fine changes the power by less than a millionth."""
    from activeControlBeamPlate.services import radiationService

    beam = table32Beam()
    model = beam.drivenBy(beam.primary, 6, 18)
    frequencies = np.array([100.0, 1500.0, 3200.0])
    bending = model.coefficients(frequencies)[:, 6:]
    coarse = Radiator(model, 3200.0).power(frequencies, bending)
    points = radiationService.thetaPoints, radiationService.phiPoints
    try:
        radiationService.thetaPoints, radiationService.phiPoints = 48, 64
        fine = Radiator(model, 3200.0).power(frequencies, bending)
    finally:
        radiationService.thetaPoints, radiationService.phiPoints = points

    assert coarse == pytest.approx(fine, rel=1e-6)


def testAtLowFrequencyTheBeamRadiatesAsABaffledMonopole() -> None:
    """k₀L ≪ 1: Π = ρ₀ ω⁴ D² / (4π c₀), D its volume displacement - here a beam moving as one."""
    beam = table32Beam()
    model = beam.alone(6, 18)
    uniform = np.zeros((1, 18))
    uniform[0, 0] = 1.0  # w(x) = 1 m everywhere
    frequency = np.array([1.0])
    air = Air()
    omega = 2 * np.pi * frequency[0]
    volume = model.length * model.width

    power = Radiator(model, 10.0, air).power(frequency, uniform)[0]

    expected = air.density * omega**4 * volume**2 / (4 * np.pi * air.soundSpeed)
    assert power == pytest.approx(expected, rel=1e-4)


def testOnlyTheBandAndTermsAreChecked() -> None:
    assert activeControlService.problemsWith(inputs(voltageAmplitude=0.0)) == []
    assert any("step" in p for p in activeControlService.problemsWith(inputs(frequencyStep=0.0)))


def testTheChoiceIsKept() -> None:
    activeControlService.saveChoice(ActiveControlChoice(ControlBeam.table34))

    assert activeControlService.loadChoice().beam is ControlBeam.table34


def testItStartsOnFigures42And43() -> None:
    assert activeControlService.loadChoice() == ActiveControlChoice(ControlBeam.table32)


def valuesAt(control, values: np.ndarray, frequency: float) -> float:
    return float(values[np.argmin(np.abs(control.frequencies - frequency))])


def testTheRadiationEfficiencyIsThatOfFigure44(simplySupported) -> None:
    """Read off Figure 4.4: control turns the monopole's slope into a dipole's below 250 Hz."""
    before = [valuesAt(simplySupported, simplySupported.efficiencyBefore, f)
              for f in (16, 100, 250, 1000)]
    after = [valuesAt(simplySupported, simplySupported.efficiencyAfter, f)
             for f in (20, 100, 1100)]

    assert before == pytest.approx([4e-5, 1.5e-3, 5e-4, 2e-2], rel=0.2)
    assert after == pytest.approx([1e-8, 8e-6, 3e-3], rel=0.3)
    low = slice(19, 59)  # 20 to 60 Hz
    beforeSlope, afterSlope = (
        np.polyfit(np.log(simplySupported.frequencies[low]), np.log(values[low]), 1)[0]
        for values in (simplySupported.efficiencyBefore, simplySupported.efficiencyAfter))
    assert beforeSlope == pytest.approx(2.0, abs=0.15)  # 6 dB per octave
    assert afterSlope == pytest.approx(4.0, abs=0.15)  # 12 dB per octave


def testTheMeanSquareVelocityIsThatOfFigure45(simplySupported) -> None:
    """In (m/s)² for 1 V on the primary, read off Figure 4.5 between the peaks."""
    before = [valuesAt(simplySupported, simplySupported.velocityBefore, f) for f in (500, 1200)]
    after = [valuesAt(simplySupported, simplySupported.velocityAfter, f) for f in (700, 2000)]

    assert before == pytest.approx([3.5e-9, 1.8e-9], rel=0.2)
    assert after == pytest.approx([1.3e-9, 7e-9], rel=0.2)


def testTheEfficiencyIsThePowerOverThePistonsAtTheSameVelocity(simplySupported) -> None:
    """Eq. 4.14 ties the three graphs on the right and below together."""
    beam = table32Beam()
    area = beam.length * beam.width
    air = Air()

    piston = air.density * air.soundSpeed * area * simplySupported.velocityAfter

    assert simplySupported.efficiencyAfter == pytest.approx(simplySupported.powerAfter / piston)


def testOnTheClampedFreeBeamControlCutsTheEfficiencyAsInFigure49(clampedFree) -> None:
    """Figure 4.9: by two to five decades below 300 Hz; Figure 4.10: the velocity soars at 600."""
    before = [valuesAt(clampedFree, clampedFree.efficiencyBefore, f) for f in (10, 40, 300)]
    after = [valuesAt(clampedFree, clampedFree.efficiencyAfter, f) for f in (100, 300)]

    assert before == pytest.approx([9e-6, 3.5e-4, 5e-3], rel=0.2)
    assert after == pytest.approx([5e-7, 2e-5], rel=0.3)
    assert valuesAt(clampedFree, clampedFree.velocityAfter, 600) > 1e-6


def testTheVolumeDisplacementsAreThoseOfFigure46(simplySupported) -> None:
    """In m³ for 1 V on each actuator alone, read off Figure 4.6 between the peaks."""
    primary = [valuesAt(simplySupported, simplySupported.volumeFromPrimary, f)
               for f in (10, 300, 1600, 2800)]
    secondary = [valuesAt(simplySupported, simplySupported.volumeFromSecondary, f)
                 for f in (10, 400, 2800)]

    assert primary == pytest.approx([2.5e-10, 2e-11, 8.5e-12, 1.5e-12], rel=0.2)
    assert secondary == pytest.approx([3e-10, 3e-11, 4.5e-12], rel=0.2)


def testEachActuatorsVolumeDisplacementDipsWhereFigure46Shows(simplySupported) -> None:
    """The primary's near 400 and 2620 Hz; the secondary's near 3100 Hz, where it loses control."""
    frequencies = simplySupported.frequencies

    def dipBetween(values: np.ndarray, low: float, high: float) -> float:
        inside = (frequencies > low) & (frequencies < high)
        return float(frequencies[inside][np.argmin(values[inside])])

    assert 370 < dipBetween(simplySupported.volumeFromPrimary, 300, 500) < 420
    assert 2600 < dipBetween(simplySupported.volumeFromPrimary, 2400, 2800) < 2680
    assert 3080 < dipBetween(simplySupported.volumeFromSecondary, 3000, 3200) < 3150


def testAfterControlNoVolumeDisplacementIsLeft(simplySupported, clampedFree) -> None:
    """Eq. 4.19 cancels it exactly; Figures 4.6 and 4.11 draw it along the bottom."""
    assert np.all(simplySupported.volumeAfter == 0.0)
    assert np.all(clampedFree.volumeAfter == 0.0)


def testTheClampedFreeVolumeDisplacementsAreThoseOfFigure411(clampedFree) -> None:
    """Within 40 % of Figure 4.11 between the peaks, the secondary's dip near 600 Hz."""
    primary = [valuesAt(clampedFree, clampedFree.volumeFromPrimary, f) for f in (100, 760, 1350)]
    secondary = [valuesAt(clampedFree, clampedFree.volumeFromSecondary, f) for f in (100, 760)]

    assert primary == pytest.approx([8e-11, 4e-11, 1.8e-11], rel=0.4)
    assert secondary == pytest.approx([2e-10, 2e-11], rel=0.4)
    near600 = (clampedFree.frequencies > 550) & (clampedFree.frequencies < 650)
    dip = clampedFree.frequencies[near600][np.argmin(clampedFree.volumeFromSecondary[near600])]
    assert 590 < dip < 615


def testRoundOffIsReportedAsTheZeroItIs() -> None:
    before = np.array([1e-9, 1e-9, 1e-9])
    after = np.array([1e-25, -3e-24j, 1e-12])

    assert list(activeControlService.volumeLeft(after, before)) == [0.0, 0.0, 1e-12]
