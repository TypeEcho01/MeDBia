# ui/main_window.py

from sqlalchemy import Engine

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QMainWindow, QPushButton, QStackedWidget,
    QVBoxLayout, QWidget, QFrame, QStyle, QToolBar,
)

from medbia.ui.theme import set_widget_color
from medbia.ui.pages.collections_page import CollectionsPage
from medbia.ui.pages.creators_page import CreatorsPage
from medbia.ui.pages.genres_page import GenresPage
from medbia.ui.pages.library_page import LibraryPage
from medbia.ui.pages.recently_deleted_page import RecentlyDeletedPage
from medbia.ui.pages.archives_page import ArchivesPage
from medbia.ui.pages.media_types_page import MediaTypesPage


#  —————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

ICONS: dict[str, QStyle.StandardPixmap] = {
    "Library"      : QStyle.StandardPixmap.SP_DirHomeIcon,
    "Collections"  : QStyle.StandardPixmap.SP_DirIcon,
    "Creators"     : QStyle.StandardPixmap.SP_FileIcon,
    "Genres"       : QStyle.StandardPixmap.SP_DialogHelpButton,
    "Media Types"  : QStyle.StandardPixmap.SP_FileDialogListView,
    "Archives"     : QStyle.StandardPixmap.SP_DirOpenIcon,
    "Deleted Items": QStyle.StandardPixmap.SP_TrashIcon,
}


class MainWindow(QMainWindow):

    def __init__(self, engine: Engine, user_id: int) -> None:
        super().__init__()

        self.engine: Engine = engine
        self.user_id: int   = user_id

        self.setWindowTitle("MeDBia")
        self.resize(1280, 800)

        self.library_page: LibraryPage                  = LibraryPage(self.engine, self.user_id)
        self.collections_page: CollectionsPage          = CollectionsPage(self.engine, self.user_id)
        self.creators_page: CreatorsPage                = CreatorsPage(self.engine)
        self.genres_page: GenresPage                    = GenresPage(self.engine)
        self.media_types_page: MediaTypesPage           = MediaTypesPage(self.engine, self.user_id)
        self.archives_page: ArchivesPage                = ArchivesPage(self.engine, self.user_id)
        self.recently_deleted_page: RecentlyDeletedPage = RecentlyDeletedPage(self.engine, self.user_id)

        self.creators_page.creator_updated.connect(self.refresh_library)

        central_widget: QWidget  = QWidget()
        main_layout: QHBoxLayout = QHBoxLayout(central_widget)

        self.sidebar: QWidget        = self.create_sidebar()
        self.content: QStackedWidget = self.create_content()

        main_layout.addWidget(self.sidebar)
        main_layout.addWidget(self.content, 1)

        self.setCentralWidget(central_widget)

        self.toolbar: QToolBar = self.create_tool_bar()

        self.create_menu_bar()
        self.statusBar().showMessage("Ready")

    # ==================================================================================================================

    def create_navigation_button(self, name: str, page_index: int) -> QPushButton:
        button: QPushButton = QPushButton(name)

        if name in ICONS:
            button.setIcon(self.style().standardIcon(ICONS[name]))

        button.setCheckable(True)
        button.setAutoExclusive(True)
        button.setFlat(True)
        button.setIconSize(QSize(18, 18))

        button.setStyleSheet(
            """
            QPushButton {
                color: #B8BEC8;
                text-align: left;
                padding: 10px 12px;
                border: none;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #292E36;
                color: #FFFFFF;
            }
            QPushButton:checked {
                background-color: #303B50;
                color: #FFFFFF;
            }
        """
            )

        button.clicked.connect(lambda checked = False: self.show_page(page_index))

        return button

    # ==================================================================================================================

    def create_menu_bar(self) -> None:
        file_menu = self.menuBar().addMenu("File")

        exit_action: QAction = QAction("Exit", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)

        file_menu.addAction(exit_action)

    # ==================================================================================================================

    def create_sidebar(self) -> QWidget:
        sidebar: QWidget = QWidget()
        sidebar.setFixedWidth(220)

        set_widget_color(sidebar, "#1A1D23")

        sidebar_layout: QVBoxLayout = QVBoxLayout(sidebar)

        title: QLabel = QLabel("MeDBia")
        title.setStyleSheet(
            """
            font-size: 22px;
            font-weight: bold;
            color: #FFFFFF;
            padding: 12px 8px;
        """
            )

        sidebar_layout.addWidget(title)

        separator: QFrame = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setStyleSheet("color: #303640;")

        sidebar_layout.addWidget(separator)

        navigation_items: list[tuple[str, int]] = [
            ("Library", 0),
            ("Collections", 1),
            ("Creators", 2),
            ("Genres", 3),
            ("Media Types", 4),
            ("Archives", 5),
            ("Deleted Items", 6),
        ]

        for name, index in navigation_items:
            button: QPushButton = self.create_navigation_button(name, index)

            if (name == "Library"):
                button.setChecked(True)

            sidebar_layout.addWidget(button)

        sidebar_layout.addStretch(1)

        return sidebar

    # ==================================================================================================================

    def create_content(self) -> QStackedWidget:
        content: QStackedWidget = QStackedWidget()

        content.addWidget(self.library_page)
        content.addWidget(self.collections_page)
        content.addWidget(self.creators_page)
        content.addWidget(self.genres_page)
        content.addWidget(self.media_types_page)
        content.addWidget(self.archives_page)
        content.addWidget(self.recently_deleted_page)

        return content

    # ==================================================================================================================

    def show_page(self, page_index: int) -> None:
        self.content.setCurrentIndex(page_index)

        if (page_index == 0):
            self.library_page.load_media()

        elif (page_index == 1):
            self.collections_page.load_collections()

        elif (page_index == 2):
            self.creators_page.load_creators()

        elif (page_index == 3):
            self.genres_page.load_genres()

        elif (page_index == 4):
            self.media_types_page.load_media_types()

        elif (page_index == 5):
            self.archives_page.load_media()

        elif (page_index == 6):
            self.recently_deleted_page.load_items()

    # ==================================================================================================================

    def create_tool_bar(self) -> QToolBar:
        toolbar: QToolBar = QToolBar("Main Toolbar", self)

        toolbar.setMovable(False)
        toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        toolbar.setIconSize(QSize(18, 18))
        toolbar.setContentsMargins(6, 4, 6, 4)

        add_media_action: QAction = QAction(
            self.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogNewFolder),
            "Add Media",
            self,
        )

        add_media_action.setStatusTip("Add a new media item")
        add_media_action.triggered.connect(self.library_page.open_add_media_dialog)

        refresh_action: QAction = QAction(
            self.style().standardIcon(QStyle.StandardPixmap.SP_BrowserReload),
            "Refresh",
            self,
        )

        refresh_action.setStatusTip("Refresh the current page")
        refresh_action.triggered.connect(self.refresh_current_page)

        toolbar.addAction(add_media_action)
        toolbar.addSeparator()
        toolbar.addAction(refresh_action)

        self.addToolBar(toolbar)

        return toolbar

    # ==================================================================================================================

    def refresh_current_page(self) -> None:
        self.show_page(self.content.currentIndex())
        self.statusBar().showMessage("Page refreshed.", 3000)

    # ==================================================================================================================

    def refresh_library(self) -> None:
        self.library_page.load_media()

#  —————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
