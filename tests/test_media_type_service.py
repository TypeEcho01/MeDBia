#


import unittest

from sqlalchemy import Engine, create_engine, text

from medbia.services.media_type_service import (
    create_media_type,
    customize_default_media_type,
    delete_media_type,
    get_available_media_types,
    get_media_type,
    get_owned_media_types,
    restore_media_type,
    update_media_type,
)


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————


class TestMediaTypeService(unittest.TestCase):

    def setUp(self) -> None:
        self.engine: Engine = create_engine("sqlite:///:memory:")

        with self.engine.begin() as connection:
            connection.execute(text("""
                CREATE TABLE Users
                (
                    UserID INTEGER PRIMARY KEY,
                    Username TEXT NOT NULL,
                    IsDeleted INTEGER NOT NULL DEFAULT 0
                )
            """))

            connection.execute(text("""
                CREATE TABLE MediaTypes
                (
                    MediaTypeID INTEGER PRIMARY KEY,
                    UserID INTEGER,
                    BaseMediaTypeID INTEGER,
                    SourceMediaTypeID INTEGER,
                    Name TEXT NOT NULL,
                    Description TEXT,
                    IsPublic INTEGER NOT NULL DEFAULT 0,
                    CreatedAt TEXT,
                    UpdatedAt TEXT,
                    IsDeleted INTEGER NOT NULL DEFAULT 0
                )
            """))

            connection.execute(text("""
                CREATE TABLE MediaTypeAttributes
                (
                    AttributeID INTEGER PRIMARY KEY,
                    MediaTypeID INTEGER NOT NULL,
                    BaseAttributeID INTEGER,
                    BaseAttributeName TEXT,
                    Name TEXT NOT NULL,
                    Description TEXT,
                    DataType TEXT NOT NULL,
                    IsRequired INTEGER NOT NULL DEFAULT 0,
                    DisplayOrder INTEGER NOT NULL DEFAULT 0,
                    IsDeleted INTEGER NOT NULL DEFAULT 0
                )
            """))

            connection.execute(text("""
                CREATE UNIQUE INDEX UX_MediaTypes_Global_Name
                ON MediaTypes (Name)
                WHERE UserID IS NULL AND IsDeleted = 0
            """))

            connection.execute(text("""
                CREATE UNIQUE INDEX UX_MediaTypes_User_Name
                ON MediaTypes (UserID, Name)
                WHERE UserID IS NOT NULL AND IsDeleted = 0
            """))

            connection.execute(text("""
                CREATE UNIQUE INDEX UX_MediaTypes_User_Base
                ON MediaTypes (UserID, BaseMediaTypeID)
                WHERE BaseMediaTypeID IS NOT NULL AND IsDeleted = 0
            """))

            connection.execute(text("""
                INSERT INTO Users (UserID, Username)
                VALUES
                    (1, 'User One'),
                    (2, 'User Two')
            """))

            connection.execute(text("""
                INSERT INTO MediaTypes
                    (MediaTypeID, Name, Description)
                VALUES
                    (1, 'Book', 'Written works'),
                    (2, 'Film', 'Motion pictures'),
                    (3, 'Video Game', 'Interactive games')
            """))

    def tearDown(self) -> None:
        self.engine.dispose()

    # --------------------------------

    def test_creates_custom_media_type(self) -> None:
        media_type_id: int = create_media_type(
            self.engine,
            1,
            "Board Game",
            "Physical tabletop games",
        )

        media_type = get_media_type(
            self.engine,
            media_type_id,
            1,
        )

        self.assertIsNotNone(media_type)
        self.assertEqual(media_type["name"], "Board Game")
        self.assertEqual(media_type["user_id"], 1)
        self.assertIsNone(media_type["base_media_type_id"])

    def test_trims_custom_media_type_name(self) -> None:
        media_type_id: int = create_media_type(
            self.engine,
            1,
            "  Board Game  ",
        )

        media_type = get_media_type(
            self.engine,
            media_type_id,
            1,
        )

        self.assertEqual(media_type["name"], "Board Game")

    def test_rejects_empty_custom_media_type_name(self) -> None:
        with self.assertRaises(ValueError):
            create_media_type(
                self.engine,
                1,
                "   ",
            )

    # --------------------------------

    def test_returns_global_defaults_to_users(self) -> None:
        media_types = get_available_media_types(
            self.engine,
            1,
        )

        names: list[str] = [
            media_type["name"]
            for media_type in media_types
        ]

        self.assertEqual(
            names,
            ["Book", "Film", "Video Game"],
        )

    def test_customized_default_replaces_global_default_for_owner(self) -> None:
        custom_id: int = customize_default_media_type(
            self.engine,
            1,
            1,
            name="Novel",
        )

        user_one_types = get_available_media_types(
            self.engine,
            1,
        )

        user_two_types = get_available_media_types(
            self.engine,
            2,
        )

        user_one_names = [
            media_type["name"]
            for media_type in user_one_types
        ]

        user_two_names = [
            media_type["name"]
            for media_type in user_two_types
        ]

        self.assertIn("Novel", user_one_names)
        self.assertNotIn("Book", user_one_names)
        self.assertIn("Book", user_two_names)
        self.assertNotIn("Novel", user_two_names)

        custom_type = get_media_type(
            self.engine,
            custom_id,
            1,
        )

        self.assertEqual(custom_type["base_media_type_id"], 1)

    def test_cannot_customize_same_default_twice(self) -> None:
        customize_default_media_type(
            self.engine,
            1,
            1,
        )

        with self.assertRaises(ValueError):
            customize_default_media_type(
                self.engine,
                1,
                1,
            )

    def test_cannot_customize_another_users_custom_type(self) -> None:
        custom_id: int = create_media_type(
            self.engine,
            1,
            "Board Game",
        )

        with self.assertRaises(ValueError):
            customize_default_media_type(
                self.engine,
                2,
                custom_id,
            )

    # --------------------------------

    def test_returns_only_owned_media_types(self) -> None:
        create_media_type(
            self.engine,
            1,
            "Board Game",
        )

        create_media_type(
            self.engine,
            2,
            "Tabletop RPG",
        )

        media_types = get_owned_media_types(
            self.engine,
            1,
        )

        self.assertEqual(len(media_types), 1)
        self.assertEqual(media_types[0]["name"], "Board Game")

    def test_updates_owned_media_type(self) -> None:
        media_type_id: int = create_media_type(
            self.engine,
            1,
            "Board Game",
        )

        update_media_type(
            self.engine,
            1,
            media_type_id,
            "Tabletop Game",
            "Games played on a table",
            True,
        )

        media_type = get_media_type(
            self.engine,
            media_type_id,
            1,
        )

        self.assertEqual(media_type["name"], "Tabletop Game")
        self.assertEqual(media_type["description"], "Games played on a table")
        self.assertTrue(media_type["is_public"])

    def test_cannot_update_global_default(self) -> None:
        with self.assertRaises(ValueError):
            update_media_type(
                self.engine,
                1,
                1,
                "Novel",
                "",
                False,
            )

    def test_cannot_update_another_users_media_type(self) -> None:
        media_type_id: int = create_media_type(
            self.engine,
            1,
            "Board Game",
        )

        with self.assertRaises(ValueError):
            update_media_type(
                self.engine,
                2,
                media_type_id,
                "Tabletop Game",
                "",
                False,
            )

    # --------------------------------

    def test_deletes_and_restores_custom_media_type(self) -> None:
        media_type_id: int = create_media_type(
            self.engine,
            1,
            "Board Game",
        )

        delete_media_type(
            self.engine,
            1,
            media_type_id,
        )

        active_types = get_owned_media_types(
            self.engine,
            1,
        )

        deleted_types = get_owned_media_types(
            self.engine,
            1,
            include_deleted=True,
        )

        self.assertEqual(active_types, [])
        self.assertEqual(len(deleted_types), 1)
        self.assertTrue(deleted_types[0]["is_deleted"])

        restore_media_type(
            self.engine,
            1,
            media_type_id,
        )

        active_types = get_owned_media_types(
            self.engine,
            1,
        )

        self.assertEqual(len(active_types), 1)
        self.assertFalse(active_types[0]["is_deleted"])

    def test_deleting_customized_default_restores_global_default(self) -> None:
        custom_id: int = customize_default_media_type(
            self.engine,
            1,
            1,
            name="Novel",
        )

        delete_media_type(
            self.engine,
            1,
            custom_id,
        )

        media_types = get_available_media_types(
            self.engine,
            1,
        )

        names = [
            media_type["name"]
            for media_type in media_types
        ]

        self.assertIn("Book", names)
        self.assertNotIn("Novel", names)


if (__name__ == "__main__"):
    unittest.main()


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
