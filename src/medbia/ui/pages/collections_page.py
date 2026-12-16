# ui/pages/collections_page.py

from sqlalchemy import Engine

from PySide6.QtCore import Qt, QPoint
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QInputDialog,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QVBoxLayout,
    QMenu,
)

from medbia.services.collection_service import (
    CollectionMediaRecord,
    CollectionRecord,
    add_collection,
    add_media_to_collection,
    delete_collection,
    get_collection_media,
    get_collections,
    remove_media_from_collection,
    update_collection,
)

from medbia.services.media_service import (
    MediaRecord,
    get_user_media,
    get_media_details,
    get_media_creators,
    update_user_media,
    get_media_genres,
    update_media_genres,
    get_user_media_notes,
    update_user_media_notes,
    update_user_media_rating,
    update_media_wishlist,
    archive_user_media,
)

from medbia.services.media_attribute_value_service import (
    get_media_attribute_values,
    set_media_attribute_value,
    delete_media_attribute_value,
)

from medbia.services.genre_service import get_genres

from medbia.ui.dialogs.edit_media_dialog import EditMediaDialog
from medbia.ui.dialogs.media_details_dialog import MediaDetailsDialog
from medbia.ui.pages.base_page import BasePage
from medbia.ui.theme import Theme
from medbia.ui.widgets.checkable_list_widget import CheckableListWidget


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————


class SortableTableWidgetItem(QTableWidgetItem):

    def __lt__(self, other: QTableWidgetItem) -> bool:
        self_value  = self.data(Qt.ItemDataRole.UserRole + 1)
        other_value = other.data(Qt.ItemDataRole.UserRole + 1)

        return self_value < other_value


class CollectionsPage(BasePage):

    def __init__(self, engine: Engine, user_id: int) -> None:
        super().__init__()

        self.engine: Engine = engine
        self.user_id: int   = user_id

        # --------------------------------
        # Page Header

        self.add_button: QPushButton = self.create_action_button(
            "Add Collection",
            primary = True,
        )
        self.add_button.clicked.connect(self.open_add_collection_dialog)

        self.edit_button: QPushButton = self.create_action_button(
            "Edit Collection",
        )
        self.edit_button.setEnabled(False)
        self.edit_button.clicked.connect(self.open_edit_collection_dialog)

        self.delete_button: QPushButton = self.create_action_button(
            "Delete Collection",
        )
        self.delete_button.setEnabled(False)
        self.delete_button.clicked.connect(self.delete_selected_collection)

        self.add_page_header(
            "Collections",
            [
                self.delete_button,
                self.edit_button,
                self.add_button,
            ],
        )

        # --------------------------------
        # Collections Section

        collections_header = self.create_page_header("My Collections")
        self.layout.addWidget(collections_header)

        self.collection_search = self.create_search_input(
            "Search collections...",
        )
        self.collection_search.textChanged.connect(
            self.apply_collection_search
        )

        self.layout.addWidget(self.collection_search)

        self.collection_table: QTableWidget = self.create_table([
            "Name",
            "Description",
        ])

        self.collection_table.itemSelectionChanged.connect(
            self.update_selection_buttons
        )

        self.collection_table.itemSelectionChanged.connect(
            self.load_selected_collection_media
        )

        self.collection_table.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )

        self.collection_table.customContextMenuRequested.connect(
            self.open_collection_context_menu
        )

        collection_header: QHeaderView = (
            self.collection_table.horizontalHeader()
        )

        collection_header.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        collection_header.setSectionResizeMode(
            1,
            QHeaderView.ResizeMode.Stretch,
        )

        self.collection_table.verticalHeader().setDefaultSectionSize(
            Theme.DIMENSIONS["table_row_height"]
        )

        collection_header.setMinimumHeight(
            Theme.DIMENSIONS["table_header_height"]
        )

        self.collection_table.setSortingEnabled(True)
        self.collection_table.sortItems(
            0,
            Qt.SortOrder.AscendingOrder,
        )

        self.layout.addWidget(self.collection_table)

        # --------------------------------
        # Collection Media Section

        media_header = self.create_page_header("Collection Media")

        self.add_media_button: QPushButton = self.create_action_button(
            "Add Media",
            primary = True,
        )
        self.add_media_button.setEnabled(False)
        self.add_media_button.clicked.connect(self.open_add_media_dialog)

        self.edit_media_button: QPushButton = self.create_action_button(
            "Edit Details",
        )
        self.edit_media_button.setEnabled(False)
        self.edit_media_button.clicked.connect(self.open_edit_media_dialog)

        self.remove_media_button: QPushButton = self.create_action_button(
            "Remove Media",
        )
        self.remove_media_button.setEnabled(False)
        self.remove_media_button.clicked.connect(self.remove_selected_media)

        media_header_layout = media_header.layout()

        if (media_header_layout is not None):
            media_header_layout.addWidget(self.remove_media_button)
            media_header_layout.addWidget(self.edit_media_button)
            media_header_layout.addWidget(self.add_media_button)

        self.layout.addWidget(media_header)

        self.media_search = self.create_search_input(
            "Search items in this collection...",
        )
        self.media_search.textChanged.connect(self.apply_media_search)

        self.layout.addWidget(self.media_search)

        self.media_table: QTableWidget = self.create_table([
            "Title",
            "Type",
            "Creators",
            "Year",
            "Status",
            "Rating",
        ])

        self.media_table.itemSelectionChanged.connect(
            self.update_media_selection_buttons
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

        media_header_view: QHeaderView = (
            self.media_table.horizontalHeader()
        )

        media_header_view.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.Stretch,
        )

        for column_index, width in [
            (1, 120),
            (2, 180),
            (3, 80),
            (4, 130),
            (5, 90),
        ]:
            media_header_view.setSectionResizeMode(
                column_index,
                QHeaderView.ResizeMode.Fixed,
            )

            self.media_table.setColumnWidth(column_index, width)

        self.media_table.verticalHeader().setDefaultSectionSize(
            Theme.DIMENSIONS["table_row_height"]
        )

        media_header_view.setMinimumHeight(
            Theme.DIMENSIONS["table_header_height"]
        )

        self.media_table.setSortingEnabled(True)
        self.media_table.sortItems(
            0,
            Qt.SortOrder.AscendingOrder,
        )

        self.layout.addWidget(self.media_table)

        # --------------------------------

        self.collections: list[CollectionRecord]           = []
        self.collection_media: list[CollectionMediaRecord] = []

        self.load_collections()

    # --------------------------------

    def load_collections(self) -> None:
        self.collections = get_collections(
            self.engine,
            self.user_id,
        )

        self.apply_collection_search()

    # --------------------------------

    def apply_collection_search(self) -> None:
        search_text: str = self.collection_search.text().strip().casefold()

        selected_collection_id: int | None = None
        selected_row: int                  = self.collection_table.currentRow()

        if (selected_row >= 0):
            selected_item: QTableWidgetItem | None = (
                self.collection_table.item(selected_row, 0)
            )

            if (selected_item is not None):
                selected_collection_id = selected_item.data(
                    Qt.ItemDataRole.UserRole
                )

        filtered_collections: list[CollectionRecord] = [
            collection
            for collection in self.collections
            if (
                search_text in collection["name"].casefold()
                or search_text in collection["description"].casefold()
            )
        ]

        self.display_collections(filtered_collections)

        if (selected_collection_id is not None):
            for row_index in range(self.collection_table.rowCount()):
                item: QTableWidgetItem | None = (
                    self.collection_table.item(row_index, 0)
                )

                if (
                    item is not None
                    and item.data(Qt.ItemDataRole.UserRole)
                    == selected_collection_id
                ):
                    self.collection_table.selectRow(row_index)
                    break

    # --------------------------------

    def display_collections(
        self,
        collections: list[CollectionRecord],
    ) -> None:
        self.collection_table.setSortingEnabled(False)
        self.collection_table.setRowCount(len(collections))

        self.collection_table.clearSelection()

        for row_index, collection in enumerate(collections):
            values: list[str] = [
                collection["name"],
                collection["description"],
            ]

            for column_index, value in enumerate(values):
                item: SortableTableWidgetItem = SortableTableWidgetItem(value)
                item.setData(
                    Qt.ItemDataRole.UserRole + 1,
                    value.casefold(),
                )

                self.collection_table.setItem(
                    row_index,
                    column_index,
                    item,
                )

                if (column_index == 0):
                    item.setData(
                        Qt.ItemDataRole.UserRole,
                        collection["collection_id"],
                    )

        self.collection_table.setSortingEnabled(True)
        self.collection_table.sortItems(
            0,
            Qt.SortOrder.AscendingOrder,
        )

        self.collection_media = []
        self.display_collection_media([])

        self.update_selection_buttons()

    # --------------------------------

    def load_selected_collection_media(self) -> None:
        selected_row: int = self.collection_table.currentRow()

        if (selected_row < 0):
            self.collection_media = []
            self.display_collection_media([])
            self.update_selection_buttons()
            return

        name_item: QTableWidgetItem | None = (
            self.collection_table.item(selected_row, 0)
        )

        if (name_item is None):
            return

        collection_id: int = name_item.data(Qt.ItemDataRole.UserRole)

        self.collection_media = get_collection_media(
            self.engine,
            self.user_id,
            collection_id,
        )

        self.apply_media_search()
        self.update_selection_buttons()

    # --------------------------------

    def apply_media_search(self) -> None:
        search_text: str = self.media_search.text().strip().casefold()

        filtered_media: list[CollectionMediaRecord] = [
            record
            for record in self.collection_media
            if (
                search_text in record["title"].casefold()
                or search_text in record["media_type"].casefold()
                or search_text in record["creators"].casefold()
                or search_text in record["year"].casefold()
                or search_text in record["status"].casefold()
                or (
                    record["rating"] is not None
                    and search_text
                    in f'{record["rating"]:g}/10'.casefold()
                )
            )
        ]

        self.display_collection_media(filtered_media)

    # --------------------------------

    def display_collection_media(
        self,
        media: list[CollectionMediaRecord],
    ) -> None:
        self.media_table.setSortingEnabled(False)
        self.media_table.setRowCount(len(media))

        self.media_table.clearSelection()

        for row_index, record in enumerate(media):
            rating: str = (
                f'{record["rating"]:g}/10'
                if (record["rating"] is not None)
                else "—"
            )

            values: list[str] = [
                record["title"],
                record["media_type"],
                record["creators"],
                record["year"],
                record["status"],
                rating,
            ]

            for column_index, value in enumerate(values):
                item: SortableTableWidgetItem = SortableTableWidgetItem(value)

                if (column_index == 3):
                    sort_value = (
                        int(value)
                        if (value.isdigit())
                        else -1
                    )

                elif (column_index == 5):
                    sort_value = (
                        float(record["rating"])
                        if (record["rating"] is not None)
                        else -1.0
                    )

                else:
                    sort_value = value.casefold()

                item.setData(
                    Qt.ItemDataRole.UserRole + 1,
                    sort_value,
                )

                self.media_table.setItem(
                    row_index,
                    column_index,
                    item,
                )

                if (column_index == 0):
                    item.setData(
                        Qt.ItemDataRole.UserRole,
                        record["media_id"],
                    )

        self.media_table.setSortingEnabled(True)
        self.media_table.sortItems(
            0,
            Qt.SortOrder.AscendingOrder,
        )

        self.update_media_selection_buttons()

    # --------------------------------

    def update_selection_buttons(self) -> None:
        has_selection: bool = self.collection_table.currentRow() >= 0

        self.edit_button.setEnabled(has_selection)
        self.delete_button.setEnabled(has_selection)
        self.add_media_button.setEnabled(has_selection)

        if (not has_selection):
            self.remove_media_button.setEnabled(False)

    def update_media_selection_buttons(self) -> None:
        has_selection: bool = (
            self.collection_table.currentRow() >= 0
            and self.media_table.currentRow() >= 0
        )

        self.remove_media_button.setEnabled(has_selection)
        self.edit_media_button.setEnabled(has_selection)

    # --------------------------------

    def open_collection_context_menu(self, position: QPoint) -> None:
        item: QTableWidgetItem | None = (
            self.collection_table.itemAt(position)
        )

        if (item is None):
            return

        self.collection_table.selectRow(item.row())

        menu: QMenu = QMenu(self)

        edit_action   = menu.addAction("Edit Collection")
        delete_action = menu.addAction("Delete Collection")

        selected_action = menu.exec(
            self.collection_table.viewport().mapToGlobal(position)
        )

        if (selected_action == edit_action):
            self.open_edit_collection_dialog()

        elif (selected_action == delete_action):
            self.delete_selected_collection()

    # --------------------------------

    def open_media_context_menu(self, position: QPoint) -> None:
        item: QTableWidgetItem | None = self.media_table.itemAt(position)

        if (item is None):
            return

        self.media_table.selectRow(item.row())

        menu: QMenu = QMenu(self)

        edit_action    = menu.addAction("Open Edit Details")
        details_action = menu.addAction("View Details")

        menu.addSeparator()

        archive_action = menu.addAction("Archive Media")
        remove_action  = menu.addAction("Remove from Collection")

        selected_action = menu.exec(
            self.media_table.viewport().mapToGlobal(position)
        )

        if (selected_action == edit_action):
            self.open_edit_media_dialog()

        elif (selected_action == details_action):
            self.open_media_details_dialog(item.row(), item.column())

        elif (selected_action == archive_action):
            self.archive_selected_media()

        elif (selected_action == remove_action):
            self.remove_selected_media()

    # --------------------------------

    def show_media_details_dialog(self, row: int) -> bool:
        title_item: QTableWidgetItem | None = self.media_table.item(row, 0)

        if (title_item is None):
            return False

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
                    "This media entry could not be found in your library.",
                )

                self.load_selected_collection_media()
                return False

            notes: str | None = get_user_media_notes(
                self.engine,
                self.user_id,
                media_id,
            )

            if (notes is None):
                QMessageBox.warning(
                    self,
                    "Media Not Found",
                    "This media entry could not be found in your library.",
                )

                self.load_selected_collection_media()
                return False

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
                    "This media entry could not be found in your library.",
                )

                self.load_selected_collection_media()
                return False

            dialog: MediaDetailsDialog = MediaDetailsDialog(
                details,
                creators,
                selected_genres,
                attributes,
                user_media["rating"],
                user_media["is_wishlisted"],
                notes,
            )

            dialog.setParent(self, Qt.WindowType.Dialog)

            return (dialog.exec() == QDialog.DialogCode.Accepted)

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Open Media Details",
                f"An error occurred while loading media details:\n\n{error}",
            )

            return False

    # --------------------------------

    def open_media_details_dialog(
        self,
        row: int,
        _column: int,
    ) -> None:
        accepted: bool = self.show_media_details_dialog(row)

        if (accepted):
            self.open_edit_media_dialog()

    # --------------------------------

    def open_edit_media_dialog(self) -> None:
        selected_row: int = self.media_table.currentRow()

        if (selected_row < 0):
            return

        title_item: QTableWidgetItem | None = (
            self.media_table.item(selected_row, 0)
        )

        if (title_item is None):
            return

        media_id: int = title_item.data(Qt.ItemDataRole.UserRole)

        # --------------------------------
        # Load Existing Media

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
            self.load_selected_collection_media()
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
            self.load_selected_collection_media()
            return

        creators: list[tuple[str, str]] = [
            (creator["name"], creator["role"])
            for creator in get_media_creators(self.engine, media_id)
        ]

        user_media: MediaRecord | None = next(
            (
                record
                for record in get_user_media(self.engine, self.user_id)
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
            return

        rating: float | None = user_media["rating"]
        is_wishlisted: bool  = user_media["is_wishlisted"]

        # --------------------------------
        # Create Edit Dialog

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

        # --------------------------------
        # Load Genres and Attributes

        available_genres = get_genres(self.engine)
        dialog.load_genres(available_genres)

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

        selected_genres: list[str] = [
            genre["name"]
            for genre in available_genres
            if (genre["genre_id"] in selected_genre_ids)
        ]

        dialog.notes_button.clicked.disconnect()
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

        # --------------------------------
        # Show Edit Dialog

        result: int = dialog.exec()

        if (result != QDialog.DialogCode.Accepted):
            return

        # --------------------------------
        # Save Changes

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
                if (value is None or value == ""):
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

            self.load_selected_collection_media()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Update Media",
                f"An error occurred while updating media:\n\n{error}",
            )

    # --------------------------------

    def open_add_collection_dialog(self) -> None:
        name: str
        accepted: bool

        name, accepted = QInputDialog.getText(
            self,
            "Add Collection",
            "Collection name:",
        )

        if (not accepted):
            return

        name = name.strip()

        if (not name):
            QMessageBox.warning(
                self,
                "Invalid Collection",
                "Collection name cannot be empty.",
            )
            return

        description: str
        accepted: bool

        description, accepted = QInputDialog.getMultiLineText(
            self,
            "Add Collection",
            "Description:",
        )

        if (not accepted):
            return

        try:
            add_collection(
                self.engine,
                self.user_id,
                name,
                description.strip(),
            )

            self.load_collections()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Add Collection",
                f"An error occurred while adding the collection:\n\n{error}",
            )

    # --------------------------------

    def open_edit_collection_dialog(self) -> None:
        selected_row: int = self.collection_table.currentRow()

        if (selected_row < 0):
            return

        name_item: QTableWidgetItem | None = (
            self.collection_table.item(selected_row, 0)
        )

        description_item: QTableWidgetItem | None = (
            self.collection_table.item(selected_row, 1)
        )

        if (name_item is None):
            return

        collection_id: int = name_item.data(Qt.ItemDataRole.UserRole)

        current_name: str = name_item.text()

        current_description: str = (
            description_item.text()
            if (description_item is not None)
            else ""
        )

        name: str
        accepted: bool

        name, accepted = QInputDialog.getText(
            self,
            "Edit Collection",
            "Collection name:",
            text = current_name,
        )

        if (not accepted):
            return

        name = name.strip()

        if (not name):
            QMessageBox.warning(
                self,
                "Invalid Collection",
                "Collection name cannot be empty.",
            )
            return

        description: str
        accepted: bool

        description, accepted = QInputDialog.getMultiLineText(
            self,
            "Edit Collection",
            "Description:",
            current_description,
        )

        if (not accepted):
            return

        try:
            update_collection(
                self.engine,
                self.user_id,
                collection_id,
                name,
                description.strip(),
            )

            self.load_collections()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Update Collection",
                f"An error occurred while updating the collection:\n\n{error}",
            )

    # --------------------------------

    def delete_selected_collection(self) -> None:
        selected_row: int = self.collection_table.currentRow()

        if (selected_row < 0):
            return

        name_item: QTableWidgetItem | None = (
            self.collection_table.item(selected_row, 0)
        )

        if (name_item is None):
            return

        collection_id: int   = name_item.data(Qt.ItemDataRole.UserRole)
        collection_name: str = name_item.text()

        confirmation: QMessageBox.StandardButton = QMessageBox.question(
            self,
            "Delete Collection",
            f'Are you sure you want to delete "{collection_name}"?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if (confirmation != QMessageBox.StandardButton.Yes):
            return

        try:
            delete_collection(
                self.engine,
                self.user_id,
                collection_id,
            )

            self.load_collections()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Delete Collection",
                f"An error occurred while deleting the collection:\n\n{error}",
            )

    # --------------------------------

    def open_add_media_dialog(self) -> None:
        selected_row: int = self.collection_table.currentRow()

        if (selected_row < 0):
            return

        name_item: QTableWidgetItem | None = (
            self.collection_table.item(selected_row, 0)
        )

        if (name_item is None):
            return

        collection_id: int = name_item.data(Qt.ItemDataRole.UserRole)

        existing_media_ids: set[int] = {
            record["media_id"]
            for record in self.collection_media
        }

        available_media: list[MediaRecord] = [
            record
            for record in get_user_media(self.engine, self.user_id)
            if (record["media_id"] not in existing_media_ids)
        ]

        if (not available_media):
            QMessageBox.information(
                self,
                "No Available Media",
                "All media in your library are already in this collection.",
            )
            return

        dialog: QDialog = QDialog(self)
        dialog.setWindowTitle("Add Media to Collection")
        dialog.resize(500, 400)

        dialog_layout: QVBoxLayout = QVBoxLayout(dialog)

        media_list: CheckableListWidget = CheckableListWidget()

        for record in available_media:
            display_text: str = (
                f'{record["title"]} — {record["media_type"]}'
            )

            if (record["year"]):
                display_text += f' ({record["year"]})'

            if (record["creators"]):
                display_text += f' — {record["creators"]}'

            media_list.add_checkable_item(
                display_text,
                record["media_id"],
            )

        dialog_layout.addWidget(media_list)

        button_box: QDialogButtonBox = QDialogButtonBox()

        button_box.addButton(
            QDialogButtonBox.StandardButton.Ok
        )

        button_box.addButton(
            QDialogButtonBox.StandardButton.Cancel
        )

        button_box.accepted.connect(dialog.accept)
        button_box.rejected.connect(dialog.reject)

        dialog_layout.addWidget(button_box)

        if (dialog.exec() != QDialog.DialogCode.Accepted):
            return

        selected_media_ids: list[int] = media_list.get_checked_data()

        if (not selected_media_ids):
            return

        try:
            for media_id in selected_media_ids:
                add_media_to_collection(
                    self.engine,
                    self.user_id,
                    collection_id,
                    media_id,
                )

            self.load_selected_collection_media()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Add Media",
                f"An error occurred while adding media:\n\n{error}",
            )

            self.load_selected_collection_media()

    # --------------------------------

    def archive_selected_media(self) -> None:
        media_row: int = self.media_table.currentRow()

        if (media_row < 0):
            return

        media_item: QTableWidgetItem | None = (
            self.media_table.item(media_row, 0)
        )

        if (media_item is None):
            return

        media_id: int    = media_item.data(Qt.ItemDataRole.UserRole)
        media_title: str = media_item.text()

        confirmation: QMessageBox.StandardButton = QMessageBox.question(
            self,
            "Archive Media",
            (
                f'Are you sure you want to archive "{media_title}"?'
                "\n\n"
                "It will be removed from your Library and Collections. "
                "You can restore it later from Archives."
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

            self.collection_media = [
                record
                for record in self.collection_media
                if (record["media_id"] != media_id)
            ]

            self.apply_media_search()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Archive Media",
                f"An error occurred while archiving media:\n\n{error}",
            )

    # --------------------------------

    def remove_selected_media(self) -> None:
        collection_row: int = self.collection_table.currentRow()
        media_row: int      = self.media_table.currentRow()

        if (collection_row < 0 or media_row < 0):
            return

        collection_item: QTableWidgetItem | None = (
            self.collection_table.item(collection_row, 0)
        )

        media_item: QTableWidgetItem | None = (
            self.media_table.item(media_row, 0)
        )

        if (collection_item is None or media_item is None):
            return

        collection_id: int = collection_item.data(
            Qt.ItemDataRole.UserRole
        )

        media_id: int = media_item.data(
            Qt.ItemDataRole.UserRole
        )

        media_title: str = media_item.text()

        confirmation: QMessageBox.StandardButton = QMessageBox.question(
            self,
            "Remove Media",
            f'Remove "{media_title}" from this collection?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if (confirmation != QMessageBox.StandardButton.Yes):
            return

        try:
            remove_media_from_collection(
                self.engine,
                self.user_id,
                collection_id,
                media_id,
            )

            self.load_selected_collection_media()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Remove Media",
                f"An error occurred while removing media:\n\n{error}",
            )

# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
