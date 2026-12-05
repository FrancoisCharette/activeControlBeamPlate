"""Tests for the plate at one frequency before and after control: Figures 7.16 to 7.31."""

from __future__ import annotations

import numpy as np
import pytest

from activeControlBeamPlate.models.plateActiveControl import ControlPlate
from activeControlBeamPlate.models.plateActuation import PlateActuation
from activeControlBeamPlate.models.plateStructureView import (
    PlateStructureChoice,
    plateExampleAt,
    plateExamples,
)
from activeControlBeamPlate.services import (
    contourLines,
    plateStructureViewService,
    plateVolumeSensorService,
    settingsService,
)
from activeControlBeamPlate.services.paepModel import PaepModel
from activeControlBeamPlate.services.plateActiveControlService import ControlInputs
from activeControlBeamPlate.services.plateConfigurationService import tableConfiguration
from activeControlBeamPlate.services.plateRadiation import PlateRadiator
from activeControlBeamPlate.services.plateResponseService import PlateInputs
from activeControlBeamPlate.services.radiationService import Air

table53 = ControlInputs(ControlPlate.table53, None)


def compute(frequency: float, inputs: ControlInputs = table53):
    return plateStructureViewService.computeStructureView(frequency, inputs)


def testTheExamplesAreSection75sFrequencies() -> None:
    theoretical = [example.frequency for example in plateExamples if example.theoretical]
    measured = [example.frequency for example in plateExamples if example.measured]

    assert theoretical == [125, 140, 165, 246, 275, 322, 375, 419]
    assert measured == [125, 139, 165, 246, 275, 320, 375, 425]
    assert plateExampleAt(ControlPlate.table53, 125.0).label == (
        "Figure 7.16 and measured 7.24, 125 Hz")
    assert plateExampleAt(ControlPlate.table53, 139.0).label == "Measured Figure 7.25, 139 Hz"
    assert plateExampleAt(ControlPlate.configured, 125.0) is None
    assert plateExampleAt(ControlPlate.table53, 130.0) is None


def testFigure716sTable() -> None:
    """125 Hz: -97.9 and -103.4 dB of mean square velocity, -170.6 dB of volume, 24.4 dB less."""
    view = compute(125.0)

    assert view.velocity.before == pytest.approx(-97.9, abs=1.5)
    assert view.velocity.difference == pytest.approx(5.5, abs=1.0)
    assert view.volume.before == pytest.approx(-170.6, abs=1.5)
    assert view.volume.after == float("-inf")
    assert view.pseudoPower.difference == pytest.approx(24.4, abs=1.5)
    assert view.isFinite()


def testFigure718sReductions() -> None:
    """165 Hz: little less vibration (1.5 dB), but 12.6 dB less pseudo-power."""
    view = compute(165.0)

    assert view.velocity.difference == pytest.approx(1.5, abs=1.0)
    assert view.pseudoPower.difference == pytest.approx(12.6, abs=1.5)


def testBelowTheFirstModeThePlateMovesOneWayAndControlSplitsIt() -> None:
    """Figure 7.16: a monopole before control; after, parts move each way."""
    view = compute(125.0)
    before, after = view.displacementBefore, view.displacementAfter

    assert before.shape == (plateStructureViewService.mapRows,
                            plateStructureViewService.mapColumns)
    large = np.abs(before) > 0.05 * np.abs(before).max()
    assert np.all(np.sign(before[large]) == np.sign(before[large][0]))
    assert after.min() < -0.2 * np.abs(after).max() and after.max() > 0.2 * np.abs(after).max()
    assert view.xPositions[[0, -1]] == pytest.approx([0.0, 500.0])
    assert view.yPositions[[0, -1]] == pytest.approx([0.0, 398.0])


def testThePressureSpansTheHalfPlane() -> None:
    view = compute(125.0)

    assert view.angles[[0, -1]] == pytest.approx([-90.0, 90.0])
    assert view.angles.size == plateStructureViewService.angleCount
    # Before control, a monopole: nearly the same level at every angle.
    assert np.ptp(view.pressureBefore) < 1.0
    assert view.pressureAfter.max() < view.pressureBefore.min() - 15


def testTheActuatorsAreOutlinedFromTheCorner() -> None:
    primary, secondary = compute(125.0).actuators

    # Table 5.3: primary at (-90, 100) and secondary at (-60, -50) from the middle.
    assert (primary.name, secondary.name) == ("Primary", "Secondary")
    assert (primary.left + primary.right) / 2 == pytest.approx(250.0 - 90.0)
    assert (primary.bottom + primary.top) / 2 == pytest.approx(199.0 + 100.0)
    assert (secondary.left + secondary.right) / 2 == pytest.approx(250.0 - 60.0)


def testAtLowFrequencyTheNormalPressureIsTheMonopoles() -> None:
    """p = ρ₀ ω² |D| / (2π R) along the normal, the volume displacement's far field."""
    model = PaepModel(plateVolumeSensorService.table53Configuration(), 10, 10)
    coefficients = model.coefficients(np.array([5.0]),
                                      model.force(model.configuration.primaryActuator, 1.0))
    air = Air()

    pressure = PlateRadiator(model, 5.0, air).planePressure(5.0, coefficients[:, 0],
                                                            np.zeros(1), 1.2)

    volume = abs(model.volumeDisplacement(coefficients)[0])
    expected = air.density * (2 * np.pi * 5.0) ** 2 * volume / (2 * np.pi * 1.2)
    assert pressure[0] == pytest.approx(expected, rel=1e-3)


def testAPressureTheSameEverywhereGivesItsOwnLevel() -> None:
    angles = np.radians(np.linspace(-90, 90, 181))
    pressure = np.full(angles.size, 20e-6 * np.sqrt(2) * 10)  # 20 dB SPL

    assert plateStructureViewService.halfPlaneLevel(angles, pressure) == pytest.approx(
        20.0, abs=0.01)


def testTheConfiguredPlateUsesTheTermsOnActuation() -> None:
    inputs = ControlInputs(ControlPlate.configured,
                           PlateInputs(tableConfiguration(), PlateActuation(xTerms=8, yTerms=8)))

    view = compute(200.0, inputs)

    assert view.terms == (8, 8)
    assert view.xPositions[-1] == pytest.approx(480.0)  # Table 5.1's length


def testContourLevelsHaveABandAboutZero() -> None:
    levels = contourLines.contourLevels(np.array([[-2.0, 1.0], [0.5, 0.0]]))

    assert levels[0] == -2.0 and levels[-1] == 2.0
    assert len(levels) % 2 == 0  # an odd number of bands
    middle = len(levels) // 2
    assert levels[middle - 1] == pytest.approx(-levels[middle])


def testContourSegmentsFollowTheCrossing() -> None:
    """A ramp along the columns crosses 1.5 halfway between columns 1 and 2, on every row."""
    values = np.tile(np.arange(4.0), (3, 1))

    segments = contourLines.contourSegments(values, 1.5)

    assert len(segments) == 2  # one per row of cells
    assert segments[:, :, 0] == pytest.approx(np.full((2, 2), 1.5))
    assert contourLines.contourSegments(values, 10.0).shape == (0, 2, 2)


def testTheChoiceIsKept() -> None:
    assert plateStructureViewService.loadChoice() == PlateStructureChoice()
    plateStructureViewService.saveChoice(PlateStructureChoice(ControlPlate.configured, 419.0))

    assert plateStructureViewService.loadChoice() == PlateStructureChoice(
        ControlPlate.configured, 419.0)
    settingsService.writeValues({"plateStructureView/plate": "round",
                                 "plateStructureView/frequency": "loud"})
    assert plateStructureViewService.loadChoice() == PlateStructureChoice()
