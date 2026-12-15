# ui/widgets/checkable_list_widget.py

from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QListWidget, QListWidgetItem


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

class CheckableListWidgetItem(QListWidgetItem):

    def __init__(
        self,
        text: str,
        data: Any = None,
        checked: bool = False,
    ) -> None:
        super().__init__()

        self.setData(
            Qt.ItemDataRole.UserRole,
            data,
        )

        self.setData(
            Qt.ItemDataRole.UserRole + 1,
            text,
        )

        self.set_checked(checked)

    # --------------------------------

    def is_checked(self) -> bool:
        return bool(
            self.data(Qt.ItemDataRole.UserRole + 2)
        )

    # --------------------------------

    def set_checked(self, checked: bool) -> None:
        self.setData(
            Qt.ItemDataRole.UserRole + 2,
            checked,
        )

        text: str = self.data(Qt.ItemDataRole.UserRole + 1)

        self.setText(
            f'[{"✓" if checked else "    "}]  {text}'
        )

    # --------------------------------

    def toggle(self) -> None:
        self.set_checked(not self.is_checked())


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————


class CheckableListWidget(QListWidget):

    def __init__(self) -> None:
        super().__init__()

        self.setSelectionMode(
            QListWidget.SelectionMode.NoSelection
        )

        self.itemClicked.connect(self.toggle_item)

    # --------------------------------

    def add_checkable_item(
        self,
        text: str,
        data: Any = None,
        checked: bool = False,
    ) -> CheckableListWidgetItem:
        item: CheckableListWidgetItem = CheckableListWidgetItem(
            text,
            data,
            checked,
        )

        self.addItem(item)

        return item

    # --------------------------------

    def toggle_item(
        self,
        item: QListWidgetItem,
    ) -> None:
        if (isinstance(item, CheckableListWidgetItem)):
            item.toggle()

    # --------------------------------

    def set_item_checked(
        self,
        item: CheckableListWidgetItem,
        checked: bool,
    ) -> None:
        item.set_checked(checked)

    # --------------------------------

    def get_checked_data(self) -> list[Any]:
        selected_data: list[Any] = []

        for index in range(self.count()):
            item: QListWidgetItem | None = self.item(index)

            if (
                isinstance(item, CheckableListWidgetItem)
                and item.is_checked()
            ):
                selected_data.append(
                    item.data(Qt.ItemDataRole.UserRole)
                )

        return selected_data


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
