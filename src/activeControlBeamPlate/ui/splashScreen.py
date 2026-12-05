"""The splash screen, shown while the main window is imported and built.

Starting the app takes one to two seconds, and little of it is Qt: PySide6
is ready after about 0.2 s, while importing the main window (QtCharts, numpy
and every tab's module) takes 0.3 s, building its tabs 0.6 s and painting
them 0.3 s more - longer from a cold disk. So Qt is up and able to draw long
before there is anything to show, which is the gap a splash screen is for.

That only works if the main window is imported *after* the splash is on
screen - see `activeControlBeamPlate.main.main`. Importing it at module scope
spends the whole wait before `main` runs, and leaves nothing to show it with.

The splash is a frameless window of our own rather than Qt's QSplashScreen,
as in the 26structuralVibration app, where QSplashScreen was measured to take
about a second to appear and this 0.02 s. A splash that costs a second of the
wait it exists to cover is worse than none.

Set the environment variable named by `appConfig.noSplashEnvVar` to 1 to
skip it; screenshot tooling and anyone who finds it irritating can then start
straight into the window.
"""

from __future__ import annotations

import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QIcon, QLinearGradient, QPainter, QPaintEvent, QPixmap
from PySide6.QtWidgets import QApplication, QWidget

from activeControlBeamPlate import appConfig

# The icon's tile (tools/makeIcons.py), so the two are recognisably one thing.
backgroundTop = QColor("#1F7A99")
backgroundBottom = QColor("#0B3550")
titleColour = QColor("#FFFFFF")
subtleColour = QColor("#B9DCE8")

splashWidth, splashHeight = 540, 240
artworkSize = 112
cornerRadius = 16
titleLeft = 28 + artworkSize + 24


def splashDisabled() -> bool:
    return os.environ.get(appConfig.noSplashEnvVar, "") == "1"


def titleFont() -> QFont:
    font = QFont()
    font.setPointSize(18)
    font.setWeight(QFont.Weight.Bold)
    return font


def artwork() -> QPixmap:
    """Drawn rather than loaded, so it needs no file beyond the icon."""
    pixmap = QPixmap(splashWidth, splashHeight)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    background = QLinearGradient(0, 0, 0, splashHeight)
    background.setColorAt(0.0, backgroundTop)
    background.setColorAt(1.0, backgroundBottom)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(background)
    painter.drawRoundedRect(0, 0, splashWidth, splashHeight, cornerRadius, cornerRadius)

    if appConfig.iconFile.is_file():
        # QIcon, not QPixmap: a .ico holds several sizes and QPixmap picks a
        # small one, which then has to be scaled *up*. QIcon.pixmap chooses the
        # best entry and scales down.
        icon = QIcon(str(appConfig.iconFile)).pixmap(artworkSize, artworkSize)
        if not icon.isNull():
            painter.drawPixmap(28, (splashHeight - icon.height()) // 2 - 16, icon)

    painter.setPen(titleColour)
    painter.setFont(titleFont())
    painter.drawText(titleLeft, 112, appConfig.appName)

    painter.setPen(subtleColour)
    font = QFont()
    font.setPointSize(9)
    painter.setFont(font)
    painter.drawText(titleLeft, 140, f"Version {appConfig.appVersion}")
    painter.drawText(titleLeft, 158, appConfig.copyrightHolder)
    painter.end()
    return pixmap


class SplashWindow(QWidget):
    """The artwork, centred on screen, with a line of progress along the bottom."""

    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            # Not decoration alone: this flag is also what makes the window
            # cheap to put up, and keeps it off the taskbar.
            | Qt.WindowType.SplashScreen,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setObjectName("splashWindow")
        self.pixmap = artwork()
        self.message = ""
        self.resize(splashWidth, splashHeight)
        self.centreOnScreen()

    def centreOnScreen(self) -> None:
        screen = QApplication.primaryScreen()
        if screen is not None:
            self.move(screen.availableGeometry().center() - self.rect().center())

    def showMessage(self, message: str) -> None:
        self.message = message
        self.update()

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self.pixmap)
        if self.message:
            painter.setPen(subtleColour)
            font = painter.font()
            font.setPointSize(9)
            painter.setFont(font)
            painter.drawText(28, splashHeight - 22, self.message)
        painter.end()


def makeSplash() -> SplashWindow | None:
    """The splash, already shown, or None if it is switched off."""
    if splashDisabled():
        return None
    splash = SplashWindow()
    splash.show()
    QApplication.processEvents()  # painted now, not after the imports that follow
    return splash


def report(splash: SplashWindow | None, message: str) -> None:
    """Say what is happening, and let Qt actually paint it."""
    if splash is None:
        return
    splash.showMessage(message)
    QApplication.processEvents()


def finish(splash: SplashWindow | None, window: QWidget | None) -> None:
    """Take the splash down as the window appears, not a moment before."""
    if splash is not None:
        splash.close()
        splash.deleteLater()
        if window is not None:
            window.raise_()
            window.activateWindow()
