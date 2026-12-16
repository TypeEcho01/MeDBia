# services/user_service.py

from sqlalchemy import Engine, text


#  —————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

def get_default_user_id(engine: Engine) -> int:
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                INSERT OR IGNORE INTO Users
                (
                    Username,
                    Email,
                    CreatedAt
                )
                VALUES
                (
                    'Default',
                    'default@medbia.local',
                    CURRENT_TIMESTAMP
                )
                """
            )
        )

        result = connection.execute(
            text(
                """
                SELECT UserID
                FROM Users
                WHERE Username = 'Default'
                  AND IsDeleted = 0
                """
            )
        )

        user_id: int | None = result.scalar_one_or_none()

        if (user_id is None):
            raise RuntimeError("Failed to initialize the default user.")

        return user_id

#  —————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
