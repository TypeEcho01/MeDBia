# ui/dialogs/add_media_dialog.py

from collections.abc import Mapping

from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import (
    QAbstractScrollArea, QApplication, QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QScrollBar, QVBoxLayout,
    QWidget,
    QScrollArea,
    QGroupBox,
    QTextEdit, QSizePolicy,
)

from PySide6.QtCore import QDate, QEvent, QObject, Qt

from sqlalchemy import Engine

from medbia.services.genre_service import GenreRecord

from medbia.services.media_type_service import (
    MediaTypeRecord,
    get_available_media_types,
)

from medbia.services.media_type_attribute_service import (
    MediaTypeAttributeRecord,
    get_media_type_attributes,
)

from medbia.ui.widgets.checkable_list_widget import (
    CheckableListWidget,
    CheckableListWidgetItem,
)

from medbia.services.media_attribute_value_service import (
    parse_media_attribute_value,
)


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————


class NestedScrollRouter(QObject):

    def __init__(
        self,
        inner_scroll_areas: tuple[QAbstractScrollArea, ...],
    ) -> None:
        super().__init__()

        self.inner_scroll_areas = inner_scroll_areas

        application = QApplication.instance()

        if (application is not None):
            application.installEventFilter(self)

    # --------------------------------

    def get_inner_scroll_area(
        self,
        watched: QWidget,
    ) -> QAbstractScrollArea | None:
        for scroll_area in self.inner_scroll_areas:
            if (
                watched is scroll_area
                or scroll_area.isAncestorOf(watched)
            ):
                return scroll_area

        return None

    # --------------------------------

    def eventFilter(self, watched, event) -> bool:
        if (event.type() != QEvent.Type.Wheel):
            return super().eventFilter(watched, event)

        if (not isinstance(watched, QWidget)):
            return super().eventFilter(watched, event)

        inner_area = self.get_inner_scroll_area(watched)

        if (inner_area is None):
            return super().eventFilter(watched, event)

        scrollbar = inner_area.verticalScrollBar()

        delta: float = (
            event.pixelDelta().y()
            if event.pixelDelta().y() != 0
            else (event.angleDelta().y() / 120) * 115
        )

        if (delta == 0):
            return True

        scrollbar.setValue(
            round(scrollbar.value() - delta)
        )

        event.accept()
        return True


class AddMediaDialog(QDialog):

    def __init__(
            self,
            engine: Engine,
            user_id: int,
    ) -> None:
        super().__init__()

        self.engine: Engine = engine
        self.user_id: int = user_id

        self.media_types: list[MediaTypeRecord] = []
        self.attributes: list[MediaTypeAttributeRecord] = []

        self.attribute_inputs: dict[int, QWidget] = {}

        self.setWindowTitle("Add Media")
        self.setMinimumSize(700, 650)
        self.resize(800, 750)

        layout: QVBoxLayout = QVBoxLayout(self)
        self.form_layout: QFormLayout = QFormLayout()
        self.form_layout.setFieldGrowthPolicy(
            QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow
        )

        # --------------------------------

        self.title_input: QLineEdit = QLineEdit()
        self.title_input.setPlaceholderText("Enter a title...")

        self.type_input: QComboBox = QComboBox()

        # --------------------------------
        # Attributes

        self.attribute_layout: QVBoxLayout = QVBoxLayout()
        self.attribute_layout.setSpacing(10)
        self.attribute_layout.setContentsMargins(8, 8, 8, 8)

        self.attribute_container: QWidget = QWidget()
        self.attribute_container.setLayout(self.attribute_layout)

        self.attribute_scroll: QScrollArea = QScrollArea()

        self.attribute_scroll.setWidgetResizable(True)
        self.attribute_scroll.setWidget(self.attribute_container)
        self.attribute_scroll.setFrameShape(QScrollArea.Shape.NoFrame)

        self.attribute_group: QGroupBox = QGroupBox("Attributes (0)")
        self.attribute_group.setFixedHeight(230)

        self.attribute_group_layout: QVBoxLayout = QVBoxLayout(self.attribute_group)
        self.attribute_group_layout.addWidget(self.attribute_scroll)

        # --------------------------------
        # Notes

        self.notes_input: QTextEdit = QTextEdit()
        self.notes_input.setPlaceholderText("Add notes about this media...")
        self.notes_input.setMinimumHeight(90)
        self.notes_input.setMaximumHeight(90)
        self.notes_input.setAcceptRichText(False)

        self.notes_group: QGroupBox = QGroupBox("Notes")
        notes_layout: QVBoxLayout = QVBoxLayout(self.notes_group)
        notes_layout.addWidget(self.notes_input)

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
        self.creator_list.setMinimumHeight(60)
        self.creator_list.setMaximumHeight(120)

        self.remove_creator_button: QPushButton = QPushButton("Remove Selected")
        self.remove_creator_button.clicked.connect(self.remove_creator)

        creator_list_layout: QVBoxLayout = QVBoxLayout()
        creator_list_layout.addWidget(self.creator_list)
        creator_list_layout.addWidget(self.remove_creator_button)

        # --------------------------------

        self.genre_list: CheckableListWidget = CheckableListWidget()
        self.genre_list.setMinimumHeight(100)
        self.genre_list.setMaximumHeight(180)

        self.genre_group: QGroupBox = QGroupBox("Genres")
        genre_group_layout: QVBoxLayout = QVBoxLayout(self.genre_group)
        genre_group_layout.addWidget(self.genre_list)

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

        self.wishlist_input: QCheckBox = QCheckBox("Add to Wishlist")
        self.rating_input: QComboBox = QComboBox()

        self.rating_input.addItem("—", None)

        for step in range(21):
            rating_value: float = (step / 2)
            self.rating_input.addItem(
                f"{rating_value:.1f}",
                rating_value,
            )

        # --------------------------------
        # Non-Scrollable Sections

        self.form_layout.addRow("Title:", self.title_input)
        self.form_layout.addRow("Media Type:", self.type_input)
        self.form_layout.addRow("Creator:", creator_input_layout)
        self.form_layout.addRow("Creators:", creator_list_layout)

        self.form_layout.addRow("Release Date:", self.has_release_date)
        self.form_layout.addRow("", self.release_date_input)

        self.form_layout.addRow("Status:", self.status_input)
        self.form_layout.addRow("Wishlist:", self.wishlist_input)
        self.form_layout.addRow("Rating:", self.rating_input)

        # --------------------------------
        # Scrollable Sections

        self.form_layout.addRow(self.attribute_group)
        self.form_layout.addRow(self.genre_group)
        self.form_layout.addRow(self.notes_group)

        # --------------------------------
        # Main Form Scroll Area

        self.form_container: QWidget = QWidget()

        form_container_layout: QVBoxLayout = QVBoxLayout(self.form_container)
        form_container_layout.addLayout(self.form_layout)

        self.form_scroll: QScrollArea = QScrollArea()
        self.form_scroll.setWidgetResizable(True)
        self.form_scroll.setWidget(self.form_container)
        self.form_scroll.setFrameShape(QScrollArea.Shape.NoFrame)

        layout.addWidget(self.form_scroll)

        self.wheel_router: NestedScrollRouter = NestedScrollRouter(
            (
                self.attribute_scroll,
                self.genre_list,
                self.notes_input,
            ),
        )

        # --------------------------------

        buttons: QDialogButtonBox = QDialogButtonBox()

        save_button: QPushButton = buttons.addButton(
            QDialogButtonBox.StandardButton.Save
        )

        cancel_button: QPushButton = buttons.addButton(
            QDialogButtonBox.StandardButton.Cancel
        )

        for (button) in (save_button, cancel_button):
            button.setFixedSize(100, 32)
            button.setCursor(Qt.CursorShape.PointingHandCursor)

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

        # --------------------------------
        # Initialize Media Types

        self.type_input.currentIndexChanged.connect(
            self.load_attributes
        )

        self.load_media_types()

    # ==================================================================================================================
    # Media types and attributes
    # ==================================================================================================================

    def load_media_types(self) -> None:
        self.type_input.blockSignals(True)

        self.type_input.clear()

        self.media_types = get_available_media_types(
            self.engine,
            self.user_id,
        )

        for media_type in self.media_types:
            self.type_input.addItem(
                media_type["name"],
                media_type["media_type_id"],
            )

        self.type_input.setEnabled(bool(self.media_types))
        self.type_input.blockSignals(False)

        self.load_attributes()

    # --------------------------------

    def get_selected_media_type_id(self) -> int | None:
        media_type_id: int | None = self.type_input.currentData()

        return media_type_id

    # --------------------------------

    def load_attributes(self) -> None:
        self.clear_attribute_inputs()

        media_type_id: int | None = self.get_selected_media_type_id()

        if (media_type_id is None):
            self.attributes = []
            self.attribute_group.setTitle("Attributes (0)")
            return

        self.attributes = get_media_type_attributes(
            self.engine,
            self.user_id,
            media_type_id,
        )

        self.attribute_group.setTitle(
            f"Attributes ({len(self.attributes)})"
        )

        for index, attribute in enumerate(self.attributes, start=1):
            self.add_attribute_input(attribute, index)

    # --------------------------------

    def clear_attribute_inputs(self) -> None:
        self.attribute_inputs.clear()

        while (self.attribute_layout.count()):
            item = self.attribute_layout.takeAt(0)

            if (item is None):
                continue

            widget: QWidget | None = item.widget()

            if (widget is not None):
                widget.setParent(None)
                widget.deleteLater()

    # --------------------------------


    def add_attribute_input(
            self,
            attribute: MediaTypeAttributeRecord,
            index: int,
    ) -> None:
        attribute_id: int = attribute["attribute_id"]
        data_type: str = attribute["data_type"]

        # --------------------------------
        # Create Input

        if (data_type == "BOOLEAN"):
            widget: QComboBox = QComboBox()
            widget.addItem("", None)
            widget.addItem("Yes", True)
            widget.addItem("No", False)

        else:
            widget = QLineEdit()

            if (data_type == "INTEGER"):
                widget.setPlaceholderText("Enter a whole number...")

            elif (data_type == "REAL"):
                widget.setPlaceholderText("Enter a number...")

            elif (data_type == "DATE"):
                widget.setPlaceholderText("YYYY-MM-DD")

            elif (data_type == "URL"):
                widget.setPlaceholderText("https://...")

            else:
                widget.setPlaceholderText(
                    f"Enter {attribute['name'].lower()}..."
                )

        self.attribute_inputs[attribute_id] = widget

        # --------------------------------
        # Create Attribute Section

        section_layout: QVBoxLayout = QVBoxLayout()
        section_layout.setContentsMargins(0, 6, 0, 6)
        section_layout.setSpacing(6)

        # --------------------------------
        # Attribute Number and Name

        header_layout: QHBoxLayout = QHBoxLayout()
        header_layout.setSpacing(8)

        number_label: QLabel = QLabel(f"{index:02d}")
        number_label.setFixedWidth(24)
        number_label.setAlignment(Qt.AlignmentFlag.AlignLeft)

        number_label.setStyleSheet("""
            color: #6FA8DC;
            font-size: 12px;
            font-weight: bold;
        """)

        label_text: str = attribute["name"]

        if (attribute["is_required"]):
            label_text += " (Required)"

        label: QLabel = QLabel(label_text)
        label.setToolTip(attribute["description"] or "")

        header_layout.addWidget(number_label)
        header_layout.addWidget(label)
        header_layout.addStretch()

        section_layout.addLayout(header_layout)
        section_layout.addWidget(widget)

        # --------------------------------
        # Description

        description: str = attribute["description"] or ""

        if (description):
            description_label: QLabel = QLabel(description)
            description_label.setStyleSheet("color: #A0A0A0;")
            description_label.setWordWrap(True)

            section_layout.addWidget(description_label)

        # --------------------------------
        # Add Section to Attribute Layout

        container: QWidget = QWidget()
        container.setLayout(section_layout)

        self.attribute_layout.addWidget(container)

    # --------------------------------

    def get_attribute_values(
            self,
    ) -> dict[int, str | int | float | bool | None]:
        values: dict[int, str | int | float | bool | None] = {}

        for attribute in self.attributes:
            attribute_id: int = attribute["attribute_id"]
            data_type: str = attribute["data_type"]

            widget: QWidget | None = self.attribute_inputs.get(attribute_id)

            if (widget is None):
                continue

            if (isinstance(widget, QComboBox)):
                raw_value = widget.currentData()

            elif (isinstance(widget, QLineEdit)):
                raw_value = widget.text().strip() or None

            else:
                continue

            values[attribute_id] = parse_media_attribute_value(
                data_type,
                raw_value,
            )

        return values

    # --------------------------------

    def set_attribute_values(
            self,
            values: Mapping[int, str | bool | None],
    ) -> None:
        for attribute_id, value in values.items():
            widget: QWidget | None = self.attribute_inputs.get(attribute_id)

            if (widget is None):
                continue

            if (isinstance(widget, QComboBox)):
                widget.setCurrentIndex(
                    widget.findData(value)
                )

            elif (isinstance(widget, QLineEdit)):
                widget.setText(
                    str(value) if value is not None else ""
                )

    # --------------------------------
    # Notes

    def get_notes(self) -> str:
        return self.notes_input.toPlainText().strip()


    def set_notes(self, notes: str) -> None:
        self.notes_input.setPlainText(notes)

    # ==================================================================================================================
    # Creators
    # ==================================================================================================================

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

    def remove_creator(self) -> None:
        selected_item: QListWidgetItem | None = self.creator_list.currentItem()

        if (selected_item is None):
            return

        self.creator_list.takeItem(
            self.creator_list.row(selected_item)
        )

    # ==================================================================================================================
    # Genres
    # ==================================================================================================================

    def load_genres(self, genres: list[GenreRecord]) -> None:
        self.genre_list.clear()

        for genre in genres:
            self.genre_list.add_checkable_item(
                genre["name"],
                genre["genre_id"],
            )

    # --------------------------------

    def set_selected_genre_ids(
        self,
        selected_genre_ids: list[int],
    ) -> None:
        for index in range(self.genre_list.count()):
            item: CheckableListWidgetItem | None = self.genre_list.item(index)

            if (item is None):
                continue

            genre_id: int = item.data(Qt.ItemDataRole.UserRole)

            self.genre_list.set_item_checked(
                item,
                genre_id in selected_genre_ids,
            )

    # --------------------------------

    def get_selected_genre_ids(self) -> list[int]:
        return self.genre_list.get_checked_data()

    # ==================================================================================================================
    # Validation
    # ==================================================================================================================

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

        if (self.get_selected_media_type_id() is None):
            QMessageBox.warning(
                self,
                "Missing Media Type",
                "Please select a media type.",
            )
            self.type_input.setFocus()
            return

        values: dict[int, str | int | float | bool | None] = {}

        for attribute in self.attributes:
            attribute_id: int = attribute["attribute_id"]
            data_type: str = attribute["data_type"]
            attribute_name: str = attribute["name"]

            widget: QWidget | None = self.attribute_inputs.get(attribute_id)

            if (widget is None):
                continue

            if (isinstance(widget, QComboBox)):
                raw_value = widget.currentData()

            elif (isinstance(widget, QLineEdit)):
                raw_value = widget.text().strip() or None

            else:
                continue

            # --------------------------------
            # Validate Data Type

            try:
                value = parse_media_attribute_value(
                    data_type,
                    raw_value,
                )

            except ValueError as error:
                QMessageBox.warning(
                    self,
                    "Invalid Attribute Value",
                    f"Invalid value for '{attribute_name}':\n\n{error}",
                )

                widget.setFocus()

                if (isinstance(widget, QLineEdit)):
                    widget.selectAll()

                return

            values[attribute_id] = value

            # --------------------------------
            # Validate Required Attributes

            if (
                attribute["is_required"]
                and (
                    value is None
                    or (
                        isinstance(value, str)
                        and not value.strip()
                    )
                )
            ):
                QMessageBox.warning(
                    self,
                    "Missing Required Attribute",
                    f"Please enter a value for '{attribute_name}'.",
                )

                widget.setFocus()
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
