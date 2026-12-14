# ui/dialogs/add_media_dialog.py

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from PySide6.QtCore import QDate, Qt

from medbia.services.genre_service import GenreRecord


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

class AddMediaDialog(QDialog):

    def __init__(self) -> None:
        super().__init__()

        self.setWindowTitle("Add Media")
        self.setMinimumWidth(450)

        layout: QVBoxLayout = QVBoxLayout(self)
        self.form_layout: QFormLayout = QFormLayout()

        # --------------------------------

        self.title_input: QLineEdit = QLineEdit()
        self.title_input.setPlaceholderText("Enter a title...")

        self.type_input: QComboBox = QComboBox()
        self.type_input.addItems([
            "Book",
            "Film",
            "Television Show",
            "Video Game",
            "Podcast",
        ])

        # --------------------------------

        self.creator_input: QLineEdit = QLineEdit()
        self.creator_input.setPlaceholderText("Enter a creator...")

        self.role_input: QComboBox = QComboBox()
        self.role_input.setEditable(True)
        self.role_input.addItems([
            "Author",
            "Director",
            "Developer",
            "Writer",
            "Actor",
            "Producer",
            "Composer",
            "Artist",
            "Host",
            "Creator",
        ])

        creator_input_layout: QHBoxLayout = QHBoxLayout()
        creator_input_layout.addWidget(self.creator_input, 2)
        creator_input_layout.addWidget(self.role_input, 2)

        self.add_creator_button: QPushButton = QPushButton("Add")
        self.add_creator_button.clicked.connect(self.add_creator)

        creator_input_layout.addWidget(self.add_creator_button)

        self.creator_list: QListWidget = QListWidget()
        self.creator_list.setMinimumHeight(100)

        self.remove_creator_button: QPushButton = QPushButton("Remove Selected")
        self.remove_creator_button.clicked.connect(self.remove_creator)

        creator_list_layout: QVBoxLayout = QVBoxLayout()
        creator_list_layout.addWidget(self.creator_list)
        creator_list_layout.addWidget(self.remove_creator_button)

        # --------------------------------

        self.genre_list: QListWidget = QListWidget()
        self.genre_list.setMinimumHeight(100)

        self.genre_list.setSelectionMode(
            QListWidget.SelectionMode.NoSelection
        )

        self.genre_list.itemClicked.connect(
            self.toggle_genre_selection
        )

        genre_list_layout: QVBoxLayout = QVBoxLayout()
        genre_list_layout.addWidget(self.genre_list)

        # --------------------------------

        self.has_release_date: QCheckBox = QCheckBox("Specify release date")

        self.release_date_input: QDateEdit = QDateEdit()
        self.release_date_input.setCalendarPopup(True)
        self.release_date_input.setDisplayFormat("yyyy-MM-dd")
        self.release_date_input.setDate(QDate.currentDate())
        self.release_date_input.setEnabled(False)

        self.has_release_date.toggled.connect(
            self.release_date_input.setEnabled
        )

        self.status_input: QComboBox = QComboBox()
        self.status_input.addItems([
            "Planned",
            "In Progress",
            "Completed",
            "On Hold",
            "Dropped",
        ])

        # --------------------------------

        self.form_layout.addRow("Title:", self.title_input)
        self.form_layout.addRow("Media Type:", self.type_input)
        self.form_layout.addRow("Creator:", creator_input_layout)
        self.form_layout.addRow("Creators:", creator_list_layout)
        self.form_layout.addRow("Genres:", genre_list_layout)
        self.form_layout.addRow("Release Date:", self.has_release_date)
        self.form_layout.addRow("", self.release_date_input)
        self.form_layout.addRow("Status:", self.status_input)

        layout.addLayout(self.form_layout)

        # --------------------------------

        buttons: QDialogButtonBox = QDialogButtonBox()

        buttons.addButton(
            QDialogButtonBox.StandardButton.Save
        )

        buttons.addButton(
            QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

    # --------------------------------

    def add_creator(self) -> None:
        creator: str = self.creator_input.text().strip()
        role: str = self.role_input.currentText().strip()

        if (not creator):
            self.creator_input.setFocus()
            return

        if (not role):
            role = "Creator"

        self.creator_list.addItem(f"{creator}  —  {role}")

        self.creator_input.clear()
        self.creator_input.setFocus()

    # --------------------------------

    def get_creator_assignments(self) -> list[tuple[str, str]]:
        assignments: list[tuple[str, str]] = []

        for index in range(self.creator_list.count()):
            item: QListWidgetItem | None = self.creator_list.item(index)

            if (item is None):
                continue

            creator: str
            role: str

            creator, role = item.text().rsplit(" — ", 1)

            assignments.append((creator, role))

        return assignments

    # --------------------------------

    def load_genres(self, genres: list[GenreRecord]) -> None:
        self.genre_list.clear()

        for genre in genres:
            item: QListWidgetItem = QListWidgetItem(
                f'[    ]  {genre["name"]}'
            )

            item.setData(
                Qt.ItemDataRole.UserRole,
                genre["genre_id"],
            )

            item.setData(
                Qt.ItemDataRole.UserRole + 1,
                genre["name"],
            )

            item.setData(
                Qt.ItemDataRole.UserRole + 2,
                False,
            )

            self.genre_list.addItem(item)

    # --------------------------------

    def toggle_genre_selection(
        self,
        item: QListWidgetItem,
    ) -> None:
        is_selected: bool = bool(
            item.data(Qt.ItemDataRole.UserRole + 2)
        )

        is_selected = not is_selected

        genre_name: str = item.data(
            Qt.ItemDataRole.UserRole + 1
        )

        item.setData(
            Qt.ItemDataRole.UserRole + 2,
            is_selected,
        )

        item.setText(
            f'[{"✓" if is_selected else "    "}]  {genre_name}'
        )

    # --------------------------------

    def set_selected_genre_ids(
        self,
        selected_genre_ids: list[int],
    ) -> None:
        for index in range(self.genre_list.count()):
            item: QListWidgetItem | None = self.genre_list.item(index)

            if (item is None):
                continue

            genre_id: int = item.data(Qt.ItemDataRole.UserRole)
            is_selected: bool = genre_id in selected_genre_ids

            genre_name: str = item.data(
                Qt.ItemDataRole.UserRole + 1
            )

            item.setData(
                Qt.ItemDataRole.UserRole + 2,
                is_selected,
            )

            item.setText(
                f'[{"✓" if is_selected else "    "}]  {genre_name}'
            )

    # --------------------------------

    def get_selected_genre_ids(self) -> list[int]:
        genre_ids: list[int] = []

        for index in range(self.genre_list.count()):
            item: QListWidgetItem | None = self.genre_list.item(index)

            if (item is None):
                continue

            is_selected: bool = bool(
                item.data(Qt.ItemDataRole.UserRole + 2)
            )

            if (is_selected):
                genre_id: int = item.data(Qt.ItemDataRole.UserRole)
                genre_ids.append(genre_id)

        return genre_ids

    # --------------------------------

    def remove_creator(self) -> None:
        selected_item: QListWidgetItem | None = self.creator_list.currentItem()

        if (selected_item is None):
            return

        self.creator_list.takeItem(
            self.creator_list.row(selected_item)
        )

    # --------------------------------

    def accept(self) -> None:
        title: str = self.title_input.text().strip()

        if (not title):
            QMessageBox.warning(
                self,
                "Missing Title",
                "Please enter a title for the media.",
            )
            self.title_input.setFocus()
            return

        assignments: list[tuple[str, str]] = self.get_creator_assignments()

        if (len(assignments) != len(set(assignments))):
            QMessageBox.warning(
                self,
                "Duplicate Creator",
                "The same creator cannot be assigned the same role more than once.",
            )
            return

        super().accept()


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
