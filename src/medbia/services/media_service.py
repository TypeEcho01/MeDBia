# services/media_service.py

from typing import TypedDict

from sqlalchemy import Engine, Integer, String, Float, text


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

class MediaRecord(TypedDict):
    media_id: int
    title: str
    media_type: str
    creators: str
    genres: str
    year: str
    status: str
    rating: float | None
    is_wishlisted: bool


class CreatorAssignment(TypedDict):
    creator_id: int
    name: str
    role: str
    credit_order: int


class MediaDetails(TypedDict):
    title: str
    media_type_id: int
    media_type: str
    release_date: str
    status: str


class DeletedMediaRecord(TypedDict):
    media_id: int
    title: str
    media_type: str
    creators: str
    year: str
    status: str
    date_deleted: str


def get_user_media(
    engine: Engine,
    user_id: int,
    wishlisted_only: bool = False,
) -> list[MediaRecord]:
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    M.MediaID AS media_id,
                    M.Title AS title,
                    MT.Name AS media_type,
                    UM.Rating AS rating,
                    UM.IsWishlisted AS is_wishlisted,
                    COALESCE(
                        GROUP_CONCAT(DISTINCT C.Name),
                        ''
                    ) AS creators,
                    COALESCE(
                        (
                            SELECT GROUP_CONCAT(G.Name, ', ')
                            FROM MediaGenres AS MG
                            JOIN Genres AS G
                                ON G.GenreID = MG.GenreID
                            WHERE MG.MediaID = M.MediaID
                              AND G.IsDeleted = 0
                        ),
                        ''
                    ) AS genres,
                    SUBSTR(M.ReleaseDate, 1, 4) AS year,
                    UM.Status AS status
                FROM UserMedia AS UM
                JOIN Media AS M
                    ON M.MediaID = UM.MediaID
                JOIN MediaTypes AS MT
                    ON MT.MediaTypeID = UM.MediaTypeID
                LEFT JOIN MediaCreators AS MC
                    ON MC.MediaID = M.MediaID
                LEFT JOIN Creators AS C
                    ON C.CreatorID = MC.CreatorID
                   AND C.IsDeleted = 0
                WHERE UM.UserID = :user_id
                  AND UM.IsDeleted = 0
                  AND UM.IsArchived = 0
                  AND M.IsDeleted = 0
                  AND MT.IsDeleted = 0
                  AND (:wishlisted_only = 0 OR UM.IsWishlisted = 1)
                GROUP BY
                    M.MediaID,
                    M.Title,
                    MT.Name,
                    M.ReleaseDate,
                    UM.Status, 
                    UM.Rating
                ORDER BY M.Title COLLATE NOCASE
            """).columns(
                media_id = Integer,
                title = String,
                media_type = String,
                creators = String,
                genres = String,
                year = String,
                status = String,
                rating = Float,
                is_wishlisted = Integer,
            ),
            {
                "user_id": user_id,
                "wishlisted_only": wishlisted_only,
            }
        )

        media: list[MediaRecord] = [
            {
                "media_id": row.media_id,
                "title": row.title,
                "media_type": row.media_type,
                "creators": row.creators,
                "genres": row.genres,
                "year": (row.year or ""),
                "status": row.status,
                "rating": row.rating,
                "is_wishlisted": bool(row.is_wishlisted),
            }
            for row in result
        ]

    return media


def get_archived_user_media(
    engine: Engine,
    user_id: int,
) -> list[MediaRecord]:
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    M.MediaID AS media_id,
                    M.Title AS title,
                    MT.Name AS media_type,
                    UM.Rating AS rating,
                    UM.IsWishlisted AS is_wishlisted,
                    COALESCE(
                        GROUP_CONCAT(DISTINCT C.Name),
                        ''
                    ) AS creators,
                    COALESCE(
                        (
                            SELECT GROUP_CONCAT(G.Name, ', ')
                            FROM MediaGenres AS MG
                            JOIN Genres AS G
                                ON G.GenreID = MG.GenreID
                            WHERE MG.MediaID = M.MediaID
                              AND G.IsDeleted = 0
                        ),
                        ''
                    ) AS genres,
                    SUBSTR(M.ReleaseDate, 1, 4) AS year,
                    UM.Status AS status
                FROM UserMedia AS UM
                JOIN Media AS M
                    ON M.MediaID = UM.MediaID
                JOIN MediaTypes AS MT
                    ON MT.MediaTypeID = UM.MediaTypeID
                LEFT JOIN MediaCreators AS MC
                    ON MC.MediaID = M.MediaID
                LEFT JOIN Creators AS C
                    ON C.CreatorID = MC.CreatorID
                   AND C.IsDeleted = 0
                WHERE UM.UserID = :user_id
                  AND UM.IsDeleted = 0
                  AND UM.IsArchived = 1
                  AND M.IsDeleted = 0
                  AND MT.IsDeleted = 0
                GROUP BY
                    M.MediaID,
                    M.Title,
                    MT.Name,
                    M.ReleaseDate,
                    UM.Status, 
                    UM.Rating
                ORDER BY M.Title COLLATE NOCASE
            """).columns(
                media_id = Integer,
                title = String,
                media_type = String,
                creators = String,
                genres = String,
                year = String,
                status = String,
                rating = Float,
                is_wishlisted = Integer,
            ),
            {
                "user_id": user_id,
            }
        )

        media: list[MediaRecord] = [
            {
                "media_id": row.media_id,
                "title": row.title,
                "media_type": row.media_type,
                "creators": row.creators,
                "genres": row.genres,
                "year": (row.year or ""),
                "status": row.status,
                "rating": row.rating,
                "is_wishlisted": bool(row.is_wishlisted),
            }
            for row in result
        ]

    return media


def archive_user_media(
    engine: Engine,
    user_id: int,
    media_id: int,
) -> None:
    with engine.begin() as connection:
        result = connection.execute(
            text("""
                UPDATE UserMedia
                SET IsArchived = 1
                WHERE UserID = :user_id
                  AND MediaID = :media_id
                  AND IsDeleted = 0
                  AND IsArchived = 0
            """),
            {
                "user_id": user_id,
                "media_id": media_id,
            },
        )

        if (result.rowcount == 0):
            raise ValueError("The user's active, unarchived media entry could not be found.")


def restore_archived_user_media(
    engine: Engine,
    user_id: int,
    media_id: int,
) -> None:
    with engine.begin() as connection:
        result = connection.execute(
            text("""
                UPDATE UserMedia
                SET IsArchived = 0
                WHERE UserID = :user_id
                  AND MediaID = :media_id
                  AND IsDeleted = 0
                  AND IsArchived = 1
            """),
            {
                "user_id": user_id,
                "media_id": media_id,
            },
        )

        if (result.rowcount == 0):
            raise ValueError("The user's archived media entry could not be found.")


# --------------------------------

def get_deleted_user_media(
    engine: Engine,
    user_id: int,
) -> list[DeletedMediaRecord]:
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
                    UM.DeletedAt AS date_deleted
                FROM UserMedia AS UM
                JOIN Media AS M
                    ON M.MediaID = UM.MediaID
                JOIN MediaTypes AS MT
                    ON MT.MediaTypeID = UM.MediaTypeID
                LEFT JOIN MediaCreators AS MC
                    ON MC.MediaID = M.MediaID
                LEFT JOIN Creators AS C
                    ON C.CreatorID = MC.CreatorID
                   AND C.IsDeleted = 0
                WHERE UM.UserID = :user_id
                  AND UM.IsDeleted = 1
                  AND M.IsDeleted = 0
                  AND MT.IsDeleted = 0
                GROUP BY
                    M.MediaID,
                    M.Title,
                    MT.Name,
                    M.ReleaseDate,
                    UM.Status,
                    UM.Rating, 
                    UM.DeletedAt
                ORDER BY M.Title COLLATE NOCASE
            """).columns(
                media_id = Integer,
                title = String,
                media_type = String,
                creators = String,
                year = String,
                status = String,
                date_deleted = String,
            ),
            {"user_id": user_id},
        )

        media: list[DeletedMediaRecord] = [
            {
                "media_id": row.media_id,
                "title": row.title,
                "media_type": row.media_type,
                "creators": row.creators,
                "year": row.year or "",
                "status": row.status,
                "date_deleted": row.date_deleted,
            }
            for row in result
        ]

    return media


# --------------------------------

def get_media_details(
    engine: Engine,
    user_id: int,
    media_id: int,
) -> MediaDetails | None:
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    M.Title AS title,
                    MT.MediaTypeID AS media_type_id,
                    MT.Name AS media_type,
                    COALESCE(M.ReleaseDate, '') AS release_date,
                    UM.Status AS status
                FROM UserMedia AS UM
                JOIN Media AS M
                    ON M.MediaID = UM.MediaID
                JOIN MediaTypes AS MT
                    ON MT.MediaTypeID = UM.MediaTypeID
                WHERE UM.UserID = :user_id
                  AND UM.MediaID = :media_id
                  AND UM.IsDeleted = 0
                  AND M.IsDeleted = 0
                  AND MT.IsDeleted = 0
            """).columns(
                title=String,
                media_type_id=Integer,
                media_type=String,
                release_date=String,
                status=String,
            ),
            {
                "user_id": user_id,
                "media_id": media_id,
            },
        )

        row = result.one_or_none()

        if (row is None):
            return None

        details: MediaDetails = {
            "title": row.title,
            "media_type_id": row.media_type_id,
            "media_type": row.media_type,
            "release_date": row.release_date,
            "status": row.status,
        }

    return details


def get_media_creators(engine: Engine, media_id: int) -> list[CreatorAssignment]:
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    C.CreatorID AS creator_id,
                    C.Name AS name,
                    MC.Role AS role,
                    MC.CreditOrder AS credit_order
                FROM MediaCreators AS MC
                JOIN Creators AS C
                    ON C.CreatorID = MC.CreatorID
                WHERE MC.MediaID = :media_id
                  AND C.IsDeleted = 0
                ORDER BY
                    MC.CreditOrder,
                    C.Name COLLATE NOCASE
            """).columns(
                creator_id = Integer,
                name = String,
                role = String,
                credit_order = Integer,
            ),
            {"media_id": media_id},
        )

        creators: list[CreatorAssignment] = [
            {
                "creator_id": row.creator_id,
                "name": row.name,
                "role": row.role,
                "credit_order": row.credit_order,
            }
            for row in result
        ]

    return creators


def get_media_genres(engine: Engine, media_id: int) -> list[int]:
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT GenreID as genre_id
                FROM MediaGenres
                WHERE MediaID = :media_id
                ORDER BY GenreID
            """).columns(
                genre_id = Integer,
            ),
            {
                "media_id": media_id,
            },
        )

        return [
            row.genre_id
            for row in result
        ]


def _get_media_type_ids(
    connection,
    user_id: int,
    media_type_id: int,
) -> tuple[int, int]:
    result = connection.execute(
        text("""
            SELECT
                MediaTypeID,
                UserID,
                BaseMediaTypeID
            FROM MediaTypes
            WHERE MediaTypeID = :media_type_id
              AND IsDeleted = 0
        """),
        {
            "media_type_id": media_type_id,
        },
    ).one_or_none()

    if (result is None):
        raise ValueError("The selected media type does not exist or is deleted.")

    if (result.UserID is not None and result.UserID != user_id):
        raise ValueError("You cannot select another user's media type.")

    user_media_type_id: int = result.MediaTypeID

    if (result.UserID is None):
        media_type_id_for_media: int = result.MediaTypeID

    elif (result.BaseMediaTypeID is not None):
        media_type_id_for_media = result.BaseMediaTypeID

    else:
        other_media_type_id: int | None = connection.execute(
            text("""
                SELECT MediaTypeID
                FROM MediaTypes
                WHERE Name = 'Other'
                  AND UserID IS NULL
                  AND IsDeleted = 0
            """)
        ).scalar_one_or_none()

        if (other_media_type_id is None):
            raise ValueError(
                "The global 'Other' media type must exist before "
                "using a custom media type without a default classification."
            )

        media_type_id_for_media = other_media_type_id

    return media_type_id_for_media, user_media_type_id


# --------------------------------


def add_user_media(
    engine: Engine,
    user_id: int,
    title: str,
    media_type_id: int,
    creators: list[tuple[str, str]],
    release_date: str,
    status: str,
    rating: float | None = None,
) -> int:
    with engine.begin() as connection:

        shared_media_type_id, user_media_type_id = _get_media_type_ids(
            connection,
            user_id,
            media_type_id,
        )

        connection.execute(
            text(
                """
                INSERT INTO Media
                (
                    MediaTypeID,
                    Title,
                    ReleaseDate,
                    CreatedAt
                )
                VALUES
                (
                    :media_type_id,
                    :title,
                    :release_date,
                    CURRENT_TIMESTAMP
                )
            """
                ),
            {
                "media_type_id": shared_media_type_id,
                "title"        : title,
                "release_date" : release_date or None,
            },
        )

        media_id: int = connection.execute(
            text("SELECT last_insert_rowid()")
        ).scalar_one()

        for credit_order, (creator_name, creator_role) in enumerate(creators, start = 1):
            creator_id: int | None = connection.execute(
                text(
                    """
                    SELECT CreatorID
                    FROM Creators
                    WHERE Name = :creator
                      AND IsDeleted = 0
                    LIMIT 1
                """
                    ),
                {"creator": creator_name},
            ).scalar_one_or_none()

            if (creator_id is None):
                connection.execute(
                    text(
                        """
                        INSERT INTO Creators (Name)
                        VALUES (:creator)
                    """
                        ),
                    {"creator": creator_name},
                )

                creator_id = connection.execute(
                    text("SELECT last_insert_rowid()")
                ).scalar_one()

            connection.execute(
                text(
                    """
                    INSERT INTO MediaCreators
                    (
                        MediaID,
                        CreatorID,
                        Role,
                        CreditOrder
                    )
                    VALUES
                    (
                        :media_id,
                        :creator_id,
                        :creator_role,
                        :credit_order
                    )
                """
                    ),
                {
                    "media_id"    : media_id,
                    "creator_id"  : creator_id,
                    "creator_role": creator_role,
                    "credit_order": credit_order,
                },
            )

        connection.execute(
            text(
                """
                INSERT INTO UserMedia
                (
                    UserID,
                    MediaID,
                    MediaTypeID,
                    Status,
                    Rating,
                    DateAdded
                )
                VALUES
                (
                    :user_id,
                    :media_id,
                    :media_type_id,
                    :status,
                    :rating,
                    CURRENT_TIMESTAMP
                )
            """
                ),
            {
                "user_id"      : user_id,
                "media_id"     : media_id,
                "media_type_id": user_media_type_id,
                "status"       : status,
                "rating"       : rating,
            },
        )

        return media_id


def update_user_media(
    engine: Engine,
    user_id: int,
    media_id: int,
    title: str,
    media_type_id: int,
    creators: list[tuple[str, str]],
    release_date: str,
    status: str,
) -> None:
    with engine.begin() as connection:

        _, user_media_type_id = _get_media_type_ids(
            connection,
            user_id,
            media_type_id,
        )

        result = connection.execute(
            text("""
                UPDATE UserMedia
                SET
                    MediaTypeID = :media_type_id,
                    Status = :status
                WHERE UserID = :user_id
                  AND MediaID = :media_id
                  AND IsDeleted = 0
            """),
            {
                "media_type_id": user_media_type_id,
                "status": status,
                "user_id": user_id,
                "media_id": media_id,
            },
        )

        if (result.rowcount == 0):
            raise ValueError("The user's active media entry could not be found.")

        connection.execute(
            text("""
                UPDATE Media
                SET
                    Title = :title,
                    ReleaseDate = :release_date,
                    UpdatedAt = CURRENT_TIMESTAMP
                WHERE MediaID = :media_id
            """),
            {
                "title": title,
                "release_date": release_date or None,
                "media_id": media_id,
            },
        )

        connection.execute(
            text("""
                DELETE FROM MediaCreators
                WHERE MediaID = :media_id
            """),
            {"media_id": media_id},
        )

        for credit_order, (creator_name, creator_role) in enumerate(creators, start=1):
            creator_id: int | None = connection.execute(
                text("""
                    SELECT CreatorID
                    FROM Creators
                    WHERE Name = :creator
                      AND IsDeleted = 0
                    LIMIT 1
                """),
                {"creator": creator_name},
            ).scalar_one_or_none()

            if (creator_id is None):
                connection.execute(
                    text("""
                        INSERT INTO Creators (Name)
                        VALUES (:creator)
                    """),
                    {"creator": creator_name},
                )

                creator_id = connection.execute(
                    text("SELECT last_insert_rowid()")
                ).scalar_one()

            connection.execute(
                text("""
                    INSERT INTO MediaCreators
                    (
                        MediaID,
                        CreatorID,
                        Role,
                        CreditOrder
                    )
                    VALUES
                    (
                        :media_id,
                        :creator_id,
                        :creator_role,
                        :credit_order
                    )
                """),
                {
                    "media_id": media_id,
                    "creator_id": creator_id,
                    "creator_role": creator_role,
                    "credit_order": credit_order,
                },
            )


def update_media_genres(
    engine: Engine,
    media_id: int,
    genre_ids: list[int],
) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                DELETE FROM MediaGenres
                WHERE MediaID = :media_id
            """),
            {
                "media_id": media_id,
            },
        )

        for genre_id in genre_ids:
            connection.execute(
                text("""
                    INSERT INTO MediaGenres (
                        MediaID,
                        GenreID
                    )
                    VALUES (
                        :media_id,
                        :genre_id
                    )
                """),
                {
                    "media_id": media_id,
                    "genre_id": genre_id,
                },
            )


def update_media_wishlist(
    engine: Engine,
    user_id: int,
    media_id: int,
    is_wishlisted: bool,
) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                UPDATE UserMedia
                SET IsWishlisted = :is_wishlisted
                WHERE UserID = :user_id
                  AND MediaID = :media_id
                  AND IsDeleted = 0
            """),
            {
                "user_id": user_id,
                "media_id": media_id,
                "is_wishlisted": int(is_wishlisted),
            },
        )


def get_user_media_notes(
    engine: Engine,
    user_id: int,
    media_id: int,
) -> str | None:
    with engine.connect() as connection:
        notes: str | None = connection.execute(
            text("""
                SELECT COALESCE(Notes, '') AS notes
                FROM UserMedia
                WHERE UserID = :user_id
                  AND MediaID = :media_id
                  AND IsDeleted = 0
            """),
            {
                "user_id": user_id,
                "media_id": media_id,
            },
        ).scalar_one_or_none()

    return notes


def update_user_media_notes(
    engine: Engine,
    user_id: int,
    media_id: int,
    notes: str,
) -> None:
    with engine.begin() as connection:
        result = connection.execute(
            text("""
                UPDATE UserMedia
                SET Notes = :notes
                WHERE UserID = :user_id
                  AND MediaID = :media_id
                  AND IsDeleted = 0
            """),
            {
                "user_id": user_id,
                "media_id": media_id,
                "notes": notes or None,
            },
        )

        if (result.rowcount == 0):
            raise ValueError("The user's active media entry could not be found.")


def update_user_media_rating(
        engine: Engine,
        user_id: int,
        media_id: int,
        rating: float | None,
) -> None:
    if (
            rating is not None
            and (
            not (0.0 <= rating <= 10.0)
            or not ((rating * 2).is_integer())
    )
    ):
        raise ValueError("Rating must be between 0 and 10 in increments of 0.5.")

    with engine.begin() as connection:
        result = connection.execute(
            text("""
                 UPDATE UserMedia
                 SET Rating = :rating
                 WHERE UserID = :user_id
                   AND MediaID = :media_id
                   AND IsDeleted = 0
                 """),
            {
                "rating": rating,
                "user_id": user_id,
                "media_id": media_id,
            },
        )

        if (result.rowcount == 0):
            raise ValueError("The user's active media entry could not be found.")


# --------------------------------


def delete_user_media(
    engine: Engine,
    user_id: int,
    media_id: int,
) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                UPDATE UserMedia
                SET IsDeleted = 1
                WHERE UserID = :user_id
                  AND MediaID = :media_id
            """),
            {
                "user_id": user_id,
                "media_id": media_id,
            },
        )


def permanently_delete_user_media(
    engine: Engine,
    user_id: int,
    media_id: int,
) -> None:
    with engine.begin() as connection:

        # --------------------------------
        # Verify that this user's entry exists and is deleted.

        is_deleted: int | None = connection.execute(
            text("""
                SELECT IsDeleted
                FROM UserMedia
                WHERE UserID = :user_id
                  AND MediaID = :media_id
            """),
            {
                "user_id": user_id,
                "media_id": media_id,
            },
        ).scalar_one_or_none()

        if (is_deleted is None):
            raise ValueError("The user's media entry does not exist.")

        if (not is_deleted):
            raise ValueError("Only deleted media entries can be permanently deleted.")

        # --------------------------------
        # Remove this user's custom attribute values.

        connection.execute(
            text("""
                DELETE FROM UserMediaAttributeValues
                WHERE UserID = :user_id
                  AND MediaID = :media_id
            """),
            {
                "user_id": user_id,
                "media_id": media_id,
            },
        )

        # --------------------------------
        # Remove this user's library entry.

        connection.execute(
            text("""
                DELETE FROM UserMedia
                WHERE UserID = :user_id
                  AND MediaID = :media_id
                  AND IsDeleted = 1
            """),
            {
                "user_id": user_id,
                "media_id": media_id,
            },
        )

        # --------------------------------
        # Preserve shared media if another user still references it.

        remaining_users: int | None = connection.execute(
            text("""
                SELECT 1
                FROM UserMedia
                WHERE MediaID = :media_id
                LIMIT 1
            """),
            {
                "media_id": media_id,
            },
        ).scalar_one_or_none()

        if (remaining_users is not None):
            return

        # --------------------------------
        # Remove relationships involving this media item.

        connection.execute(
            text("""
                DELETE FROM MediaRelationships
                WHERE MediaID = :media_id
                   OR RelatedMediaID = :media_id
            """),
            {
                "media_id": media_id,
            },
        )

        # --------------------------------
        # Remove collection memberships.

        connection.execute(
            text("""
                DELETE FROM CollectionMedia
                WHERE MediaID = :media_id
            """),
            {
                "media_id": media_id,
            },
        )

        # --------------------------------
        # Remove creator assignments.

        connection.execute(
            text("""
                DELETE FROM MediaCreators
                WHERE MediaID = :media_id
            """),
            {
                "media_id": media_id,
            },
        )

        # --------------------------------
        # Remove genre assignments.

        connection.execute(
            text("""
                DELETE FROM MediaGenres
                WHERE MediaID = :media_id
            """),
            {
                "media_id": media_id,
            },
        )

        # --------------------------------
        # Finally, remove the shared media record.

        connection.execute(
            text("""
                DELETE FROM Media
                WHERE MediaID = :media_id
            """),
            {
                "media_id": media_id,
            },
        )


def permanently_delete_archived_user_media(
    engine: Engine,
    user_id: int,
    media_id: int,
) -> None:
    with engine.begin() as connection:

        is_archived: int | None = connection.execute(
            text("""
                SELECT IsArchived
                FROM UserMedia
                WHERE UserID = :user_id
                  AND MediaID = :media_id
                  AND IsDeleted = 0
            """),
            {
                "user_id": user_id,
                "media_id": media_id,
            },
        ).scalar_one_or_none()

        if (is_archived is None):
            raise ValueError("The user's active media entry does not exist.")

        if (not is_archived):
            raise ValueError("Only archived media entries can be permanently deleted.")

        connection.execute(
            text("""
                DELETE FROM UserMediaAttributeValues
                WHERE UserID = :user_id
                  AND MediaID = :media_id
            """),
            {
                "user_id": user_id,
                "media_id": media_id,
            },
        )

        connection.execute(
            text("""
                DELETE FROM UserMedia
                WHERE UserID = :user_id
                  AND MediaID = :media_id
                  AND IsDeleted = 0
                  AND IsArchived = 1
            """),
            {
                "user_id": user_id,
                "media_id": media_id,
            },
        )

        remaining_users: int | None = connection.execute(
            text("""
                SELECT 1
                FROM UserMedia
                WHERE MediaID = :media_id
                LIMIT 1
            """),
            {"media_id": media_id},
        ).scalar_one_or_none()

        if (remaining_users is not None):
            return

        connection.execute(
            text("""
                DELETE FROM MediaRelationships
                WHERE MediaID = :media_id
                   OR RelatedMediaID = :media_id
            """),
            {"media_id": media_id},
        )

        connection.execute(
            text("""
                DELETE FROM CollectionMedia
                WHERE MediaID = :media_id
            """),
            {"media_id": media_id},
        )

        connection.execute(
            text("""
                DELETE FROM MediaCreators
                WHERE MediaID = :media_id
            """),
            {"media_id": media_id},
        )

        connection.execute(
            text("""
                DELETE FROM MediaGenres
                WHERE MediaID = :media_id
            """),
            {"media_id": media_id},
        )

        connection.execute(
            text("""
                DELETE FROM Media
                WHERE MediaID = :media_id
            """),
            {"media_id": media_id},
        )


def restore_user_media(
    engine: Engine,
    user_id: int,
    media_id: int,
) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                UPDATE UserMedia
                SET IsDeleted = 0
                WHERE UserID = :user_id
                  AND MediaID = :media_id
                  AND IsDeleted = 1
            """),
            {
                "user_id": user_id,
                "media_id": media_id,
            },
        )


# --------------------------------


def add_media_creator(engine: Engine, media_id: int, creator_id: int, role: str, credit_order: int) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO MediaCreators
                (
                    MediaID,
                    CreatorID,
                    Role,
                    CreditOrder
                )
                VALUES
                (
                    :media_id,
                    :creator_id,
                    :role,
                    :credit_order
                )
            """),
            {
                "media_id": media_id,
                "creator_id": creator_id,
                "role": role,
                "credit_order": credit_order,
            },
        )


# --------------------------------

def update_media_creator(
    engine: Engine,
    media_id: int, creator_id: int,
    current_role: str, new_role: str,
    credit_order: int
) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                UPDATE MediaCreators
                SET
                    Role = :new_role,
                    CreditOrder = :credit_order
                WHERE MediaID = :media_id
                  AND CreatorID = :creator_id
                  AND Role = :current_role
            """),
            {
                "media_id": media_id,
                "creator_id": creator_id,
                "current_role": current_role,
                "new_role": new_role,
                "credit_order": credit_order,
            },
        )


# --------------------------------

def remove_media_creator(engine: Engine, media_id: int, creator_id: int, role: str) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                DELETE FROM MediaCreators
                WHERE MediaID = :media_id
                  AND CreatorID = :creator_id
                  AND Role = :role
            """),
            {
                "media_id": media_id,
                "creator_id": creator_id,
                "role": role,
            },
        )


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

