# tests/test_user_service.py

import unittest

from sqlalchemy import Engine, create_engine, text

from medbia.services.user_service import get_default_user_id


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

class TestUserService(unittest.TestCase):

    def setUp(self) -> None:
        self.engine: Engine = create_engine("sqlite:///:memory:")

        with self.engine.begin() as connection:
            connection.execute(text("""
                CREATE TABLE Users
                (
                    UserID INTEGER PRIMARY KEY,
                    Username TEXT NOT NULL UNIQUE,
                    Email TEXT NOT NULL UNIQUE,
                    CreatedAt TEXT,
                    IsDeleted INTEGER NOT NULL DEFAULT 0
                )
            """))

    def tearDown(self) -> None:
        self.engine.dispose()

    # --------------------------------

    def test_creates_default_user(self) -> None:
        user_id: int = get_default_user_id(self.engine)

        with self.engine.connect() as connection:
            result = connection.execute(
                text("""
                    SELECT Username, Email
                    FROM Users
                    WHERE UserID = :user_id
                """),
                {"user_id": user_id},
            )

            user: object = result.one()

        self.assertEqual(user_id, 1)
        self.assertEqual(user.Username, "Default")
        self.assertEqual(user.Email, "default@medbia.local")

    def test_reuses_existing_default_user(self) -> None:
        first_id: int = get_default_user_id(self.engine)
        second_id: int = get_default_user_id(self.engine)

        self.assertEqual(first_id, second_id)

        with self.engine.connect() as connection:
            result = connection.execute(
                text("SELECT COUNT(*) FROM Users")
            )

            user_count: int = result.scalar_one()

        self.assertEqual(user_count, 1)


if (__name__ == "__main__"):
    unittest.main()


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
