# services/creator_service.py

from typing import TypedDict

from sqlalchemy import Engine, Integer, String, text


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

class CreatorRecord(TypedDict):
    creator_id: int
    name: str
    description: str


class DeletedCreatorRecord(TypedDict):
    creator_id: int
    name: str
    description: str
    date_deleted: str


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

def get_creators(engine: Engine) -> list[CreatorRecord]:
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    CreatorID AS creator_id,
                    Name AS name,
                    COALESCE(Description, '') AS description
                FROM Creators
                WHERE IsDeleted = 0
                ORDER BY Name COLLATE NOCASE
            """).columns(
                creator_id = Integer,
                name = String,
                description = String,
            )
        )

        creators: list[CreatorRecord] = [
            {
                "creator_id": row.creator_id,
                "name": row.name,
                "description": row.description,
            }
            for row in result
        ]

    return creators


def get_deleted_creators(engine: Engine) -> list[DeletedCreatorRecord]:
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    CreatorID AS creator_id,
                    Name AS name,
                    COALESCE(Description, '') AS description,
                    DeletedAt AS date_deleted
                FROM Creators
                WHERE IsDeleted = 1
                ORDER BY DeletedAt DESC, Name COLLATE NOCASE
            """).columns(
                creator_id = Integer,
                name = String,
                description = String,
                date_deleted = String,
            )
        )

        creators: list[DeletedCreatorRecord] = [
            {
                "creator_id": row.creator_id,
                "name": row.name,
                "description": row.description,
                "date_deleted": row.date_deleted,
            }
            for row in result
        ]

    return creators


def add_creator(engine: Engine, name: str, description: str) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO Creators
                (
                    Name,
                    Description,
                    CreatedAt
                )
                VALUES
                (
                    :name,
                    :description,
                    CURRENT_TIMESTAMP
                )
            """),
            {
                "name": name,
                "description": description or None,
            },
        )


# --------------------------------

def update_creator(engine: Engine, creator_id: int, name: str, description: str) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                UPDATE Creators
                SET
                    Name = :name,
                    Description = :description,
                    UpdatedAt = CURRENT_TIMESTAMP
                WHERE CreatorID = :creator_id
                  AND IsDeleted = 0
            """),
            {
                "creator_id": creator_id,
                "name": name,
                "description": description or None,
            },
        )


# --------------------------------

def delete_creator(engine: Engine, creator_id: int) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                UPDATE Creators
                SET
                    IsDeleted = 1,
                    UpdatedAt = CURRENT_TIMESTAMP
                WHERE CreatorID = :creator_id
                  AND IsDeleted = 0
            """),
            {"creator_id": creator_id},
        )


# --------------------------------

def restore_creator(engine: Engine, creator_id: int) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                UPDATE Creators
                SET
                    IsDeleted = 0,
                    UpdatedAt = CURRENT_TIMESTAMP
                WHERE CreatorID = :creator_id
                  AND IsDeleted = 1
            """),
            {"creator_id": creator_id},
        )


# --------------------------------

def permanently_delete_creator(engine: Engine, creator_id: int) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                DELETE FROM MediaCreators
                WHERE CreatorID = :creator_id
            """),
            {"creator_id": creator_id},
        )

        connection.execute(
            text("""
                DELETE FROM Creators
                WHERE CreatorID = :creator_id
                  AND IsDeleted = 1
            """),
            {"creator_id": creator_id},
        )


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
