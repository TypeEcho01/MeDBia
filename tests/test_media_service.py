# tests/test_media_service.py

import unittest

from sqlalchemy import Engine, create_engine, text

from medbia.services.media_service import (
    MediaRecord,
    archive_user_media,
    get_archived_user_media,
    get_user_media,
    permanently_delete_archived_user_media, permanently_delete_user_media,
    restore_archived_user_media,
)


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————


class TestMediaService(unittest.TestCase):

    def setUp(self) -> None:
        self.engine: Engine = create_engine("sqlite:///:memory:")

        with self.engine.begin() as connection:
            connection.execute(text("""
                CREATE TABLE MediaTypes
                (
                    MediaTypeID INTEGER PRIMARY KEY,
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
                    CreatorID INTEGER NOT NULL
                )
            """))

            connection.execute(text("""
                CREATE TABLE Genres
                (
                    GenreID INTEGER PRIMARY KEY,
                    Name TEXT NOT NULL,
                    IsDeleted INTEGER NOT NULL DEFAULT 0
                )
            """))

            connection.execute(text("""
                CREATE TABLE MediaGenres
                (
                    MediaID INTEGER NOT NULL,
                    GenreID INTEGER NOT NULL
                )
            """))

            connection.execute(text("""
                CREATE TABLE UserMedia
                (
                    UserID INTEGER NOT NULL,
                    MediaID INTEGER NOT NULL,
                    MediaTypeID INTEGER NOT NULL,
                    Status TEXT NOT NULL,
                    Notes TEXT,
                    Rating REAL,
                    IsDeleted INTEGER NOT NULL DEFAULT 0,
                    IsArchived INTEGER NOT NULL DEFAULT 0,
                    IsWishlisted INTEGER NOT NULL DEFAULT 0
                )
            """))

            connection.execute(text("""
                CREATE TABLE UserMediaAttributeValues
                (
                    UserID INTEGER NOT NULL,
                    MediaID INTEGER NOT NULL,
                    AttributeID INTEGER NOT NULL,
                    Value TEXT
                )
            """))

            connection.execute(text("""
                CREATE TABLE CollectionMedia
                (
                    CollectionID INTEGER NOT NULL,
                    MediaID INTEGER NOT NULL
                )
            """))

            connection.execute(text("""
                CREATE TABLE MediaRelationships
                (
                    MediaID INTEGER NOT NULL,
                    RelatedMediaID INTEGER NOT NULL
                )
            """))

            connection.execute(text("""
                INSERT INTO MediaTypes
                    (MediaTypeID, Name)
                VALUES
                    (1, 'Books'),
                    (2, 'Films')
            """))

            connection.execute(text("""
                INSERT INTO Media
                    (MediaID, MediaTypeID, Title, ReleaseDate, IsDeleted)
                VALUES
                    (1, 1, 'Dune', '1965-08-01', 0),
                    (2, 2, 'Interstellar', '2014-11-07', 0),
                    (3, 1, 'Deleted Book', '2000-01-01', 1),
                    (4, 2, 'Deleted Type Film', '2020-01-01', 0),
                    (5, 1, 'Other User Book', '2022-01-01', 0),
                    (6, 1, 'Permanently Deleted Book', '2023-01-01', 0)
            """))

            connection.execute(text("""
                UPDATE MediaTypes
                SET IsDeleted = 1
                WHERE MediaTypeID = 2
            """))

            connection.execute(text("""
                INSERT INTO Creators
                    (CreatorID, Name, IsDeleted)
                VALUES
                    (1, 'Frank Herbert', 0),
                    (2, 'Brian Herbert', 0),
                    (3, 'Deleted Creator', 1)
            """))

            connection.execute(text("""
                INSERT INTO MediaCreators (MediaID, CreatorID)
                VALUES
                    (1, 1),
                    (1, 2),
                    (1, 3),
                    (6, 1)
            """))

            connection.execute(text("""
                INSERT INTO Genres
                    (GenreID, Name)
                VALUES
                    (1, 'Science Fiction')
            """))

            connection.execute(text("""
                INSERT INTO MediaGenres (MediaID, GenreID)
                VALUES
                    (6, 1)
            """))

            connection.execute(
                text(
                    """
                INSERT INTO UserMedia (
                    UserID,
                    MediaID,
                    MediaTypeID,
                    Status,
                    Notes,
                    Rating,
                    IsDeleted,
                    IsArchived,
                    IsWishlisted
                )
                VALUES
                    (1, 1, 1, 'Completed', 'Test notes', 9.5, 0, 0, 1),
                    (1, 2, 2, 'Completed', NULL, NULL, 0, 0, 0),
                    (1, 3, 1, 'Completed', NULL, NULL, 0, 0, 0),
                    (1, 4, 2, 'Completed', NULL, NULL, 0, 0, 0),
                    (1, 5, 1, 'Completed', NULL, NULL, 1, 0, 0),
                    (2, 5, 1, 'Completed', NULL, NULL, 0, 0, 0),
                    (1, 6, 1, 'Completed', NULL, NULL, 1, 0, 0)
            """
                    )
                )

            connection.execute(
                text(
                    """
                INSERT INTO UserMediaAttributeValues
                    (UserID, MediaID, AttributeID, Value)
                VALUES
                    (1, 1, 1, 'Preserved attribute'),
                    (1, 6, 1, 'Test attribute')
            """
                    )
                )

            connection.execute(text("""
                INSERT INTO CollectionMedia
                    (CollectionID, MediaID)
                VALUES
                    (1, 6)
            """))

            connection.execute(text("""
                INSERT INTO MediaRelationships
                    (MediaID, RelatedMediaID)
                VALUES
                    (6, 1),
                    (1, 6)
            """))

    def tearDown(self) -> None:
        self.engine.dispose()

    # --------------------------------

    def test_returns_only_active_user_media(self) -> None:
        media: list[MediaRecord] = get_user_media(self.engine, 1)

        self.assertEqual(len(media), 1)
        self.assertEqual(media[0]["title"], "Dune")
        self.assertEqual(media[0]["media_type"], "Books")
        self.assertEqual(media[0]["status"], "Completed")

    def test_combines_creators_and_excludes_deleted_creators(self) -> None:
        media: list[MediaRecord] = get_user_media(self.engine, 1)

        creators: str = media[0]["creators"]

        self.assertIn("Frank Herbert", creators)
        self.assertIn("Brian Herbert", creators)
        self.assertNotIn("Deleted Creator", creators)

    def test_returns_media_without_creators(self) -> None:
        with self.engine.begin() as connection:
            connection.execute(text("""
                UPDATE MediaTypes
                SET IsDeleted = 0
                WHERE MediaTypeID = 2
            """))

        media: list[MediaRecord] = get_user_media(self.engine, 1)

        interstellar: MediaRecord = next(
            item for item in media
            if item["title"] == "Interstellar"
        )

        self.assertEqual(interstellar["creators"], "")
        self.assertEqual(interstellar["year"], "2014")

    # --------------------------------

    def test_archiving_removes_media_from_normal_library(self) -> None:
        archive_user_media(self.engine, 1, 1)

        media: list[MediaRecord] = get_user_media(self.engine, 1)

        self.assertEqual(media, [])

    def test_archived_media_can_be_retrieved(self) -> None:
        archive_user_media(self.engine, 1, 1)

        media: list[MediaRecord] = get_archived_user_media(self.engine, 1)

        self.assertEqual(len(media), 1)
        self.assertEqual(media[0]["title"], "Dune")

    def test_restoring_archived_media_returns_it_to_library(self) -> None:
        archive_user_media(self.engine, 1, 1)
        restore_archived_user_media(self.engine, 1, 1)

        media: list[MediaRecord] = get_user_media(self.engine, 1)
        archived_media: list[MediaRecord] = get_archived_user_media(
            self.engine,
            1,
        )

        self.assertEqual(len(media), 1)
        self.assertEqual(media[0]["title"], "Dune")
        self.assertEqual(archived_media, [])

    def test_cannot_archive_already_archived_media(self) -> None:
        archive_user_media(self.engine, 1, 1)

        with self.assertRaises(ValueError):
            archive_user_media(self.engine, 1, 1)

    def test_cannot_archive_another_users_media(self) -> None:
        with self.assertRaises(ValueError):
            archive_user_media(self.engine, 1, 5)

    def test_cannot_restore_non_archived_media(self) -> None:
        with self.assertRaises(ValueError):
            restore_archived_user_media(self.engine, 1, 1)

    def test_archiving_preserves_user_media_data(self) -> None:
        archive_user_media(self.engine, 1, 1)

        with self.engine.connect() as connection:
            user_media = connection.execute(
                text(
                    """
                    SELECT Notes, Rating, IsWishlisted
                    FROM UserMedia
                    WHERE UserID = 1
                      AND MediaID = 1
                """
                    )
            ).one()

            attribute_value: str | None = connection.execute(
                text(
                    """
                    SELECT Value
                    FROM UserMediaAttributeValues
                    WHERE UserID = 1
                      AND MediaID = 1
                      AND AttributeID = 1
                """
                    )
            ).scalar_one_or_none()

        self.assertEqual(user_media.Notes, "Test notes")
        self.assertEqual(user_media.Rating, 9.5)
        self.assertEqual(user_media.IsWishlisted, 1)
        self.assertEqual(attribute_value, "Preserved attribute")

    def test_permanently_deletes_archived_media(self) -> None:
        archive_user_media(self.engine, 1, 1)

        permanently_delete_archived_user_media(
            self.engine,
            1,
            1,
        )

        with self.engine.connect() as connection:
            user_media_count: int = connection.execute(
                text(
                    """
                    SELECT COUNT(*)
                    FROM UserMedia
                    WHERE UserID = 1
                      AND MediaID = 1
                """
                    )
            ).scalar_one()

            media_count: int = connection.execute(
                text(
                    """
                    SELECT COUNT(*)
                    FROM Media
                    WHERE MediaID = 1
                """
                    )
            ).scalar_one()

        self.assertEqual(user_media_count, 0)
        self.assertEqual(media_count, 0)

    # --------------------------------

    def test_permanently_deletes_user_media_entry(self) -> None:
        permanently_delete_user_media(
            self.engine,
            1,
            6,
        )

        with self.engine.connect() as connection:
            user_media: int = connection.execute(
                text("""
                    SELECT COUNT(*)
                    FROM UserMedia
                    WHERE UserID = 1
                      AND MediaID = 6
                """)
            ).scalar_one()

        self.assertEqual(user_media, 0)

    def test_cannot_permanently_delete_active_media(self) -> None:
        with self.assertRaises(ValueError):
            permanently_delete_user_media(
                self.engine,
                1,
                1,
            )

        with self.engine.connect() as connection:
            media_count: int = connection.execute(
                text("""
                    SELECT COUNT(*)
                    FROM Media
                    WHERE MediaID = 1
                """)
            ).scalar_one()

        self.assertEqual(media_count, 1)

    def test_preserves_media_referenced_by_another_user(self) -> None:
        permanently_delete_user_media(
            self.engine,
            1,
            5,
        )

        with self.engine.connect() as connection:
            media_count: int = connection.execute(
                text("""
                    SELECT COUNT(*)
                    FROM Media
                    WHERE MediaID = 5
                """)
            ).scalar_one()

            remaining_user_media: int = connection.execute(
                text("""
                    SELECT COUNT(*)
                    FROM UserMedia
                    WHERE UserID = 2
                      AND MediaID = 5
                """)
            ).scalar_one()

        self.assertEqual(media_count, 1)
        self.assertEqual(remaining_user_media, 1)

    def test_permanently_deletes_media_and_dependencies(self) -> None:
        permanently_delete_user_media(
            self.engine,
            1,
            6,
        )

        with self.engine.connect() as connection:
            media_count: int = connection.execute(
                text("""
                    SELECT COUNT(*)
                    FROM Media
                    WHERE MediaID = 6
                """)
            ).scalar_one()

            attribute_count: int = connection.execute(
                text("""
                    SELECT COUNT(*)
                    FROM UserMediaAttributeValues
                    WHERE MediaID = 6
                """)
            ).scalar_one()

            collection_count: int = connection.execute(
                text("""
                    SELECT COUNT(*)
                    FROM CollectionMedia
                    WHERE MediaID = 6
                """)
            ).scalar_one()

            creator_count: int = connection.execute(
                text("""
                    SELECT COUNT(*)
                    FROM MediaCreators
                    WHERE MediaID = 6
                """)
            ).scalar_one()

            genre_count: int = connection.execute(
                text("""
                    SELECT COUNT(*)
                    FROM MediaGenres
                    WHERE MediaID = 6
                """)
            ).scalar_one()

            relationship_count: int = connection.execute(
                text("""
                    SELECT COUNT(*)
                    FROM MediaRelationships
                    WHERE MediaID = 6
                       OR RelatedMediaID = 6
                """)
            ).scalar_one()

        self.assertEqual(media_count, 0)
        self.assertEqual(attribute_count, 0)
        self.assertEqual(collection_count, 0)
        self.assertEqual(creator_count, 0)
        self.assertEqual(genre_count, 0)
        self.assertEqual(relationship_count, 0)


if (__name__ == "__main__"):
    unittest.main()


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
