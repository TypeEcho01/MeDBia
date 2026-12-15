# ui/dialogs/edit_media_dialog.py

from sqlalchemy import Engine

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import QPushButton

from medbia.ui.dialogs.add_media_dialog import AddMediaDialog


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————


class EditMediaDialog(AddMediaDialog):

    def __init__(
        self,
        engine: Engine,
        user_id: int,
        title: str,
        media_type_id: int,
        creators: list[tuple[str, str]],
        release_date: str,
        status: str,
        rating: float | None = None,
    ) -> None:
        super().__init__(engine, user_id)

        self.setWindowTitle("Edit Media")

        self.title_input.setText(title)

        media_type_index: int = self.type_input.findData(media_type_id)

        if (media_type_index >= 0):
            self.type_input.setCurrentIndex(media_type_index)

        self.status_input.setCurrentText(status)

        for creator, role in creators:
            self.creator_list.addItem(f"{creator} — {role}")

        if (release_date):
            date: QDate = QDate.fromString(release_date, "yyyy-MM-dd")

            if (date.isValid()):
                self.has_release_date.setChecked(True)
                self.release_date_input.setDate(date)

        # --------------------------------
        # Rating

        self.rating_input.setCurrentIndex(
            self.rating_input.findData(rating)
        )

        # --------------------------------
        # View Details Button

        self.notes_button: QPushButton = QPushButton("Open View Details")
        self.notes_button.setFixedSize(180, 32)
        self.notes_button.setCursor(Qt.CursorShape.PointingHandCursor)

        self.notes_button.setStyleSheet(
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

        # Insert above the Save / Cancel buttons.

        main_layout = self.layout()

        main_layout.insertWidget(
            main_layout.count() - 1,
            self.notes_button,
            alignment = Qt.AlignmentFlag.AlignCenter,
        )

    # --------------------------------

    def get_rating(self) -> float | None:
        rating: float | None = self.rating_input.currentData()

        return rating

# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
