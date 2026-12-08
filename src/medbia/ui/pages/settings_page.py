# ui/pages/settings_page.py

from PySide6.QtWidgets import QLabel, QVBoxLayout

from medbia.ui.pages.base_page import BasePage


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

class SettingsPage(BasePage):

    def __init__(self) -> None:
        super().__init__()

        title: QLabel = QLabel("Settings\nNot yet implemented\nEnjoy the blank space!")
        self.layout.addWidget(title)


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
