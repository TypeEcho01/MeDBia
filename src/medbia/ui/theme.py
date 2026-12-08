
# ui/theme.py

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QWidget


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

def set_widget_color(widget: QWidget, color: str) -> None:
    palette: QPalette = widget.palette()
    palette.setColor(QPalette.ColorRole.Window, QColor(color))

    widget.setPalette(palette)
    widget.setAutoFillBackground(True)


class Theme:

    def __init__(self, application: QApplication) -> None:
        self.application: QApplication = application
        self.palette: QPalette = QPalette()

    # --------------------------------

    def set_color(self, role: QPalette.ColorRole, color: str) -> None:
        self.palette.setColor(role, QColor(color))

    # --------------------------------

    def set_window_color(self, color: str) -> None:
        self.set_color(QPalette.ColorRole.Window, color)

    def set_window_text_color(self, color: str) -> None:
        self.set_color(QPalette.ColorRole.WindowText, color)

    def set_base_color(self, color: str) -> None:
        self.set_color(QPalette.ColorRole.Base, color)

    def set_alternate_base_color(self, color: str) -> None:
        self.set_color(QPalette.ColorRole.AlternateBase, color)

    def set_text_color(self, color: str) -> None:
        self.set_color(QPalette.ColorRole.Text, color)

    def set_button_color(self, color: str) -> None:
        self.set_color(QPalette.ColorRole.Button, color)

    def set_button_text_color(self, color: str) -> None:
        self.set_color(QPalette.ColorRole.ButtonText, color)

    def set_highlight_color(self, color: str) -> None:
        self.set_color(QPalette.ColorRole.Highlight, color)

    def set_highlighted_text_color(self, color: str) -> None:
        self.set_color(QPalette.ColorRole.HighlightedText, color)

    def set_colors(
            self,
            window: str | None = None, window_text: str | None = None,
            base: str | None = None, alternate_base: str | None = None,
            text: str | None = None,
            button: str | None = None, button_text: str | None = None,
            highlight: str | None = None, highlighted_text: str | None = None
    ) -> None:
        if (window is not None): self.set_window_color(window)

        if (window_text is not None): self.set_window_text_color(window_text)

        if (base is not None): self.set_base_color(base)

        if (alternate_base is not None): self.set_alternate_base_color(alternate_base)

        if (text is not None): self.set_text_color(text)

        if (button is not None): self.set_button_color(button)

        if (button_text is not None): self.set_button_text_color(button_text)

        if (highlight is not None): self.set_highlight_color(highlight)

        if (highlighted_text is not None): self.set_highlighted_text_color(highlighted_text)

    # --------------------------------

    def set_style(self, style: str) -> None:
        self.application.setStyle(style)

    def apply(self) -> None:
        self.application.setPalette(self.palette)

    # --------------------------------

    def set_dark_theme(self) -> None:
        self.set_style("Fusion")

        self.set_colors(
            window = "#202329",
            window_text = "#E6E8EB",
            base = "#181B20",
            alternate_base = "#252A31",
            text = "#E6E8EB",
            button = "#292E36",
            button_text = "#E6E8EB",
            highlight = "#5277B8",
            highlighted_text = "#FFFFFF",
        )

    def set_light_theme(self) -> None:
        self.set_style("Fusion")

        self.set_colors(
            window = "#F4F5F7",
            window_text = "#252A31",
            base = "#FFFFFF",
            alternate_base = "#ECEEF2",
            text = "#252A31",
            button = "#E8EAF0",
            button_text = "#252A31",
            highlight = "#5277B8",
            highlighted_text = "#FFFFFF",
        )


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
