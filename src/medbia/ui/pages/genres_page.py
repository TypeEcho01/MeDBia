# ui/pages/genres_page.py

from sqlalchemy import Engine

from PySide6.QtCore import Qt, QPoint
from PySide6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QInputDialog,
    QMessageBox,
    QMenu,
    QLineEdit
)

from medbia.ui.pages.base_page import BasePage

from medbia.services.genre_service import (
    GenreRecord,
    add_genre,
    delete_genre,
    get_genres,
    update_genre,
)

from sqlalchemy.exc import IntegrityError


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

class SortableTableWidgetItem(QTableWidgetItem):

    def __lt__(self, other: QTableWidgetItem) -> bool:
        self_value = self.data(Qt.ItemDataRole.UserRole + 1)
        other_value = other.data(Qt.ItemDataRole.UserRole + 1)

        return self_value < other_value


class GenresPage(BasePage):

    def __init__(self, engine: Engine) -> None:
        super().__init__()

        self.engine: Engine = engine

        header_layout: QHBoxLayout = QHBoxLayout()

        title: QLabel = QLabel("Genres")
        title.setStyleSheet("font-size: 24px; font-weight: bold;")

        self.add_button: QPushButton = QPushButton("Add Genre")
        self.add_button.clicked.connect(self.open_add_genre_dialog)

        self.edit_button: QPushButton = QPushButton("Edit Genre")
        self.edit_button.clicked.connect(self.open_edit_genre_dialog)

        self.delete_button: QPushButton = QPushButton("Delete Genre")
        self.delete_button.clicked.connect(self.open_delete_genre_dialog)

        header_layout.addWidget(title)

        header_layout.addStretch()

        header_layout.addWidget(self.delete_button)
        header_layout.addWidget(self.edit_button)
        header_layout.addWidget(self.add_button)

        self.layout.addLayout(header_layout)

        self.genre_search: QLineEdit = QLineEdit()
        self.genre_search.setPlaceholderText("Search genres...")
        self.genre_search.textChanged.connect(self.apply_genre_search)
        self.layout.addWidget(self.genre_search)

        self.genre_table: QTableWidget = QTableWidget()

        self.genre_table.setColumnCount(2)
        self.genre_table.setHorizontalHeaderLabels([
            "Name",
            "Description",
        ])

        self.genre_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        self.genre_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        self.genre_table.setSelectionMode(
            QTableWidget.SelectionMode.SingleSelection
        )

        self.genre_table.itemSelectionChanged.connect(
            self.update_selection_buttons
        )

        self.edit_button.setEnabled(False)
        self.delete_button.setEnabled(False)

        self.genre_table.verticalHeader().setVisible(False)

        header: QHeaderView = self.genre_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)

        self.genre_table.verticalHeader().setDefaultSectionSize(36)
        self.genre_table.setSortingEnabled(True)
        self.genre_table.sortItems(0, Qt.SortOrder.AscendingOrder)

        self.genre_table.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )

        self.genre_table.customContextMenuRequested.connect(
            self.open_genre_context_menu
        )

        header.setMinimumHeight(36)
        header.setDefaultAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )

        self.layout.addWidget(self.genre_table)

        self.genre_records: list[GenreRecord] = []

        self.load_genres()

    # --------------------------------

    def load_genres(self) -> None:
        self.genre_records = get_genres(self.engine)
        self.apply_genre_search()

    # --------------------------------

    def apply_genre_search(self) -> None:
        search_text: str = self.genre_search.text().strip().casefold()

        filtered_genres: list[GenreRecord] = [
            genre
            for genre in self.genre_records
            if (
                search_text in genre["name"].casefold()
                or search_text in genre["description"].casefold()
            )
        ]

        self.display_genres(filtered_genres)

    # --------------------------------

    def display_genres(self, genres: list[GenreRecord]) -> None:
        self.genre_table.setSortingEnabled(False)
        self.genre_table.setRowCount(len(genres))

        for row_index, genre in enumerate(genres):
            values: list[str] = [
                genre["name"],
                genre["description"],
            ]

            for column_index, value in enumerate(values):
                item: SortableTableWidgetItem = SortableTableWidgetItem(value)
                sort_value: str = value.casefold()
                item.setData(Qt.ItemDataRole.UserRole + 1, sort_value)
                self.genre_table.setItem(row_index, column_index, item)

                if (column_index == 0):
                    item.setData(
                        Qt.ItemDataRole.UserRole,
                        genre["genre_id"],
                    )

        self.genre_table.setSortingEnabled(True)
        self.genre_table.sortItems(0, Qt.SortOrder.AscendingOrder)
    # --------------------------------

    def update_selection_buttons(self) -> None:
        has_selection: bool = self.genre_table.currentRow() >= 0

        self.edit_button.setEnabled(has_selection)
        self.delete_button.setEnabled(has_selection)

    # --------------------------------

    def open_add_genre_dialog(self) -> None:
        name: str
        accepted: bool

        name, accepted = QInputDialog.getText(
            self,
            "Add Genre",
            "Genre Name:",
        )

        if (not accepted):
            return

        name = name.strip()

        if (not name):
            QMessageBox.warning(
                self,
                "Missing Name",
                "Please enter a genre name.",
            )
            return

        description: str
        accepted: bool

        description, accepted = QInputDialog.getMultiLineText(
            self,
            "Add Genre",
            "Description:",
        )

        if (not accepted):
            return

        try:
            add_genre(
                self.engine,
                name,
                description.strip(),
            )

            self.load_genres()


        except IntegrityError:
            QMessageBox.warning(
                self,
                "Duplicate Genre",
                f"A genre named '{name}' already exists.",
            )

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Add Genre",
                f"An error occurred while adding the genre:\n\n{error}",
            )

    # --------------------------------

    def open_edit_genre_dialog(self) -> None:
        selected_row: int = self.genre_table.currentRow()

        if (selected_row < 0):
            QMessageBox.information(
                self,
                "No Genre Selected",
                "Please select a genre to edit.",
            )
            return

        genre_id: int = self.genre_table.item(
            selected_row,
            0,
        ).data(Qt.ItemDataRole.UserRole)

        genre: GenreRecord = next(
            record
            for record in self.genre_records
            if (record["genre_id"] == genre_id)
        )

        name: str
        accepted: bool

        name, accepted = QInputDialog.getText(
            self,
            "Edit Genre",
            "Genre Name:",
            text = genre["name"],
        )

        if (not accepted):
            return

        name = name.strip()

        if (not name):
            QMessageBox.warning(
                self,
                "Missing Name",
                "Please enter a genre name.",
            )
            return

        description: str
        accepted: bool

        description, accepted = QInputDialog.getMultiLineText(
            self,
            "Edit Genre",
            "Description:",
            text = genre["description"],
        )

        if (not accepted):
            return

        try:
            update_genre(
                self.engine,
                genre_id,
                name,
                description.strip(),
            )

            self.load_genres()


        except IntegrityError:
            QMessageBox.warning(
                self,
                "Duplicate Genre",
                f"A genre named '{name}' already exists.",
            )

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Update Genre",
                f"An error occurred while updating the genre:\n\n{error}",
            )

    # --------------------------------

    def open_delete_genre_dialog(self) -> None:
        selected_row: int = self.genre_table.currentRow()

        if (selected_row < 0):
            QMessageBox.information(
                self,
                "No Genre Selected",
                "Please select a genre to delete.",
            )
            return

        genre_id: int = self.genre_table.item(
            selected_row,
            0,
        ).data(Qt.ItemDataRole.UserRole)

        genre: GenreRecord = next(
            record
            for record in self.genre_records
            if (record["genre_id"] == genre_id)
        )

        confirmation: QMessageBox.StandardButton = QMessageBox.question(
            self,
            "Delete Genre",
            f"Are you sure you want to delete '{genre['name']}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if (confirmation != QMessageBox.StandardButton.Yes):
            return

        try:
            delete_genre(
                self.engine,
                genre_id,
            )

            self.load_genres()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Delete Genre",
                f"An error occurred while deleting the genre:\n\n{error}",
            )

    # --------------------------------

    def open_genre_context_menu(self, position: QPoint) -> None:
        item: QTableWidgetItem | None = self.genre_table.itemAt(position)

        if (item is None):
            return

        self.genre_table.selectRow(item.row())

        menu: QMenu = QMenu(self)

        edit_action = menu.addAction("Edit Genre")
        delete_action = menu.addAction("Delete Genre")

        selected_action = menu.exec(
            self.genre_table.viewport().mapToGlobal(position)
        )

        if (selected_action == edit_action):
            self.open_edit_genre_dialog()

        elif (selected_action == delete_action):
            self.open_delete_genre_dialog()


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
