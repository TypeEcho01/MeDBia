
# ui/pages/creators_page.py

from sqlalchemy import Engine

from PySide6.QtCore import Qt, Signal, QPoint
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QHeaderView,
    QInputDialog,
    QMessageBox,
    QMenu
)

from medbia.ui.pages.base_page import BasePage
from medbia.services.creator_service import (
    CreatorRecord,
    add_creator,
    get_creators,
    update_creator,
    delete_creator
)


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

class SortableTableWidgetItem(QTableWidgetItem):

    def __lt__(self, other: QTableWidgetItem) -> bool:
        self_value = self.data(Qt.ItemDataRole.UserRole + 1)
        other_value = other.data(Qt.ItemDataRole.UserRole + 1)

        return self_value < other_value


class CreatorsPage(BasePage):

    creator_updated: Signal = Signal()

    def __init__(self, engine: Engine) -> None:
        super().__init__()

        self.engine: Engine = engine

        # --------------------------------

        header_layout: QHBoxLayout = QHBoxLayout()

        title: QLabel = QLabel("Creators")
        title.setStyleSheet("font-size: 24px; font-weight: bold;")

        self.add_button: QPushButton = QPushButton("Add Creator")
        self.add_button.clicked.connect(self.open_add_creator_dialog)

        self.edit_button: QPushButton = QPushButton("Edit Creator")
        self.edit_button.clicked.connect(self.open_edit_creator_dialog)

        self.delete_button: QPushButton = QPushButton("Delete Creator")
        self.delete_button.clicked.connect(self.open_delete_creator_dialog)

        header_layout.addWidget(title)

        header_layout.addStretch()

        header_layout.addWidget(self.delete_button)
        header_layout.addWidget(self.edit_button)
        header_layout.addWidget(self.add_button)

        self.layout.addLayout(header_layout)

        # --------------------------------

        self.search_input: QLineEdit = QLineEdit()
        self.search_input.setPlaceholderText("Search creators...")
        self.search_input.textChanged.connect(self.filter_creators)

        self.layout.addWidget(self.search_input)

        # --------------------------------

        self.creator_table: QTableWidget = QTableWidget()

        self.creator_table.setColumnCount(2)
        self.creator_table.setHorizontalHeaderLabels([
            "Name",
            "Description",
        ])

        self.creator_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        self.creator_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        self.creator_table.setSelectionMode(
            QTableWidget.SelectionMode.SingleSelection
        )

        self.creator_table.verticalHeader().setVisible(False)

        header: QHeaderView = self.creator_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)

        self.creator_table.verticalHeader().setDefaultSectionSize(36)
        self.creator_table.setSortingEnabled(True)
        self.creator_table.sortItems(0, Qt.SortOrder.AscendingOrder)

        self.creator_table.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )

        self.creator_table.customContextMenuRequested.connect(
            self.open_creator_context_menu
        )

        header.setMinimumHeight(36)
        header.setDefaultAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )

        self.layout.addWidget(self.creator_table)

        self.creator_records: list[CreatorRecord] = []

        self.load_creators()

    # --------------------------------

    def load_creators(self) -> None:
        self.creator_records = get_creators(self.engine)
        self.display_creators(self.creator_records)

    # --------------------------------

    def display_creators(self, creators: list[CreatorRecord]) -> None:
        self.creator_table.setSortingEnabled(False)
        self.creator_table.setRowCount(len(creators))

        for row_index, creator in enumerate(creators):
            values: list[str] = [
                creator["name"],
                creator["description"],
            ]

            for column_index, value in enumerate(values):
                item: SortableTableWidgetItem = SortableTableWidgetItem(value)
                sort_value: str = value.casefold()
                item.setData(Qt.ItemDataRole.UserRole + 1, sort_value)
                self.creator_table.setItem(row_index, column_index, item)

                if (column_index == 0):
                    item.setData(
                        Qt.ItemDataRole.UserRole,
                        creator["creator_id"],
                    )

        self.creator_table.setSortingEnabled(True)
        self.creator_table.sortItems(0, Qt.SortOrder.AscendingOrder)
    # --------------------------------

    def filter_creators(self) -> None:
        search_text: str = self.search_input.text().strip().casefold()

        filtered_creators: list[CreatorRecord] = [
            creator
            for creator in self.creator_records
            if (
                    (search_text in creator["name"].casefold())
                    or (search_text in creator["description"].casefold())
            )
        ]

        self.display_creators(filtered_creators)

    # --------------------------------

    def open_add_creator_dialog(self) -> None:
        name: str
        accepted: bool

        name, accepted = QInputDialog.getText(
            self,
            "Add Creator",
            "Creator Name:",
        )

        if (not accepted):
            return

        name = name.strip()

        if (not name):
            QMessageBox.warning(
                self,
                "Missing Name",
                "Please enter a creator name.",
            )
            return

        description: str
        accepted: bool

        description, accepted = QInputDialog.getMultiLineText(
            self,
            "Add Creator",
            "Description:",
        )

        if (not accepted):
            return

        try:
            add_creator(
                self.engine,
                name,
                description.strip(),
            )

            self.load_creators()
            self.filter_creators()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Add Creator",
                f"An error occurred while adding the creator:\n\n{error}",
            )

    def open_edit_creator_dialog(self) -> None:
        selected_row: int = self.creator_table.currentRow()

        if (selected_row < 0):
            QMessageBox.information(
                self,
                "No Creator Selected",
                "Please select a creator to edit.",
            )
            return

        creator_id: int = self.creator_table.item(
            selected_row,
            0,
        ).data(Qt.ItemDataRole.UserRole)

        creator: CreatorRecord = next(
            record
            for record in self.creator_records
            if (record["creator_id"] == creator_id)
        )

        name: str
        accepted: bool
        name, accepted = QInputDialog.getText(
            self,
            "Edit Creator",
            "Creator Name:",
            text = creator["name"],
        )

        if (not accepted):
            return

        name = name.strip()

        if (not name):
            QMessageBox.warning(
                self,
                "Missing Name",
                "Please enter a creator name.",
            )
            return

        description: str
        accepted: bool

        description, accepted = QInputDialog.getMultiLineText(
            self,
            "Edit Creator",
            "Description:",
            text = creator["description"],
        )

        if (not accepted):
            return

        try:
            update_creator(
                self.engine,
                creator["creator_id"],
                name,
                description.strip(),
            )
            self.creator_updated.emit()

            self.load_creators()
            self.filter_creators()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Update Creator",
                f"An error occurred while updating the creator:\n\n{error}",
            )

    def open_delete_creator_dialog(self) -> None:
        selected_row: int = self.creator_table.currentRow()

        if (selected_row < 0):
            QMessageBox.information(
                self,
                "No Creator Selected",
                "Please select a creator to delete.",
            )
            return

        creator_id: int = self.creator_table.item(
            selected_row,
            0,
        ).data(Qt.ItemDataRole.UserRole)

        creator: CreatorRecord = next(
            record
            for record in self.creator_records
            if (record["creator_id"] == creator_id)
        )

        confirmation: QMessageBox.StandardButton = QMessageBox.question(
            self,
            "Delete Creator",
            f"Are you sure you want to delete '{creator['name']}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if (confirmation != QMessageBox.StandardButton.Yes):
            return

        try:
            delete_creator(
                self.engine,
                creator["creator_id"],
            )

            self.load_creators()
            self.filter_creators()
            self.creator_updated.emit()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Delete Creator",
                f"An error occurred while deleting the creator:\n\n{error}",
            )

    # --------------------------------

    def open_creator_context_menu(self, position: QPoint) -> None:
        item: QTableWidgetItem | None = self.creator_table.itemAt(position)

        if (item is None):
            return

        self.creator_table.selectRow(item.row())

        menu: QMenu = QMenu(self)

        edit_action = menu.addAction("Edit Creator")
        delete_action = menu.addAction("Delete Creator")

        selected_action = menu.exec(
            self.creator_table.viewport().mapToGlobal(position)
        )

        if (selected_action == edit_action):
            self.open_edit_creator_dialog()

        elif (selected_action == delete_action):
            self.open_delete_creator_dialog()


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
