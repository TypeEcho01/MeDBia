# ui/pages/archives_page.py

from sqlalchemy import Engine

from PySide6.QtCore import Qt, QPoint
from PySide6.QtWidgets import (
    QHeaderView,
    QMessageBox,
    QMenu,
    QTableWidgetItem,
)

from medbia.services.media_service import (
    MediaRecord,
    get_archived_user_media,
    restore_archived_user_media,
    permanently_delete_archived_user_media,
)

from medbia.ui.pages.base_page import BasePage


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

class SortableTableWidgetItem(QTableWidgetItem):

    def __lt__(self, other: QTableWidgetItem) -> bool:
        self_value  = self.data(Qt.ItemDataRole.UserRole + 1)
        other_value = other.data(Qt.ItemDataRole.UserRole + 1)

        return self_value < other_value


class ArchivesPage(BasePage):

    def __init__(self, engine: Engine, user_id: int) -> None:
        super().__init__()

        self.engine: Engine = engine
        self.user_id: int   = user_id

        self.media_records: list[MediaRecord] = []

        # --------------------------------
        # Page header
        # --------------------------------

        self.delete_button = self.create_action_button(
            "Permanently Delete"
        )
        self.delete_button.setEnabled(False)
        self.delete_button.clicked.connect(self.delete_selected_media)

        self.restore_button = self.create_action_button(
            "Restore to Library",
            primary = True,
        )
        self.restore_button.setEnabled(False)
        self.restore_button.clicked.connect(self.restore_selected_media)

        self.add_page_header(
            "Archives",
            [
                self.delete_button,
                self.restore_button,
            ],
        )

        # --------------------------------
        # Search
        # --------------------------------

        self.search_input = self.create_search_input(
            "Search archived media..."
        )
        self.search_input.textChanged.connect(self.filter_media)

        self.layout.addWidget(self.search_input)

        # --------------------------------
        # Media table
        # --------------------------------

        self.media_table = self.create_table([
            "Title",
            "Type",
            "Creators",
            "Genres",
            "Year",
            "Status",
            "Rating",
            "Wishlist",
        ])

        self.media_table.itemSelectionChanged.connect(
            self.update_button_states
        )

        self.media_table.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )
        self.media_table.customContextMenuRequested.connect(
            self.open_context_menu
        )

        header = self.media_table.horizontalHeader()

        header.setSectionsClickable(True)
        header.setSortIndicatorShown(True)

        header.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.Stretch,
        )

        for column in range(1, 8):
            header.setSectionResizeMode(
                column,
                QHeaderView.ResizeMode.Fixed,
            )

        for column, width in {
            1: 120,
            2: 180,
            3: 180,
            4: 80,
            5: 130,
            6: 80,
            7: 90,
        }.items():
            self.media_table.setColumnWidth(column, width)

        self.media_table.setSortingEnabled(True)
        self.media_table.sortItems(0, Qt.SortOrder.AscendingOrder)

        self.layout.addWidget(self.media_table)

        # --------------------------------

        self.load_media()

    # ==================================================================================================================
    # Media retrieval and display
    # ==================================================================================================================

    def load_media(self) -> None:
        self.media_records = get_archived_user_media(
            self.engine,
            self.user_id,
        )

        self.filter_media()

    # --------------------------------

    def filter_media(self) -> None:
        search_text: str = self.search_input.text().strip().casefold()

        filtered_media: list[MediaRecord] = [
            record
            for record in self.media_records
            if (
                not search_text
                or search_text in record["title"].casefold()
                or search_text in record["media_type"].casefold()
                or search_text in record["creators"].casefold()
                or search_text in record["genres"].casefold()
                or search_text in record["year"].casefold()
                or search_text in record["status"].casefold()
            )
        ]

        self.display_media(filtered_media)

    # --------------------------------

    def display_media(self, media: list[MediaRecord]) -> None:
        self.media_table.setSortingEnabled(False)
        self.media_table.setRowCount(len(media))

        for row, record in enumerate(media):
            values: list[str] = [
                record["title"],
                record["media_type"],
                record["creators"],
                record["genres"],
                record["year"],
                record["status"],
                (
                    f'{record["rating"]}/10'
                    if record["rating"] is not None
                    else "—"
                ),
                "Yes" if record["is_wishlisted"] else "No",
            ]

            sort_values: list[str | int | float | bool] = [
                record["title"].casefold(),
                record["media_type"].casefold(),
                record["creators"].casefold(),
                record["genres"].casefold(),
                int(record["year"]) if record["year"] else -1,
                record["status"].casefold(),
                (
                    record["rating"]
                    if record["rating"] is not None
                    else -1.0
                ),
                record["is_wishlisted"],
            ]

            for column, value in enumerate(values):
                item: SortableTableWidgetItem = SortableTableWidgetItem(
                    value
                )

                item.setData(
                    Qt.ItemDataRole.UserRole + 1,
                    sort_values[column],
                )

                if (column == 0):
                    item.setData(
                        Qt.ItemDataRole.UserRole,
                        record["media_id"],
                    )

                self.media_table.setItem(row, column, item)

        self.media_table.setSortingEnabled(True)
        self.update_button_states()

    # --------------------------------

    def get_selected_media(self) -> tuple[int, str] | None:
        row: int = self.media_table.currentRow()

        if (row < 0):
            return None

        item: QTableWidgetItem | None = self.media_table.item(row, 0)

        if (item is None):
            return None

        return item.data(Qt.ItemDataRole.UserRole), item.text()

    # --------------------------------

    def update_button_states(self) -> None:
        has_selection: bool = self.get_selected_media() is not None

        self.restore_button.setEnabled(has_selection)
        self.delete_button.setEnabled(has_selection)

    # ==================================================================================================================
    # Media restoration
    # ==================================================================================================================

    def restore_selected_media(self) -> None:
        selected: tuple[int, str] | None = self.get_selected_media()

        if (selected is None):
            return

        media_id, _ = selected

        try:
            restore_archived_user_media(
                self.engine,
                self.user_id,
                media_id,
            )

            self.load_media()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Restore Media",
                f"Could not restore this item:\n{error}",
            )

    # ==================================================================================================================
    # Permanent deletion
    # ==================================================================================================================

    def delete_selected_media(self) -> None:
        selected: tuple[int, str] | None = self.get_selected_media()

        if (selected is None):
            return

        media_id, title = selected

        confirmation: QMessageBox.StandardButton = QMessageBox.warning(
            self,
            "Permanently Delete Archived Media",
            (
                f'Are you sure you want to permanently delete "{title}"?'
                "\n\nThis action cannot be undone."
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if (confirmation != QMessageBox.StandardButton.Yes):
            return

        try:
            permanently_delete_archived_user_media(
                self.engine,
                self.user_id,
                media_id,
            )

            self.load_media()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Delete Media",
                f"Could not permanently delete this item:\n{error}",
            )

    # ==================================================================================================================
    # Context menu
    # ==================================================================================================================

    def open_context_menu(self, position: QPoint) -> None:
        clicked_item: QTableWidgetItem | None = (
            self.media_table.itemAt(position)
        )

        if (clicked_item is None):
            return

        self.media_table.selectRow(clicked_item.row())

        menu: QMenu = QMenu(self)

        restore_action = menu.addAction("Restore to Library")
        delete_action  = menu.addAction("Permanently Delete")

        selected_action = menu.exec(
            self.media_table.viewport().mapToGlobal(position)
        )

        if (selected_action == restore_action):
            self.restore_selected_media()

        elif (selected_action == delete_action):
            self.delete_selected_media()

# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
