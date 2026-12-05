"""Tests for the startup splash screen."""

from __future__ import annotations

import time

import pytest
from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import QWidget

import activeControlBeamPlate.main as entry
from activeControlBeamPlate import appConfig
from activeControlBeamPlate.ui import splashScreen


def testTheSplashCarriesTheAppsNameAndIcon(qapp) -> None:
    splash = splashScreen.makeSplash()

    try:
        assert splash is not None
        assert splash.isVisible()
        assert splash.width() == splashScreen.splashWidth
        assert splash.height() == splashScreen.splashHeight
        assert not splash.pixmap.isNull()
    finally:
        splash.close()


def testItCanBeSwitchedOff(qapp, monkeypatch) -> None:
    monkeypatch.setenv(appConfig.noSplashEnvVar, "1")

    assert splashScreen.splashDisabled()
    assert splashScreen.makeSplash() is None


def testWithoutASplashTheHelpersDoNothing(qapp) -> None:
    """main() calls these whether or not there is a splash to call them on."""
    splashScreen.report(None, "Loading...")
    splashScreen.finish(None, None)


def testTheSplashIsTakenDownAsTheWindowAppears(qapp, qtbot) -> None:
    splash = splashScreen.makeSplash()
    window = QWidget()
    qtbot.addWidget(window)
    splashScreen.report(splash, "Building the tabs...")
    assert splash.message == "Building the tabs..."
    window.show()

    splashScreen.finish(splash, window)

    assert not splash.isVisible()


def testTheWindowIsImportedOnlyAfterTheSplashIsUp() -> None:
    """The point of the splash: the wait it covers must come after it."""
    assert not hasattr(entry, "MainWindow")
    constants = entry.main.__code__.co_consts
    assert any("Loading the beam and plate models" in c for c in constants
               if isinstance(c, str))


def testTheSplashIsCheapToPutUp(qapp) -> None:
    """Qt's own QSplashScreen took about a second in 26structuralVibration: too slow."""
    started = time.perf_counter()
    splash = splashScreen.makeSplash()
    elapsed = time.perf_counter() - started

    try:
        assert splash is not None
        assert elapsed < 0.5, f"the splash took {elapsed:.2f} s to appear"
    finally:
        splash.close()


def testTheTitleFitsBesideTheIcon(qapp) -> None:
    """A title wider than its space would be clipped mid-word.

    Measured in the font Windows draws it in, which the offscreen plugin does
    not have, so this skips there and runs under a plain `pytest`."""
    if qapp.platformName() == "offscreen":
        pytest.skip("the offscreen platform does not measure text as Windows does")
    needed = QFontMetrics(splashScreen.titleFont()).horizontalAdvance(appConfig.appName)

    assert needed <= splashScreen.splashWidth - splashScreen.titleLeft - 20
