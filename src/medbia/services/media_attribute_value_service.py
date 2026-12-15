# services/media_attribute_value_service.py

from datetime import date
from math import isfinite
from typing import TypedDict
from urllib.parse import urlparse

from sqlalchemy import Engine, text


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

# ============================================================
# Types
# ============================================================

class MediaAttributeValueRecord(TypedDict):
    attribute_id: int
    name: str
    description: str | None
    data_type: str
    is_required: bool
    display_order: int
    value: str | None


# ============================================================
# Validation
# ============================================================

def _validate_value(data_type: str, value) -> str | None:
    if (value is None):
        return None

    if (data_type == "TEXT"):
        if (not isinstance(value, str)):
            raise ValueError("TEXT attributes require a string value.")

        return value

    if (data_type == "INTEGER"):
        if (isinstance(value, bool) or not isinstance(value, int)):
            raise ValueError("INTEGER attributes require an integer value.")

        return str(value)

    if (data_type == "REAL"):
        if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
        ):
            raise ValueError("REAL attributes require a numeric value.")

        if (not isfinite(value)):
            raise ValueError("REAL attributes must contain a finite number.")

        return str(value)

    if (data_type == "BOOLEAN"):
        if (not isinstance(value, bool)):
            raise ValueError("BOOLEAN attributes require a boolean value.")

        return "1" if value else "0"

    if (data_type == "DATE"):
        if (isinstance(value, date)):
            return value.isoformat()

        if (not isinstance(value, str)):
            raise ValueError("DATE attributes require a date or ISO date string.")

        try:
            parsed_date = date.fromisoformat(value)
        except ValueError as error:
            raise ValueError(
                "DATE attributes must use the YYYY-MM-DD format."
            ) from error

        if (parsed_date.isoformat() != value):
            raise ValueError(
                "DATE attributes must use the YYYY-MM-DD format."
            )

        return value

    if (data_type == "URL"):
        if (not isinstance(value, str)):
            raise ValueError("URL attributes require a string value.")

        parsed_url = urlparse(value)

        if (
                parsed_url.scheme not in ("http", "https")
                or not parsed_url.netloc
                or any(character.isspace() for character in value)
        ):
            raise ValueError("URL attributes require a valid HTTP or HTTPS URL.")

        return value

    raise ValueError(f"Unsupported attribute data type: {data_type}.")


def parse_media_attribute_value(
        data_type: str,
        value,
) -> str | int | float | bool | None:
    if (value is None or value == ""):
        return None

    if (data_type == "INTEGER"):
        try:
            value = int(value)
        except (ValueError, TypeError) as error:
            raise ValueError(
                "Please enter a valid whole number."
            ) from error

    elif (data_type == "REAL"):
        try:
            value = float(value)
        except (ValueError, TypeError) as error:
            raise ValueError(
                "Please enter a valid number."
            ) from error

    _validate_value(data_type, value)

    return value


def _validate_user_media(
        connection,
        user_id: int,
        media_id: int,
) -> int:
    row = connection.execute(
        text("""
            SELECT MediaTypeID
            FROM UserMedia
            WHERE UserID = :user_id
              AND MediaID = :media_id
              AND IsDeleted = 0
        """),
        {
            "user_id": user_id,
            "media_id": media_id,
        },
    ).mappings().one_or_none()

    if (row is None):
        raise ValueError(
            "The user's active media entry could not be found."
        )

    return row["MediaTypeID"]


def _get_active_attribute(
        connection,
        media_type_id: int,
        attribute_id: int,
):
    row = connection.execute(
        text("""
            SELECT
                AttributeID,
                MediaTypeID,
                Name,
                Description,
                DataType,
                IsRequired,
                DisplayOrder
            FROM MediaTypeAttributes
            WHERE AttributeID = :attribute_id
              AND MediaTypeID = :media_type_id
              AND IsDeleted = 0
        """),
        {
            "attribute_id": attribute_id,
            "media_type_id": media_type_id,
        },
    ).mappings().one_or_none()

    if (row is None):
        raise ValueError(
            "The attribute does not belong to the user's active media type."
        )

    return row


# ============================================================
# Retrieval
# ============================================================

def get_media_attribute_values(
        engine: Engine,
        user_id: int,
        media_id: int,
) -> list[MediaAttributeValueRecord]:
    with engine.connect() as connection:
        media_type_id = _validate_user_media(
            connection,
            user_id,
            media_id,
        )

        rows = connection.execute(
            text("""
                SELECT
                    MTA.AttributeID,
                    MTA.Name,
                    MTA.Description,
                    MTA.DataType,
                    MTA.IsRequired,
                    MTA.DisplayOrder,
                    UMAV.Value
                FROM MediaTypeAttributes AS MTA
                LEFT JOIN UserMediaAttributeValues AS UMAV
                    ON UMAV.AttributeID = MTA.AttributeID
                   AND UMAV.UserID = :user_id
                   AND UMAV.MediaID = :media_id
                WHERE MTA.MediaTypeID = :media_type_id
                  AND MTA.IsDeleted = 0
                ORDER BY
                    MTA.DisplayOrder,
                    MTA.Name COLLATE NOCASE,
                    MTA.AttributeID
            """),
            {
                "user_id": user_id,
                "media_id": media_id,
                "media_type_id": media_type_id,
            },
        ).mappings().all()

        return [
            {
                "attribute_id": row["AttributeID"],
                "name": row["Name"],
                "description": row["Description"],
                "data_type": row["DataType"],
                "is_required": bool(row["IsRequired"]),
                "display_order": row["DisplayOrder"],
                "value": row["Value"],
            }
            for row in rows
        ]


def get_media_attribute_value(
        engine: Engine,
        user_id: int,
        media_id: int,
        attribute_id: int,
) -> str | None:
    with engine.connect() as connection:
        media_type_id = _validate_user_media(
            connection,
            user_id,
            media_id,
        )

        _get_active_attribute(
            connection,
            media_type_id,
            attribute_id,
        )

        return connection.execute(
            text("""
                SELECT Value
                FROM UserMediaAttributeValues
                WHERE UserID = :user_id
                  AND MediaID = :media_id
                  AND AttributeID = :attribute_id
            """),
            {
                "user_id": user_id,
                "media_id": media_id,
                "attribute_id": attribute_id,
            },
        ).scalar_one_or_none()


# ============================================================
# Creation and updating
# ============================================================

def set_media_attribute_value(
        engine: Engine,
        user_id: int,
        media_id: int,
        attribute_id: int,
        value,
) -> None:
    with engine.begin() as connection:
        media_type_id = _validate_user_media(
            connection,
            user_id,
            media_id,
        )

        attribute = _get_active_attribute(
            connection,
            media_type_id,
            attribute_id,
        )

        validated_value = _validate_value(
            attribute["DataType"],
            value,
        )

        if (
                attribute["IsRequired"]
                and (
                    validated_value is None
                    or (
                        isinstance(validated_value, str)
                        and not validated_value.strip()
                    )
                )
        ):
            raise ValueError(
                f"The required attribute '{attribute['Name']}' cannot be empty."
            )

        connection.execute(
            text("""
                INSERT INTO UserMediaAttributeValues
                (
                    UserID,
                    MediaID,
                    AttributeID,
                    Value
                )
                VALUES
                (
                    :user_id,
                    :media_id,
                    :attribute_id,
                    :value
                )
                ON CONFLICT (UserID, MediaID, AttributeID)
                DO UPDATE SET Value = excluded.Value
            """),
            {
                "user_id": user_id,
                "media_id": media_id,
                "attribute_id": attribute_id,
                "value": validated_value,
            },
        )


# ============================================================
# Deletion
# ============================================================

def delete_media_attribute_value(
        engine: Engine,
        user_id: int,
        media_id: int,
        attribute_id: int,
) -> None:
    with engine.begin() as connection:
        _validate_user_media(
            connection,
            user_id,
            media_id,
        )

        connection.execute(
            text("""
                DELETE FROM UserMediaAttributeValues
                WHERE UserID = :user_id
                  AND MediaID = :media_id
                  AND AttributeID = :attribute_id
            """),
            {
                "user_id": user_id,
                "media_id": media_id,
                "attribute_id": attribute_id,
            },
        )


# ============================================================
# Required attribute validation
# ============================================================

def get_missing_required_media_attributes(
        engine: Engine,
        user_id: int,
        media_id: int,
) -> list[str]:
    with engine.connect() as connection:
        media_type_id = _validate_user_media(
            connection,
            user_id,
            media_id,
        )

        rows = connection.execute(
            text("""
                SELECT
                    MTA.Name
                FROM MediaTypeAttributes AS MTA
                LEFT JOIN UserMediaAttributeValues AS UMAV
                    ON UMAV.AttributeID = MTA.AttributeID
                   AND UMAV.UserID = :user_id
                   AND UMAV.MediaID = :media_id
                WHERE MTA.MediaTypeID = :media_type_id
                  AND MTA.IsDeleted = 0
                  AND MTA.IsRequired = 1
                  AND (
                      UMAV.Value IS NULL
                      OR TRIM(UMAV.Value) = ''
                  )
                ORDER BY
                    MTA.DisplayOrder,
                    MTA.Name COLLATE NOCASE
            """),
            {
                "user_id": user_id,
                "media_id": media_id,
                "media_type_id": media_type_id,
            },
        ).mappings().all()

        return [
            row["Name"]
            for row in rows
        ]


def validate_required_media_attributes(
        engine: Engine,
        user_id: int,
        media_id: int,
) -> None:
    missing_attributes = get_missing_required_media_attributes(
        engine,
        user_id,
        media_id,
    )

    if (missing_attributes):
        missing_names = ", ".join(missing_attributes)

        raise ValueError(
            f"Required attributes are missing: {missing_names}."
        )


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
