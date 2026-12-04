"""Tests for Plate > Active Control: Acoustic Radiation and Structure Views."""

from __future__ import annotations

from activeControlBeamPlate.ui.plate.plateAcousticRadiationView import (
    PlateAcousticRadiationView,
)
from activeControlBeamPlate.ui.plate.plateActiveControlView import PlateActiveControlView
from activeControlBeamPlate.ui.plate.plateStructureViewsView import PlateStructureViewsView
from activeControlBeamPlate.ui.plate.plateView import PlateView
from activeControlBeamPlate.ui.widgets.fullWidthTabWidget import FullWidthTabWidget


def testItHasAcousticRadiationThenStructureViews(qtbot) -> None:
    plate = PlateView()
    qtbot.addWidget(plate)
    control = plate.activeControlView

    assert isinstance(control, PlateActiveControlView)
    assert control.pageTitles() == ["Acoustic Radiation", "Structure Views"]
    assert isinstance(control.acousticRadiationView, PlateAcousticRadiationView)
    assert isinstance(control.structureViewsView, PlateStructureViewsView)
    assert control.tabs.currentWidget() is control.acousticRadiationView
    assert isinstance(control.tabs, FullWidthTabWidget)
    assert not control.emptyLabel.isVisibleTo(control)


def testEachTabSaysWhatIsStillToCome(qtbot) -> None:
    plate = PlateView()
    qtbot.addWidget(plate)
    plate.show()
    control = plate.activeControlView
    plate.tabs.setCurrentWidget(control)

    for page, words in ((control.acousticRadiationView, "acoustic radiation"),
                        (control.structureViewsView, "structure views")):
        control.tabs.setCurrentWidget(page)
        assert page.emptyLabel.isVisible()
        assert words in page.emptyLabel.text().lower()


def testTheOpenTabIsPartOfTheWindowsState(qtbot) -> None:
    plate = PlateView()
    qtbot.addWidget(plate)
    control = plate.activeControlView
    control.tabs.setCurrentWidget(control.structureViewsView)
    saved = plate.openTabs()

    reopened = PlateView()
    qtbot.addWidget(reopened)
    reopened.restoreOpenTabs(saved)

    control = reopened.activeControlView
    assert control.tabs.currentWidget() is control.structureViewsView
