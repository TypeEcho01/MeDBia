# tests/test_media_type_assignment.py

import unittest

from sqlalchemy import Engine, create_engine, text

from medbia.services.media_service import (
    add_user_media,
    update_user_media,
)


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————


class TestMediaTypeAssignment(unittest.TestCase):

    def setUp(self) -> None:
        self.engine: Engine = create_engine("sqlite:///:memory:")

        with self.engine.begin() as connection:
            connection.execute(text("""
                CREATE TABLE MediaTypes
                (
                    MediaTypeID INTEGER PRIMARY KEY,
                    UserID INTEGER,
                    BaseMediaTypeID INTEGER,
                    Name TEXT NOT NULL,
                    IsDeleted INTEGER NOT NULL DEFAULT 0
                )
            """))

            connection.execute(text("""
                CREATE TABLE Media
                (
                    MediaID INTEGER PRIMARY KEY,
                    MediaTypeID INTEGER NOT NULL,
                    Title TEXT NOT NULL,
                    ReleaseDate TEXT,
                    CreatedAt TEXT,
                    UpdatedAt TEXT,
                    IsDeleted INTEGER NOT NULL DEFAULT 0
                )
            """))

            connection.execute(text("""
                CREATE TABLE Creators
                (
                    CreatorID INTEGER PRIMARY KEY,
                    Name TEXT NOT NULL,
                    IsDeleted INTEGER NOT NULL DEFAULT 0
                )
            """))

            connection.execute(text("""
                CREATE TABLE MediaCreators
                (
                    MediaID INTEGER NOT NULL,
                    CreatorID INTEGER NOT NULL,
                    Role TEXT,
                    CreditOrder INTEGER
                )
            """))

            connection.execute(text("""
                CREATE TABLE UserMedia
                (
                    UserID INTEGER NOT NULL,
                    MediaID INTEGER NOT NULL,
                    MediaTypeID INTEGER NOT NULL,
                    Status TEXT NOT NULL,
                    Rating REAL,
                    DateAdded TEXT,
                    IsDeleted INTEGER NOT NULL DEFAULT 0
                )
            """))

            connection.execute(text("""
                INSERT INTO MediaTypes
                    (MediaTypeID, UserID, BaseMediaTypeID, Name)
                VALUES
                    (1, NULL, NULL, 'Book'),
                    (2, NULL, NULL, 'Film'),
                    (9, NULL, NULL, 'Other'),
                    (10, 1, 1, 'Customized Book'),
                    (11, 1, NULL, 'Board Game'),
                    (12, 2, NULL, 'Another User Type')
            """))

    def tearDown(self) -> None:
        self.engine.dispose()

    # --------------------------------

    def _add_media(self, media_type_id: int) -> int:
        return add_user_media(
            self.engine,
            1,
            "Test Media",
            media_type_id,
            [],
            "2020-01-01",
            "Planned",
        )

    # --------------------------------

    def test_global_type_is_used_for_both_records(self) -> None:
        media_id: int = self._add_media(1)

        with self.engine.connect() as connection:
            media_type_id: int = connection.execute(
                text("""
                    SELECT MediaTypeID
                    FROM Media
                    WHERE MediaID = :media_id
                """),
                {"media_id": media_id},
            ).scalar_one()

            user_media_type_id: int = connection.execute(
                text("""
                    SELECT MediaTypeID
                    FROM UserMedia
                    WHERE UserID = 1
                      AND MediaID = :media_id
                """),
                {"media_id": media_id},
            ).scalar_one()

        self.assertEqual(media_type_id, 1)
        self.assertEqual(user_media_type_id, 1)

    def test_customized_type_uses_base_for_shared_media(self) -> None:
        media_id: int = self._add_media(10)

        with self.engine.connect() as connection:
            media_type_id: int = connection.execute(
                text("""
                    SELECT MediaTypeID
                    FROM Media
                    WHERE MediaID = :media_id
                """),
                {"media_id": media_id},
            ).scalar_one()

            user_media_type_id: int = connection.execute(
                text("""
                    SELECT MediaTypeID
                    FROM UserMedia
                    WHERE UserID = 1
                      AND MediaID = :media_id
                """),
                {"media_id": media_id},
            ).scalar_one()

        self.assertEqual(media_type_id, 1)
        self.assertEqual(user_media_type_id, 10)

    def test_new_custom_type_uses_other_for_shared_media(self) -> None:
        media_id: int = self._add_media(11)

        with self.engine.connect() as connection:
            media_type_id: int = connection.execute(
                text("""
                    SELECT MediaTypeID
                    FROM Media
                    WHERE MediaID = :media_id
                """),
                {"media_id": media_id},
            ).scalar_one()

            user_media_type_id: int = connection.execute(
                text("""
                    SELECT MediaTypeID
                    FROM UserMedia
                    WHERE UserID = 1
                      AND MediaID = :media_id
                """),
                {"media_id": media_id},
            ).scalar_one()

        self.assertEqual(media_type_id, 9)
        self.assertEqual(user_media_type_id, 11)

    def test_cannot_select_another_users_private_type(self) -> None:
        with self.assertRaises(ValueError):
            self._add_media(12)

        with self.engine.connect() as connection:
            media_count: int = connection.execute(
                text("SELECT COUNT(*) FROM Media")
            ).scalar_one()

        self.assertEqual(media_count, 0)

    def test_updating_user_type_does_not_change_shared_type(self) -> None:
        media_id: int = self._add_media(1)

        update_user_media(
            self.engine,
            1,
            media_id,
            "Updated Test Media",
            10,
            [],
            "2021-01-01",
            "Completed",
        )

        with self.engine.connect() as connection:
            media_type_id: int = connection.execute(
                text("""
                    SELECT MediaTypeID
                    FROM Media
                    WHERE MediaID = :media_id
                """),
                {"media_id": media_id},
            ).scalar_one()

            user_media_type_id: int = connection.execute(
                text("""
                    SELECT MediaTypeID
                    FROM UserMedia
                    WHERE UserID = 1
                      AND MediaID = :media_id
                """),
                {"media_id": media_id},
            ).scalar_one()

        self.assertEqual(media_type_id, 1)
        self.assertEqual(user_media_type_id, 10)


if (__name__ == "__main__"):
    unittest.main()


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
