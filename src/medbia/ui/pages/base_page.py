# ui/pages/base_page.py

from PySide6.QtWidgets import QVBoxLayout, QWidget


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

class BasePage(QWidget):

    def __init__(self) -> None:
        super().__init__()

        self.layout: QVBoxLayout = QVBoxLayout(self)


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
