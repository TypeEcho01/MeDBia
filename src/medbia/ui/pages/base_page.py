# ui/pages/base_page.py

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QVBoxLayout,
    QWidget,
)

from medbia.ui.theme import Theme


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

class BasePage(QWidget):

    # ==================================================================================================================

    def __init__(self) -> None:
        super().__init__()

        self.layout: QVBoxLayout = QVBoxLayout(self)

    # ==================================================================================================================

    def create_page_header(
        self,
        title: str,
        actions: list[QWidget] | None = None
    ) -> QWidget:

        header: QWidget            = QWidget()
        header_layout: QHBoxLayout = QHBoxLayout(header)

        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(Theme.DIMENSIONS["section_spacing"])

        title_label: QLabel = QLabel(title)

        title_label.setStyleSheet(
            f"""
            font-size: {Theme.DIMENSIONS["page_title_size"]}px;
            font-weight: bold;
            color: {Theme.COLORS["window_text"]};
        """
            )

        header_layout.addWidget(title_label)
        header_layout.addStretch(1)

        if (actions is not None):
            for action in actions:
                header_layout.addWidget(action)

        return header

    # ==================================================================================================================

    def add_page_header(
        self,
        title: str,
        actions: list[QWidget] | None = None
    ) -> QWidget:

        header: QWidget = self.create_page_header(title, actions)

        self.layout.addWidget(header)

        return header

    # ==================================================================================================================

    @staticmethod
    def create_action_button(
        text: str,
        primary: bool = False
    ) -> QPushButton:

        button: QPushButton = QPushButton(text)

        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setStyleSheet(Theme.button_style(primary))

        return button

    # ==================================================================================================================

    @staticmethod
    def create_search_input(
        placeholder: str = "Search..."
    ) -> QLineEdit:

        search_input: QLineEdit = QLineEdit()

        search_input.setPlaceholderText(placeholder)
        search_input.setClearButtonEnabled(True)
        search_input.setStyleSheet(Theme.input_style())

        return search_input

    # ==================================================================================================================

    @staticmethod
    def create_table(
        columns: list[str]
    ) -> QTableWidget:

        table: QTableWidget = QTableWidget(0, len(columns))

        table.setHorizontalHeaderLabels(columns)
        table.setAlternatingRowColors(True)
        table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(
            Theme.DIMENSIONS["table_row_height"]
        )

        table.horizontalHeader().setMinimumHeight(
            Theme.DIMENSIONS["table_header_height"]
        )

        table.setStyleSheet(Theme.table_style())

        return table

    # ==================================================================================================================

    def add_section_spacing(self, spacing: int | None = None) -> None:

        if (spacing is None):
            spacing = Theme.DIMENSIONS["section_spacing"]

        self.layout.addSpacing(spacing)

# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
