# services/genre_service.py

from typing import TypedDict

from sqlalchemy import Engine, Integer, String, text


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

class GenreRecord(TypedDict):
    genre_id: int
    name: str
    description: str


class DeletedGenreRecord(TypedDict):
    genre_id: int
    name: str
    description: str
    date_deleted: str


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

def get_genres(engine: Engine) -> list[GenreRecord]:
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    GenreID AS genre_id,
                    Name AS name,
                    Description AS description
                FROM Genres
                WHERE IsDeleted = 0
                ORDER BY Name COLLATE NOCASE
            """).columns(
                genre_id = Integer,
                name = String,
                description = String,
            )
        )

        genres: list[GenreRecord] = [
            {
                "genre_id": row.genre_id,
                "name": row.name,
                "description": row.description or "",
            }
            for row in result
        ]

    return genres


def get_deleted_genres(engine: Engine) -> list[DeletedGenreRecord]:
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    GenreID AS genre_id,
                    Name AS name,
                    Description AS description,
                    DeletedAt AS date_deleted
                FROM Genres
                WHERE IsDeleted = 1
                ORDER BY DeletedAt DESC, Name COLLATE NOCASE
            """).columns(
                genre_id = Integer,
                name = String,
                description = String,
                date_deleted = String,
            )
        )

        genres: list[DeletedGenreRecord] = [
            {
                "genre_id": row.genre_id,
                "name": row.name,
                "description": row.description or "",
                "date_deleted": row.date_deleted,
            }
            for row in result
        ]

    return genres


def add_genre(
    engine: Engine,
    name: str,
    description: str,
) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO Genres (
                    Name,
                    Description
                )
                VALUES (
                    :name,
                    :description
                )
            """),
            {
                "name": name,
                "description": description,
            },
        )


def update_genre(
    engine: Engine,
    genre_id: int,
    name: str,
    description: str,
) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                UPDATE Genres
                SET
                    Name = :name,
                    Description = :description
                WHERE GenreID = :genre_id
                  AND IsDeleted = 0
            """),
            {
                "genre_id": genre_id,
                "name": name,
                "description": description,
            },
        )


def delete_genre(engine: Engine, genre_id: int) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                UPDATE Genres
                SET IsDeleted = 1
                WHERE GenreID = :genre_id
                  AND IsDeleted = 0
            """),
            {
                "genre_id": genre_id,
            },
        )


# --------------------------------

def restore_genre(engine: Engine, genre_id: int) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                UPDATE Genres
                SET IsDeleted = 0
                WHERE GenreID = :genre_id
                  AND IsDeleted = 1
            """),
            {
                "genre_id": genre_id,
            },
        )


# --------------------------------

def permanently_delete_genre(engine: Engine, genre_id: int) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                DELETE FROM MediaGenres
                WHERE GenreID = :genre_id
            """),
            {
                "genre_id": genre_id,
            },
        )

        connection.execute(
            text("""
                DELETE FROM Genres
                WHERE GenreID = :genre_id
                  AND IsDeleted = 1
            """),
            {
                "genre_id": genre_id,
            },
        )


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
