# services/collection_service.py

from typing import TypedDict

from sqlalchemy import Engine, Float, Integer, String, text


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

class CollectionRecord(TypedDict):
    collection_id: int
    name: str
    description: str


class DeletedCollectionRecord(TypedDict):
    collection_id: int
    name: str
    description: str
    date_deleted: str


class CollectionMediaRecord(TypedDict):
    media_id: int
    title: str
    media_type: str
    creators: str
    year: str
    status: str
    rating: float | None


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

def get_collections(engine: Engine, user_id: int) -> list[CollectionRecord]:
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    CollectionID AS collection_id,
                    Name AS name,
                    COALESCE(Description, '') AS description
                FROM Collections
                WHERE UserID = :user_id
                  AND IsDeleted = 0
                ORDER BY Name COLLATE NOCASE
            """).columns(
                collection_id = Integer,
                name = String,
                description = String,
            ),
            {"user_id": user_id},
        )

        collections: list[CollectionRecord] = [
            {
                "collection_id": row.collection_id,
                "name": row.name,
                "description": row.description,
            }
            for row in result
        ]

    return collections


def get_deleted_collections(
    engine: Engine,
    user_id: int,
) -> list[DeletedCollectionRecord]:
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    CollectionID AS collection_id,
                    Name AS name,
                    COALESCE(Description, '') AS description,
                    DeletedAt AS date_deleted
                FROM Collections
                WHERE UserID = :user_id
                  AND IsDeleted = 1
                ORDER BY DeletedAt DESC, Name COLLATE NOCASE
            """).columns(
                collection_id = Integer,
                name = String,
                description = String,
                date_deleted = String,
            ),
            {"user_id": user_id},
        )

        collections: list[DeletedCollectionRecord] = [
            {
                "collection_id": row.collection_id,
                "name": row.name,
                "description": row.description,
                "date_deleted": row.date_deleted,
            }
            for row in result
        ]

    return collections


# --------------------------------

def add_collection(
    engine: Engine,
    user_id: int,
    name: str,
    description: str,
) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO Collections
                (
                    UserID,
                    Name,
                    Description,
                    CreatedAt
                )
                VALUES
                (
                    :user_id,
                    :name,
                    :description,
                    CURRENT_TIMESTAMP
                )
            """),
            {
                "user_id": user_id,
                "name": name,
                "description": description or None,
            },
        )


def update_collection(
    engine: Engine,
    user_id: int,
    collection_id: int,
    name: str,
    description: str,
) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                UPDATE Collections
                SET
                    Name = :name,
                    Description = :description,
                    UpdatedAt = CURRENT_TIMESTAMP
                WHERE CollectionID = :collection_id
                  AND UserID = :user_id
                  AND IsDeleted = 0
            """),
            {
                "collection_id": collection_id,
                "user_id": user_id,
                "name": name,
                "description": description or None,
            },
        )


def delete_collection(
    engine: Engine,
    user_id: int,
    collection_id: int,
) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                UPDATE Collections
                SET IsDeleted = 1
                WHERE CollectionID = :collection_id
                  AND UserID = :user_id
                  AND IsDeleted = 0
            """),
            {
                "collection_id": collection_id,
                "user_id": user_id,
            },
        )


# --------------------------------

def restore_collection(
    engine: Engine,
    user_id: int,
    collection_id: int,
) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                UPDATE Collections
                SET
                    IsDeleted = 0,
                    UpdatedAt = CURRENT_TIMESTAMP
                WHERE CollectionID = :collection_id
                  AND UserID = :user_id
                  AND IsDeleted = 1
            """),
            {
                "collection_id": collection_id,
                "user_id": user_id,
            },
        )


# --------------------------------

def permanently_delete_collection(
    engine: Engine,
    user_id: int,
    collection_id: int,
) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                DELETE FROM CollectionMedia
                WHERE CollectionID = :collection_id
                  AND CollectionID IN (
                      SELECT CollectionID
                      FROM Collections
                      WHERE CollectionID = :collection_id
                        AND UserID = :user_id
                        AND IsDeleted = 1
                  )
            """),
            {
                "collection_id": collection_id,
                "user_id": user_id,
            },
        )

        connection.execute(
            text("""
                DELETE FROM Collections
                WHERE CollectionID = :collection_id
                  AND UserID = :user_id
                  AND IsDeleted = 1
            """),
            {
                "collection_id": collection_id,
                "user_id": user_id,
            },
        )


# --------------------------------

def get_collection_media(
    engine: Engine,
    user_id: int,
    collection_id: int,
) -> list[CollectionMediaRecord]:
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    M.MediaID AS media_id,
                    M.Title AS title,
                    MT.Name AS media_type,
                    COALESCE(
                        GROUP_CONCAT(DISTINCT C.Name),
                        ''
                    ) AS creators,
                    SUBSTR(M.ReleaseDate, 1, 4) AS year,
                    UM.Status AS status,
                    UM.Rating AS rating
                FROM CollectionMedia AS CM
                JOIN Collections AS CO
                    ON CO.CollectionID = CM.CollectionID
                JOIN Media AS M
                    ON M.MediaID = CM.MediaID
               JOIN UserMedia AS UM
                   ON UM.MediaID = M.MediaID
                  AND UM.UserID = :user_id
                  AND UM.IsDeleted = 0
                  AND UM.IsArchived = 0
                JOIN MediaTypes AS MT
                    ON MT.MediaTypeID = UM.MediaTypeID
                LEFT JOIN MediaCreators AS MC
                    ON MC.MediaID = M.MediaID
                LEFT JOIN Creators AS C
                    ON C.CreatorID = MC.CreatorID
                   AND C.IsDeleted = 0
                WHERE CM.CollectionID = :collection_id
                  AND CO.UserID = :user_id
                  AND CO.IsDeleted = 0
                  AND M.IsDeleted = 0
                  AND MT.IsDeleted = 0
                GROUP BY
                    M.MediaID,
                    M.Title,
                    MT.Name,
                    M.ReleaseDate,
                    UM.Status,
                    UM.Rating,
                    CM.DisplayOrder
                ORDER BY
                    CM.DisplayOrder IS NULL,
                    CM.DisplayOrder,
                    M.Title COLLATE NOCASE
            """).columns(
                media_id = Integer,
                title = String,
                media_type = String,
                creators = String,
                year = String,
                status = String,
                rating = Float,
            ),
            {
                "user_id": user_id,
                "collection_id": collection_id,
            },
        )

        media: list[CollectionMediaRecord] = [
            {
                "media_id": row.media_id,
                "title": row.title,
                "media_type": row.media_type,
                "creators": row.creators,
                "year": row.year or "",
                "status": row.status,
                "rating": row.rating,
            }
            for row in result
        ]

    return media


# --------------------------------

def add_media_to_collection(
    engine: Engine,
    user_id: int,
    collection_id: int,
    media_id: int,
) -> None:
    with engine.begin() as connection:

        collection_exists: int | None = connection.execute(
            text("""
                SELECT CollectionID
                FROM Collections
                WHERE CollectionID = :collection_id
                  AND UserID = :user_id
                  AND IsDeleted = 0
            """),
            {
                "collection_id": collection_id,
                "user_id": user_id,
            },
        ).scalar_one_or_none()

        if (collection_exists is None):
            raise ValueError("The selected collection does not exist.")

        media_exists: int | None = connection.execute(
            text("""
                SELECT MediaID
                FROM UserMedia
                WHERE UserID = :user_id
                 AND MediaID = :media_id
                 AND IsDeleted = 0
                 AND IsArchived = 0
            """),
            {
                "user_id": user_id,
                "media_id": media_id,
            },
        ).scalar_one_or_none()

        if (media_exists is None):
            raise ValueError("The selected media is not in your library.")

        display_order: int = connection.execute(
            text("""
                SELECT COALESCE(MAX(DisplayOrder), 0) + 1
                FROM CollectionMedia
                WHERE CollectionID = :collection_id
            """),
            {"collection_id": collection_id},
        ).scalar_one()

        connection.execute(
            text("""
                INSERT INTO CollectionMedia
                (
                    CollectionID,
                    MediaID,
                    DisplayOrder
                )
                VALUES
                (
                    :collection_id,
                    :media_id,
                    :display_order
                )
            """),
            {
                "collection_id": collection_id,
                "media_id": media_id,
                "display_order": display_order,
            },
        )


def remove_media_from_collection(
    engine: Engine,
    user_id: int,
    collection_id: int,
    media_id: int,
) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                DELETE FROM CollectionMedia
                WHERE CollectionID = :collection_id
                  AND MediaID = :media_id
                  AND CollectionID IN (
                      SELECT CollectionID
                      FROM Collections
                      WHERE UserID = :user_id
                        AND IsDeleted = 0
                  )
            """),
            {
                "user_id": user_id,
                "collection_id": collection_id,
                "media_id": media_id,
            },
        )


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
