-- ============================================================
-- MeDBia - Database Triggers
-- ============================================================

PRAGMA foreign_keys = ON;
BEGIN TRANSACTION;


-- ============================================================
-- MediaTypes Ownership Validation
-- ============================================================

-- Prevents a media type from being reassigned to a different owner after creation.
CREATE TRIGGER TR_MediaTypes_PreventOwnerChange
BEFORE UPDATE OF UserID ON MediaTypes
FOR EACH ROW
WHEN OLD.UserID IS NOT NEW.UserID
BEGIN
    SELECT RAISE(ABORT, 'MediaTypes Trigger Error (TR_MediaTypes_PreventOwnerChange): A media type owner cannot be changed.');
END;


-- ============================================================
-- MediaTypes Lineage Validation
-- ============================================================

-- INSERT: Validates that a customized type references an active global base type and that an imported type references an eligible public type owned by another user.
CREATE TRIGGER TR_MediaTypes_ValidateLineage_Insert
BEFORE INSERT ON MediaTypes
FOR EACH ROW
WHEN
    (
        NEW.BaseMediaTypeID IS NOT NULL
        AND NOT EXISTS
        (
            SELECT 1
            FROM MediaTypes
            WHERE MediaTypeID = NEW.BaseMediaTypeID
              AND UserID IS NULL
              AND IsDeleted = 0
        )
    )
    OR
    (
        NEW.SourceMediaTypeID IS NOT NULL
        AND
        (
            NEW.UserID IS NULL
            OR NOT EXISTS
            (
                SELECT 1
                FROM MediaTypes
                WHERE MediaTypeID = NEW.SourceMediaTypeID
                  AND UserID IS NOT NULL
                  AND UserID <> NEW.UserID
                  AND IsPublic = 1
                  AND IsDeleted = 0
            )
        )
    )
BEGIN
    SELECT RAISE(ABORT, 'MediaTypes Trigger Error (TR_MediaTypes_ValidateLineage_Insert): Invalid media type lineage.');
END;


-- UPDATE: Revalidates base and source media type references whenever either lineage reference changes.
CREATE TRIGGER TR_MediaTypes_ValidateLineage_Update
BEFORE UPDATE OF BaseMediaTypeID, SourceMediaTypeID ON MediaTypes
FOR EACH ROW
WHEN
    (
        NEW.BaseMediaTypeID IS NOT NULL
        AND NOT EXISTS
        (
            SELECT 1
            FROM MediaTypes
            WHERE MediaTypeID = NEW.BaseMediaTypeID
              AND UserID IS NULL
              AND IsDeleted = 0
        )
    )
    OR
    (
        NEW.SourceMediaTypeID IS NOT NULL
        AND
        (
            NEW.UserID IS NULL
            OR NOT EXISTS
            (
                SELECT 1
                FROM MediaTypes
                WHERE MediaTypeID = NEW.SourceMediaTypeID
                  AND UserID IS NOT NULL
                  AND UserID <> NEW.UserID
                  AND IsPublic = 1
                  AND IsDeleted = 0
            )
        )
    )
BEGIN
    SELECT RAISE(ABORT, 'MediaTypes Trigger Error (TR_MediaTypes_ValidateLineage_Update): Invalid media type lineage.');
END;


-- ============================================================
-- MediaTypes Import Unlinking
-- ============================================================

-- Automatically unlinks imported media types and attributes when their source becomes private or is soft-deleted, while retaining historical attribution.
CREATE TRIGGER TR_MediaTypes_UnlinkImports_AfterVisibilityChange
AFTER UPDATE OF IsPublic, IsDeleted ON MediaTypes
FOR EACH ROW
WHEN
    (
        OLD.IsPublic = 1
        AND NEW.IsPublic = 0
    )
    OR
    (
        OLD.IsDeleted = 0
        AND NEW.IsDeleted = 1
    )
BEGIN
    -- Unlink imported attributes while their source type is identifiable.
    UPDATE MediaTypeAttributes
    SET SourceAttributeID = NULL
    WHERE SourceAttributeID IN
    (
        SELECT AttributeID
        FROM MediaTypeAttributes
        WHERE MediaTypeID = NEW.MediaTypeID
    );

    -- Unlink imported media types.
    UPDATE MediaTypes
    SET SourceMediaTypeID = NULL
    WHERE SourceMediaTypeID = NEW.MediaTypeID;
END;


-- ============================================================
-- Media Type Validation
-- ============================================================

-- INSERT: Requires new shared media to reference an active global media type.
CREATE TRIGGER TR_Media_ValidateMediaType_Insert
BEFORE INSERT ON Media
FOR EACH ROW
WHEN NOT EXISTS
(
    SELECT 1
    FROM MediaTypes
    WHERE MediaTypeID = NEW.MediaTypeID
      AND UserID IS NULL
      AND IsDeleted = 0
)
BEGIN
    SELECT RAISE
    (
        ABORT,
        'Media Trigger Error (TR_Media_ValidateMediaType_Insert): Media must reference an active global media type.'
    );
END;


-- UPDATE: Ensures a changed media type reference still points to an active global media type.
CREATE TRIGGER TR_Media_ValidateMediaType_Update
BEFORE UPDATE OF MediaTypeID ON Media
FOR EACH ROW
WHEN NOT EXISTS
(
    SELECT 1
    FROM MediaTypes
    WHERE MediaTypeID = NEW.MediaTypeID
      AND UserID IS NULL
      AND IsDeleted = 0
)
BEGIN
    SELECT RAISE
    (
        ABORT,
        'Media Trigger Error (TR_Media_ValidateMediaType_Update): Media must reference an active global media type.'
    );
END;


-- ============================================================
-- Creators Deletion Timestamp
-- ============================================================

CREATE TRIGGER TR_Creators_UpdateDeletedAt
AFTER UPDATE OF IsDeleted ON Creators
FOR EACH ROW
WHEN OLD.IsDeleted <> NEW.IsDeleted
BEGIN
    UPDATE Creators
    SET DeletedAt =
        CASE
            WHEN NEW.IsDeleted = 1 THEN CURRENT_TIMESTAMP
            ELSE NULL
        END
    WHERE CreatorID = NEW.CreatorID;
END;


-- ============================================================
-- Genres Deletion Timestamp
-- ============================================================

CREATE TRIGGER TR_Genres_UpdateDeletedAt
AFTER UPDATE OF IsDeleted ON Genres
FOR EACH ROW
WHEN OLD.IsDeleted <> NEW.IsDeleted
BEGIN
    UPDATE Genres
    SET DeletedAt =
        CASE
            WHEN NEW.IsDeleted = 1 THEN CURRENT_TIMESTAMP
            ELSE NULL
        END
    WHERE GenreID = NEW.GenreID;
END;


-- ============================================================
-- UserMedia Deletion Timestamp
-- ============================================================

-- Records when a user's media entry is soft-deleted and clears the timestamp when the entry is restored.
CREATE TRIGGER TR_UserMedia_UpdateDeletedAt
AFTER UPDATE OF IsDeleted ON UserMedia
FOR EACH ROW
WHEN OLD.IsDeleted <> NEW.IsDeleted
BEGIN
    UPDATE UserMedia
    SET DeletedAt =
        CASE
            WHEN NEW.IsDeleted = 1 THEN CURRENT_TIMESTAMP
            ELSE NULL
        END
    WHERE UserID = NEW.UserID
      AND MediaID = NEW.MediaID;
END;


-- ============================================================
-- UserMedia Validation
-- ============================================================

-- INSERT: Requires the user's selected media type to be active and either global or owned by that user.
CREATE TRIGGER TR_UserMedia_ValidateMediaType_Insert
BEFORE INSERT ON UserMedia
FOR EACH ROW
WHEN NOT EXISTS
(
    SELECT 1
    FROM MediaTypes
    WHERE (MediaTypeID = NEW.MediaTypeID)
      AND (IsDeleted = 0)
      AND (UserID IS NULL OR UserID = NEW.UserID)
)
BEGIN
    SELECT RAISE(ABORT, 'UserMedia Trigger Error (TR_UserMedia_ValidateMediaType_Insert): Media type must be active and global or owned by the user.');
END;


-- UPDATE: Revalidates that the selected media type is active and either global or owned by the user after the user or media type reference changes.
CREATE TRIGGER TR_UserMedia_ValidateMediaType_Update
BEFORE UPDATE OF UserID, MediaTypeID ON UserMedia
FOR EACH ROW
WHEN NOT EXISTS
(
    SELECT 1
    FROM MediaTypes
    WHERE (MediaTypeID = NEW.MediaTypeID)
      AND (IsDeleted = 0)
      AND (UserID IS NULL OR UserID = NEW.UserID)
)
BEGIN
    SELECT RAISE(ABORT, 'UserMedia Trigger Error (TR_UserMedia_ValidateMediaType_Update): Media type must be active and global or owned by the user.');
END;


-- ============================================================
-- Collections Deletion Timestamp
-- ============================================================

CREATE TRIGGER TR_Collections_UpdateDeletedAt
AFTER UPDATE OF IsDeleted ON Collections
FOR EACH ROW
WHEN OLD.IsDeleted <> NEW.IsDeleted
BEGIN
    UPDATE Collections
    SET DeletedAt =
        CASE
            WHEN NEW.IsDeleted = 1 THEN CURRENT_TIMESTAMP
            ELSE NULL
        END
    WHERE CollectionID = NEW.CollectionID;
END;


-- ============================================================
-- MediaTypeAttributes Ownership Validation
-- ============================================================

-- Prevents an attribute from being reassigned to a different media type after creation.
CREATE TRIGGER TR_MediaTypeAttributes_PreventMediaTypeChange
BEFORE UPDATE OF MediaTypeID ON MediaTypeAttributes
FOR EACH ROW
WHEN OLD.MediaTypeID IS NOT NEW.MediaTypeID
BEGIN
    SELECT RAISE(ABORT, 'MediaTypeAttributes Trigger Error (TR_MediaTypeAttributes_PreventMediaTypeChange): An attribute cannot be moved to another media type.');
END;


-- ============================================================
-- MediaTypeAttributes Lineage Validation
-- ============================================================

-- INSERT: Validates that a customized attribute belongs to its media type's base type, or that an imported attribute matches its source type and original attribute.
CREATE TRIGGER TR_MediaTypeAttributes_ValidateLineage_Insert
BEFORE INSERT ON MediaTypeAttributes
FOR EACH ROW
WHEN
    (
        NEW.BaseAttributeID IS NOT NULL
        AND NOT EXISTS
        (
            SELECT 1
            FROM MediaTypes AS MT
            JOIN MediaTypeAttributes AS BA
                ON BA.AttributeID = NEW.BaseAttributeID
            WHERE MT.MediaTypeID = NEW.MediaTypeID
              AND MT.BaseMediaTypeID IS NOT NULL
              AND BA.MediaTypeID = MT.BaseMediaTypeID
              AND BA.IsDeleted = 0
        )
    )
    OR
    (
        NEW.SourceAttributeID IS NOT NULL
        AND
        (
            NEW.OriginalAttributeID IS NOT NEW.SourceAttributeID
            OR NOT EXISTS
            (
                SELECT 1
                FROM MediaTypes AS MT
                JOIN MediaTypeAttributes AS SA
                    ON SA.AttributeID = NEW.SourceAttributeID
                WHERE MT.MediaTypeID = NEW.MediaTypeID
                  AND MT.SourceMediaTypeID IS NOT NULL
                  AND SA.MediaTypeID = MT.SourceMediaTypeID
                  AND SA.IsDeleted = 0
            )
        )
    )
BEGIN
    SELECT RAISE(ABORT, 'MediaTypeAttributes Trigger Error (TR_MediaTypeAttributes_ValidateLineage_Insert): Invalid attribute lineage.');
END;


-- UPDATE: Revalidates customized and imported attribute lineage whenever a lineage reference changes.
CREATE TRIGGER TR_MediaTypeAttributes_ValidateLineage_Update
BEFORE UPDATE OF
    BaseAttributeID,
    SourceAttributeID,
    OriginalAttributeID
ON MediaTypeAttributes
FOR EACH ROW
WHEN
    (
        NEW.BaseAttributeID IS NOT NULL
        AND NOT EXISTS
        (
            SELECT 1
            FROM MediaTypes AS MT
            JOIN MediaTypeAttributes AS BA
                ON BA.AttributeID = NEW.BaseAttributeID
            WHERE MT.MediaTypeID = NEW.MediaTypeID
              AND MT.BaseMediaTypeID IS NOT NULL
              AND BA.MediaTypeID = MT.BaseMediaTypeID
              AND BA.IsDeleted = 0
        )
    )
    OR
    (
        NEW.SourceAttributeID IS NOT NULL
        AND
        (
            NEW.OriginalAttributeID IS NOT NEW.SourceAttributeID
            OR NOT EXISTS
            (
                SELECT 1
                FROM MediaTypes AS MT
                JOIN MediaTypeAttributes AS SA
                    ON SA.AttributeID = NEW.SourceAttributeID
                WHERE MT.MediaTypeID = NEW.MediaTypeID
                  AND MT.SourceMediaTypeID IS NOT NULL
                  AND SA.MediaTypeID = MT.SourceMediaTypeID
                  AND SA.IsDeleted = 0
            )
        )
    )
BEGIN
    SELECT RAISE(ABORT, 'MediaTypeAttributes Trigger Error (TR_MediaTypeAttributes_ValidateLineage_Update): Invalid attribute lineage.');
END;


-- ============================================================
-- MediaTypeAttributes Historical Lineage Validation
-- ============================================================

-- Prevents populated historical lineage IDs and names from being changed, preserving their original attribution.
CREATE TRIGGER TR_MediaTypeAttributes_PreventHistoricalLineageChange
BEFORE UPDATE OF
    BaseAttributeID,
    BaseAttributeName,
    OriginalAttributeID,
    OriginalAttributeName,
    SourceUserID,
    SourceUserName
ON MediaTypeAttributes
FOR EACH ROW
WHEN
    (OLD.BaseAttributeID IS NOT NULL
        AND NEW.BaseAttributeID IS NOT OLD.BaseAttributeID)
    OR
    (OLD.BaseAttributeName IS NOT NULL
        AND NEW.BaseAttributeName IS NOT OLD.BaseAttributeName)
    OR
    (OLD.OriginalAttributeID IS NOT NULL
        AND NEW.OriginalAttributeID IS NOT OLD.OriginalAttributeID)
    OR
    (OLD.OriginalAttributeName IS NOT NULL
        AND NEW.OriginalAttributeName IS NOT OLD.OriginalAttributeName)
    OR
    (OLD.SourceUserID IS NOT NULL
        AND NEW.SourceUserID IS NOT OLD.SourceUserID)
    OR
    (OLD.SourceUserName IS NOT NULL
        AND NEW.SourceUserName IS NOT OLD.SourceUserName)
BEGIN
    SELECT RAISE(ABORT, 'MediaTypeAttributes Trigger Error (TR_MediaTypeAttributes_PreventHistoricalLineageChange): Historical attribute lineage cannot be changed.');
END;


-- ============================================================
-- MediaTypeAttributes Original Name Validation
-- ============================================================

-- INSERT: Requires an imported attribute to retain a nonempty name identifying the original source attribute.
CREATE TRIGGER TR_MediaTypeAttributes_ValidateOriginalName_Insert
BEFORE INSERT ON MediaTypeAttributes
FOR EACH ROW
WHEN
    NEW.SourceAttributeID IS NOT NULL
    AND (
        NEW.OriginalAttributeName IS NULL
        OR TRIM(NEW.OriginalAttributeName) = ''
    )
BEGIN
    SELECT RAISE(ABORT, 'MediaTypeAttributes Trigger Error (TR_MediaTypeAttributes_ValidateOriginalName_Insert): An imported attribute must have an original attribute name.');
END;


-- UPDATE: Requires an imported attribute to retain a nonempty original source attribute name when its source reference or historical name changes.
CREATE TRIGGER TR_MediaTypeAttributes_ValidateOriginalName_Update
BEFORE UPDATE OF SourceAttributeID, OriginalAttributeName
ON MediaTypeAttributes
FOR EACH ROW
WHEN
    NEW.SourceAttributeID IS NOT NULL
    AND (
        NEW.OriginalAttributeName IS NULL
        OR TRIM(NEW.OriginalAttributeName) = ''
    )
BEGIN
    SELECT RAISE(ABORT, 'MediaTypeAttributes Trigger Error (TR_MediaTypeAttributes_ValidateOriginalName_Update): An imported attribute must have an original attribute name.');
END;


-- ============================================================
-- MediaTypeAttributes Base Name Validation
-- ============================================================

-- INSERT: Requires a customized attribute to retain a nonempty name identifying its original base attribute.
CREATE TRIGGER TR_MediaTypeAttributes_ValidateBaseName_Insert
BEFORE INSERT ON MediaTypeAttributes
FOR EACH ROW
WHEN
    NEW.BaseAttributeID IS NOT NULL
    AND (
        NEW.BaseAttributeName IS NULL
        OR TRIM(NEW.BaseAttributeName) = ''
    )
BEGIN
    SELECT RAISE(ABORT, 'MediaTypeAttributes Trigger Error (TR_MediaTypeAttributes_ValidateBaseName_Insert): A customized attribute must have a base attribute name.');
END;


-- UPDATE: Requires a customized attribute to retain a nonempty base attribute name when its base reference or historical name changes.
CREATE TRIGGER TR_MediaTypeAttributes_ValidateBaseName_Update
BEFORE UPDATE OF BaseAttributeID, BaseAttributeName
ON MediaTypeAttributes
FOR EACH ROW
WHEN
    NEW.BaseAttributeID IS NOT NULL
    AND (
        NEW.BaseAttributeName IS NULL
        OR TRIM(NEW.BaseAttributeName) = ''
    )
BEGIN
    SELECT RAISE(ABORT, 'MediaTypeAttributes Trigger Error (TR_MediaTypeAttributes_ValidateBaseName_Update): A customized attribute must have a base attribute name.');
END;


-- ============================================================
-- MediaTypeAttributes Historical Pair Validation
-- ============================================================

-- INSERT: Requires each historical base or original attribute ID and its corresponding name to be populated together; historical names cannot be blank.
CREATE TRIGGER TR_MediaTypeAttributes_ValidateHistoricalPairs_Insert
BEFORE INSERT ON MediaTypeAttributes
FOR EACH ROW
WHEN
    (
        (NEW.BaseAttributeID IS NULL)
        !=
        (NEW.BaseAttributeName IS NULL)
    )
    OR
    (
        NEW.BaseAttributeName IS NOT NULL
        AND TRIM(NEW.BaseAttributeName) = ''
    )
    OR
    (
        (NEW.OriginalAttributeID IS NULL)
        !=
        (NEW.OriginalAttributeName IS NULL)
    )
    OR
    (
        NEW.OriginalAttributeName IS NOT NULL
        AND TRIM(NEW.OriginalAttributeName) = ''
    )
BEGIN
    SELECT RAISE(ABORT, 'MediaTypeAttributes Trigger Error (TR_MediaTypeAttributes_ValidateHistoricalPairs_Insert): Historical attribute IDs and names must be populated together.');
END;


-- UPDATE: Preserves the paired historical attribute ID/name fields and rejects blank historical names when those fields are changed.
CREATE TRIGGER TR_MediaTypeAttributes_ValidateHistoricalPairs_Update
BEFORE UPDATE OF
    BaseAttributeID,
    BaseAttributeName,
    OriginalAttributeID,
    OriginalAttributeName
ON MediaTypeAttributes
FOR EACH ROW
WHEN
    (
        (NEW.BaseAttributeID IS NULL)
        !=
        (NEW.BaseAttributeName IS NULL)
    )
    OR
    (
        NEW.BaseAttributeName IS NOT NULL
        AND TRIM(NEW.BaseAttributeName) = ''
    )
    OR
    (
        (NEW.OriginalAttributeID IS NULL)
        !=
        (NEW.OriginalAttributeName IS NULL)
    )
    OR
    (
        NEW.OriginalAttributeName IS NOT NULL
        AND TRIM(NEW.OriginalAttributeName) = ''
    )
BEGIN
    SELECT RAISE(ABORT, 'MediaTypeAttributes Trigger Error (TR_MediaTypeAttributes_ValidateHistoricalPairs_Update): Historical attribute IDs and names must be populated together.');
END;


-- ============================================================
-- UserMediaAttributeValues Validation
-- ============================================================

-- INSERT: Requires the attribute value to reference an active attribute belonging to the active media type selected by the user for that media item.
CREATE TRIGGER TR_UserMediaAttributeValues_Validate_Insert
BEFORE INSERT ON UserMediaAttributeValues
FOR EACH ROW
WHEN NOT EXISTS
(
    SELECT 1
    FROM UserMedia AS UM
    JOIN MediaTypeAttributes AS MTA
        ON MTA.MediaTypeID = UM.MediaTypeID
    WHERE UM.UserID = NEW.UserID
      AND UM.MediaID = NEW.MediaID
      AND UM.IsDeleted = 0
      AND MTA.AttributeID = NEW.AttributeID
      AND MTA.IsDeleted = 0
)
BEGIN
    SELECT RAISE(ABORT, 'UserMediaAttributeValues Trigger Error (TR_UserMediaAttributeValues_Validate_Insert): Attribute must belong to the active media type selected by the user.');
END;


-- UPDATE: Revalidates the user, media, and attribute references to ensure the attribute remains active and belongs to the user's selected media type.
CREATE TRIGGER TR_UserMediaAttributeValues_Validate_Update
BEFORE UPDATE OF UserID, MediaID, AttributeID ON UserMediaAttributeValues
FOR EACH ROW
WHEN NOT EXISTS
(
    SELECT 1
    FROM UserMedia AS UM
    JOIN MediaTypeAttributes AS MTA
        ON MTA.MediaTypeID = UM.MediaTypeID
    WHERE UM.UserID = NEW.UserID
      AND UM.MediaID = NEW.MediaID
      AND UM.IsDeleted = 0
      AND MTA.AttributeID = NEW.AttributeID
      AND MTA.IsDeleted = 0
)
BEGIN
    SELECT RAISE(ABORT, 'UserMediaAttributeValues Trigger Error (TR_UserMediaAttributeValues_Validate_Update): Attribute must belong to the active media type selected by the user.');
END;


COMMIT;
