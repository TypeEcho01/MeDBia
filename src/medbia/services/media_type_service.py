# services/media_type_service.py

from typing import TypedDict

from sqlalchemy import Engine, Integer, String, text


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

class MediaTypeRecord(TypedDict):
    media_type_id: int
    user_id: int | None
    base_media_type_id: int | None
    source_media_type_id: int | None
    name: str
    description: str
    is_public: bool
    is_deleted: bool


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

def _validate_user(
    connection,
    user_id: int,
) -> None:
    user_exists: int | None = connection.execute(
        text("""
            SELECT UserID
            FROM Users
            WHERE UserID = :user_id
              AND IsDeleted = 0
        """),
        {"user_id": user_id},
    ).scalar_one_or_none()

    if (user_exists is None):
        raise ValueError("The user does not exist or has been deleted.")


# --------------------------------

def _validate_name(name: str) -> str:
    normalized_name: str = name.strip()

    if (not normalized_name):
        raise ValueError("Media type name cannot be empty.")

    return normalized_name


# --------------------------------

def _validate_is_public(is_public: bool) -> bool:
    if (not isinstance(is_public, bool)):
        raise ValueError("is_public must be a boolean.")

    return is_public


# --------------------------------

def _row_to_media_type(row) -> MediaTypeRecord:
    return {
        "media_type_id": row.media_type_id,
        "user_id": row.user_id,
        "base_media_type_id": row.base_media_type_id,
        "source_media_type_id": row.source_media_type_id,
        "name": row.name,
        "description": row.description or "",
        "is_public": bool(row.is_public),
        "is_deleted": bool(row.is_deleted),
    }


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————


# --------------------------------

def get_available_media_types(
    engine: Engine,
    user_id: int,
) -> list[MediaTypeRecord]:
    """
    Returns the active media types available for a user's personal catalog.

    Includes:
    - Global defaults not replaced by the user's customization.
    - All active media types owned by the user.
    - Public media types owned by other users.

    Other users' private types are never returned.
    """

    with engine.connect() as connection:
        _validate_user(connection, user_id)

        result = connection.execute(
            text(
                """
                SELECT
                    MT.MediaTypeID AS media_type_id,
                    MT.UserID AS user_id,
                    MT.BaseMediaTypeID AS base_media_type_id,
                    MT.SourceMediaTypeID AS source_media_type_id,
                    MT.Name AS name,
                    MT.Description AS description,
                    MT.IsPublic AS is_public,
                    MT.IsDeleted AS is_deleted
                FROM MediaTypes AS MT
                WHERE MT.IsDeleted = 0
                  AND
                  (
                      MT.UserID = :user_id
                      OR
                      (
                          MT.UserID IS NULL
                          AND NOT EXISTS
                          (
                              SELECT 1
                              FROM MediaTypes AS Custom
                              WHERE Custom.UserID = :user_id
                                AND Custom.BaseMediaTypeID = MT.MediaTypeID
                                AND Custom.IsDeleted = 0
                          )
                      )
                      OR
                      (
                          MT.UserID IS NOT NULL
                          AND MT.UserID != :user_id
                          AND MT.IsPublic = 1
                      )
                  )
                ORDER BY MT.Name COLLATE NOCASE
            """
                ).columns(
                media_type_id = Integer,
                user_id = Integer,
                base_media_type_id = Integer,
                source_media_type_id = Integer,
                name = String,
                description = String,
                is_public = Integer,
                is_deleted = Integer,
            ),
            {"user_id": user_id},
        )

        media_types: list[MediaTypeRecord] = [
            _row_to_media_type(row)
            for row in result
        ]

    return media_types


# --------------------------------

def get_owned_media_types(
    engine: Engine,
    user_id: int,
    include_deleted: bool = False,
) -> list[MediaTypeRecord]:
    """
    Returns media types owned by the specified user.

    This includes new custom types and customized global defaults.
    Imported types will also appear here once importing is implemented.
    """

    with engine.connect() as connection:
        _validate_user(connection, user_id)

        result = connection.execute(
            text("""
                SELECT
                    MediaTypeID AS media_type_id,
                    UserID AS user_id,
                    BaseMediaTypeID AS base_media_type_id,
                    SourceMediaTypeID AS source_media_type_id,
                    Name AS name,
                    Description AS description,
                    IsPublic AS is_public,
                    IsDeleted AS is_deleted
                FROM MediaTypes
                WHERE UserID = :user_id
                  AND (:include_deleted = 1 OR IsDeleted = 0)
                ORDER BY Name COLLATE NOCASE
            """).columns(
                media_type_id = Integer,
                user_id = Integer,
                base_media_type_id = Integer,
                source_media_type_id = Integer,
                name = String,
                description = String,
                is_public = Integer,
                is_deleted = Integer,
            ),
            {
                "user_id": user_id,
                "include_deleted": int(include_deleted),
            },
        )

        media_types: list[MediaTypeRecord] = [
            _row_to_media_type(row)
            for row in result
        ]

    return media_types


# --------------------------------

def get_media_type(
    engine: Engine,
    media_type_id: int,
    user_id: int,
) -> MediaTypeRecord | None:
    """
    Retrieves an active global default, an owned media type,
    or another user's public media type.
    """

    with engine.connect() as connection:
        _validate_user(connection, user_id)

        row = connection.execute(
            text("""
                SELECT
                    MediaTypeID AS media_type_id,
                    UserID AS user_id,
                    BaseMediaTypeID AS base_media_type_id,
                    SourceMediaTypeID AS source_media_type_id,
                    Name AS name,
                    Description AS description,
                    IsPublic AS is_public,
                    IsDeleted AS is_deleted
                FROM MediaTypes
                WHERE MediaTypeID = :media_type_id
                  AND IsDeleted = 0
                  AND
                  (
                      UserID IS NULL
                      OR UserID = :user_id
                      OR IsPublic = 1
                  )
            """).columns(
                media_type_id = Integer,
                user_id = Integer,
                base_media_type_id = Integer,
                source_media_type_id = Integer,
                name = String,
                description = String,
                is_public = Integer,
                is_deleted = Integer,
            ),
            {
                "media_type_id": media_type_id,
                "user_id": user_id,
            },
        ).one_or_none()

        if (row is None):
            return None

        return _row_to_media_type(row)


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

def create_media_type(
    engine: Engine,
    user_id: int,
    name: str,
    description: str = "",
    is_public: bool = False,
) -> int:
    """
    Creates a new custom media type owned by the specified user.

    Returns the new MediaTypeID.
    """

    name = _validate_name(name)
    is_public = _validate_is_public(is_public)

    with engine.begin() as connection:
        _validate_user(connection, user_id)

        connection.execute(
            text("""
                INSERT INTO MediaTypes
                (
                    UserID,
                    Name,
                    Description,
                    IsPublic,
                    CreatedAt
                )
                VALUES
                (
                    :user_id,
                    :name,
                    :description,
                    :is_public,
                    CURRENT_TIMESTAMP
                )
            """),
            {
                "user_id": user_id,
                "name": name,
                "description": description.strip() or None,
                "is_public": int(is_public),
            },
        )

        media_type_id: int = connection.execute(
            text("SELECT last_insert_rowid()")
        ).scalar_one()

    return media_type_id


# --------------------------------

def customize_default_media_type(
        engine: Engine,
        user_id: int,
        base_media_type_id: int,
        name: str | None = None,
        description: str | None = None,
        is_public: bool = False,
) -> int:

    with engine.begin() as connection:
        _validate_user(connection, user_id)

        base_media_type = connection.execute(
            text("""
                SELECT
                    MediaTypeID,
                    UserID,
                    Name,
                    Description,
                    IsDeleted
                FROM MediaTypes
                WHERE MediaTypeID = :base_media_type_id
            """),
            {"base_media_type_id": base_media_type_id},
        ).mappings().one_or_none()

        if (base_media_type is None):
            raise ValueError("The media type does not exist.")

        if (base_media_type["UserID"] is not None):
            raise ValueError("Only global default media types can be customized.")

        if (base_media_type["IsDeleted"]):
            raise ValueError("The default media type is deleted.")

        existing: int | None = connection.execute(
            text("""
                SELECT MediaTypeID
                FROM MediaTypes
                WHERE UserID = :user_id
                  AND BaseMediaTypeID = :base_media_type_id
                  AND IsDeleted = 0
            """),
            {
                "user_id": user_id,
                "base_media_type_id": base_media_type_id,
            },
        ).scalar_one_or_none()

        if (existing is not None):
            raise ValueError(
                "You have already customized this default media type."
            )

        media_type_name = (
            _validate_name(name)
            if name is not None
            else base_media_type["Name"]
        )

        media_type_description = (
            description
            if description is not None
            else base_media_type["Description"]
        )

        is_public = _validate_is_public(is_public)

        # ------------------------------------------------------------
        # Create the customized media type.
        # ------------------------------------------------------------

        result = connection.execute(
            text("""
                INSERT INTO MediaTypes
                (
                    UserID,
                    BaseMediaTypeID,
                    Name,
                    Description,
                    IsPublic
                )
                VALUES
                (
                    :user_id,
                    :base_media_type_id,
                    :name,
                    :description,
                    :is_public
                )
            """),
            {
                "user_id": user_id,
                "base_media_type_id": base_media_type_id,
                "name": media_type_name,
                "description": media_type_description,
                "is_public": int(is_public),
            },
        )

        new_media_type_id: int = int(result.lastrowid)

        # ------------------------------------------------------------
        # Copy the active attributes from the global default.
        # ------------------------------------------------------------

        connection.execute(
            text("""
                INSERT INTO MediaTypeAttributes
                (
                    MediaTypeID,
                    BaseAttributeID,
                    BaseAttributeName,
                    Name,
                    Description,
                    DataType,
                    IsRequired,
                    DisplayOrder
                )
                SELECT
                    :new_media_type_id,
                    AttributeID,
                    Name,
                    Name,
                    Description,
                    DataType,
                    IsRequired,
                    DisplayOrder
                FROM MediaTypeAttributes
                WHERE MediaTypeID = :base_media_type_id
                  AND IsDeleted = 0
            """),
            {
                "new_media_type_id": new_media_type_id,
                "base_media_type_id": base_media_type_id,
            },
        )

        return new_media_type_id


# --------------------------------

def copy_public_media_type(
    engine: Engine,
    user_id: int,
    source_media_type_id: int,
    name: str,
    description: str | None = None,
) -> int:
    """
    Creates a private copy of another user's active public media type.

    The copy is independently owned by the requesting user. Source and
    original lineage information is retained for the media type and
    its attributes.

    If description is None, the source description is preserved.

    Returns the new MediaTypeID.
    """

    name = _validate_name(name)

    with engine.begin() as connection:
        _validate_user(connection, user_id)

        source = connection.execute(
            text(
                """
                SELECT
                    MT.MediaTypeID,
                    MT.UserID,
                    MT.Name,
                    MT.Description,
                    MT.IsPublic,
                    MT.IsDeleted,
                    U.Username AS SourceUserName
                FROM MediaTypes AS MT
                INNER JOIN Users AS U
                    ON U.UserID = MT.UserID
                WHERE MT.MediaTypeID = :source_media_type_id
            """
                ),
            {"source_media_type_id": source_media_type_id},
        ).mappings().one_or_none()

        if (source is None):
            raise ValueError("The source media type does not exist.")

        if (source["IsDeleted"]):
            raise ValueError("The source media type is deleted.")

        if (source["UserID"] == user_id):
            raise ValueError("You cannot copy your own media type.")

        if (not source["IsPublic"]):
            raise ValueError("Only public media types can be copied.")

        copied_description = (
            source["Description"]
            if description is None
            else description.strip() or None
        )

        # ------------------------------------------------------------
        # Create the independent media type.
        # ------------------------------------------------------------

        result = connection.execute(
            text(
                """
                INSERT INTO MediaTypes
                (
                    UserID,
                    SourceMediaTypeID,
                    SourceUserID,
                    SourceUserName,
                    SourceMediaTypeName,
                    Name,
                    Description,
                    IsPublic,
                    CreatedAt
                )
                VALUES
                (
                    :user_id,
                    :source_media_type_id,
                    :source_user_id,
                    :source_user_name,
                    :source_media_type_name,
                    :name,
                    :description,
                    0,
                    CURRENT_TIMESTAMP
                )
            """
                ),
            {
                "user_id"               : user_id,
                "source_media_type_id"  : source["MediaTypeID"],
                "source_user_id"        : source["UserID"],
                "source_user_name"      : source["SourceUserName"],
                "source_media_type_name": source["Name"],
                "name"                  : name,
                "description"           : copied_description,
            },
        )

        new_media_type_id: int = int(result.lastrowid)

        # ------------------------------------------------------------
        # Copy active attributes and preserve their lineage.
        # ------------------------------------------------------------

        connection.execute(
            text(
                """
                INSERT INTO MediaTypeAttributes
                (
                    MediaTypeID,
                    BaseAttributeName,
                    SourceAttributeID,
                    OriginalAttributeID,
                    OriginalAttributeName,
                    SourceUserID,
                    SourceUserName,
                    Name,
                    Description,
                    DataType,
                    IsRequired,
                    DisplayOrder
                )
                SELECT
                    :new_media_type_id,
                    BaseAttributeName,
                    AttributeID,
                    COALESCE(OriginalAttributeID, AttributeID),
                    COALESCE(OriginalAttributeName, Name),
                    :source_user_id,
                    :source_user_name,
                    Name,
                    Description,
                    DataType,
                    IsRequired,
                    DisplayOrder
                FROM MediaTypeAttributes
                WHERE MediaTypeID = :source_media_type_id
                  AND IsDeleted = 0
            """
                ),
            {
                "new_media_type_id"   : new_media_type_id,
                "source_media_type_id": source_media_type_id,
                "source_user_id"      : source["UserID"],
                "source_user_name"    : source["SourceUserName"],
            },
        )

        return new_media_type_id


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

def update_media_type(
    engine: Engine,
    user_id: int,
    media_type_id: int,
    name: str,
    description: str,
    is_public: bool,
) -> None:
    """
    Updates a media type owned by the specified user.

    Global defaults and other users' types cannot be modified.
    """

    name = _validate_name(name)
    is_public = _validate_is_public(is_public)

    with engine.begin() as connection:
        _validate_user(connection, user_id)

        result = connection.execute(
            text("""
                UPDATE MediaTypes
                SET
                    Name = :name,
                    Description = :description,
                    IsPublic = :is_public,
                    UpdatedAt = CURRENT_TIMESTAMP
                WHERE MediaTypeID = :media_type_id
                  AND UserID = :user_id
                  AND IsDeleted = 0
            """),
            {
                "name": name,
                "description": description.strip() or None,
                "is_public": int(is_public),
                "media_type_id": media_type_id,
                "user_id": user_id,
            },
        )

        if (result.rowcount == 0):
            raise ValueError("The active media type could not be found or is not owned by this user.")


# --------------------------------

def delete_media_type(
    engine: Engine,
    user_id: int,
    media_type_id: int,
) -> None:
    """
    Soft-deletes a media type owned by the specified user.

    Existing UserMedia references and attribute definitions remain intact.
    """

    with engine.begin() as connection:
        _validate_user(connection, user_id)

        result = connection.execute(
            text("""
                UPDATE MediaTypes
                SET
                    IsDeleted = 1,
                    UpdatedAt = CURRENT_TIMESTAMP
                WHERE MediaTypeID = :media_type_id
                  AND UserID = :user_id
                  AND IsDeleted = 0
            """),
            {
                "media_type_id": media_type_id,
                "user_id": user_id,
            },
        )

        if (result.rowcount == 0):
            raise ValueError("The active media type could not be found or is not owned by this user.")


# --------------------------------

def restore_media_type(
    engine: Engine,
    user_id: int,
    media_type_id: int,
) -> None:
    """
    Restores a soft-deleted media type owned by the specified user.
    """

    with engine.begin() as connection:
        _validate_user(connection, user_id)

        result = connection.execute(
            text("""
                UPDATE MediaTypes
                SET
                    IsDeleted = 0,
                    UpdatedAt = CURRENT_TIMESTAMP
                WHERE MediaTypeID = :media_type_id
                  AND UserID = :user_id
                  AND IsDeleted = 1
            """),
            {
                "media_type_id": media_type_id,
                "user_id": user_id,
            },
        )

        if (result.rowcount == 0):
            raise ValueError("The deleted media type could not be found or is not owned by this user.")


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
