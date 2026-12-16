# ui/dialogs/edit_media_dialog.py

from sqlalchemy import Engine

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from medbia.ui.dialogs.add_media_dialog import AddMediaDialog
from medbia.ui.dialogs.media_details_dialog import MediaDetailsView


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
            self.creator_list.addItem(
                f"{creator} — {role}"
            )

        if (release_date):
            date: QDate = QDate.fromString(
                release_date,
                "yyyy-MM-dd",
            )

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

        self.notes_button: QPushButton = QPushButton(
            "Open View Details"
        )

        self.notes_button.setFixedSize(180, 32)
        self.notes_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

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

        # --------------------------------
        # Stack Setup

        main_layout: QVBoxLayout = self.layout()

        self.view_stack: QStackedWidget = QStackedWidget(self)

        edit_page: QWidget       = QWidget()
        edit_layout: QVBoxLayout = QVBoxLayout(edit_page)
        edit_layout.setContentsMargins(0, 0, 0, 0)

        # Move the existing AddMediaDialog contents into the edit page.
        while (main_layout.count()):
            item = main_layout.takeAt(0)

            if (item is None):
                continue

            widget: QWidget | None = item.widget()
            edit_layout.addWidget(widget)

        # Insert the View Details button above Save / Cancel.
        edit_layout.insertWidget(
            edit_layout.count() - 1,
            self.notes_button,
            alignment = Qt.AlignmentFlag.AlignCenter,
        )
        edit_layout.setSpacing(8)

        self.view_stack.addWidget(edit_page)

        main_layout.addWidget(self.view_stack)

        self.edit_page: QWidget                    = edit_page
        self.details_view: MediaDetailsView | None = None

        self.notes_button.clicked.connect(self.show_details_view)

    # --------------------------------

    def show_details(
        self,
        details: dict,
        creators: list[dict],
        genres: list[str],
        attributes: list[dict],
        rating: float | None,
        is_wishlisted: bool,
        notes: str,
    ) -> None:
        if (self.details_view is not None):
            self.view_stack.removeWidget(self.details_view)
            self.details_view.deleteLater()

        self.details_view = MediaDetailsView(
            details,
            creators,
            genres,
            attributes,
            rating,
            is_wishlisted,
            notes,
        )

        self.details_view.edit_button.clicked.connect(
            self.show_edit_view
        )

        self.details_view.close_button.clicked.connect(
            self.reject
        )

        self.view_stack.addWidget(self.details_view)

        self.show_details_view()

    # --------------------------------

    def show_details_view(self) -> None:
        if (self.details_view is None):
            return

        self.setWindowTitle("Media Details")
        self.view_stack.setCurrentIndex(1)

    # --------------------------------

    def show_edit_view(self) -> None:
        if (self.view_stack.indexOf(self.edit_page) < 0):
            return

        self.setWindowTitle("Edit Media")
        self.view_stack.setCurrentWidget(self.edit_page)

        self.view_stack.update()
        self.update()

    # --------------------------------

    def get_rating(self) -> float | None:
        rating: float | None = self.rating_input.currentData()

        return rating

# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
