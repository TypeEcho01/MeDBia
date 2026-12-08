# ui/dialogs/manage_media_creators_dialog.py

from sqlalchemy import Engine

from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QLabel,
    QListWidget,
    QDialogButtonBox,
    QHBoxLayout,
    QPushButton,
    QInputDialog,
    QMessageBox,
)

from medbia.services.media_service import (
    CreatorAssignment,
    get_media_creators,
    add_media_creator,
    update_media_creator,
    remove_media_creator,
)

from medbia.services.creator_service import CreatorRecord, get_creators


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

class ManageMediaCreatorsDialog(QDialog):

    def __init__(
        self,
        engine: Engine,
        media_id: int,
        media_title: str,
    ) -> None:
        super().__init__()

        self.engine: Engine = engine
        self.media_id: int = media_id
        self.media_title: str = media_title

        self.setWindowTitle("Manage Creators")
        self.setMinimumWidth(450)

        layout: QVBoxLayout = QVBoxLayout(self)

        title: QLabel = QLabel(f"Creators for: {self.media_title}")
        layout.addWidget(title)

        self.creator_list: QListWidget = QListWidget()
        layout.addWidget(self.creator_list)

        creator_button_layout: QHBoxLayout = QHBoxLayout()

        self.add_creator_button: QPushButton = QPushButton("Add Creator")
        self.add_creator_button.clicked.connect(self.add_creator)

        creator_button_layout.addWidget(self.add_creator_button)
        creator_button_layout.addStretch()

        self.remove_creator_button: QPushButton = QPushButton("Remove Selected")
        self.remove_creator_button.setEnabled(False)
        self.remove_creator_button.clicked.connect(self.remove_creator)

        self.creator_list.itemSelectionChanged.connect(
            self.update_selection_buttons
        )

        creator_button_layout.addWidget(self.remove_creator_button)

        self.edit_role_button: QPushButton = QPushButton("Edit Role")
        self.edit_role_button.setEnabled(False)
        self.edit_role_button.clicked.connect(self.edit_role)

        creator_button_layout.addWidget(self.edit_role_button)

        layout.addLayout(creator_button_layout)

        buttons: QDialogButtonBox = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Close
        )

        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)

        layout.addWidget(buttons)

        self.load_creators()

    # --------------------------------

    def load_creators(self) -> None:
        self.creator_list.clear()

        creators: list[CreatorAssignment] = get_media_creators(
            self.engine,
            self.media_id,
        )

        for creator in creators:
            self.creator_list.addItem(
                f"{creator['name']} — {creator['role']}"
            )

    # --------------------------------

    def add_creator(self) -> None:
        creators: list[CreatorRecord] = get_creators(self.engine)

        if (not creators):
            QMessageBox.information(
                self,
                "No Creators",
                "There are no active creators available. Add a creator first.",
            )
            return

        creator_names: list[str] = [
            creator["name"]
            for creator in creators
        ]

        creator_name: str
        accepted: bool

        creator_name, accepted = QInputDialog.getItem(
            self,
            "Add Creator",
            "Select a creator:",
            creator_names,
            0,
            False,
        )

        if (not accepted):
            return

        selected_creator: CreatorRecord = next(
            creator
            for creator in creators
            if (creator["name"] == creator_name)
        )

        role: str
        role, accepted = QInputDialog.getText(
            self,
            "Creator Role",
            f"Enter the role for {creator_name}:",
        )

        if (not accepted):
            return

        role = role.strip()

        if (not role):
            QMessageBox.warning(
                self,
                "Missing Role",
                "Please enter a role for this creator.",
            )
            return

        try:
            add_media_creator(
                self.engine,
                self.media_id,
                selected_creator["creator_id"],
                role,
                self.creator_list.count() + 1,
            )

            self.load_creators()


        except Exception as error:
            error_message: str = str(error)

            if ("UNIQUE constraint failed" in error_message):
                QMessageBox.warning(
                    self,
                    "Duplicate Assignment",
                    "This creator already has that role for this media.",
                )

                return

            QMessageBox.critical(
                self,
                "Unable to Add Creator",
                f"An error occurred while adding the creator:\n\n{error}",
            )

    # --------------------------------

    def remove_creator(self) -> None:
        selected_row: int = self.creator_list.currentRow()

        if (selected_row < 0):
            return

        creators: list[CreatorAssignment] = get_media_creators(
            self.engine,
            self.media_id,
        )

        if (selected_row >= len(creators)):
            return

        creator: CreatorAssignment = creators[selected_row]

        confirmation: QMessageBox.StandardButton = QMessageBox.question(
            self,
            "Remove Creator",
            (
                f"Remove {creator['name']} ({creator['role']}) "
                f"from {self.media_title}?"
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if (confirmation != QMessageBox.StandardButton.Yes):
            return

        try:
            remove_media_creator(
                self.engine,
                self.media_id,
                creator["creator_id"],
                creator["role"],
            )

            self.load_creators()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Remove Creator",
                f"An error occurred while removing the creator:\n\n{error}",
            )

    # --------------------------------

    def edit_role(self) -> None:
        selected_row: int = self.creator_list.currentRow()

        if (selected_row < 0):
            return

        creators: list[CreatorAssignment] = get_media_creators(
            self.engine,
            self.media_id,
        )

        if (selected_row >= len(creators)):
            return

        creator: CreatorAssignment = creators[selected_row]

        new_role: str
        accepted: bool

        new_role, accepted = QInputDialog.getText(
            self,
            "Edit Creator Role",
            f"Enter the new role for {creator['name']}:",
            text = creator["role"],
        )

        if (not accepted):
            return

        new_role = new_role.strip()

        if (not new_role):
            QMessageBox.warning(
                self,
                "Missing Role",
                "Please enter a role for this creator.",
            )
            return

        if (new_role == creator["role"]):
            return

        try:
            update_media_creator(
                self.engine,
                self.media_id,
                creator["creator_id"],
                creator["role"],
                new_role,
                creator["credit_order"],
            )

            self.load_creators()

        except Exception as error:
            error_message: str = str(error)

            if ("UNIQUE constraint failed" in error_message):
                QMessageBox.warning(
                    self,
                    "Duplicate Assignment",
                    "This creator already has that role for this media.",
                )
                return

            QMessageBox.critical(
                self,
                "Unable to Update Role",
                f"An error occurred while updating the creator's role:\n\n{error}",
            )

    # --------------------------------

    def update_selection_buttons(self) -> None:
        has_selection: bool = (self.creator_list.currentRow() >= 0)

        self.remove_creator_button.setEnabled(has_selection)
        self.edit_role_button.setEnabled(has_selection)


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
