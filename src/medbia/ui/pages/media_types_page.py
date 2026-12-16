# ui/pages/media_types_page.py

from sqlalchemy import Engine

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QInputDialog,
)

from medbia.services.media_type_service import (
    MediaTypeRecord,
    copy_public_media_type,
    create_media_type,
    customize_default_media_type,
    delete_media_type,
    get_available_media_types,
)

from medbia.services.media_type_attribute_service import (
    MediaTypeAttributeRecord,
    SUPPORTED_DATA_TYPES,
    create_media_type_attribute,
    delete_media_type_attribute,
    get_media_type_attributes,
    restore_media_type_attribute,
    update_media_type_attribute,
)

from medbia.ui.pages.base_page import BasePage
from medbia.ui.theme import Theme


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

DATA_TYPE_LABELS: dict[str, str] = {
    "TEXT"   : "Text",
    "INTEGER": "Integer",
    "REAL"   : "Decimal",
    "BOOLEAN": "Yes / No",
    "DATE"   : "Date",
    "URL"    : "URL",
}


class SortableTableWidgetItem(QTableWidgetItem):

    def __lt__(self, other: QTableWidgetItem) -> bool:
        self_value  = self.data(Qt.ItemDataRole.UserRole + 1)
        other_value = other.data(Qt.ItemDataRole.UserRole + 1)

        return self_value < other_value


# ======================================================================================================================
# Attribute dialog
# ======================================================================================================================

class MediaTypeAttributeDialog(QDialog):

    def __init__(
        self,
        parent,
        title: str,
        attribute: MediaTypeAttributeRecord | None = None,
        display_order: int = 0,
    ) -> None:
        super().__init__(parent)

        self.setWindowTitle(title)
        self.setMinimumWidth(400)

        layout: QVBoxLayout      = QVBoxLayout(self)
        form_layout: QFormLayout = QFormLayout()

        self.name_input: QLineEdit = QLineEdit()
        self.name_input.setStyleSheet(Theme.input_style())

        self.description_input: QTextEdit = QTextEdit()
        self.description_input.setMaximumHeight(100)
        self.description_input.setStyleSheet(Theme.input_style())

        self.data_type_input: QComboBox = QComboBox()
        self.data_type_input.setStyleSheet(Theme.input_style())

        for data_type in SUPPORTED_DATA_TYPES:
            self.data_type_input.addItem(
                DATA_TYPE_LABELS[data_type],
                data_type,
            )

        self.required_input: QCheckBox = QCheckBox(
            "This attribute is required"
        )

        self.display_order_input: QSpinBox = QSpinBox()
        self.display_order_input.setRange(0, 999999)
        self.display_order_input.setValue(display_order)
        self.display_order_input.setStyleSheet(Theme.input_style())

        form_layout.addRow("Name:", self.name_input)
        form_layout.addRow("Description:", self.description_input)
        form_layout.addRow("Data Type:", self.data_type_input)
        form_layout.addRow("", self.required_input)
        form_layout.addRow("Display Order:", self.display_order_input)

        layout.addLayout(form_layout)

        buttons: QDialogButtonBox = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

        if (attribute is not None):
            self.name_input.setText(attribute["name"])
            self.description_input.setPlainText(
                attribute["description"] or ""
            )

            data_type_index: int = self.data_type_input.findData(
                attribute["data_type"]
            )

            self.data_type_input.setCurrentIndex(data_type_index)

            self.required_input.setChecked(attribute["is_required"])
            self.display_order_input.setValue(
                attribute["display_order"]
            )

    # --------------------------------

    def get_values(self) -> tuple[str, str | None, str, bool, int]:
        name: str = self.name_input.text().strip()

        description: str | None = (
            self.description_input.toPlainText().strip() or None
        )

        data_type: str = self.data_type_input.currentData()

        is_required: bool = self.required_input.isChecked()

        display_order: int = self.display_order_input.value()

        return (
            name,
            description,
            data_type,
            is_required,
            display_order,
        )


# ======================================================================================================================
# Media Types page
# ======================================================================================================================

class MediaTypesPage(BasePage):

    def __init__(self, engine: Engine, user_id: int) -> None:
        super().__init__()

        self.engine: Engine = engine
        self.user_id: int   = user_id

        self.media_type_records: list[MediaTypeRecord]         = []
        self.attribute_records: list[MediaTypeAttributeRecord] = []

        # --------------------------------
        # Page header
        # --------------------------------

        self.add_button = self.create_action_button(
            "Add Media Type",
            primary = True,
        )
        self.add_button.clicked.connect(self.open_add_media_type_dialog)

        self.add_page_header("Media Types", [self.add_button])

        description: QLabel = QLabel(
            "Manage the types of media and their custom attributes."
        )

        self.layout.addWidget(description)

        # --------------------------------
        # Media types section
        # --------------------------------

        media_type_header = self.create_page_header("Media Types")
        self.layout.addWidget(media_type_header)

        self.search_input = self.create_search_input(
            "Search media types..."
        )
        self.search_input.textChanged.connect(self.filter_media_types)

        self.layout.addWidget(self.search_input)

        self.media_type_table = self.create_table([
            "Name",
            "Description",
            "Origin",
        ])

        self.media_type_table.itemSelectionChanged.connect(
            self.load_selected_media_type_attributes
        )

        media_type_header_view = self.media_type_table.horizontalHeader()

        media_type_header_view.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        media_type_header_view.setSectionResizeMode(
            1,
            QHeaderView.ResizeMode.Stretch,
        )

        media_type_header_view.setSectionResizeMode(
            2,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        self.media_type_table.setSortingEnabled(True)

        self.layout.addWidget(self.media_type_table)

        # --------------------------------
        # Attributes section
        # --------------------------------

        attribute_header_layout: QHBoxLayout = QHBoxLayout()

        attribute_title: QLabel = QLabel("Attributes")
        attribute_title.setStyleSheet(
            "font-size: 18px; font-weight: bold;"
        )

        self.selected_type_label: QLabel = QLabel(
            "Select a media type above."
        )

        self.customize_button = self.create_action_button("Customize")
        self.customize_button.clicked.connect(
            self.customize_or_delete_selected_media_type
        )

        self.copy_button = self.create_action_button("Copy")
        self.copy_button.clicked.connect(
            self.copy_selected_media_type
        )

        attribute_header_layout.addWidget(attribute_title)
        attribute_header_layout.addStretch()
        attribute_header_layout.addWidget(self.selected_type_label)
        attribute_header_layout.addWidget(self.customize_button)
        attribute_header_layout.addWidget(self.copy_button)

        self.layout.addLayout(attribute_header_layout)

        attribute_description: QLabel = QLabel(
            "Define the custom fields used to describe each item "
            "of the selected media type."
        )

        self.layout.addWidget(attribute_description)

        # --------------------------------
        # Attribute actions
        # --------------------------------

        attribute_actions_layout: QHBoxLayout = QHBoxLayout()

        self.add_attribute_button = self.create_action_button(
            "Add Attribute",
            primary = True,
        )

        self.edit_attribute_button = self.create_action_button(
            "Edit Attribute"
        )

        self.delete_attribute_button = self.create_action_button(
            "Delete Attribute"
        )

        self.restore_attribute_button = self.create_action_button(
            "Restore Attribute"
        )

        self.move_up_button   = self.create_action_button("Move Up")
        self.move_down_button = self.create_action_button("Move Down")

        self.show_deleted_checkbox: QCheckBox = QCheckBox(
            "Show Deleted"
        )

        self.add_attribute_button.clicked.connect(
            self.open_add_attribute_dialog
        )

        self.edit_attribute_button.clicked.connect(
            self.open_edit_attribute_dialog
        )

        self.delete_attribute_button.clicked.connect(
            self.open_delete_attribute_dialog
        )

        self.restore_attribute_button.clicked.connect(
            self.restore_selected_attribute
        )

        self.move_up_button.clicked.connect(
            lambda: self.move_selected_attribute(-1)
        )

        self.move_down_button.clicked.connect(
            lambda: self.move_selected_attribute(1)
        )

        self.show_deleted_checkbox.stateChanged.connect(
            self.load_selected_media_type_attributes
        )

        attribute_actions_layout.addWidget(self.add_attribute_button)
        attribute_actions_layout.addWidget(self.edit_attribute_button)
        attribute_actions_layout.addWidget(self.delete_attribute_button)
        attribute_actions_layout.addWidget(self.restore_attribute_button)
        attribute_actions_layout.addWidget(self.move_up_button)
        attribute_actions_layout.addWidget(self.move_down_button)
        attribute_actions_layout.addStretch()
        attribute_actions_layout.addWidget(self.show_deleted_checkbox)

        self.layout.addLayout(attribute_actions_layout)

        # --------------------------------
        # Attribute table
        # --------------------------------

        self.attribute_table = self.create_table([
            "Name",
            "Data Type",
            "Required",
            "Display Order",
            "Status",
        ])

        attribute_header_view = self.attribute_table.horizontalHeader()

        attribute_header_view.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.Stretch,
        )

        for column in range(1, 5):
            attribute_header_view.setSectionResizeMode(
                column,
                QHeaderView.ResizeMode.ResizeToContents,
            )

        self.attribute_table.itemSelectionChanged.connect(
            self.update_attribute_buttons
        )

        self.layout.addWidget(self.attribute_table)

        # --------------------------------

        self.update_attribute_buttons()
        self.load_media_types()

    # ==================================================================================================================
    # Media types
    # ==================================================================================================================

    def load_media_types(
        self,
        selected_id: int | None = None,
    ) -> None:
        if (selected_id is None):
            selected_id = self.get_selected_media_type_id()

        self.media_type_records = get_available_media_types(
            self.engine,
            self.user_id,
        )

        self.filter_media_types(selected_id)

    # --------------------------------

    def filter_media_types(
        self,
        selected_id: int | None = None,
    ) -> None:
        if (selected_id is None):
            selected_id = self.get_selected_media_type_id()

        search_text: str = self.search_input.text().strip().casefold()

        matching_records: list[MediaTypeRecord] = [
            record
            for record in self.media_type_records
            if (
                search_text in record["name"].casefold()
                or search_text in (record["description"] or "").casefold()
            )
        ]

        self.display_media_types(matching_records, selected_id)

    # --------------------------------

    def display_media_types(
        self,
        records: list[MediaTypeRecord],
        selected_id: int | None = None,
    ) -> None:
        self.media_type_table.blockSignals(True)
        self.media_type_table.setSortingEnabled(False)
        self.media_type_table.setRowCount(len(records))

        for row, record in enumerate(records):
            name_item: SortableTableWidgetItem = SortableTableWidgetItem(
                record["name"]
            )

            name_item.setData(
                Qt.ItemDataRole.UserRole,
                record["media_type_id"],
            )

            name_item.setData(
                Qt.ItemDataRole.UserRole + 1,
                record["name"].casefold(),
            )

            description: str = record["description"] or ""

            description_item: SortableTableWidgetItem = (
                SortableTableWidgetItem(description)
            )

            description_item.setData(
                Qt.ItemDataRole.UserRole + 1,
                description.casefold(),
            )

            if (record["user_id"] is None):
                origin: str = "Default"

            elif (record["base_media_type_id"] is not None):
                origin = "Customized"

            else:
                origin = "Custom"

            origin_item: SortableTableWidgetItem = SortableTableWidgetItem(
                origin
            )

            origin_item.setData(
                Qt.ItemDataRole.UserRole + 1,
                origin.casefold(),
            )

            self.media_type_table.setItem(row, 0, name_item)
            self.media_type_table.setItem(row, 1, description_item)
            self.media_type_table.setItem(row, 2, origin_item)

        self.media_type_table.setSortingEnabled(True)
        self.media_type_table.sortItems(
            0,
            Qt.SortOrder.AscendingOrder,
        )

        selected_row: int = -1

        if (selected_id is not None):
            for row in range(self.media_type_table.rowCount()):
                item: QTableWidgetItem | None = (
                    self.media_type_table.item(row, 0)
                )

                if (
                    item is not None
                    and item.data(Qt.ItemDataRole.UserRole) == selected_id
                ):
                    selected_row = row
                    break

        if (
            selected_row < 0
            and self.media_type_table.rowCount() > 0
        ):
            selected_row = 0

        if (selected_row >= 0):
            self.media_type_table.selectRow(selected_row)

        self.media_type_table.blockSignals(False)

        self.load_selected_media_type_attributes()

    # --------------------------------

    def get_selected_media_type_id(self) -> int | None:
        row: int = self.media_type_table.currentRow()

        if (row < 0):
            return None

        item: QTableWidgetItem | None = self.media_type_table.item(row, 0)

        if (item is None):
            return None

        return item.data(Qt.ItemDataRole.UserRole)

    # --------------------------------

    def get_selected_media_type(self) -> MediaTypeRecord | None:
        media_type_id: int | None = self.get_selected_media_type_id()

        if (media_type_id is None):
            return None

        return next(
            (
                record
                for record in self.media_type_records
                if (record["media_type_id"] == media_type_id)
            ),
            None,
        )

    # --------------------------------

    def open_add_media_type_dialog(self) -> None:
        name, accepted = QInputDialog.getText(
            self,
            "Add Media Type",
            "Media type name:",
        )

        if (not accepted):
            return

        name = name.strip()

        if (not name):
            QMessageBox.warning(
                self,
                "Invalid Name",
                "Media type name cannot be empty.",
            )
            return

        try:
            create_media_type(
                self.engine,
                self.user_id,
                name,
            )

        except ValueError as error:
            QMessageBox.warning(
                self,
                "Unable to Create Media Type",
                str(error),
            )
            return

        self.load_media_types()

    def customize_or_delete_selected_media_type(self) -> None:
        media_type: MediaTypeRecord | None = (
            self.get_selected_media_type()
        )

        if (media_type is None):
            return

        # ==============================================================================================================
        # Customize a global default
        # ==============================================================================================================

        if (media_type["user_id"] is None):
            confirmation: QMessageBox.StandardButton = QMessageBox.question(
                self,
                "Customize Media Type",
                (
                    f"Are you sure you want to customize "
                    f"'{media_type['name']}'?\n\n"
                    "This will create a personal copy of this media type. "
                    "The original default will remain unchanged."
                ),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )

            if (confirmation != QMessageBox.StandardButton.Yes):
                return

            try:
                new_media_type_id: int = customize_default_media_type(
                    self.engine,
                    self.user_id,
                    media_type["media_type_id"],
                )

                self.load_media_types(new_media_type_id)

            except ValueError as error:
                QMessageBox.warning(
                    self,
                    "Unable to Customize Media Type",
                    str(error),
                )

            except Exception as error:
                QMessageBox.critical(
                    self,
                    "Unable to Customize Media Type",
                    (
                        "An error occurred while customizing the media type:"
                        f"\n\n{error}"
                    ),
                )

            return

        # ==============================================================================================================
        # Delete a customized default
        # ==============================================================================================================

        if (
            media_type["user_id"] == self.user_id
            and media_type["base_media_type_id"] is not None
        ):
            confirmation = QMessageBox.question(
                self,
                "Delete Customization",
                (
                    f"Are you sure you want to delete your customization "
                    f"of '{media_type['name']}'?\n\n"
                    "Your customized version will be deleted, and the "
                    "original default media type will become available again."
                ),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )

            if (confirmation != QMessageBox.StandardButton.Yes):
                return

            try:
                base_media_type_id: int = media_type["base_media_type_id"]

                delete_media_type(
                    self.engine,
                    self.user_id,
                    media_type["media_type_id"],
                )

                self.load_media_types(base_media_type_id)

            except ValueError as error:
                QMessageBox.warning(
                    self,
                    "Unable to Delete Customization",
                    str(error),
                )

            except Exception as error:
                QMessageBox.critical(
                    self,
                    "Unable to Delete Customization",
                    (
                        "An error occurred while deleting the customization:"
                        f"\n\n{error}"
                    ),
                )

    # ==================================================================================================================
    # Public media type copying
    # ==================================================================================================================

    def copy_selected_media_type(self) -> None:
        media_type: MediaTypeRecord | None = (
            self.get_selected_media_type()
        )

        if (
            media_type is None
            or media_type["user_id"] is None
            or media_type["user_id"] == self.user_id
            or not media_type["is_public"]
        ):
            return

        name, accepted = QInputDialog.getText(
            self,
            "Copy Public Media Type",
            "Name for your copy:",
            text = media_type["name"],
        )

        if (not accepted):
            return

        name = name.strip()

        if (not name):
            QMessageBox.warning(
                self,
                "Invalid Name",
                "Media type name cannot be empty.",
            )
            return

        try:
            new_media_type_id: int = copy_public_media_type(
                self.engine,
                self.user_id,
                media_type["media_type_id"],
                name,
            )

            self.load_media_types(new_media_type_id)

        except ValueError as error:
            QMessageBox.warning(
                self,
                "Unable to Copy Media Type",
                str(error),
            )

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Copy Media Type",
                f"An error occurred while copying the media type:\n\n{error}",
            )

    # ==================================================================================================================
    # Attribute retrieval and display
    # ==================================================================================================================

    def load_selected_media_type_attributes(self) -> None:
        media_type: MediaTypeRecord | None = (
            self.get_selected_media_type()
        )

        if (media_type is None):
            self.attribute_records = []
            self.attribute_table.setRowCount(0)
            self.selected_type_label.setText(
                "Select a media type above."
            )
            self.update_attribute_buttons()
            return

        self.selected_type_label.setText(media_type["name"])

        self.attribute_records = get_media_type_attributes(
            self.engine,
            self.user_id,
            media_type["media_type_id"],
            include_deleted = self.show_deleted_checkbox.isChecked(),
        )

        self.display_attributes()

    # --------------------------------

    def display_attributes(self) -> None:
        self.attribute_table.setRowCount(len(self.attribute_records))

        for row, attribute in enumerate(self.attribute_records):
            values: list[str] = [
                attribute["name"],
                DATA_TYPE_LABELS[attribute["data_type"]],
                "Yes" if attribute["is_required"] else "No",
                str(attribute["display_order"]),
                "Deleted" if attribute["is_deleted"] else "Active",
            ]

            for column, value in enumerate(values):
                item: SortableTableWidgetItem = SortableTableWidgetItem(
                    value
                )

                item.setData(
                    Qt.ItemDataRole.UserRole + 1,
                    value.casefold(),
                )

                if (column == 0):
                    item.setData(
                        Qt.ItemDataRole.UserRole,
                        attribute["attribute_id"],
                    )

                self.attribute_table.setItem(row, column, item)

        self.update_attribute_buttons()

    # --------------------------------

    def get_selected_attribute(self) -> MediaTypeAttributeRecord | None:
        row: int = self.attribute_table.currentRow()

        if (row < 0):
            return None

        item: QTableWidgetItem | None = self.attribute_table.item(row, 0)

        if (item is None):
            return None

        attribute_id: int = item.data(Qt.ItemDataRole.UserRole)

        return next(
            (
                attribute
                for attribute in self.attribute_records
                if (attribute["attribute_id"] == attribute_id)
            ),
            None,
        )

    # --------------------------------

    def update_attribute_buttons(self) -> None:
        media_type: MediaTypeRecord | None = (
            self.get_selected_media_type()
        )

        attribute: MediaTypeAttributeRecord | None = (
            self.get_selected_attribute()
        )

        is_default: bool = (
            media_type is not None
            and media_type["user_id"] is None
        )

        is_customized: bool = (
            media_type is not None
            and media_type["user_id"] == self.user_id
            and media_type["base_media_type_id"] is not None
        )

        can_manage: bool = (
            media_type is not None
            and media_type["user_id"] == self.user_id
        )

        is_public_from_other_user: bool = (
            media_type is not None
            and media_type["user_id"] is not None
            and media_type["user_id"] != self.user_id
            and media_type["is_public"]
        )

        has_attribute: bool = attribute is not None

        is_deleted: bool = (
            attribute is not None
            and attribute["is_deleted"]
        )

        # --------------------------------
        # Media type customization
        # --------------------------------

        self.customize_button.setVisible(
            is_default or is_customized
        )

        self.copy_button.setVisible(is_public_from_other_user)

        if (is_default):
            self.customize_button.setText("Customize")

        elif (is_customized):
            self.customize_button.setText("Delete Customization")

        # --------------------------------
        # Attribute management
        # --------------------------------

        self.add_attribute_button.setVisible(can_manage)
        self.edit_attribute_button.setVisible(can_manage)
        self.delete_attribute_button.setVisible(can_manage)
        self.restore_attribute_button.setVisible(can_manage)
        self.move_up_button.setVisible(can_manage)
        self.move_down_button.setVisible(can_manage)
        self.show_deleted_checkbox.setVisible(can_manage)

        self.add_attribute_button.setEnabled(can_manage)

        self.edit_attribute_button.setEnabled(
            can_manage and has_attribute and not is_deleted
        )

        self.delete_attribute_button.setEnabled(
            can_manage and has_attribute and not is_deleted
        )

        self.restore_attribute_button.setEnabled(
            can_manage and has_attribute and is_deleted
        )

        self.move_up_button.setEnabled(
            can_manage and has_attribute and not is_deleted
        )

        self.move_down_button.setEnabled(
            can_manage and has_attribute and not is_deleted
        )

    # ==================================================================================================================
    # Attribute creation
    # ==================================================================================================================

    def open_add_attribute_dialog(self) -> None:
        media_type: MediaTypeRecord | None = (
            self.get_selected_media_type()
        )

        if (
            media_type is None
            or media_type["user_id"] != self.user_id
        ):
            return

        active_orders: list[int] = [
            attribute["display_order"]
            for attribute in self.attribute_records
            if (not attribute["is_deleted"])
        ]

        next_order: int = (
            max(active_orders) + 1
            if active_orders
            else 0
        )

        dialog: MediaTypeAttributeDialog = MediaTypeAttributeDialog(
            self,
            "Add Attribute",
            display_order = next_order,
        )

        if (dialog.exec() != QDialog.DialogCode.Accepted):
            return

        (
            name,
            description,
            data_type,
            is_required,
            display_order,
        ) = dialog.get_values()

        try:
            create_media_type_attribute(
                self.engine,
                self.user_id,
                media_type["media_type_id"],
                name,
                data_type,
                description,
                is_required,
                display_order,
            )

            self.load_selected_media_type_attributes()

        except ValueError as error:
            QMessageBox.warning(
                self,
                "Unable to Add Attribute",
                str(error),
            )

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Add Attribute",
                f"An error occurred while adding the attribute:\n\n{error}",
            )

    # ==================================================================================================================
    # Attribute editing
    # ==================================================================================================================

    def open_edit_attribute_dialog(self) -> None:
        attribute: MediaTypeAttributeRecord | None = (
            self.get_selected_attribute()
        )

        if (attribute is None or attribute["is_deleted"]):
            return

        dialog: MediaTypeAttributeDialog = MediaTypeAttributeDialog(
            self,
            "Edit Attribute",
            attribute,
        )

        if (dialog.exec() != QDialog.DialogCode.Accepted):
            return

        (
            name,
            description,
            data_type,
            is_required,
            display_order,
        ) = dialog.get_values()

        try:
            update_media_type_attribute(
                self.engine,
                self.user_id,
                attribute["attribute_id"],
                name,
                description,
                data_type,
                is_required,
                display_order,
            )

            self.load_selected_media_type_attributes()

        except ValueError as error:
            QMessageBox.warning(
                self,
                "Unable to Update Attribute",
                str(error),
            )

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Update Attribute",
                f"An error occurred while updating the attribute:\n\n{error}",
            )

    # ==================================================================================================================
    # Attribute deletion and restoration
    # ==================================================================================================================

    def open_delete_attribute_dialog(self) -> None:
        attribute: MediaTypeAttributeRecord | None = (
            self.get_selected_attribute()
        )

        if (attribute is None or attribute["is_deleted"]):
            return

        confirmation: QMessageBox.StandardButton = QMessageBox.question(
            self,
            "Delete Attribute",
            (
                f"Are you sure you want to delete "
                f"'{attribute['name']}'?"
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if (confirmation != QMessageBox.StandardButton.Yes):
            return

        try:
            delete_media_type_attribute(
                self.engine,
                self.user_id,
                attribute["attribute_id"],
            )

            self.load_selected_media_type_attributes()

        except ValueError as error:
            QMessageBox.warning(
                self,
                "Unable to Delete Attribute",
                str(error),
            )

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Delete Attribute",
                f"An error occurred while deleting the attribute:\n\n{error}",
            )

    # --------------------------------

    def restore_selected_attribute(self) -> None:
        attribute: MediaTypeAttributeRecord | None = (
            self.get_selected_attribute()
        )

        if (attribute is None or not attribute["is_deleted"]):
            return

        try:
            restore_media_type_attribute(
                self.engine,
                self.user_id,
                attribute["attribute_id"],
            )

            self.load_selected_media_type_attributes()

        except ValueError as error:
            QMessageBox.warning(
                self,
                "Unable to Restore Attribute",
                str(error),
            )

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Restore Attribute",
                f"An error occurred while restoring the attribute:\n\n{error}",
            )

    # ==================================================================================================================
    # Attribute ordering
    # ==================================================================================================================

    def move_selected_attribute(self, direction: int) -> None:
        selected_attribute: MediaTypeAttributeRecord | None = (
            self.get_selected_attribute()
        )

        if (
            selected_attribute is None
            or selected_attribute["is_deleted"]
        ):
            return

        active_attributes: list[MediaTypeAttributeRecord] = sorted(
            [
                attribute
                for attribute in self.attribute_records
                if (not attribute["is_deleted"])
            ],
            key = lambda attribute: (
                attribute["display_order"],
                attribute["name"].casefold(),
                attribute["attribute_id"],
            ),
        )

        current_index: int = next(
            index
            for index, attribute in enumerate(active_attributes)
            if (
                attribute["attribute_id"]
                == selected_attribute["attribute_id"]
            )
        )

        new_index: int = current_index + direction

        if (new_index < 0 or new_index >= len(active_attributes)):
            return

        active_attributes[current_index], active_attributes[new_index] = (
            active_attributes[new_index],
            active_attributes[current_index],
        )

        try:
            for index, attribute in enumerate(active_attributes):
                update_media_type_attribute(
                    self.engine,
                    self.user_id,
                    attribute["attribute_id"],
                    attribute["name"],
                    attribute["description"],
                    attribute["data_type"],
                    attribute["is_required"],
                    index * 10,
                )

            self.load_selected_media_type_attributes()

            for row in range(self.attribute_table.rowCount()):
                item: QTableWidgetItem | None = (
                    self.attribute_table.item(row, 0)
                )

                if (
                    item is not None
                    and item.data(Qt.ItemDataRole.UserRole)
                    == selected_attribute["attribute_id"]
                ):
                    self.attribute_table.selectRow(row)
                    break

        except Exception as error:
            QMessageBox.critical(
                self,
                "Unable to Reorder Attributes",
                f"An error occurred while reordering attributes:\n\n{error}",
            )

# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
