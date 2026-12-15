# tests/media_attribute_value_service.py

import unittest
from datetime import date

from sqlalchemy import Engine, create_engine, text

from medbia.services.media_attribute_value_service import (
    delete_media_attribute_value,
    get_media_attribute_value,
    get_media_attribute_values,
    get_missing_required_media_attributes,
    set_media_attribute_value,
    validate_required_media_attributes,
)


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

class TestMediaAttributeValueService(unittest.TestCase):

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
                    IsDeleted INTEGER NOT NULL DEFAULT 0
                )
            """))

            connection.execute(text("""
                CREATE TABLE UserMedia
                (
                    UserID INTEGER NOT NULL,
                    MediaID INTEGER NOT NULL,
                    MediaTypeID INTEGER NOT NULL,
                    IsDeleted INTEGER NOT NULL DEFAULT 0,
                    IsArchived INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY (UserID, MediaID)
                )
            """))

            connection.execute(text("""
                CREATE TABLE MediaTypeAttributes
                (
                    AttributeID INTEGER PRIMARY KEY,
                    MediaTypeID INTEGER NOT NULL,
                    Name TEXT NOT NULL,
                    Description TEXT,
                    DataType TEXT NOT NULL,
                    IsRequired INTEGER NOT NULL DEFAULT 0,
                    DisplayOrder INTEGER NOT NULL DEFAULT 0,
                    IsDeleted INTEGER NOT NULL DEFAULT 0
                )
            """))

            connection.execute(text("""
                CREATE TABLE UserMediaAttributeValues
                (
                    UserID INTEGER NOT NULL,
                    MediaID INTEGER NOT NULL,
                    AttributeID INTEGER NOT NULL,
                    Value TEXT,
                    PRIMARY KEY (UserID, MediaID, AttributeID)
                )
            """))

            connection.execute(text("""
                INSERT INTO Users (UserID, IsDeleted)
                VALUES (1, 0), (2, 0)
            """))

            connection.execute(text("""
                INSERT INTO MediaTypes (MediaTypeID, UserID, IsDeleted)
                VALUES (1, NULL, 0), (2, 1, 0)
            """))

            connection.execute(text("""
                INSERT INTO UserMedia
                (
                    UserID,
                    MediaID,
                    MediaTypeID,
                    IsDeleted,
                    IsArchived
                )
                VALUES
                    (1, 1, 1, 0, 0),
                    (2, 1, 1, 0, 0),
                    (1, 2, 2, 0, 0),
                    (1, 3, 1, 0, 1),
                    (1, 4, 1, 1, 0),
                    (2, 5, 1, 0, 0)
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
                    (1, 1, 'Title', NULL, 'TEXT', 1, 1, 0),
                    (2, 1, 'Page Count', NULL, 'INTEGER', 0, 2, 0),
                    (3, 1, 'Rating', NULL, 'REAL', 0, 3, 0),
                    (4, 1, 'Favorite', NULL, 'BOOLEAN', 0, 4, 0),
                    (5, 1, 'Date Read', NULL, 'DATE', 0, 5, 0),
                    (6, 1, 'Website', NULL, 'URL', 0, 6, 0),
                    (7, 2, 'Platform', NULL, 'TEXT', 0, 1, 0),
                    (8, 1, 'Deleted Attribute', NULL, 'TEXT', 0, 7, 1)
            """))

    def tearDown(self) -> None:
        self.engine.dispose()

    # --------------------------------------------------------
    # Retrieval
    # --------------------------------------------------------

    def test_get_attributes_returns_values_and_definitions(self) -> None:
        set_media_attribute_value(
            self.engine,
            1,
            1,
            1,
            "The Hobbit",
        )

        attributes = get_media_attribute_values(
            self.engine,
            1,
            1,
        )

        self.assertEqual(len(attributes), 6)
        self.assertEqual(attributes[0]["name"], "Title")
        self.assertEqual(attributes[0]["value"], "The Hobbit")
        self.assertTrue(attributes[0]["is_required"])
        self.assertIsNone(attributes[1]["value"])

    def test_get_attributes_excludes_deleted_definitions(self) -> None:
        attributes = get_media_attribute_values(
            self.engine,
            1,
            1,
        )

        names = [
            attribute["name"]
            for attribute in attributes
        ]

        self.assertNotIn("Deleted Attribute", names)

    def test_get_attribute_value_returns_saved_value(self) -> None:
        set_media_attribute_value(
            self.engine,
            1,
            1,
            1,
            "The Hobbit",
        )

        value = get_media_attribute_value(
            self.engine,
            1,
            1,
            1,
        )

        self.assertEqual(value, "The Hobbit")

    def test_get_attribute_value_returns_none_when_missing(self) -> None:
        value = get_media_attribute_value(
            self.engine,
            1,
            1,
            1,
        )

        self.assertIsNone(value)

        def test_get_attributes_rejects_another_users_media_entry(self) -> None:
            with self.assertRaises(ValueError):
                get_media_attribute_values(
                    self.engine,
                    1,
                    5,
                )

    # --------------------------------------------------------
    # Saving and updating
    # --------------------------------------------------------

    def test_save_text_value(self) -> None:
        set_media_attribute_value(
            self.engine,
            1,
            1,
            1,
            "The Hobbit",
        )

        self.assertEqual(
            get_media_attribute_value(self.engine, 1, 1, 1),
            "The Hobbit",
        )

    def test_update_existing_value(self) -> None:
        set_media_attribute_value(
            self.engine,
            1,
            1,
            1,
            "The Hobbit",
        )

        set_media_attribute_value(
            self.engine,
            1,
            1,
            1,
            "The Lord of the Rings",
        )

        self.assertEqual(
            get_media_attribute_value(self.engine, 1, 1, 1),
            "The Lord of the Rings",
        )

    def test_save_integer_value(self) -> None:
        set_media_attribute_value(
            self.engine,
            1,
            1,
            2,
            310,
        )

        self.assertEqual(
            get_media_attribute_value(self.engine, 1, 1, 2),
            "310",
        )

    def test_save_real_value(self) -> None:
        set_media_attribute_value(
            self.engine,
            1,
            1,
            3,
            8.5,
        )

        self.assertEqual(
            get_media_attribute_value(self.engine, 1, 1, 3),
            "8.5",
        )

    def test_save_boolean_value(self) -> None:
        set_media_attribute_value(
            self.engine,
            1,
            1,
            4,
            True,
        )

        self.assertEqual(
            get_media_attribute_value(self.engine, 1, 1, 4),
            "1",
        )

    def test_save_false_boolean_value(self) -> None:
        set_media_attribute_value(
            self.engine,
            1,
            1,
            4,
            False,
        )

        self.assertEqual(
            get_media_attribute_value(self.engine, 1, 1, 4),
            "0",
        )

    def test_save_date_value(self) -> None:
        set_media_attribute_value(
            self.engine,
            1,
            1,
            5,
            date(2026, 12, 14),
        )

        self.assertEqual(
            get_media_attribute_value(self.engine, 1, 1, 5),
            "2026-12-14",
        )

    def test_save_url_value(self) -> None:
        set_media_attribute_value(
            self.engine,
            1,
            1,
            6,
            "https://example.com",
        )

        self.assertEqual(
            get_media_attribute_value(self.engine, 1, 1, 6),
            "https://example.com",
        )

    # --------------------------------------------------------
    # Validation
    # --------------------------------------------------------

    def test_rejects_wrong_integer_type(self) -> None:
        with self.assertRaises(ValueError):
            set_media_attribute_value(
                self.engine,
                1,
                1,
                2,
                "310",
            )

    def test_rejects_non_finite_real_value(self) -> None:
        with self.assertRaises(ValueError):
            set_media_attribute_value(
                self.engine,
                1,
                1,
                3,
                float("inf"),
            )

    def test_rejects_wrong_boolean_type(self) -> None:
        with self.assertRaises(ValueError):
            set_media_attribute_value(
                self.engine,
                1,
                1,
                4,
                1,
            )

    def test_rejects_invalid_date(self) -> None:
        with self.assertRaises(ValueError):
            set_media_attribute_value(
                self.engine,
                1,
                1,
                5,
                "12/14/2026",
            )

    def test_rejects_invalid_url(self) -> None:
        with self.assertRaises(ValueError):
            set_media_attribute_value(
                self.engine,
                1,
                1,
                6,
                "not a URL",
            )

    def test_rejects_attribute_from_another_media_type(self) -> None:
        with self.assertRaises(ValueError):
            set_media_attribute_value(
                self.engine,
                1,
                1,
                7,
                "PC",
            )

    def test_rejects_deleted_attribute(self) -> None:
        with self.assertRaises(ValueError):
            set_media_attribute_value(
                self.engine,
                1,
                1,
                8,
                "Some value",
            )

    def test_rejects_deleted_media_entry(self) -> None:
        with self.assertRaises(ValueError):
            set_media_attribute_value(
                self.engine,
                1,
                4,
                1,
                "Some value",
            )

    def test_archived_media_entry_accepts_values(self) -> None:
        set_media_attribute_value(
            self.engine,
            1,
            3,
            1,
            "Archived Book",
        )

        self.assertEqual(
            get_media_attribute_value(self.engine, 1, 3, 1),
            "Archived Book",
        )

    def test_users_have_separate_values(self) -> None:
        set_media_attribute_value(
            self.engine,
            1,
            1,
            1,
            "User One's Title",
        )

        set_media_attribute_value(
            self.engine,
            2,
            1,
            1,
            "User Two's Title",
        )

        self.assertEqual(
            get_media_attribute_value(self.engine, 1, 1, 1),
            "User One's Title",
        )

        self.assertEqual(
            get_media_attribute_value(self.engine, 2, 1, 1),
            "User Two's Title",
        )

    def test_required_attribute_cannot_be_saved_empty(self) -> None:
        with self.assertRaises(ValueError):
            set_media_attribute_value(
                self.engine,
                1,
                1,
                1,
                "   ",
            )

    def test_optional_attribute_can_be_empty(self) -> None:
        set_media_attribute_value(
            self.engine,
            1,
            1,
            2,
            None,
        )

        self.assertIsNone(
            get_media_attribute_value(self.engine, 1, 1, 2)
        )

    # --------------------------------------------------------
    # Required attribute validation
    # --------------------------------------------------------

    def test_get_missing_required_attributes(self) -> None:
        missing = get_missing_required_media_attributes(
            self.engine,
            1,
            1,
        )

        self.assertEqual(missing, ["Title"])

    def test_required_validation_passes_when_filled(self) -> None:
        set_media_attribute_value(
            self.engine,
            1,
            1,
            1,
            "The Hobbit",
        )

        validate_required_media_attributes(
            self.engine,
            1,
            1,
        )

    def test_required_validation_fails_when_missing(self) -> None:
        with self.assertRaises(ValueError):
            validate_required_media_attributes(
                self.engine,
                1,
                1,
            )

    # --------------------------------------------------------
    # Deletion
    # --------------------------------------------------------

    def test_delete_attribute_value(self) -> None:
        set_media_attribute_value(
            self.engine,
            1,
            1,
            1,
            "The Hobbit",
        )

        delete_media_attribute_value(
            self.engine,
            1,
            1,
            1,
        )

        self.assertIsNone(
            get_media_attribute_value(self.engine, 1, 1, 1)
        )

    # --------------------------------------------------------
    # Media type switching
    # --------------------------------------------------------

    def test_values_survive_media_type_switch(self) -> None:
        set_media_attribute_value(
            self.engine,
            1,
            1,
            1,
            "The Hobbit",
        )

        with self.engine.begin() as connection:
            connection.execute(
                text("""
                    UPDATE UserMedia
                    SET MediaTypeID = 2
                    WHERE UserID = 1
                      AND MediaID = 1
                """)
            )

        attributes = get_media_attribute_values(
            self.engine,
            1,
            1,
        )

        self.assertEqual(len(attributes), 1)
        self.assertEqual(attributes[0]["name"], "Platform")

        with self.engine.begin() as connection:
            connection.execute(
                text("""
                    UPDATE UserMedia
                    SET MediaTypeID = 1
                    WHERE UserID = 1
                      AND MediaID = 1
                """)
            )

        self.assertEqual(
            get_media_attribute_value(self.engine, 1, 1, 1),
            "The Hobbit",
        )


if __name__ == "__main__":
    unittest.main()


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
