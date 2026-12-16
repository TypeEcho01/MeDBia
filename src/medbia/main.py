# main.py

from sqlalchemy import Engine

from PySide6.QtWidgets import QApplication

from medbia.ui.main_window import MainWindow
from medbia.ui.theme import Theme
from medbia.database.connection import create_database_engine
from medbia.services.user_service import get_default_user_id


#  —————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

def main() -> int:
    application: QApplication = QApplication()

    theme: Theme = Theme(application)

    theme.set_dark_theme()
    theme.apply()

    application.setApplicationName("MeDBia")
    application.setApplicationVersion("0.1.0")

    engine: Engine = create_database_engine()

    user_id: int = get_default_user_id(engine)

    window: MainWindow = MainWindow(
        engine,
        user_id,
    )

    window.show()

    return_code: int

    try:
        return_code = application.exec()
    except (SystemExit, KeyboardInterrupt):
        return_code = 0

    return return_code


if (__name__ == "__main__"):
    raise SystemExit(main())


#  —————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
