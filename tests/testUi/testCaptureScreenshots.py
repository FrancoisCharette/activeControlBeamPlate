"""tools/captureScreenshots.py: it finds every tab, and names each one apart.

The capture itself draws on the real platform and works out every graph, so it
is not run here. What can go wrong quietly as the app grows is covered: a tab
the walk misses, two tabs saved over one file, or a tab opened at the wrong
level.
"""

from __future__ import annotations

import importlib.util

from activeControlBeamPlate import appConfig
from activeControlBeamPlate.services.windowStateService import tabPath
from activeControlBeamPlate.ui.mainWindow import MainWindow


def loadTool():
    spec = importlib.util.spec_from_file_location(
        "captureScreenshots", appConfig.projectRoot / "tools" / "captureScreenshots.py"
    )
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool


def testItFindsTabsAtEveryDepthAndOnlyTabsThatHoldAPage(qtbot) -> None:
    mainWindow = MainWindow()
    qtbot.addWidget(mainWindow)
    tabs = loadTool().contentTabs(mainWindow.structureTabs)

    assert ("Beam", "Actuation") in tabs  # a page straight under a structure
    assert ("Beam", "Active Control", "Side View") in tabs  # three levels down
    assert ("Plate", "Sensing", "Volume Displacement") in tabs
    assert ("Beam", "Sensing") not in tabs  # holds more tabs, not a page
    assert ("Plate",) not in tabs


def testEveryTabGetsAFileOfItsOwn(qtbot) -> None:
    mainWindow = MainWindow()
    qtbot.addWidget(mainWindow)
    tool = loadTool()
    names = [tool.fileName(titles) for titles in tool.contentTabs(mainWindow.structureTabs)]

    assert len(names) == len(set(names))


def testFileNamesAreTheTabsPathInCamelCase() -> None:
    tool = loadTool()

    assert tool.fileName(("Beam", "Active Control", "Side View")) == "beamActiveControlSideView"
    assert tool.fileName(("Beam", "Sensing", "Shaped PVDF Sensor")) == "beamSensingShapedPvdfSensor"


def testOpeningATabNamesItAtEveryLevelAboveIt() -> None:
    titles = ("Plate", "Sensing", "Volume Displacement")
    plate = tabPath("", "Plate")

    assert loadTool().openTabsFor(titles) == {
        "": "Plate",
        plate: "Sensing",
        tabPath(plate, "Sensing"): "Volume Displacement",
    }
