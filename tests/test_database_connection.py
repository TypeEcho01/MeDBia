# tests/test_database_connection.py

import unittest

from sqlalchemy import Connection, Engine, inspect

from sqlalchemy.engine.interfaces import (
    ReflectedForeignKeyConstraint,
    ReflectedUniqueConstraint,
    ReflectedIndex,
    ReflectedCheckConstraint,
    ReflectedColumn
)

from medbia.database.connection import create_database_engine

from medbia.database.schema import (
    get_table_names, get_column_names, get_primary_key_columns,
    get_foreign_keys, get_foreign_key_actions,
    get_unique_constraints, get_indexes, get_all_indexes,
    get_check_constraints, get_all_check_constraints,
    get_columns, get_column
)


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

class TestDatabaseConnection(unittest.TestCase):

    def setUp(self) -> None:
        self.engine: Engine = create_database_engine()

    def tearDown(self) -> None:
        self.engine.dispose()

    def test_database_connection(self) -> None:
        with self.engine.connect() as connection:
            self.assertIsInstance(connection, Connection)

    def test_foreign_keys_enabled(self) -> None:
        with self.engine.connect() as connection:
            result: int = connection.exec_driver_sql(
                "PRAGMA foreign_keys"
            ).scalar_one()

            self.assertEqual(result, 1)

    def test_database_tables_exist(self) -> None:
        inspector = inspect(self.engine)
        table_names: list[str] = inspector.get_table_names()

        self.assertEqual(len(table_names), 14)

    def test_database_table_names(self) -> None:
        table_names: list[str] = get_table_names(self.engine)

        self.assertEqual(len(table_names), 14)
        self.assertIn("Media", table_names)
        self.assertIn("Users", table_names)

    def test_database_column_names(self) -> None:
        column_names: list[str] = get_column_names(
            self.engine,
            "Users",
        )

        self.assertIn("UserID", column_names)
        self.assertIn("Username", column_names)
        self.assertIn("Email", column_names)

    def test_database_invalid_table(self) -> None:
        with self.assertRaises(Exception):
            get_column_names(self.engine, "NonExistentTable")

    def test_single_column_primary_key(self) -> None:
        column_names: list[str] = get_primary_key_columns(
            self.engine,
            "Users",
        )

        self.assertEqual(column_names, ["UserID"])

    def test_composite_primary_key(self) -> None:
        column_names: list[str] = get_primary_key_columns(
            self.engine,
            "UserMedia",
        )

        self.assertEqual(column_names, ["UserID", "MediaID"])

    def test_media_creators_foreign_keys(self) -> None:
        foreign_keys: list[ReflectedForeignKeyConstraint] = get_foreign_keys(
            self.engine,
            "MediaCreators",
        )

        referenced_tables: list[str] = [
            str(foreign_key["referred_table"])
            for foreign_key in foreign_keys
        ]

        self.assertIn("Media", referenced_tables)
        self.assertIn("Creators", referenced_tables)

    def test_user_media_foreign_keys(self) -> None:
        foreign_keys: list[ReflectedForeignKeyConstraint] = get_foreign_keys(
            self.engine,
            "UserMedia",
        )

        referenced_tables: list[str] = [
            str(foreign_key["referred_table"])
            for foreign_key in foreign_keys
        ]

        self.assertIn("Users", referenced_tables)
        self.assertIn("Media", referenced_tables)
        self.assertIn("MediaTypes", referenced_tables)

    def test_foreign_key_delete_action(self) -> None:
        actions: list[tuple[str, str, str]] = get_foreign_key_actions(
            self.engine,
            "MediaCreators",
        )

        delete_actions: list[str] = [
            action[1]
            for action in actions
        ]

        self.assertTrue(delete_actions)
        self.assertTrue(
            all(action == "RESTRICT" for action in delete_actions)
        )

    def test_foreign_key_update_action(self) -> None:
        actions: list[tuple[str, str, str]] = get_foreign_key_actions(
            self.engine,
            "MediaCreators",
        )

        update_actions: list[str] = [
            action[2]
            for action in actions
        ]

        self.assertTrue(update_actions)
        self.assertTrue(
            all(action == "NO ACTION" for action in update_actions)
        )

    def test_unique_constraints(self) -> None:
        unique_constraints: list[ReflectedUniqueConstraint] = get_unique_constraints(
            self.engine,
            "Users",
        )

        self.assertIsInstance(unique_constraints, list)

    def test_indexes(self) -> None:
        indexes: list[ReflectedIndex] = get_indexes(
            self.engine,
            "Media",
        )

        self.assertEqual(len(indexes), 2)

        user_media_indexes: list[ReflectedIndex] = get_indexes(
            self.engine,
            "UserMedia",
        )

        user_media_index_names: list[str] = [
            str(index["name"])
            for index in user_media_indexes
        ]

        self.assertIn("IX_UserMedia_Active_Archived", user_media_index_names)

        index_names: list[str] = [
            str(index["name"])
            for index in indexes
        ]

        self.assertIn("IX_Media_Active_Title", index_names)
        self.assertIn("IX_Media_MediaTypeID", index_names)

    def test_media_index_properties(self) -> None:
        indexes: list[ReflectedIndex] = get_indexes(
            self.engine,
            "Media",
        )

        indexes_by_name: dict[str, ReflectedIndex] = {
            str(index["name"]): index
            for index in indexes
        }

        active_title_index: ReflectedIndex = indexes_by_name["IX_Media_Active_Title"]
        media_type_index: ReflectedIndex = indexes_by_name["IX_Media_MediaTypeID"]

        self.assertEqual(active_title_index["column_names"], ["Title"])
        self.assertEqual(active_title_index["unique"], False)
        self.assertIn("sqlite_where", active_title_index["dialect_options"])

        self.assertEqual(media_type_index["column_names"], ["MediaTypeID"])
        self.assertEqual(media_type_index["unique"], False)

    def test_all_indexes(self) -> None:
        indexes: dict[str, list[ReflectedIndex]] = get_all_indexes(self.engine)

        self.assertEqual(len(indexes), 14)
        self.assertIn("Media", indexes)
        self.assertIsInstance(indexes["Media"], list)
        self.assertEqual(len(indexes["Media"]), 2)

    def test_check_constraints(self) -> None:
        check_constraints: list[ReflectedCheckConstraint] = get_check_constraints(
            self.engine,
            "UserMedia",
        )

        self.assertEqual(len(check_constraints), 5)

        constraint_expressions: list[str] = [
            str(constraint["sqltext"])
            for constraint in check_constraints
        ]

        self.assertIn(
            "Status IN ('Planned', 'In Progress', 'Completed', 'On Hold', 'Dropped')",
            constraint_expressions,
        )

        self.assertIn("IsFavorite IN (0, 1)", constraint_expressions)
        self.assertIn("IsWishlisted IN (0, 1)", constraint_expressions)
        self.assertIn("IsDeleted IN (0, 1)", constraint_expressions)
        self.assertIn("IsArchived IN (0, 1)", constraint_expressions)

    def test_all_check_constraints(self) -> None:
        check_constraints: dict[str, list[ReflectedCheckConstraint]] = get_all_check_constraints(
            self.engine,
        )

        self.assertEqual(len(check_constraints), 14)
        self.assertIn("UserMedia", check_constraints)
        self.assertEqual(len(check_constraints["UserMedia"]), 5)
        self.assertIsInstance(check_constraints["Media"], list)

    def test_columns(self) -> None:
        columns: list[ReflectedColumn] = get_columns(
            self.engine,
            "UserMedia",
        )

        self.assertEqual(len(columns), 14)

        columns_by_name: dict[str, ReflectedColumn] = {
            str(column["name"]): column
            for column in columns
        }

        self.assertFalse(columns_by_name["UserID"]["nullable"])
        self.assertTrue(columns_by_name["Rating"]["nullable"])

        self.assertEqual(columns_by_name["IsFavorite"]["default"], "0")
        self.assertEqual(columns_by_name["IsWishlisted"]["default"], "0")
        self.assertEqual(columns_by_name["IsDeleted"]["default"], "0")
        self.assertEqual(columns_by_name["IsArchived"]["default"], "0")

    def test_get_column(self) -> None:
        column: ReflectedColumn | None = get_column(
            self.engine,
            "UserMedia",
            "Status",
        )

        self.assertIsNotNone(column)

        if column is not None:
            self.assertEqual(column["name"], "Status")
            self.assertFalse(column["nullable"])

    def test_get_column_not_found(self) -> None:
        column: ReflectedColumn | None = get_column(
            self.engine,
            "UserMedia",
            "NonexistentColumn",
        )

        self.assertIsNone(column)


if (__name__ == "__main__"):
    unittest.main()


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
