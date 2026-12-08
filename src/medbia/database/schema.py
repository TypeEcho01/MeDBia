# database/schema.py

from sqlalchemy import Engine, inspect
from sqlalchemy.engine.interfaces import (
    ReflectedColumn,
    ReflectedPrimaryKeyConstraint, ReflectedForeignKeyConstraint,
    ReflectedUniqueConstraint, ReflectedIndex,
    ReflectedCheckConstraint
)


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

def get_table_names(engine: Engine) -> list[str]:
    inspector = inspect(engine)

    table_names: list[str] = inspector.get_table_names()

    return table_names



def get_column_names(engine: Engine, table_name: str) -> list[str]:
    inspector = inspect(engine)

    columns: list[ReflectedColumn] = inspector.get_columns(table_name)
    column_names: list[str] = [
        str(column["name"])
        for column in columns
    ]

    return column_names


def get_primary_key_columns(engine: Engine, table_name: str) -> list[str]:
    inspector = inspect(engine)

    primary_key: ReflectedPrimaryKeyConstraint = inspector.get_pk_constraint(table_name)

    column_names: list[str] = [
        str(column_name)
        for column_name in primary_key["constrained_columns"]
    ]

    return column_names


def get_foreign_keys(engine: Engine, table_name: str) -> list[ReflectedForeignKeyConstraint]:
    inspector = inspect(engine)

    foreign_keys: list[ReflectedForeignKeyConstraint] = inspector.get_foreign_keys(table_name)

    return foreign_keys


def get_foreign_key_actions(engine: Engine, table_name: str) -> list[tuple[str, str, str]]:
    inspector = inspect(engine)

    foreign_keys: list[ReflectedForeignKeyConstraint] = inspector.get_foreign_keys(table_name)

    actions: list[tuple[str, str, str]] = [
        (
            str(foreign_key["name"]),
            str(foreign_key["options"].get("ondelete", "NO ACTION")),
            str(foreign_key["options"].get("onupdate", "NO ACTION")),
        )
        for foreign_key in foreign_keys
    ]

    return actions


def get_unique_constraints(engine: Engine, table_name: str) -> list[ReflectedUniqueConstraint]:
    inspector = inspect(engine)

    unique_constraints: list[ReflectedUniqueConstraint] = inspector.get_unique_constraints(table_name)

    return unique_constraints


def get_indexes(engine: Engine, table_name: str) -> list[ReflectedIndex]:
    inspector = inspect(engine)

    indexes: list[ReflectedIndex] = inspector.get_indexes(table_name)

    return indexes


def get_all_indexes(engine: Engine) -> dict[str, list[ReflectedIndex]]:
    inspector = inspect(engine)

    indexes: dict[str, list[ReflectedIndex]] = {
        table_name: inspector.get_indexes(table_name)
        for table_name in inspector.get_table_names()
    }

    return indexes


def get_check_constraints(engine: Engine, table_name: str) -> list[ReflectedCheckConstraint]:
    inspector = inspect(engine)

    check_constraints: list[ReflectedCheckConstraint] = inspector.get_check_constraints(table_name)

    return check_constraints


def get_all_check_constraints(engine: Engine) -> dict[str, list[ReflectedCheckConstraint]]:
    inspector = inspect(engine)

    check_constraints: dict[str, list[ReflectedCheckConstraint]] = {
        table_name: inspector.get_check_constraints(table_name)
        for table_name in inspector.get_table_names()
    }

    return check_constraints


def get_columns(engine: Engine, table_name: str) -> list[ReflectedColumn]:
    inspector = inspect(engine)

    columns: list[ReflectedColumn] = inspector.get_columns(table_name)

    return columns


def get_column(engine: Engine, table_name: str, column_name: str) -> ReflectedColumn | None:
    inspector = inspect(engine)

    columns: list[ReflectedColumn] = inspector.get_columns(table_name)

    column: ReflectedColumn | None = next(
        (
            column
            for column in columns
            if column["name"] == column_name
        ),
        None,
    )

    return column


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
