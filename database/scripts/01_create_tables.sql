-- 01_create_tables.sql

-- ============================================================
-- MeDBia - Core Tables
-- ============================================================

PRAGMA foreign_keys = ON;
BEGIN TRANSACTION;


-- ============================================================
-- Users
-- ============================================================

CREATE TABLE Users
(
    UserID INTEGER PRIMARY KEY,
    Username TEXT NOT NULL,
    Email TEXT NOT NULL,
    CreatedAt TEXT,
    IsDeleted INTEGER NOT NULL DEFAULT 0
        CHECK (IsDeleted IN (0, 1))
);


-- Usernames and email addresses remain reserved until
-- the account is permanently deleted.
CREATE UNIQUE INDEX UX_Users_Username
    ON Users (Username);


CREATE UNIQUE INDEX UX_Users_Email
    ON Users (Email);


-- ============================================================
-- MediaTypes
-- ============================================================

CREATE TABLE MediaTypes
(
    MediaTypeID INTEGER PRIMARY KEY,
    UserID INTEGER,
    BaseMediaTypeID INTEGER,
    SourceMediaTypeID INTEGER,
    SourceUserID INTEGER,
    SourceUserName TEXT,
    SourceMediaTypeName TEXT,
    Name TEXT NOT NULL,
    Description TEXT,
    IsPublic INTEGER NOT NULL DEFAULT 0
        CHECK (IsPublic IN (0, 1)),
    CreatedAt TEXT,
    UpdatedAt TEXT,
    IsDeleted INTEGER NOT NULL DEFAULT 0
        CHECK (IsDeleted IN (0, 1)),
    FOREIGN KEY (UserID)
        REFERENCES Users (UserID)
        ON DELETE RESTRICT,
    FOREIGN KEY (BaseMediaTypeID)
        REFERENCES MediaTypes (MediaTypeID)
        ON DELETE RESTRICT,
    FOREIGN KEY (SourceMediaTypeID)
        REFERENCES MediaTypes (MediaTypeID)
        ON DELETE RESTRICT,
    CHECK
    (
        (
        	UserID IS NULL
            AND BaseMediaTypeID IS NULL
            AND SourceMediaTypeID IS NULL
            AND IsPublic = 0
        )
        OR
        (
        	UserID IS NOT NULL
            AND BaseMediaTypeID IS NULL
            AND SourceMediaTypeID IS NULL
        )
        OR
        (
        	UserID IS NOT NULL
            AND BaseMediaTypeID IS NOT NULL
            AND SourceMediaTypeID IS NULL
        )
        OR
        (
        	UserID IS NOT NULL
            AND BaseMediaTypeID IS NULL
            AND SourceMediaTypeID IS NOT NULL
        )
    )
);


-- Active global default names must be unique.
CREATE UNIQUE INDEX UX_MediaTypes_Global_Name
    ON MediaTypes (Name)
    WHERE UserID IS NULL
      AND IsDeleted = 0;


-- Active user-owned names must be unique per user.
CREATE UNIQUE INDEX UX_MediaTypes_User_Name
    ON MediaTypes (UserID, Name)
    WHERE UserID IS NOT NULL
      AND IsDeleted = 0;


-- A user may have only one active shadow of a default.
CREATE UNIQUE INDEX UX_MediaTypes_User_Base
    ON MediaTypes (UserID, BaseMediaTypeID)
    WHERE BaseMediaTypeID IS NOT NULL
      AND IsDeleted = 0;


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
-- Media
-- ============================================================

CREATE TABLE Media
(
    MediaID INTEGER PRIMARY KEY,
    MediaTypeID INTEGER NOT NULL,
    Title TEXT NOT NULL,
    Description TEXT,
    ReleaseDate TEXT,
    CreatedAt TEXT,
    UpdatedAt TEXT,
    IsDeleted INTEGER NOT NULL DEFAULT 0
        CHECK (IsDeleted IN (0, 1)),
    FOREIGN KEY (MediaTypeID)
        REFERENCES MediaTypes (MediaTypeID)
        ON DELETE RESTRICT
);


CREATE INDEX IX_Media_MediaTypeID
    ON Media (MediaTypeID);


CREATE INDEX IX_Media_Active_Title
    ON Media (Title)
    WHERE IsDeleted = 0;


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
-- Creators
-- ============================================================

CREATE TABLE Creators
(
    CreatorID INTEGER PRIMARY KEY,
    Name TEXT NOT NULL,
    Description TEXT,
    CreatedAt TEXT,
    UpdatedAt TEXT,
    DeletedAt TEXT,
    IsDeleted INTEGER NOT NULL DEFAULT 0
        CHECK (IsDeleted IN (0, 1))
);


CREATE INDEX IX_Creators_Active_Name
    ON Creators (Name)
    WHERE IsDeleted = 0;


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
-- MediaCreators
-- ============================================================

CREATE TABLE MediaCreators
(
    MediaID INTEGER NOT NULL,
    CreatorID INTEGER NOT NULL,
    Role TEXT NOT NULL,
    CreditOrder INTEGER,
    PRIMARY KEY (MediaID, CreatorID, Role),
    FOREIGN KEY (MediaID) REFERENCES Media (MediaID) ON DELETE RESTRICT,
    FOREIGN KEY (CreatorID) REFERENCES Creators (CreatorID) ON DELETE RESTRICT
);


CREATE INDEX IX_MediaCreators_CreatorID
    ON MediaCreators (CreatorID);


-- ============================================================
-- Genres
-- ============================================================

CREATE TABLE Genres
(
    GenreID INTEGER PRIMARY KEY,
    Name TEXT NOT NULL,
    Description TEXT,
    DeletedAt TEXT,
    IsDeleted INTEGER NOT NULL DEFAULT 0
        CHECK (IsDeleted IN (0, 1))
);


CREATE UNIQUE INDEX UX_Genres_Active_Name
    ON Genres (Name)
    WHERE IsDeleted = 0;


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
-- MediaGenres
-- ============================================================

CREATE TABLE MediaGenres
(
    MediaID INTEGER NOT NULL,
    GenreID INTEGER NOT NULL,
    PRIMARY KEY (MediaID, GenreID),
    FOREIGN KEY (MediaID) REFERENCES Media (MediaID) ON DELETE RESTRICT,
    FOREIGN KEY (GenreID) REFERENCES Genres (GenreID) ON DELETE RESTRICT
);


CREATE INDEX IX_MediaGenres_GenreID
    ON MediaGenres (GenreID);


-- ============================================================
-- UserMedia
-- ============================================================

CREATE TABLE UserMedia
(
    UserID INTEGER NOT NULL,
    MediaID INTEGER NOT NULL,
    MediaTypeID INTEGER NOT NULL,
    Status TEXT NOT NULL
        CHECK (Status IN ('Planned', 'In Progress', 'Completed', 'On Hold', 'Dropped')),
    Rating REAL,
    Notes TEXT,
    IsFavorite INTEGER NOT NULL DEFAULT 0
        CHECK (IsFavorite IN (0, 1)),
    IsWishlisted INTEGER NOT NULL DEFAULT 0
        CHECK (IsWishlisted IN (0, 1)),
    DateAdded TEXT,
    DateStarted TEXT,
    DateFinished TEXT,
    
    IsDeleted INTEGER NOT NULL DEFAULT 0
        CHECK (IsDeleted IN (0, 1)),
    DeletedAt TEXT,
    IsArchived INTEGER NOT NULL DEFAULT 0
        CHECK (IsArchived IN (0, 1)),
    PRIMARY KEY (UserID, MediaID),
    FOREIGN KEY (UserID) REFERENCES Users (UserID) ON DELETE RESTRICT,
    FOREIGN KEY (MediaID) REFERENCES Media (MediaID) ON DELETE RESTRICT,
    FOREIGN KEY (MediaTypeID) REFERENCES MediaTypes (MediaTypeID) ON DELETE RESTRICT
);


CREATE INDEX IX_UserMedia_MediaID
    ON UserMedia (MediaID);


CREATE INDEX IX_UserMedia_User_Status
    ON UserMedia (UserID, Status)
    WHERE (IsDeleted = 0);


CREATE INDEX IX_UserMedia_Active_Wishlist
    ON UserMedia (UserID)
    WHERE ((IsWishlisted = 1) AND (IsDeleted = 0));


CREATE INDEX IX_UserMedia_Active_Archived
    ON UserMedia (UserID)
    WHERE ((IsArchived = 1) AND (IsDeleted = 0));


-- ============================================================
-- UserMedia Deletion Timestamp
-- ============================================================

-- Records when a user's media entry is soft-deleted and clears
-- the timestamp when the entry is restored.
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
-- Collections
-- ============================================================

CREATE TABLE Collections
(
    CollectionID INTEGER PRIMARY KEY,
    UserID INTEGER NOT NULL,
    Name TEXT NOT NULL,
    Description TEXT,
    CreatedAt TEXT,
    UpdatedAt TEXT,
    DeletedAt TEXT,
    IsDeleted INTEGER NOT NULL DEFAULT 0
        CHECK (IsDeleted IN (0, 1)),
    FOREIGN KEY (UserID) REFERENCES Users (UserID) ON DELETE RESTRICT
);


CREATE UNIQUE INDEX UX_Collections_User_Name
    ON Collections (UserID, Name)
    WHERE (IsDeleted = 0);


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
-- CollectionMedia
-- ============================================================

CREATE TABLE CollectionMedia
(
    CollectionID INTEGER NOT NULL,
    MediaID INTEGER NOT NULL,
    DisplayOrder INTEGER,
    PRIMARY KEY (CollectionID, MediaID),
    FOREIGN KEY (CollectionID) REFERENCES Collections (CollectionID) ON DELETE RESTRICT,
    FOREIGN KEY (MediaID) REFERENCES Media (MediaID) ON DELETE RESTRICT
);


CREATE INDEX IX_CollectionMedia_MediaID
    ON CollectionMedia (MediaID);


-- ============================================================
-- RelationshipTypes
-- ============================================================

CREATE TABLE RelationshipTypes
(
    RelationshipTypeID INTEGER PRIMARY KEY,
    Name TEXT NOT NULL,
    Description TEXT,
    IsDeleted INTEGER NOT NULL DEFAULT 0
        CHECK (IsDeleted IN (0, 1))
);
CREATE UNIQUE INDEX UX_RelationshipTypes_Active_Name
    ON RelationshipTypes (Name)
    WHERE IsDeleted = 0;


-- ============================================================
-- MediaRelationships
-- ============================================================

CREATE TABLE MediaRelationships
(
    MediaRelationshipID INTEGER PRIMARY KEY,
    MediaID INTEGER NOT NULL,
    RelatedMediaID INTEGER NOT NULL,
    RelationshipTypeID INTEGER NOT NULL,
    CHECK (MediaID <> RelatedMediaID), -- prevents a media item from relating to itself
    FOREIGN KEY (MediaID) REFERENCES Media (MediaID) ON DELETE RESTRICT,
    FOREIGN KEY (RelatedMediaID) REFERENCES Media (MediaID) ON DELETE RESTRICT,
    FOREIGN KEY (RelationshipTypeID) REFERENCES RelationshipTypes (RelationshipTypeID) ON DELETE RESTRICT,
    UNIQUE (MediaID, RelatedMediaID, RelationshipTypeID)
);
CREATE INDEX IX_MediaRelationships_RelatedMediaID
    ON MediaRelationships (RelatedMediaID);
CREATE INDEX IX_MediaRelationships_RelationshipTypeID
    ON MediaRelationships (RelationshipTypeID);


-- ============================================================
-- MediaTypeAttributes
-- ============================================================

CREATE TABLE MediaTypeAttributes
(
    AttributeID INTEGER PRIMARY KEY,
    MediaTypeID INTEGER NOT NULL,
    BaseAttributeID INTEGER,
    BaseAttributeName TEXT,
    SourceAttributeID INTEGER,
    OriginalAttributeID INTEGER,
    OriginalAttributeName TEXT,
    SourceUserID INTEGER,
    SourceUserName TEXT,
    Name TEXT NOT NULL,
    Description TEXT,
    DataType TEXT NOT NULL
        CHECK (DataType IN ('TEXT', 'INTEGER', 'REAL', 'BOOLEAN', 'DATE', 'URL')),
    IsRequired INTEGER NOT NULL DEFAULT 0
        CHECK (IsRequired IN (0, 1)),
    DisplayOrder INTEGER NOT NULL DEFAULT 0,
    IsDeleted INTEGER NOT NULL DEFAULT 0
        CHECK (IsDeleted IN (0, 1)),
    FOREIGN KEY (MediaTypeID) REFERENCES MediaTypes (MediaTypeID) ON DELETE RESTRICT,
    CHECK (BaseAttributeID IS NULL OR SourceAttributeID IS NULL)
);

CREATE UNIQUE INDEX UX_MediaTypeAttributes_Active_Name
    ON MediaTypeAttributes (MediaTypeID, Name)
    WHERE IsDeleted = 0;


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
-- UserMediaAttributeValues
-- ============================================================

CREATE TABLE UserMediaAttributeValues
(
    UserID INTEGER NOT NULL,
    MediaID INTEGER NOT NULL,
    AttributeID INTEGER NOT NULL,
    Value TEXT,
    PRIMARY KEY (UserID, MediaID, AttributeID),
    FOREIGN KEY (UserID, MediaID)
        REFERENCES UserMedia (UserID, MediaID) ON DELETE RESTRICT,
    FOREIGN KEY (AttributeID)
        REFERENCES MediaTypeAttributes (AttributeID) ON DELETE RESTRICT
);
CREATE INDEX IX_UserMediaAttributeValues_AttributeID
    ON UserMediaAttributeValues (AttributeID);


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
