# tests/test_media_type_service.py

import unittest

from sqlalchemy import Engine, create_engine, text

from medbia.services.media_type_service import (
    copy_public_media_type,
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
                    SourceUserID INTEGER,
                    SourceUserName TEXT,
                    SourceMediaTypeName TEXT,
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
                    SourceAttributeID INTEGER,
                    OriginalAttributeID INTEGER,
                    OriginalAttributeName TEXT,
                    SourceUserID INTEGER,
                    SourceUserName TEXT,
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

    # --------------------------------

    def test_copies_public_media_type(self) -> None:
        source_id: int = create_media_type(
            self.engine,
            1,
            "Board Game",
            "Physical tabletop games",
            True,
        )

        copied_id: int = copy_public_media_type(
            self.engine,
            2,
            source_id,
            "Tabletop Game",
        )

        copied_type = get_media_type(
            self.engine,
            copied_id,
            2,
        )

        self.assertIsNotNone(copied_type)
        self.assertEqual(copied_type["name"], "Tabletop Game")
        self.assertEqual(
            copied_type["description"],
            "Physical tabletop games",
        )
        self.assertEqual(copied_type["user_id"], 2)
        self.assertEqual(copied_type["source_media_type_id"], source_id)
        self.assertFalse(copied_type["is_public"])

        with self.engine.connect() as connection:
            source_info = connection.execute(
                text(
                    """
                    SELECT
                        SourceUserID,
                        SourceUserName,
                        SourceMediaTypeName
                    FROM MediaTypes
                    WHERE MediaTypeID = :media_type_id
                """
                    ),
                {"media_type_id": copied_id},
            ).mappings().one()

        self.assertEqual(source_info["SourceUserID"], 1)
        self.assertEqual(source_info["SourceUserName"], "User One")
        self.assertEqual(source_info["SourceMediaTypeName"], "Board Game")

    def test_copy_public_media_type_description_override(self) -> None:
        source_id: int = create_media_type(
            self.engine,
            1,
            "Board Game",
            "Original description",
            True,
        )

        copied_id: int = copy_public_media_type(
            self.engine,
            2,
            source_id,
            "Tabletop Game",
            "Replacement description",
        )

        copied_type = get_media_type(
            self.engine,
            copied_id,
            2,
        )

        self.assertEqual(
            copied_type["description"],
            "Replacement description",
        )

    def test_copies_public_media_type_attributes_with_lineage(self) -> None:
        source_id: int = create_media_type(
            self.engine,
            1,
            "Board Game",
            "Physical tabletop games",
            True,
        )

        with self.engine.begin() as connection:
            connection.execute(
                text(
                    """
                    INSERT INTO MediaTypeAttributes
                    (
                        AttributeID,
                        MediaTypeID,
                        Name,
                        Description,
                        DataType,
                        IsRequired,
                        DisplayOrder
                    )
                    VALUES
                    (
                        100,
                        :media_type_id,
                        'Player Count',
                        'Number of players',
                        'INTEGER',
                        1,
                        1
                    )
                """
                    ),
                {"media_type_id": source_id},
            )

        copied_id: int = copy_public_media_type(
            self.engine,
            2,
            source_id,
            "Tabletop Game",
        )

        with self.engine.connect() as connection:
            attribute = connection.execute(
                text(
                    """
                    SELECT *
                    FROM MediaTypeAttributes
                    WHERE MediaTypeID = :media_type_id
                """
                    ),
                {"media_type_id": copied_id},
            ).mappings().one()

        self.assertEqual(attribute["Name"], "Player Count")
        self.assertEqual(attribute["DataType"], "INTEGER")
        self.assertEqual(attribute["IsRequired"], 1)
        self.assertEqual(attribute["DisplayOrder"], 1)
        self.assertEqual(attribute["SourceAttributeID"], 100)
        self.assertEqual(attribute["OriginalAttributeID"], 100)
        self.assertEqual(attribute["OriginalAttributeName"], "Player Count")
        self.assertEqual(attribute["SourceUserID"], 1)
        self.assertEqual(attribute["SourceUserName"], "User One")
        self.assertIsNone(attribute["BaseAttributeID"])

    def test_copied_attributes_are_independent(self) -> None:
        source_id: int = create_media_type(
            self.engine,
            1,
            "Board Game",
            is_public = True,
        )

        with self.engine.begin() as connection:
            connection.execute(
                text(
                    """
                    INSERT INTO MediaTypeAttributes
                    (
                        AttributeID,
                        MediaTypeID,
                        Name,
                        DataType
                    )
                    VALUES (100, :media_type_id, 'Player Count', 'INTEGER')
                """
                    ),
                {"media_type_id": source_id},
            )

        copied_id: int = copy_public_media_type(
            self.engine,
            2,
            source_id,
            "Tabletop Game",
        )

        with self.engine.begin() as connection:
            connection.execute(
                text(
                    """
                    UPDATE MediaTypeAttributes
                    SET Name = 'Updated Player Count'
                    WHERE MediaTypeID = :media_type_id
                """
                    ),
                {"media_type_id": source_id},
            )

            copied_name = connection.execute(
                text(
                    """
                    SELECT Name
                    FROM MediaTypeAttributes
                    WHERE MediaTypeID = :media_type_id
                """
                    ),
                {"media_type_id": copied_id},
            ).scalar_one()

        self.assertEqual(copied_name, "Player Count")

    def test_cannot_copy_private_media_type(self) -> None:
        source_id: int = create_media_type(
            self.engine,
            1,
            "Private Type",
        )

        with self.assertRaises(ValueError):
            copy_public_media_type(
                self.engine,
                2,
                source_id,
                "Copied Type",
            )

    def test_cannot_copy_deleted_public_media_type(self) -> None:
        source_id: int = create_media_type(
            self.engine,
            1,
            "Public Type",
            is_public = True,
        )

        delete_media_type(
            self.engine,
            1,
            source_id,
        )

        with self.assertRaises(ValueError):
            copy_public_media_type(
                self.engine,
                2,
                source_id,
                "Copied Type",
            )

    def test_cannot_copy_own_public_media_type(self) -> None:
        source_id: int = create_media_type(
            self.engine,
            1,
            "Public Type",
            is_public = True,
        )

        with self.assertRaises(ValueError):
            copy_public_media_type(
                self.engine,
                1,
                source_id,
                "Copied Type",
            )

    # --------------------------------

    def test_public_media_type_is_available_to_other_users(self) -> None:
        public_id: int = create_media_type(
            self.engine,
            1,
            "Public Type",
            is_public = True,
        )

        user_two_types = get_available_media_types(
            self.engine,
            2,
        )

        public_ids = [
            media_type["media_type_id"]
            for media_type in user_two_types
        ]

        self.assertIn(public_id, public_ids)

    def test_private_media_type_is_not_available_to_other_users(self) -> None:
        private_id: int = create_media_type(
            self.engine,
            1,
            "Private Type",
        )

        user_two_types = get_available_media_types(
            self.engine,
            2,
        )

        private_ids = [
            media_type["media_type_id"]
            for media_type in user_two_types
        ]

        self.assertNotIn(private_id, private_ids)

    def test_can_retrieve_another_users_public_media_type(self) -> None:
        public_id: int = create_media_type(
            self.engine,
            1,
            "Public Type",
            is_public = True,
        )

        media_type = get_media_type(
            self.engine,
            public_id,
            2,
        )

        self.assertIsNotNone(media_type)
        self.assertEqual(media_type["user_id"], 1)
        self.assertTrue(media_type["is_public"])

    def test_cannot_retrieve_another_users_private_media_type(self) -> None:
        private_id: int = create_media_type(
            self.engine,
            1,
            "Private Type",
        )

        media_type = get_media_type(
            self.engine,
            private_id,
            2,
        )

        self.assertIsNone(media_type)

    # --------------------------------

    def test_cannot_delete_another_users_media_type(self) -> None:
        media_type_id: int = create_media_type(
            self.engine,
            1,
            "Board Game",
        )

        with self.assertRaises(ValueError):
            delete_media_type(
                self.engine,
                2,
                media_type_id,
            )

        media_type = get_media_type(
            self.engine,
            media_type_id,
            1,
        )

        self.assertIsNotNone(media_type)
        self.assertFalse(media_type["is_deleted"])

    def test_cannot_restore_another_users_media_type(self) -> None:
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

        with self.assertRaises(ValueError):
            restore_media_type(
                self.engine,
                2,
                media_type_id,
            )

        deleted_types = get_owned_media_types(
            self.engine,
            1,
            include_deleted = True,
        )

        self.assertEqual(len(deleted_types), 1)
        self.assertTrue(deleted_types[0]["is_deleted"])

    def test_deleted_public_media_type_is_unavailable_to_other_users(self) -> None:
        public_id: int = create_media_type(
            self.engine,
            1,
            "Public Type",
            is_public = True,
        )

        delete_media_type(
            self.engine,
            1,
            public_id,
        )

        self.assertIsNone(
            get_media_type(
                self.engine,
                public_id,
                2,
            )
        )

        user_two_types = get_available_media_types(
            self.engine,
            2,
        )

        public_ids = [
            media_type["media_type_id"]
            for media_type in user_two_types
        ]

        self.assertNotIn(public_id, public_ids)


if (__name__ == "__main__"):
    unittest.main()


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
