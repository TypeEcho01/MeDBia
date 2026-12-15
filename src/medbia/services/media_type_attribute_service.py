# services/media_type_attribute_service.py

from typing import TypedDict

from sqlalchemy import Connection, Engine, text


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

# ======================================================================================================================
# Types
# ======================================================================================================================

SUPPORTED_DATA_TYPES: tuple[str, ...] = (
    "TEXT",
    "INTEGER",
    "REAL",
    "BOOLEAN",
    "DATE",
    "URL",
)


class MediaTypeAttributeRecord(TypedDict):
    attribute_id: int
    media_type_id: int
    base_attribute_id: int | None
    base_attribute_name: str | None
    source_attribute_id: int | None
    original_attribute_id: int | None
    original_attribute_name: str | None
    source_user_id: int | None
    source_user_name: str | None
    name: str
    description: str | None
    data_type: str
    is_required: bool
    display_order: int
    is_deleted: bool


# ======================================================================================================================
# Validation and conversion
# ======================================================================================================================

def _validate_user(connection: Connection, user_id: int) -> None:
    exists: int | None = connection.execute(
        text("""
            SELECT 1
            FROM Users
            WHERE UserID = :user_id
              AND IsDeleted = 0
        """),
        {"user_id": user_id},
    ).scalar_one_or_none()

    if (exists is None):
        raise ValueError("The user does not exist or is deleted.")


def _validate_name(name: str) -> str:
    if (not isinstance(name, str)):
        raise ValueError("Attribute name must be text.")

    name = name.strip()

    if (not name):
        raise ValueError("Attribute name cannot be empty.")

    return name


def _validate_data_type(data_type: str) -> str:
    if (not isinstance(data_type, str)):
        raise ValueError("Attribute data type must be text.")

    data_type = data_type.strip().upper()

    if (data_type not in SUPPORTED_DATA_TYPES):
        raise ValueError(
            f"Unsupported attribute data type: {data_type}."
        )

    return data_type


def _row_to_attribute(row) -> MediaTypeAttributeRecord:
    return {
        "attribute_id": row["AttributeID"],
        "media_type_id": row["MediaTypeID"],
        "base_attribute_id": row["BaseAttributeID"],
        "base_attribute_name": row["BaseAttributeName"],
        "source_attribute_id": row["SourceAttributeID"],
        "original_attribute_id": row["OriginalAttributeID"],
        "original_attribute_name": row["OriginalAttributeName"],
        "source_user_id": row["SourceUserID"],
        "source_user_name": row["SourceUserName"],
        "name": row["Name"],
        "description": row["Description"],
        "data_type": row["DataType"],
        "is_required": bool(row["IsRequired"]),
        "display_order": row["DisplayOrder"],
        "is_deleted": bool(row["IsDeleted"]),
    }


def _get_accessible_media_type(
        connection: Connection,
        user_id: int,
        media_type_id: int,
):
    row = connection.execute(
        text("""
            SELECT
                MediaTypeID,
                UserID,
                BaseMediaTypeID,
                SourceMediaTypeID,
                IsDeleted
            FROM MediaTypes
            WHERE MediaTypeID = :media_type_id
        """),
        {"media_type_id": media_type_id},
    ).mappings().one_or_none()

    if (row is None):
        raise ValueError("The media type does not exist.")

    if (row["IsDeleted"]):
        raise ValueError("The media type is deleted.")

    if (
            row["UserID"] is not None
            and row["UserID"] != user_id
    ):
        raise ValueError("You do not have access to this media type.")

    return row


def _get_owned_media_type(
        connection: Connection,
        user_id: int,
        media_type_id: int,
):
    row = _get_accessible_media_type(
        connection,
        user_id,
        media_type_id,
    )

    if (row["UserID"] != user_id):
        raise ValueError("You can only modify attributes on your own media types.")

    return row


# ======================================================================================================================
# Retrieval
# ======================================================================================================================

def get_media_type_attributes(
        engine: Engine,
        user_id: int,
        media_type_id: int,
        include_deleted: bool = False,
) -> list[MediaTypeAttributeRecord]:

    with engine.connect() as connection:
        _validate_user(connection, user_id)

        _get_accessible_media_type(
            connection,
            user_id,
            media_type_id,
        )

        query = """
            SELECT
                AttributeID,
                MediaTypeID,
                BaseAttributeID,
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
                DisplayOrder,
                IsDeleted
            FROM MediaTypeAttributes
            WHERE MediaTypeID = :media_type_id
        """

        if (not include_deleted):
            query += " AND IsDeleted = 0"

        query += """
            ORDER BY DisplayOrder, Name COLLATE NOCASE, AttributeID
        """

        rows = connection.execute(
            text(query),
            {"media_type_id": media_type_id},
        ).mappings().all()

        return [
            _row_to_attribute(row)
            for row in rows
        ]


def get_media_type_attribute(
        engine: Engine,
        user_id: int,
        attribute_id: int,
) -> MediaTypeAttributeRecord | None:

    with engine.connect() as connection:
        _validate_user(connection, user_id)

        row = connection.execute(
            text("""
                SELECT
                    MTA.AttributeID,
                    MTA.MediaTypeID,
                    MTA.BaseAttributeID,
                    MTA.BaseAttributeName,
                    MTA.SourceAttributeID,
                    MTA.OriginalAttributeID,
                    MTA.OriginalAttributeName,
                    MTA.SourceUserID,
                    MTA.SourceUserName,
                    MTA.Name,
                    MTA.Description,
                    MTA.DataType,
                    MTA.IsRequired,
                    MTA.DisplayOrder,
                    MTA.IsDeleted
                FROM MediaTypeAttributes AS MTA
                JOIN MediaTypes AS MT
                    ON MT.MediaTypeID = MTA.MediaTypeID
                WHERE MTA.AttributeID = :attribute_id
                  AND MT.IsDeleted = 0
                  AND (MT.UserID IS NULL OR MT.UserID = :user_id)
            """),
            {
                "attribute_id": attribute_id,
                "user_id": user_id,
            },
        ).mappings().one_or_none()

        if (row is None):
            return None

        return _row_to_attribute(row)


# ======================================================================================================================
# Creation
# ======================================================================================================================

def create_media_type_attribute(
        engine: Engine,
        user_id: int,
        media_type_id: int,
        name: str,
        data_type: str,
        description: str | None = None,
        is_required: bool = False,
        display_order: int = 0,
) -> int:

    name = _validate_name(name)
    data_type = _validate_data_type(data_type)

    if (not isinstance(is_required, bool)):
        raise ValueError("is_required must be a boolean.")

    if (not isinstance(display_order, int)):
        raise ValueError("Display order must be an integer.")

    with engine.begin() as connection:
        _validate_user(connection, user_id)

        _get_owned_media_type(
            connection,
            user_id,
            media_type_id,
        )

        result = connection.execute(
            text("""
                INSERT INTO MediaTypeAttributes
                (
                    MediaTypeID,
                    Name,
                    Description,
                    DataType,
                    IsRequired,
                    DisplayOrder
                )
                VALUES
                (
                    :media_type_id,
                    :name,
                    :description,
                    :data_type,
                    :is_required,
                    :display_order
                )
            """),
            {
                "media_type_id": media_type_id,
                "name": name,
                "description": description,
                "data_type": data_type,
                "is_required": int(is_required),
                "display_order": display_order,
            },
        )

        return int(result.lastrowid)


# ======================================================================================================================
# Default attribute customization
# ======================================================================================================================

def customize_default_media_type_attribute(
        engine: Engine,
        user_id: int,
        media_type_id: int,
        base_attribute_id: int,
        name: str | None = None,
        description: str | None = None,
        data_type: str | None = None,
        is_required: bool | None = None,
        display_order: int | None = None,
) -> int:

    with engine.begin() as connection:
        _validate_user(connection, user_id)

        media_type = _get_owned_media_type(
            connection,
            user_id,
            media_type_id,
        )

        base_media_type_id: int | None = media_type["BaseMediaTypeID"]

        if (base_media_type_id is None):
            raise ValueError(
                "Only a customized default media type can customize default attributes."
            )

        base_attribute = connection.execute(
            text("""
                SELECT
                    AttributeID,
                    Name,
                    Description,
                    DataType,
                    IsRequired,
                    DisplayOrder
                FROM MediaTypeAttributes
                WHERE AttributeID = :base_attribute_id
                  AND MediaTypeID = :base_media_type_id
                  AND IsDeleted = 0
            """),
            {
                "base_attribute_id": base_attribute_id,
                "base_media_type_id": base_media_type_id,
            },
        ).mappings().one_or_none()

        if (base_attribute is None):
            raise ValueError(
                "The selected attribute does not belong to the default media type."
            )

        existing: int | None = connection.execute(
            text("""
                SELECT AttributeID
                FROM MediaTypeAttributes
                WHERE MediaTypeID = :media_type_id
                  AND BaseAttributeID = :base_attribute_id
                  AND IsDeleted = 0
            """),
            {
                "media_type_id": media_type_id,
                "base_attribute_id": base_attribute_id,
            },
        ).scalar_one_or_none()

        if (existing is not None):
            raise ValueError(
                "This default attribute has already been customized."
            )

        attribute_name = (
            _validate_name(name)
            if name is not None
            else base_attribute["Name"]
        )

        attribute_description = (
            description
            if description is not None
            else base_attribute["Description"]
        )

        attribute_data_type = _validate_data_type(
            data_type
            if data_type is not None
            else base_attribute["DataType"]
        )

        attribute_is_required = (
            is_required
            if is_required is not None
            else bool(base_attribute["IsRequired"])
        )

        attribute_display_order = (
            display_order
            if display_order is not None
            else base_attribute["DisplayOrder"]
        )

        if (not isinstance(attribute_is_required, bool)):
            raise ValueError("is_required must be a boolean.")

        if (not isinstance(attribute_display_order, int)):
            raise ValueError("Display order must be an integer.")

        result = connection.execute(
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
                VALUES
                (
                    :media_type_id,
                    :base_attribute_id,
                    :base_attribute_name,
                    :name,
                    :description,
                    :data_type,
                    :is_required,
                    :display_order
                )
            """),
            {
                "media_type_id": media_type_id,
                "base_attribute_id": base_attribute_id,
                "base_attribute_name": base_attribute["Name"],
                "name": attribute_name,
                "description": attribute_description,
                "data_type": attribute_data_type,
                "is_required": int(attribute_is_required),
                "display_order": attribute_display_order,
            },
        )

        return int(result.lastrowid)


# ======================================================================================================================
# Updating
# ======================================================================================================================

def update_media_type_attribute(
        engine: Engine,
        user_id: int,
        attribute_id: int,
        name: str,
        description: str | None,
        data_type: str,
        is_required: bool,
        display_order: int,
) -> None:

    name = _validate_name(name)
    data_type = _validate_data_type(data_type)

    if (not isinstance(is_required, bool)):
        raise ValueError("is_required must be a boolean.")

    if (not isinstance(display_order, int)):
        raise ValueError("Display order must be an integer.")

    with engine.begin() as connection:
        _validate_user(connection, user_id)

        row = connection.execute(
            text("""
                SELECT
                    MTA.MediaTypeID,
                    MTA.IsDeleted
                FROM MediaTypeAttributes AS MTA
                JOIN MediaTypes AS MT
                    ON MT.MediaTypeID = MTA.MediaTypeID
                WHERE MTA.AttributeID = :attribute_id
                  AND MT.UserID = :user_id
            """),
            {
                "attribute_id": attribute_id,
                "user_id": user_id,
            },
        ).mappings().one_or_none()

        if (row is None):
            raise ValueError(
                "The attribute does not exist or is not owned by this user."
            )

        if (row["IsDeleted"]):
            raise ValueError("A deleted attribute cannot be updated.")

        connection.execute(
            text("""
                UPDATE MediaTypeAttributes
                SET
                    Name = :name,
                    Description = :description,
                    DataType = :data_type,
                    IsRequired = :is_required,
                    DisplayOrder = :display_order
                WHERE AttributeID = :attribute_id
            """),
            {
                "attribute_id": attribute_id,
                "name": name,
                "description": description,
                "data_type": data_type,
                "is_required": int(is_required),
                "display_order": display_order,
            },
        )


# ======================================================================================================================
# Deletion and restoration
# ======================================================================================================================

def delete_media_type_attribute(
        engine: Engine,
        user_id: int,
        attribute_id: int,
) -> None:

    with engine.begin() as connection:
        _validate_user(connection, user_id)

        result = connection.execute(
            text("""
                UPDATE MediaTypeAttributes
                SET IsDeleted = 1
                WHERE AttributeID = :attribute_id
                  AND IsDeleted = 0
                  AND MediaTypeID IN
                  (
                      SELECT MediaTypeID
                      FROM MediaTypes
                      WHERE UserID = :user_id
                  )
            """),
            {
                "attribute_id": attribute_id,
                "user_id": user_id,
            },
        )

        if (result.rowcount == 0):
            raise ValueError(
                "The active attribute does not exist or is not owned by this user."
            )


def restore_media_type_attribute(
        engine: Engine,
        user_id: int,
        attribute_id: int,
) -> None:

    with engine.begin() as connection:
        _validate_user(connection, user_id)

        result = connection.execute(
            text("""
                UPDATE MediaTypeAttributes
                SET IsDeleted = 0
                WHERE AttributeID = :attribute_id
                  AND IsDeleted = 1
                  AND MediaTypeID IN
                  (
                      SELECT MediaTypeID
                      FROM MediaTypes
                      WHERE UserID = :user_id
                        AND IsDeleted = 0
                  )
            """),
            {
                "attribute_id": attribute_id,
                "user_id": user_id,
            },
        )

        if (result.rowcount == 0):
            raise ValueError(
                "The deleted attribute does not exist or is not owned by this user."
            )


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
