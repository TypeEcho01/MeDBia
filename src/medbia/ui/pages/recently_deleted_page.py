# ui/pages/recently_deleted_page.py

from datetime import datetime, timezone
from typing import TypedDict

from sqlalchemy import Engine

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QMenu,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
)

from medbia.services.collection_service import (
    DeletedCollectionRecord,
    get_deleted_collections,
    permanently_delete_collection,
    restore_collection,
)
from medbia.services.creator_service import (
    DeletedCreatorRecord,
    get_deleted_creators,
    permanently_delete_creator,
    restore_creator,
)
from medbia.services.genre_service import (
    DeletedGenreRecord,
    get_deleted_genres,
    permanently_delete_genre,
    restore_genre,
)
from medbia.services.media_service import (
    DeletedMediaRecord,
    get_deleted_user_media,
    permanently_delete_user_media,
    restore_user_media,
)

from medbia.ui.pages.base_page import BasePage


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————


class SortableTableWidgetItem(QTableWidgetItem):

    def __lt__(self, other: QTableWidgetItem) -> bool:
        self_value = self.data(Qt.ItemDataRole.UserRole + 1)
        other_value = other.data(Qt.ItemDataRole.UserRole + 1)

        return self_value < other_value


class DeletedItem(TypedDict):
    item_type: str
    item_id: int
    name: str
    details: str
    date_deleted: str


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————


class RecentlyDeletedPage(BasePage):

    def __init__(self, engine: Engine, user_id: int) -> None:
        super().__init__()

        self.engine: Engine = engine
        self.user_id: int = user_id

        # --------------------------------

        self.title_label: QLabel = QLabel("Deleted Items")
        self.title_label.setStyleSheet("font-size: 24px; font-weight: bold;")

        self.restore_button: QPushButton = QPushButton("Restore Item")
        self.restore_button.setEnabled(False)
        self.restore_button.clicked.connect(self.restore_selected_item)

        self.delete_button: QPushButton = QPushButton("Erase Item")
        self.delete_button.setEnabled(False)
        self.delete_button.clicked.connect(self.delete_selected_item)

        header_layout: QHBoxLayout = QHBoxLayout()
        header_layout.addWidget(self.title_label)
        header_layout.addStretch()
        header_layout.addWidget(self.delete_button)
        header_layout.addWidget(self.restore_button)

        # --------------------------------

        self.filter_combo: QComboBox = QComboBox()
        self.filter_combo.addItems([
            "All Types",
            "Media",
            "Creators",
            "Genres",
            "Collections",
        ])
        self.filter_combo.currentTextChanged.connect(self.load_items)

        self.search_input: QLineEdit = QLineEdit()
        self.search_input.setPlaceholderText("Search deleted items...")
        self.search_input.textChanged.connect(self.load_items)

        # filter_label: QLabel = QLabel("Type Filter:")

        filter_layout: QHBoxLayout = QHBoxLayout()
        filter_layout.addWidget(self.search_input, 1)
        # filter_layout.addWidget(filter_label)
        filter_layout.addWidget(self.filter_combo)

        # --------------------------------

        self.item_table: QTableWidget = QTableWidget()
        self.item_table.setColumnCount(4)
        self.item_table.setHorizontalHeaderLabels([
            "Type",
            "Name",
            "Details",
            "Date Deleted",
        ])
        self.item_table.setSortingEnabled(True)

        self.item_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        self.item_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        self.item_table.setSelectionMode(
            QTableWidget.SelectionMode.SingleSelection
        )

        self.item_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.item_table.itemSelectionChanged.connect(
            self.update_button_states
        )

        self.item_table.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )

        self.item_table.customContextMenuRequested.connect(
            self.open_context_menu
        )

        # --------------------------------

        self.layout.addLayout(header_layout)
        self.layout.addLayout(filter_layout)
        self.layout.addWidget(self.item_table)

        self.load_items()

    # --------------------------------

    @staticmethod
    def format_local_datetime(value: str) -> str:
        if (not value):
            return ""

        utc_datetime: datetime = datetime.strptime(
            value,
            "%Y-%m-%d %H:%M:%S",
        ).replace(tzinfo = timezone.utc)

        local_datetime: datetime = utc_datetime.astimezone()

        return local_datetime.strftime("%Y-%m-%d %I:%M:%S %p")

    # --------------------------------

    def get_deleted_items(self) -> list[DeletedItem]:
        items: list[DeletedItem] = []

        media: list[DeletedMediaRecord] = get_deleted_user_media(
            self.engine,
            self.user_id,
        )

        for record in media:
            items.append({
                "item_type": "Media",
                "item_id": record["media_id"],
                "name": record["title"],
                "details": (
                    f'{record["media_type"]} | '
                    f'{record["creators"]} | '
                    f'{record["year"]} | '
                    f'{record["status"]}'
                ),
                "date_deleted": record["date_deleted"],
            })

        creators: list[DeletedCreatorRecord] = get_deleted_creators(
            self.engine,
        )

        for record in creators:
            items.append({
                "item_type": "Creator",
                "item_id": record["creator_id"],
                "name": record["name"],
                "details": record["description"] or "",
                "date_deleted": record["date_deleted"],
            })

        genres: list[DeletedGenreRecord] = get_deleted_genres(
            self.engine,
        )

        for record in genres:
            items.append({
                "item_type": "Genre",
                "item_id": record["genre_id"],
                "name": record["name"],
                "details": record["description"] or "",
                "date_deleted": record["date_deleted"],
            })

        collections: list[DeletedCollectionRecord] = get_deleted_collections(
            self.engine,
            self.user_id,
        )

        for record in collections:
            items.append({
                "item_type": "Collection",
                "item_id": record["collection_id"],
                "name": record["name"],
                "details": record["description"] or "",
                "date_deleted": record["date_deleted"],
            })

        return items

    # --------------------------------

    def load_items(self, _value: str = "") -> None:
        items: list[DeletedItem] = self.get_deleted_items()

        filter_type: str = self.filter_combo.currentText()
        search_text: str = self.search_input.text().strip().casefold()

        type_mapping: dict[str, str] = {
            "Media": "Media",
            "Creators": "Creator",
            "Genres": "Genre",
            "Collections": "Collection",
        }

        if (filter_type != "All Types"):
            selected_type: str = type_mapping[filter_type]

            items = [
                item for item in items
                if item["item_type"] == selected_type
            ]

        if (search_text):
            items = [
                item for item in items
                if search_text in " ".join([
                    item["item_type"],
                    item["name"],
                    item["details"],
                    item["date_deleted"],
                ]).casefold()
            ]

        items.sort(
            key = lambda item: item["date_deleted"] or "",
            reverse = True,
        )

        self.item_table.setSortingEnabled(False)
        self.item_table.setRowCount(len(items))

        for row, record in enumerate(items):
            values: list[str] = [
                record["item_type"],
                record["name"],
                record["details"],
                self.format_local_datetime(record["date_deleted"]),
            ]

            for column, value in enumerate(values):
                item: SortableTableWidgetItem = SortableTableWidgetItem(value)
                sort_value = (
                    record["date_deleted"] or ""
                    if (column == 3)
                    else value.casefold()
                )
                item.setData(Qt.ItemDataRole.UserRole + 1, sort_value)
                self.item_table.setItem(row, column, item)

                if (column == 1):
                    item.setData(
                        Qt.ItemDataRole.UserRole,
                        (
                            record["item_type"],
                            record["item_id"],
                        ),
                    )

        self.item_table.setSortingEnabled(True)
        self.item_table.sortItems(3, Qt.SortOrder.DescendingOrder)
        self.item_table.clearSelection()
        self.update_button_states()

    # --------------------------------

    def open_context_menu(self, position: QPoint) -> None:
        clicked_item: QTableWidgetItem | None = self.item_table.itemAt(
            position
        )

        if (clicked_item is None):
            return

        self.item_table.selectRow(clicked_item.row())

        if (self.get_selected_item() is None):
            return

        menu: QMenu = QMenu(self)

        restore_action = menu.addAction("Restore Item")
        delete_action = menu.addAction("Erase Item")

        selected_action = menu.exec(
            self.item_table.viewport().mapToGlobal(position)
        )

        if (selected_action == restore_action):
            self.restore_selected_item()

        elif (selected_action == delete_action):
            self.delete_selected_item()

    # --------------------------------

    def update_button_states(self) -> None:
        has_selection: bool = self.item_table.currentRow() >= 0

        self.restore_button.setEnabled(has_selection)
        self.delete_button.setEnabled(has_selection)

    # --------------------------------

    def get_selected_item(self) -> tuple[str, int] | None:
        selected_row: int = self.item_table.currentRow()

        if (selected_row < 0):
            return None

        name_item: QTableWidgetItem | None = self.item_table.item(
            selected_row,
            1,
        )

        if (name_item is None):
            return None

        selected_data: tuple[str, int] | None = name_item.data(
            Qt.ItemDataRole.UserRole
        )

        return selected_data

    # --------------------------------

    def restore_selected_item(self) -> None:
        selected_item: tuple[str, int] | None = self.get_selected_item()

        if (selected_item is None):
            return

        item_type: str
        item_id: int
        item_type, item_id = selected_item

        try:
            if (item_type == "Media"):
                restore_user_media(
                    self.engine,
                    self.user_id,
                    item_id,
                )

            elif (item_type == "Creator"):
                restore_creator(self.engine, item_id)

            elif (item_type == "Genre"):
                restore_genre(self.engine, item_id)

            elif (item_type == "Collection"):
                restore_collection(
                    self.engine,
                    self.user_id,
                    item_id,
                )

            self.load_items()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Restore Item",
                f"An error occurred while restoring the item:\n\n{error}",
            )

    # --------------------------------

    def delete_selected_item(self) -> None:
        selected_item: tuple[str, int] | None = self.get_selected_item()

        if (selected_item is None):
            return

        item_type: str
        item_id: int
        item_type, item_id = selected_item

        name_item: QTableWidgetItem | None = self.item_table.item(
            self.item_table.currentRow(),
            1,
        )

        if (name_item is None):
            return

        item_name: str = name_item.text()

        confirmation: QMessageBox.StandardButton = QMessageBox.warning(
            self,
            "Delete Permanently",
            (
                f'Are you sure you want to permanently delete '
                f'"{item_name}"?\n\n'
                "This action cannot be undone."
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
            )

        if (confirmation != QMessageBox.StandardButton.Yes):
            return

        try:
            if (item_type == "Media"):
                permanently_delete_user_media(
                    self.engine,
                    self.user_id,
                    item_id,
                )

            elif (item_type == "Creator"):
                permanently_delete_creator(self.engine, item_id)

            elif (item_type == "Genre"):
                permanently_delete_genre(self.engine, item_id)

            elif (item_type == "Collection"):
                permanently_delete_collection(
                    self.engine,
                    self.user_id,
                    item_id,
                )

            self.load_items()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Delete Item",
                f"An error occurred while permanently deleting the item:\n\n{error}",
            )


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
