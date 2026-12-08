# ui/dialogs/media_notes_dialog.py

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QTextEdit,
    QVBoxLayout,
)


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

class MediaNotesDialog(QDialog):

    def __init__(
        self,
        media_title: str,
        notes: str,
    ) -> None:
        super().__init__()

        self.setWindowTitle("Media Notes")
        self.setMinimumSize(500, 350)

        # --------------------------------

        layout: QVBoxLayout = QVBoxLayout(self)

        title_label: QLabel = QLabel(media_title)
        title_label.setStyleSheet("font-size: 18px; font-weight: bold;")

        layout.addWidget(title_label)

        # --------------------------------

        self.notes_input: QTextEdit = QTextEdit()
        self.notes_input.setPlaceholderText("Write your notes here...")
        self.notes_input.setPlainText(notes)

        layout.addWidget(self.notes_input)

        # --------------------------------

        button_box: QDialogButtonBox = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )

        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)

        layout.addWidget(button_box)

    # --------------------------------

    def get_notes(self) -> str:
        return self.notes_input.toPlainText().strip()


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
