# test/test_media_type_attribute_service.py

import unittest

from sqlalchemy import Engine, create_engine, text

from medbia.services.media_type_attribute_service import (
    create_media_type_attribute,
    customize_default_media_type_attribute,
    delete_media_type_attribute,
    get_media_type_attribute,
    get_media_type_attributes,
    restore_media_type_attribute,
    update_media_type_attribute,
)


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

class TestMediaTypeAttributeService(unittest.TestCase):

    def setUp(self) -> None:
        self.engine: Engine = create_engine("sqlite:///:memory:")

        with self.engine.begin() as connection:
            connection.execute(text("""
                CREATE TABLE Users
                (
                    UserID INTEGER PRIMARY KEY,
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
                    DataType TEXT NOT NULL
                        CHECK (
                            DataType IN (
                                'TEXT',
                                'INTEGER',
                                'REAL',
                                'BOOLEAN',
                                'DATE',
                                'URL'
                            )
                        ),
                    IsRequired INTEGER NOT NULL DEFAULT 0,
                    DisplayOrder INTEGER NOT NULL DEFAULT 0,
                    IsDeleted INTEGER NOT NULL DEFAULT 0
                )
            """))

            connection.execute(text("""
                CREATE UNIQUE INDEX UX_MediaTypeAttributes_Active_Name
                ON MediaTypeAttributes (MediaTypeID, Name)
                WHERE IsDeleted = 0
            """))

            connection.execute(text("""
                INSERT INTO Users (UserID, IsDeleted)
                VALUES
                    (1, 0),
                    (2, 0)
            """))

            connection.execute(text("""
                INSERT INTO MediaTypes
                (
                    MediaTypeID,
                    UserID,
                    BaseMediaTypeID,
                    IsDeleted
                )
                VALUES
                    (1, NULL, NULL, 0),
                    (2, 1, 1, 0),
                    (3, 1, NULL, 0),
                    (4, 2, NULL, 0)
            """))

            connection.execute(text("""
                INSERT INTO MediaTypeAttributes
                (
                    AttributeID,
                    MediaTypeID,
                    Name,
                    Description,
                    DataType,
                    IsRequired,
                    DisplayOrder,
                    IsDeleted
                )
                VALUES
                    (1, 1, 'Page Count', 'Number of pages', 'INTEGER', 0, 1, 0),
                    (2, 1, 'Language', NULL, 'TEXT', 0, 2, 0),
                    (3, 3, 'Platform', NULL, 'TEXT', 0, 1, 0)
            """))

    def tearDown(self) -> None:
        self.engine.dispose()

    # --------------------------------------------------------
    # Creation
    # --------------------------------------------------------

    def test_create_attribute(self) -> None:
        attribute_id = create_media_type_attribute(
            self.engine,
            1,
            3,
            "Developer",
            "TEXT",
            "The game's developer",
            True,
            2,
        )

        attribute = get_media_type_attribute(
            self.engine,
            1,
            attribute_id,
        )

        self.assertIsNotNone(attribute)
        self.assertEqual(attribute["name"], "Developer")
        self.assertEqual(attribute["data_type"], "TEXT")
        self.assertTrue(attribute["is_required"])
        self.assertEqual(attribute["display_order"], 2)

    def test_create_attribute_trims_name(self) -> None:
        attribute_id = create_media_type_attribute(
            self.engine,
            1,
            3,
            "  Publisher  ",
            "TEXT",
        )

        attribute = get_media_type_attribute(
            self.engine,
            1,
            attribute_id,
        )

        self.assertEqual(attribute["name"], "Publisher")

    def test_create_attribute_rejects_empty_name(self) -> None:
        with self.assertRaises(ValueError):
            create_media_type_attribute(
                self.engine,
                1,
                3,
                "   ",
                "TEXT",
            )

    def test_create_attribute_rejects_invalid_data_type(self) -> None:
        with self.assertRaises(ValueError):
            create_media_type_attribute(
                self.engine,
                1,
                3,
                "Developer",
                "INVALID",
            )

    def test_create_attribute_requires_owned_media_type(self) -> None:
        with self.assertRaises(ValueError):
            create_media_type_attribute(
                self.engine,
                1,
                4,
                "Developer",
                "TEXT",
            )

    def test_create_attribute_cannot_modify_global_default(self) -> None:
        with self.assertRaises(ValueError):
            create_media_type_attribute(
                self.engine,
                1,
                1,
                "Publisher",
                "TEXT",
            )

    # --------------------------------------------------------
    # Retrieval
    # --------------------------------------------------------

    def test_get_attributes_returns_active_attributes(self) -> None:
        attributes = get_media_type_attributes(
            self.engine,
            1,
            1,
        )

        self.assertEqual(len(attributes), 2)
        self.assertEqual(attributes[0]["name"], "Page Count")
        self.assertEqual(attributes[1]["name"], "Language")

    def test_get_attributes_can_include_deleted_attributes(self) -> None:
        delete_media_type_attribute(
            self.engine,
            1,
            3,
        )

        attributes = get_media_type_attributes(
            self.engine,
            1,
            3,
            include_deleted=True,
        )

        self.assertEqual(len(attributes), 1)
        self.assertTrue(attributes[0]["is_deleted"])

    def test_get_attributes_hides_deleted_attributes_by_default(self) -> None:
        delete_media_type_attribute(
            self.engine,
            1,
            3,
        )

        attributes = get_media_type_attributes(
            self.engine,
            1,
            3,
        )

        self.assertEqual(attributes, [])

    def test_get_attributes_rejects_another_users_media_type(self) -> None:
        with self.assertRaises(ValueError):
            get_media_type_attributes(
                self.engine,
                1,
                4,
            )

    # --------------------------------------------------------
    # Default attribute customization
    # --------------------------------------------------------

    def test_customize_default_attribute(self) -> None:
        attribute_id = customize_default_media_type_attribute(
            self.engine,
            1,
            2,
            1,
        )

        attribute = get_media_type_attribute(
            self.engine,
            1,
            attribute_id,
        )

        self.assertIsNotNone(attribute)
        self.assertEqual(attribute["media_type_id"], 2)
        self.assertEqual(attribute["base_attribute_id"], 1)
        self.assertEqual(attribute["base_attribute_name"], "Page Count")
        self.assertEqual(attribute["name"], "Page Count")
        self.assertEqual(attribute["data_type"], "INTEGER")

    def test_customize_default_attribute_allows_overrides(self) -> None:
        attribute_id = customize_default_media_type_attribute(
            self.engine,
            1,
            2,
            1,
            name="Number of Pages",
            description="Custom description",
            data_type="REAL",
            is_required=True,
            display_order=5,
        )

        attribute = get_media_type_attribute(
            self.engine,
            1,
            attribute_id,
        )

        self.assertEqual(attribute["name"], "Number of Pages")
        self.assertEqual(attribute["base_attribute_name"], "Page Count")
        self.assertEqual(attribute["description"], "Custom description")
        self.assertEqual(attribute["data_type"], "REAL")
        self.assertTrue(attribute["is_required"])
        self.assertEqual(attribute["display_order"], 5)

    def test_customize_default_attribute_rejects_wrong_base_type(self) -> None:
        with self.assertRaises(ValueError):
            customize_default_media_type_attribute(
                self.engine,
                1,
                2,
                3,
            )

    def test_customize_default_attribute_requires_customized_type(self) -> None:
        with self.assertRaises(ValueError):
            customize_default_media_type_attribute(
                self.engine,
                1,
                3,
                1,
            )

    def test_customize_default_attribute_rejects_duplicate(self) -> None:
        customize_default_media_type_attribute(
            self.engine,
            1,
            2,
            1,
        )

        with self.assertRaises(ValueError):
            customize_default_media_type_attribute(
                self.engine,
                1,
                2,
                1,
            )

    # --------------------------------------------------------
    # Updating
    # --------------------------------------------------------

    def test_update_attribute(self) -> None:
        update_media_type_attribute(
            self.engine,
            1,
            3,
            "Game Platform",
            "The platform the game runs on",
            "TEXT",
            True,
            4,
        )

        attribute = get_media_type_attribute(
            self.engine,
            1,
            3,
        )

        self.assertEqual(attribute["name"], "Game Platform")
        self.assertEqual(
            attribute["description"],
            "The platform the game runs on",
        )
        self.assertTrue(attribute["is_required"])
        self.assertEqual(attribute["display_order"], 4)


    def test_update_attribute_rejects_another_users_attribute(self) -> None:
        with self.assertRaises(ValueError):
            update_media_type_attribute(
                self.engine,
                2,
                3,
                "Changed",
                None,
                "TEXT",
                False,
                0,
            )


    # --------------------------------------------------------
    # Deletion and restoration
    # --------------------------------------------------------

    def test_delete_attribute(self) -> None:
        delete_media_type_attribute(
            self.engine,
            1,
            3,
        )

        attribute = get_media_type_attribute(
            self.engine,
            1,
            3,
        )

        self.assertTrue(attribute["is_deleted"])

    def test_restore_attribute(self) -> None:
        delete_media_type_attribute(
            self.engine,
            1,
            3,
        )

        restore_media_type_attribute(
            self.engine,
            1,
            3,
        )

        attribute = get_media_type_attribute(
            self.engine,
            1,
            3,
        )

        self.assertFalse(attribute["is_deleted"])

    def test_restore_rejects_another_users_attribute(self) -> None:
        with self.assertRaises(ValueError):
            restore_media_type_attribute(
                self.engine,
                2,
                3,
            )

    def test_delete_rejects_global_attribute(self) -> None:
        with self.assertRaises(ValueError):
            delete_media_type_attribute(
                self.engine,
                1,
                1,
            )


if __name__ == "__main__":
    unittest.main()


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
