# ui/theme.py

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QWidget


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

class Theme:
    # ==================================================================================================================

    COLORS: dict[str, str] = {
        "window"          : "#202329",
        "window_text"     : "#E6E8EB",
        "base"            : "#181B20",
        "alternate_base"  : "#252A31",
        "text"            : "#E6E8EB",
        "button"          : "#292E36",
        "button_text"     : "#E6E8EB",
        "highlight"       : "#5277B8",
        "highlighted_text": "#FFFFFF",
        "sidebar"         : "#1A1D23",
        "sidebar_text"    : "#B8BEC8",
        "sidebar_hover"   : "#292E36",
        "sidebar_selected": "#303B50",
        "border"          : "#424852",
        "muted_text"      : "#AEB5C0",
        "primary"         : "#5277B8",
        "primary_hover"   : "#6288CA",
        "danger"          : "#B94A48",
        "danger_hover"    : "#CC5A57",
    }

    # ==================================================================================================================

    DIMENSIONS: dict[str, int] = {
        "sidebar_width"      : 220,
        "page_title_size"    : 24,
        "sidebar_title_size" : 22,
        "button_height"      : 34,
        "input_height"       : 34,
        "table_row_height"   : 36,
        "table_header_height": 36,
        "icon_size"          : 18,
        "page_spacing"       : 12,
        "section_spacing"    : 8,
    }

    # ==================================================================================================================

    def __init__(self, application: QApplication) -> None:
        self.application: QApplication = application
        self.palette: QPalette         = QPalette()

    # ==================================================================================================================

    def set_color(self, role: QPalette.ColorRole, color: str) -> None:
        self.palette.setColor(role, QColor(color))

    # ==================================================================================================================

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

    # ==================================================================================================================

    def set_colors(
        self,
        window: str | None = None,
        window_text: str | None = None,
        base: str | None = None,
        alternate_base: str | None = None,
        text: str | None = None,
        button: str | None = None,
        button_text: str | None = None,
        highlight: str | None = None,
        highlighted_text: str | None = None
    ) -> None:

        if (window is not None):
            self.set_window_color(window)

        if (window_text is not None):
            self.set_window_text_color(window_text)

        if (base is not None):
            self.set_base_color(base)

        if (alternate_base is not None):
            self.set_alternate_base_color(alternate_base)

        if (text is not None):
            self.set_text_color(text)

        if (button is not None):
            self.set_button_color(button)

        if (button_text is not None):
            self.set_button_text_color(button_text)

        if (highlight is not None):
            self.set_highlight_color(highlight)

        if (highlighted_text is not None):
            self.set_highlighted_text_color(highlighted_text)

    # ==================================================================================================================

    def set_style(self, style: str) -> None:
        self.application.setStyle(style)

    def apply(self) -> None:
        self.application.setPalette(self.palette)

    # ==================================================================================================================

    def set_dark_theme(self) -> None:
        self.set_style("Fusion")

        self.set_colors(
            window = self.COLORS["window"],
            window_text = self.COLORS["window_text"],
            base = self.COLORS["base"],
            alternate_base = self.COLORS["alternate_base"],
            text = self.COLORS["text"],
            button = self.COLORS["button"],
            button_text = self.COLORS["button_text"],
            highlight = self.COLORS["highlight"],
            highlighted_text = self.COLORS["highlighted_text"],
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

    # ==================================================================================================================

    @staticmethod
    def set_widget_color(widget: QWidget, color: str) -> None:
        palette: QPalette = widget.palette()
        palette.setColor(QPalette.ColorRole.Window, QColor(color))

        widget.setPalette(palette)
        widget.setAutoFillBackground(True)

    # ==================================================================================================================

    @staticmethod
    def button_style(primary: bool = False) -> str:

        if (primary):
            return f"""
                QPushButton {{
                    color: {Theme.COLORS["highlighted_text"]};
                    background-color: {Theme.COLORS["primary"]};
                    border: none;
                    border-radius: 5px;
                    padding: 6px 12px;
                    min-height: {Theme.DIMENSIONS["button_height"]}px;
                }}

                QPushButton:hover {{
                    background-color: {Theme.COLORS["primary_hover"]};
                }}

                QPushButton:disabled {{
                    color: #858B95;
                    background-color: #343941;
                }}
            """

        return f"""
            QPushButton {{
                color: {Theme.COLORS["button_text"]};
                background-color: {Theme.COLORS["button"]};
                border: 1px solid {Theme.COLORS["border"]};
                border-radius: 5px;
                padding: 6px 12px;
                min-height: {Theme.DIMENSIONS["button_height"]}px;
            }}

            QPushButton:hover {{
                background-color: #353B45;
            }}

            QPushButton:disabled {{
                color: #858B95;
                background-color: #252A31;
                border-color: #343941;
            }}
        """

    # ==================================================================================================================

    @staticmethod
    def input_style() -> str:
        return f"""
            QLineEdit, QComboBox {{
                color: {Theme.COLORS["text"]};
                background-color: {Theme.COLORS["base"]};
                border: 1px solid {Theme.COLORS["border"]};
                border-radius: 5px;
                padding: 5px 8px;
                min-height: {Theme.DIMENSIONS["input_height"]}px;
            }}

            QLineEdit:focus, QComboBox:focus {{
                border: 1px solid {Theme.COLORS["highlight"]};
            }}
        """

    # ==================================================================================================================

    @staticmethod
    def table_style() -> str:
        return f"""
            QTableWidget {{
                color: {Theme.COLORS["text"]};
                background-color: {Theme.COLORS["base"]};
                alternate-background-color: {Theme.COLORS["alternate_base"]};
                gridline-color: {Theme.COLORS["border"]};
                border: 1px solid {Theme.COLORS["border"]};
                selection-background-color: {Theme.COLORS["highlight"]};
                selection-color: {Theme.COLORS["highlighted_text"]};
            }}

            QHeaderView::section {{
                color: {Theme.COLORS["text"]};
                background-color: {Theme.COLORS["button"]};
                border: none;
                border-bottom: 1px solid {Theme.COLORS["border"]};
                padding: 6px 8px;
                min-height: {Theme.DIMENSIONS["table_header_height"]}px;
                font-weight: bold;
            }}
        """


# ==================================================================================================================

def set_widget_color(widget: QWidget, color: str) -> None:
    Theme.set_widget_color(widget, color)


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
