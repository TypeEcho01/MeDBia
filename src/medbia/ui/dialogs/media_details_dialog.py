# ui/dialogs/media_details_dialog.py

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox, QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from medbia.ui.theme import Theme


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

class MediaDetailsView(QWidget):

    def __init__(
        self,
        details: dict,
        creators: list[dict],
        genres: list[str],
        attributes: list[dict],
        rating: float | None,
        is_wishlisted: bool,
        notes: str,
    ) -> None:
        super().__init__()

        main_layout: QVBoxLayout = QVBoxLayout(self)

        scroll_area: QScrollArea = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        content: QWidget            = QWidget()
        content_layout: QVBoxLayout = QVBoxLayout(content)
        content_layout.setSpacing(14)

        scroll_area.setWidget(content)
        main_layout.addWidget(scroll_area)

        # --------------------------------
        # Title

        title_label: QLabel = QLabel(details["title"])
        title_label.setWordWrap(True)
        title_label.setStyleSheet(
            """
            font-size: 24px;
            font-weight: bold;
            padding: 4px 0;
            """
        )

        content_layout.addWidget(title_label)

        # --------------------------------
        # General Information

        information_group: QGroupBox    = QGroupBox("General Information")
        information_layout: QFormLayout = QFormLayout(information_group)

        information_layout.addRow(
            "Media Type:",
            self.create_value_label(details["media_type"]),
        )

        information_layout.addRow(
            "Release Date:",
            self.create_value_label(details["release_date"] or "—"),
        )

        information_layout.addRow(
            "Status:",
            self.create_value_label(details["status"]),
        )

        rating_text: str = (
            f"{rating:.1f} / 10"
            if rating is not None
            else "Not rated"
        )

        information_layout.addRow(
            "Rating:",
            self.create_value_label(rating_text),
        )

        information_layout.addRow(
            "Wishlist:",
            self.create_value_label(
                "Yes" if is_wishlisted else "No"
            ),
        )

        content_layout.addWidget(information_group)

        # --------------------------------
        # Creators

        creator_group: QGroupBox = QGroupBox(
            f"Creators ({len(creators)})"
        )

        creator_layout: QVBoxLayout = QVBoxLayout(creator_group)

        if (creators):
            for creator in creators:
                name: str = creator["name"]
                role: str = creator["role"] or "Unspecified role"

                creator_label: QLabel = QLabel(
                    f"{name} — {role}"
                )

                creator_label.setWordWrap(True)
                creator_layout.addWidget(creator_label)

        else:
            creator_layout.addWidget(
                self.create_value_label("No creators assigned.")
            )

        content_layout.addWidget(creator_group)

        # --------------------------------
        # Genres

        genre_group: QGroupBox = QGroupBox(
            f"Genres ({len(genres)})"
        )

        genre_layout: QVBoxLayout = QVBoxLayout(genre_group)

        genre_text: str = (
            ", ".join(genres)
            if genres
            else "No genres assigned."
        )

        genre_layout.addWidget(
            self.create_value_label(genre_text)
        )

        content_layout.addWidget(genre_group)

        # --------------------------------
        # Custom Attributes

        attribute_group: QGroupBox = QGroupBox(
            f"Attributes ({len(attributes)})"
        )

        attribute_layout: QFormLayout = QFormLayout(attribute_group)

        for attribute in attributes:
            name: str = attribute["name"]
            value     = attribute["value"]

            if (value is None or value == ""):
                value_text: str = "Not set"

            elif (attribute["data_type"] == "BOOLEAN"):
                value_text = (
                    "Yes"
                    if str(value).casefold() in ("1", "true")
                    else "No"
                )

            else:
                value_text = str(value)

            attribute_layout.addRow(
                f"{name}:",
                self.create_value_label(value_text),
            )

        if (not attributes):
            attribute_layout.addRow(
                self.create_value_label("No custom attributes.")
            )

        content_layout.addWidget(attribute_group)

        # --------------------------------
        # Notes

        notes_group: QGroupBox    = QGroupBox("Notes")
        notes_layout: QVBoxLayout = QVBoxLayout(notes_group)

        self.notes_input: QTextEdit = QTextEdit()
        self.notes_input.setReadOnly(True)
        self.notes_input.setPlainText(notes or "")
        self.notes_input.setMinimumHeight(110)
        self.notes_input.setMaximumHeight(180)

        if (not notes):
            self.notes_input.setPlaceholderText("No notes.")

        notes_layout.addWidget(self.notes_input)
        content_layout.addWidget(notes_group)

        # --------------------------------
        # Navigation Buttons

        self.edit_button: QPushButton = QPushButton("Open Edit Menu")
        self.edit_button.setFixedSize(180, 32)
        self.edit_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.edit_button.setStyleSheet(
            """
            QPushButton {
                background-color: #303844;
                color: #E6EAF0;
                border: 1px solid #465363;
                border-radius: 5px;
                padding: 4px 10px;
                font-size: 12px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #3B4858;
                border-color: #6FA8DC;
            }

            QPushButton:pressed {
                background-color: #27313D;
            }
            """
        )

        self.close_button: QPushButton = QPushButton("Cancel")
        self.close_button.setFixedSize(100, 32)
        self.close_button.setCursor(Qt.CursorShape.PointingHandCursor)

        # --------------------------------
        # Bottom Buttons

        button_layout: QHBoxLayout = QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(
            self.edit_button,
            alignment = Qt.AlignmentFlag.AlignCenter,
        )
        button_layout.addStretch()

        cancel_layout: QHBoxLayout = QHBoxLayout()
        cancel_layout.addStretch()
        cancel_layout.addWidget(self.close_button)

        main_layout.addLayout(button_layout)
        main_layout.addLayout(cancel_layout)

        main_layout.setSpacing(8)
        main_layout.setContentsMargins(0, 0, 0, 0)

    # --------------------------------

    @staticmethod
    def create_value_label(value: str) -> QLabel:
        label: QLabel = QLabel(value)
        label.setWordWrap(True)

        return label


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————


class MediaDetailsDialog(QDialog):

    def __init__(
        self,
        details: dict,
        creators: list[dict],
        genres: list[str],
        attributes: list[dict],
        rating: float | None,
        is_wishlisted: bool,
        notes: str,
    ) -> None:
        super().__init__()

        self.setWindowTitle("Media Details")
        self.setMinimumSize(600, 650)
        self.resize(750, 800)

        layout: QVBoxLayout = QVBoxLayout(self)

        self.details_view: MediaDetailsView = MediaDetailsView(
            details,
            creators,
            genres,
            attributes,
            rating,
            is_wishlisted,
            notes,
        )

        self.details_view.edit_button.clicked.connect(self.accept)
        self.details_view.close_button.clicked.connect(self.reject)

        layout.addWidget(self.details_view)

# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
