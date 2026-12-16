# ui/pages/library_page.py

from sqlalchemy import Engine

from PySide6.QtCore import Qt, QPoint
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QListWidgetItem,
    QMenu,
)

from medbia.services.media_service import (
    MediaRecord,
    add_user_media,
    delete_user_media,
    get_media_details,
    get_media_creators,
    get_user_media,
    update_user_media,
    get_media_genres,
    update_media_genres,
    update_media_wishlist,
    get_user_media_notes,
    update_user_media_notes,
    update_user_media_rating,
    archive_user_media,
)

from medbia.services.media_attribute_value_service import (
    delete_media_attribute_value,
    get_media_attribute_values,
    set_media_attribute_value,
)

from medbia.services.genre_service import get_genres

from medbia.ui.dialogs.add_media_dialog import AddMediaDialog
from medbia.ui.dialogs.edit_media_dialog import EditMediaDialog
from medbia.ui.dialogs.manage_media_creators_dialog import ManageMediaCreatorsDialog
from medbia.ui.dialogs.media_details_dialog import MediaDetailsDialog

from medbia.ui.pages.base_page import BasePage
from medbia.ui.theme import Theme


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————


class SortableTableWidgetItem(QTableWidgetItem):

    def __lt__(self, other: QTableWidgetItem) -> bool:
        self_value  = self.data(Qt.ItemDataRole.UserRole + 1)
        other_value = other.data(Qt.ItemDataRole.UserRole + 1)

        return (self_value < other_value)


class LibraryPage(BasePage):

    def __init__(self, engine: Engine, user_id: int) -> None:
        super().__init__()

        self.engine: Engine = engine
        self.user_id: int   = user_id

        # --------------------------------

        add_button: QPushButton = self.create_action_button(
            "Add Media",
            primary = True,
        )
        add_button.clicked.connect(self.open_add_media_dialog)

        self.edit_media_button: QPushButton = self.create_action_button(
            "Edit Media",
        )
        self.edit_media_button.setEnabled(False)
        self.edit_media_button.clicked.connect(self.open_edit_media_dialog)

        self.delete_media_button: QPushButton = self.create_action_button(
            "Delete Media",
        )
        self.delete_media_button.setEnabled(False)
        self.delete_media_button.clicked.connect(self.delete_selected_media)

        self.archive_media_button: QPushButton = self.create_action_button(
            "Archive Media",
        )
        self.archive_media_button.setEnabled(False)
        self.archive_media_button.clicked.connect(self.archive_selected_media)

        self.manage_creators_button: QPushButton = self.create_action_button(
            "Manage Creators",
        )
        self.manage_creators_button.setEnabled(False)
        self.manage_creators_button.clicked.connect(
            self.open_manage_creators_dialog
        )

        self.wishlist_button: QPushButton = self.create_action_button(
            "Add to Wishlist",
        )
        self.wishlist_button.setEnabled(False)
        self.wishlist_button.clicked.connect(self.toggle_selected_wishlist)

        self.add_page_header(
            "Library",
            [
                self.wishlist_button,
                self.manage_creators_button,
                self.delete_media_button,
                self.archive_media_button,
                self.edit_media_button,
                add_button,
            ],
        )

        # --------------------------------

        filter_layout: QHBoxLayout = QHBoxLayout()

        self.search_input: QLineEdit = self.create_search_input(
            "Search media...",
        )
        self.search_input.textChanged.connect(self.filter_media)

        self.type_filter: QComboBox = QComboBox()
        self.type_filter.addItems([
            "All Types",
            "Book",
            "Film",
            "Television Show",
            "Video Game",
            "Podcast",
        ])
        self.type_filter.currentTextChanged.connect(self.filter_media)

        self.status_filter: QComboBox = QComboBox()
        self.status_filter.addItems([
            "All Statuses",
            "Planned",
            "In Progress",
            "Completed",
            "On Hold",
            "Dropped",
        ])
        self.status_filter.currentTextChanged.connect(self.filter_media)

        self.wishlist_filter: QComboBox = QComboBox()
        self.wishlist_filter.addItems([
            "All Media",
            "Wishlisted Only",
        ])
        self.wishlist_filter.currentTextChanged.connect(self.filter_media)

        self.type_filter.setStyleSheet(Theme.input_style())
        self.status_filter.setStyleSheet(Theme.input_style())
        self.wishlist_filter.setStyleSheet(Theme.input_style())

        filter_layout.addWidget(self.search_input, 1)
        filter_layout.addWidget(self.type_filter)
        filter_layout.addWidget(self.status_filter)
        filter_layout.addWidget(self.wishlist_filter)

        self.layout.addLayout(filter_layout)

        # --------------------------------

        self.media_table: QTableWidget = self.create_table([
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
            self.update_selection_buttons
        )

        self.media_table.cellDoubleClicked.connect(
            self.open_media_details_dialog
        )

        self.media_table.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )

        self.media_table.customContextMenuRequested.connect(
            self.open_media_context_menu
        )

        header: QHeaderView = self.media_table.horizontalHeader()
        header.setSectionsClickable(True)
        header.setSortIndicatorShown(True)

        self.media_table.setSortingEnabled(True)
        self.media_table.sortItems(0, Qt.SortOrder.AscendingOrder)

        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)

        for column_index in range(1, 8):
            header.setSectionResizeMode(
                column_index,
                QHeaderView.ResizeMode.Fixed,
            )

        self.media_table.setColumnWidth(1, 120)
        self.media_table.setColumnWidth(2, 180)
        self.media_table.setColumnWidth(3, 180)
        self.media_table.setColumnWidth(4, 80)
        self.media_table.setColumnWidth(5, 130)
        self.media_table.setColumnWidth(6, 80)
        self.media_table.setColumnWidth(7, 90)

        header.setDefaultAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )

        self.layout.addWidget(self.media_table)

        # --------------------------------

        self.media_records: list[MediaRecord] = []

        self.load_media()

    # --------------------------------

    def load_media(self) -> None:
        self.media_records = get_user_media(
            self.engine,
            self.user_id,
        )

        self.filter_media()

    # --------------------------------

    def filter_media(self) -> None:
        search_text: str       = self.search_input.text().strip().casefold()
        selected_type: str     = self.type_filter.currentText()
        selected_status: str   = self.status_filter.currentText()
        selected_wishlist: str = self.wishlist_filter.currentText()

        filtered_media: list[MediaRecord] = [
            record
            for record in self.media_records
            if (
                (
                    (not search_text)
                    or (search_text in record["title"].casefold())
                    or (search_text in record["creators"].casefold())
                    or (search_text in record["genres"].casefold())
                )
                and (
                    (selected_type == "All Types")
                    or (record["media_type"] == selected_type)
                )
                and (
                    (selected_status == "All Statuses")
                    or (record["status"] == selected_status)
                )
                and (
                    (selected_wishlist == "All Media")
                    or record["is_wishlisted"]
                )
            )
        ]

        self.display_media(filtered_media)

    # --------------------------------

    def display_media(self, media: list[MediaRecord]) -> None:
        self.media_table.setSortingEnabled(False)
        self.media_table.setRowCount(len(media))

        for row_index, record in enumerate(media):
            values: list[str] = [
                record["title"],
                record["media_type"],
                record["creators"],
                record["genres"],
                record["year"],
                record["status"],
                (
                    f'{record["rating"]:g}/10'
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
                record["rating"] if record["rating"] is not None else -1.0,
                record["is_wishlisted"],
            ]

            for column_index, value in enumerate(values):
                item: SortableTableWidgetItem = SortableTableWidgetItem(value)

                item.setData(
                    Qt.ItemDataRole.UserRole + 1,
                    sort_values[column_index],
                )

                if (column_index == 0):
                    item.setData(
                        Qt.ItemDataRole.UserRole,
                        record["media_id"],
                    )

                self.media_table.setItem(
                    row_index,
                    column_index,
                    item,
                )

        self.media_table.setSortingEnabled(True)

        self.update_selection_buttons()

    # --------------------------------

    def update_selection_buttons(self) -> None:
        selected_row: int   = self.media_table.currentRow()
        has_selection: bool = selected_row >= 0

        self.manage_creators_button.setEnabled(has_selection)
        self.edit_media_button.setEnabled(has_selection)
        self.delete_media_button.setEnabled(has_selection)
        self.archive_media_button.setEnabled(has_selection)
        self.wishlist_button.setEnabled(has_selection)

        if (not has_selection):
            self.wishlist_button.setText("Add to Wishlist")
            return

        title_item: QTableWidgetItem | None = self.media_table.item(
            selected_row,
            0,
        )

        if (title_item is None):
            return

        media_id: int = title_item.data(Qt.ItemDataRole.UserRole)

        record: MediaRecord | None = next(
            (
                record
                for record in self.media_records
                if (record["media_id"] == media_id)
            ),
            None,
        )

        if (record is None):
            return

        self.wishlist_button.setText(
            "Remove from Wishlist"
            if record["is_wishlisted"]
            else "Add to Wishlist"
        )

    # --------------------------------

    def toggle_selected_wishlist(self) -> None:
        selected_row: int = self.media_table.currentRow()

        if (selected_row < 0):
            return

        title_item: QTableWidgetItem | None = self.media_table.item(
            selected_row,
            0,
        )

        if (title_item is None):
            return

        media_id: int = title_item.data(Qt.ItemDataRole.UserRole)

        record: MediaRecord | None = next(
            (
                record
                for record in self.media_records
                if (record["media_id"] == media_id)
            ),
            None,
        )

        if (record is None):
            return

        new_wishlist_state: bool = not record["is_wishlisted"]

        try:
            update_media_wishlist(
                self.engine,
                self.user_id,
                media_id,
                new_wishlist_state,
            )

            self.load_media()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Update Wishlist",
                f"An error occurred while updating the wishlist:\n\n{error}",
            )

    # --------------------------------

    def delete_selected_media(self) -> None:
        selected_row: int = self.media_table.currentRow()

        if (selected_row < 0):
            return

        title_item: QTableWidgetItem | None = self.media_table.item(
            selected_row,
            0,
        )

        if (title_item is None):
            return

        media_id: int    = title_item.data(Qt.ItemDataRole.UserRole)
        media_title: str = title_item.text()

        confirmation: QMessageBox.StandardButton = QMessageBox.question(
            self,
            "Delete Media",
            f"Are you sure you want to remove \"{media_title}\" from your library?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if (confirmation != QMessageBox.StandardButton.Yes):
            return

        try:
            delete_user_media(
                self.engine,
                self.user_id,
                media_id,
            )

            self.load_media()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Delete Media",
                f"An error occurred while deleting media:\n\n{error}",
            )

    # --------------------------------

    def archive_selected_media(self) -> None:
        selected_row: int = self.media_table.currentRow()

        if (selected_row < 0):
            return

        title_item: QTableWidgetItem | None = self.media_table.item(
            selected_row,
            0,
        )

        if (title_item is None):
            return

        media_id: int    = title_item.data(Qt.ItemDataRole.UserRole)
        media_title: str = title_item.text()

        confirmation: QMessageBox.StandardButton = QMessageBox.question(
            self,
            "Archive Media",
            (
                f'Are you sure you want to archive "{media_title}"?'
                "\n\nYou can restore it later from Archives."
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if (confirmation != QMessageBox.StandardButton.Yes):
            return

        try:
            archive_user_media(
                self.engine,
                self.user_id,
                media_id,
            )

            # Remove the archived record from memory.
            self.media_records = [
                record
                for record in self.media_records
                if (record["media_id"] != media_id)
            ]

            # Remove the row directly instead of reloading the entire library.
            self.media_table.removeRow(selected_row)

            self.media_table.clearSelection()
            self.media_table.setCurrentCell(-1, -1)

            self.update_selection_buttons()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Archive Media",
                f"An error occurred while archiving media:\n\n{error}",
            )

    # --------------------------------

    def open_add_media_dialog(self) -> None:
        dialog: AddMediaDialog = AddMediaDialog(
            self.engine,
            self.user_id,
        )

        dialog.load_genres(get_genres(self.engine))

        if (dialog.exec() != QDialog.DialogCode.Accepted):
            return

        try:
            media_id: int = add_user_media(
                self.engine,
                self.user_id,
                dialog.title_input.text().strip(),
                dialog.get_selected_media_type_id(),
                dialog.get_creator_assignments(),
                (
                    dialog.release_date_input.date().toString("yyyy-MM-dd")
                    if (dialog.has_release_date.isChecked())
                    else ""
                ),
                dialog.status_input.currentText(),
                rating = dialog.rating_input.currentData(),
            )

            update_media_wishlist(
                self.engine,
                self.user_id,
                media_id,
                dialog.wishlist_input.isChecked(),
            )

            update_media_genres(
                self.engine,
                media_id,
                dialog.get_selected_genre_ids(),
            )

            update_user_media_notes(
                self.engine,
                self.user_id,
                media_id,
                dialog.get_notes(),
            )

            for attribute_id, value in dialog.get_attribute_values().items():
                if ((value is None) or (value == "")):
                    delete_media_attribute_value(
                        self.engine,
                        self.user_id,
                        media_id,
                        attribute_id,
                    )

                else:
                    set_media_attribute_value(
                        self.engine,
                        self.user_id,
                        media_id,
                        attribute_id,
                        value,
                    )

            self.load_media()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Add Media",
                f"An error occurred while adding media:\n\n{error}",
            )

    # --------------------------------

    def open_edit_media_dialog(self) -> None:
        selected_row: int = self.media_table.currentRow()

        if (selected_row < 0):
            return

        title_item: QTableWidgetItem | None = self.media_table.item(
            selected_row,
            0,
        )

        if (title_item is None):
            return

        media_id: int              = title_item.data(Qt.ItemDataRole.UserRole)

        # Retrieve the selected media's rating and Wishlist state.
        record: MediaRecord | None = next(
            (
                record
                for record in self.media_records
                if (record["media_id"] == media_id)
            ),
            None,
        )

        if (record is None):
            return

        rating: float | None = record["rating"]
        is_wishlisted: bool  = record["is_wishlisted"]

        details = get_media_details(
            self.engine,
            self.user_id,
            media_id,
        )

        if (details is None):
            QMessageBox.warning(
                self,
                "Media Not Found",
                "The selected media could not be found.",
            )
            self.load_media()
            return

        notes: str | None = get_user_media_notes(
            self.engine,
            self.user_id,
            media_id,
        )

        if (notes is None):
            QMessageBox.warning(
                self,
                "Media Not Found",
                "The selected media entry could not be found.",
            )
            self.load_media()
            return

        creators: list[tuple[str, str]] = [
            (creator["name"], creator["role"])
            for creator in get_media_creators(self.engine, media_id)
        ]

        dialog: EditMediaDialog = EditMediaDialog(
            self.engine,
            self.user_id,
            details["title"],
            details["media_type_id"],
            creators,
            details["release_date"],
            details["status"],
            rating,
        )

        dialog.set_notes(notes)

        dialog.wishlist_input.setText("On Wishlist")
        dialog.wishlist_input.setChecked(is_wishlisted)

        dialog.load_genres(get_genres(self.engine))

        selected_genre_ids: list[int] = get_media_genres(
            self.engine,
            media_id,
        )

        dialog.set_selected_genre_ids(selected_genre_ids)

        existing_attribute_values = get_media_attribute_values(
            self.engine,
            self.user_id,
            media_id,
        )

        dialog.set_attribute_values(
            {
                attribute["attribute_id"]: attribute["value"]
                for attribute in existing_attribute_values
            }
        )

        # --------------------------------
        # Details Navigation

        detail_creators = get_media_creators(
            self.engine,
            media_id,
        )

        available_genres = get_genres(self.engine)

        genre_names: dict[int, str] = {
            genre["genre_id"]: genre["name"]
            for genre in available_genres
        }

        selected_genres: list[str] = [
            genre_names[genre_id]
            for genre_id in selected_genre_ids
            if (genre_id in genre_names)
        ]

        dialog.notes_button.clicked.connect(
            lambda: dialog.show_details(
                details,
                detail_creators,
                selected_genres,
                existing_attribute_values,
                rating,
                is_wishlisted,
                notes,
            )
        )

        if (dialog.exec() != QDialog.DialogCode.Accepted):
            return

        try:
            update_user_media(
                self.engine,
                self.user_id,
                media_id,
                dialog.title_input.text().strip(),
                dialog.get_selected_media_type_id(),
                dialog.get_creator_assignments(),
                (
                    dialog.release_date_input.date().toString("yyyy-MM-dd")
                    if (dialog.has_release_date.isChecked())
                    else ""
                ),
                dialog.status_input.currentText(),
            )

            update_media_wishlist(
                self.engine,
                self.user_id,
                media_id,
                dialog.wishlist_input.isChecked(),
            )

            update_user_media_notes(
                self.engine,
                self.user_id,
                media_id,
                dialog.get_notes(),
            )

            for attribute_id, value in dialog.get_attribute_values().items():
                if ((value is None) or (value == "")):
                    delete_media_attribute_value(
                        self.engine,
                        self.user_id,
                        media_id,
                        attribute_id,
                    )

                else:
                    set_media_attribute_value(
                        self.engine,
                        self.user_id,
                        media_id,
                        attribute_id,
                        value,
                    )

            update_user_media_rating(
                self.engine,
                self.user_id,
                media_id,
                dialog.get_rating(),
            )

            update_media_genres(
                self.engine,
                media_id,
                dialog.get_selected_genre_ids(),
            )

            self.load_media()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Update Media",
                f"An error occurred while updating media:\n\n{error}",
            )

    # --------------------------------

    def open_manage_creators_dialog(self) -> None:
        selected_row: int = self.media_table.currentRow()

        if (selected_row < 0):
            return

        title_item: QTableWidgetItem | None = self.media_table.item(
            selected_row,
            0,
        )

        if (title_item is None):
            return

        media_id: int    = title_item.data(Qt.ItemDataRole.UserRole)
        media_title: str = title_item.text()

        dialog: ManageMediaCreatorsDialog = ManageMediaCreatorsDialog(
            self.engine,
            media_id,
            media_title,
        )

        dialog.exec()
        self.load_media()

    # --------------------------------

    def open_media_details_dialog(
        self,
        row: int,
        _column: int,
    ) -> None:

        title_item: QTableWidgetItem | None = self.media_table.item(
            row,
            0,
        )

        if (title_item is None):
            return

        self.media_table.selectRow(row)

        media_id: int = title_item.data(Qt.ItemDataRole.UserRole)

        try:
            details = get_media_details(
                self.engine,
                self.user_id,
                media_id,
            )

            if (details is None):
                QMessageBox.warning(
                    self,
                    "Media Not Found",
                    "The selected media could not be found.",
                )

                self.load_media()
                return

            notes: str | None = get_user_media_notes(
                self.engine,
                self.user_id,
                media_id,
            )

            if (notes is None):
                QMessageBox.warning(
                    self,
                    "Media Not Found",
                    "The selected media entry could not be found.",
                )

                self.load_media()
                return

            creators = get_media_creators(
                self.engine,
                media_id,
            )

            genre_ids: list[int] = get_media_genres(
                self.engine,
                media_id,
            )

            available_genres = get_genres(self.engine)

            genre_names: dict[int, str] = {
                genre["genre_id"]: genre["name"]
                for genre in available_genres
            }

            selected_genres: list[str] = [
                genre_names[genre_id]
                for genre_id in genre_ids
                if (genre_id in genre_names)
            ]

            attributes = get_media_attribute_values(
                self.engine,
                self.user_id,
                media_id,
            )

            user_media: MediaRecord | None = next(
                (
                    record
                    for record in get_user_media(
                    self.engine,
                    self.user_id,
                )
                    if (record["media_id"] == media_id)
                ),
                None,
            )

            if (user_media is None):
                QMessageBox.warning(
                    self,
                    "Media Not Found",
                    "The selected media entry could not be found.",
                )

                self.load_media()
                return

            dialog: MediaDetailsDialog = MediaDetailsDialog(
                details,
                creators,
                selected_genres,
                attributes,
                user_media["rating"],
                user_media["is_wishlisted"],
                notes,
            )

            if (dialog.exec() == QDialog.DialogCode.Accepted):
                self.open_edit_media_dialog()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Open Media Details",
                f"An error occurred while loading media details:\n\n{error}",
            )

    # --------------------------------

    def open_media_context_menu(self, position: QPoint) -> None:
        item: QTableWidgetItem | None = self.media_table.itemAt(position)

        if (item is None):
            return

        self.media_table.selectRow(item.row())

        menu: QMenu = QMenu(self)

        edit_action     = menu.addAction("Edit Media")
        details_action  = menu.addAction("View Details")
        creators_action = menu.addAction("Manage Creators")

        menu.addSeparator()

        wishlist_action = menu.addAction(self.wishlist_button.text())
        archive_action  = menu.addAction("Archive Media")
        delete_action   = menu.addAction("Delete Media")

        selected_action = menu.exec(
            self.media_table.viewport().mapToGlobal(position)
        )

        if (selected_action == edit_action):
            self.open_edit_media_dialog()

        elif (selected_action == details_action):
            self.open_media_details_dialog(item.row(), item.column())

        elif (selected_action == creators_action):
            self.open_manage_creators_dialog()

        elif (selected_action == wishlist_action):
            self.toggle_selected_wishlist()

        elif (selected_action == delete_action):
            self.delete_selected_media()

        elif (selected_action == archive_action):
            self.archive_selected_media()

# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
