"""Tests for the tabs under Beam and Plate: Configuration (Parameters, Schematic),
Actuation, Sensing and Active Control."""

from __future__ import annotations

import pytest
from PySide6.QtWidgets import QTabWidget

from activeControlBeamPlate.ui.beam.beamActiveControlView import BeamActiveControlView
from activeControlBeamPlate.ui.beam.beamActuationView import BeamActuationView
from activeControlBeamPlate.ui.beam.beamConfigurationView import BeamConfigurationView
from activeControlBeamPlate.ui.beam.beamParametersView import BeamParametersView
from activeControlBeamPlate.ui.beam.beamSchematicView import BeamSchematicView
from activeControlBeamPlate.ui.beam.beamSensingView import BeamSensingView
from activeControlBeamPlate.ui.beam.beamView import BeamView
from activeControlBeamPlate.ui.plate.plateActiveControlView import PlateActiveControlView
from activeControlBeamPlate.ui.plate.plateActuationView import PlateActuationView
from activeControlBeamPlate.ui.plate.plateConfigurationView import PlateConfigurationView
from activeControlBeamPlate.ui.plate.plateParametersView import PlateParametersView
from activeControlBeamPlate.ui.plate.plateSchematicView import PlateSchematicView
from activeControlBeamPlate.ui.plate.plateSensingView import PlateSensingView
from activeControlBeamPlate.ui.plate.plateView import PlateView
from activeControlBeamPlate.ui.widgets.fullWidthTabWidget import FullWidthTabWidget
from activeControlBeamPlate.ui.widgets.reportingView import ReportingView
from activeControlBeamPlate.ui.widgets.tabbedView import TabbedView

structures = [
    pytest.param(
        BeamView, "beam",
        (BeamConfigurationView, BeamActuationView, BeamSensingView, BeamActiveControlView),
        id="beam",
    ),
    pytest.param(
        PlateView, "plate",
        (PlateConfigurationView, PlateActuationView, PlateSensingView, PlateActiveControlView),
        id="plate",
    ),
]


@pytest.mark.parametrize(("viewClass", "name", "pageClasses"), structures)
def testItHasConfigurationActuationSensingAndActiveControlInThatOrder(
    qtbot, viewClass, name: str, pageClasses
) -> None:
    view = viewClass()
    qtbot.addWidget(view)

    pages = [view.configurationView, view.actuationView, view.sensingView,
             view.activeControlView]
    titles = ["Configuration", "Actuation", "Sensing", "Active Control"]
    assert view.pageTitles() == titles
    assert [view.tabs.widget(index) for index in range(len(pages))] == pages
    assert [type(page) for page in pages] == list(pageClasses)
    assert view.tabs.currentWidget() is view.configurationView


@pytest.mark.parametrize(("viewClass", "name", "pageClasses"), structures)
def testItsTabControlIsHighlighted(qtbot, viewClass, name: str, pageClasses) -> None:
    view = viewClass()
    qtbot.addWidget(view)

    assert isinstance(view.tabs, FullWidthTabWidget)
    assert all(isinstance(control, FullWidthTabWidget)
               for control in view.findChildren(QTabWidget))


@pytest.mark.parametrize(("viewClass", "name", "pageClasses"), structures)
def testThePagesStillToComeSayTheyAreEmptyAndCanTakeChildTabs(
    qtbot, viewClass, name: str, pageClasses
) -> None:
    """Plate > Active Control's two tabs - the others have their own tests."""
    view = viewClass()
    qtbot.addWidget(view)
    view.show()

    control = view.activeControlView
    pending = [] if viewClass is BeamView else [control.acousticRadiationView,
                                                control.structureViewsView]
    view.tabs.setCurrentWidget(control)
    for page in pending:
        control.tabs.setCurrentWidget(page)
        assert isinstance(page, TabbedView)
        assert page.pageTitles() == []
        assert page.emptyLabel.isVisible()
        assert name in page.emptyLabel.text().lower()


@pytest.mark.parametrize(("viewClass", "name", "pageClasses"), structures)
def testReportsFromASecondLevelTabReachTheStructure(
    qtbot, viewClass, name: str, pageClasses
) -> None:
    view = viewClass()
    qtbot.addWidget(view)
    page = ReportingView()
    view.configurationView.addPage("Sensor", page)
    messages: list[str] = []
    view.statusMessage.connect(messages.append)

    page.reportStatus("Reading sensors...")

    assert messages == ["Reading sensors..."]


configurations = [
    pytest.param(BeamView, "beam", (BeamParametersView, BeamSchematicView), id="beam"),
    pytest.param(PlateView, "plate", (PlateParametersView, PlateSchematicView), id="plate"),
]


@pytest.mark.parametrize(("viewClass", "name", "pageClasses"), configurations)
def testConfigurationHasParametersThenSchematic(qtbot, viewClass, name: str, pageClasses) -> None:
    view = viewClass()
    qtbot.addWidget(view)
    configuration = view.configurationView

    # Parameters first: it is where the work is; the figure is for reference.
    assert configuration.pageTitles() == ["Parameters", "Schematic"]
    pages = [configuration.parametersView, configuration.schematicView]
    assert [configuration.tabs.widget(index) for index in range(2)] == pages
    assert [type(page) for page in pages] == list(pageClasses)
    assert configuration.tabs.currentWidget() is configuration.parametersView
    assert isinstance(configuration.tabs, FullWidthTabWidget)
    assert configuration.tabs.styleSheet() == view.tabs.styleSheet()
