
# ui/dialogs/edit_media_dialog.py

from PySide6.QtCore import QDate
from PySide6.QtWidgets import QComboBox, QPushButton

from medbia.ui.dialogs.add_media_dialog import AddMediaDialog


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

class EditMediaDialog(AddMediaDialog):

    def __init__(
            self,
            title: str,
            media_type: str,
            creators: list[tuple[str, str]],
            release_date: str,
            status: str,
            rating: float | None = None,
    ) -> None:
        super().__init__()

        self.setWindowTitle("Edit Media")

        self.title_input.setText(title)
        self.type_input.setCurrentText(media_type)
        self.status_input.setCurrentText(status)

        for creator, role in creators:
            self.creator_list.addItem(f"{creator} — {role}")

        if (release_date):
            date: QDate = QDate.fromString(release_date, "yyyy-MM-dd")

            if (date.isValid()):
                self.has_release_date.setChecked(True)
                self.release_date_input.setDate(date)

        # --------------------------------

        self.rating_input: QComboBox = QComboBox()
        self.rating_input.addItem("—", None)

        for step in range(21):
            rating_value: float = step / 2
            self.rating_input.addItem(f"{rating_value:.1f}", rating_value)

        self.rating_input.setCurrentIndex(
            self.rating_input.findData(rating)
        )

        self.form_layout.addRow("Rating:", self.rating_input)

        # --------------------------------

        self.notes_button: QPushButton = QPushButton("View/Edit Notes")
        self.form_layout.addRow(self.notes_button)

    # --------------------------------

    def get_rating(self) -> float | None:
        rating: float | None = self.rating_input.currentData()

        return rating


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
