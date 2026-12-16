-- ============================================================
-- MeDBia - Database Indexes
-- ============================================================

PRAGMA foreign_keys = ON;
BEGIN TRANSACTION;


-- ============================================================
-- Users
-- ============================================================

-- Usernames and email addresses remain reserved until
-- the account is permanently deleted.
CREATE UNIQUE INDEX UX_Users_Username
    ON Users (Username);

CREATE UNIQUE INDEX UX_Users_Email
    ON Users (Email);


-- ============================================================
-- MediaTypes
-- ============================================================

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
-- Media
-- ============================================================

CREATE INDEX IX_Media_MediaTypeID
    ON Media (MediaTypeID);

CREATE INDEX IX_Media_Active_Title
    ON Media (Title)
    WHERE IsDeleted = 0;


-- ============================================================
-- Creators
-- ============================================================

CREATE INDEX IX_Creators_Active_Name
    ON Creators (Name)
    WHERE IsDeleted = 0;


-- ============================================================
-- MediaCreators
-- ============================================================

CREATE INDEX IX_MediaCreators_CreatorID
    ON MediaCreators (CreatorID);


-- ============================================================
-- Genres
-- ============================================================

CREATE UNIQUE INDEX UX_Genres_Active_Name
    ON Genres (Name)
    WHERE IsDeleted = 0;


-- ============================================================
-- MediaGenres
-- ============================================================

CREATE INDEX IX_MediaGenres_GenreID
    ON MediaGenres (GenreID);


-- ============================================================
-- UserMedia
-- ============================================================

CREATE INDEX IX_UserMedia_MediaID
    ON UserMedia (MediaID);

CREATE INDEX IX_UserMedia_User_Status
    ON UserMedia (UserID, Status)
    WHERE IsDeleted = 0;

CREATE INDEX IX_UserMedia_Active_Wishlist
    ON UserMedia (UserID)
    WHERE IsWishlisted = 1
      AND IsDeleted = 0;

CREATE INDEX IX_UserMedia_Active_Archived
    ON UserMedia (UserID)
    WHERE IsArchived = 1
      AND IsDeleted = 0;


-- ============================================================
-- Collections
-- ============================================================

CREATE UNIQUE INDEX UX_Collections_User_Name
    ON Collections (UserID, Name)
    WHERE IsDeleted = 0;


-- ============================================================
-- CollectionMedia
-- ============================================================

CREATE INDEX IX_CollectionMedia_MediaID
    ON CollectionMedia (MediaID);


-- ============================================================
-- RelationshipTypes
-- ============================================================

CREATE UNIQUE INDEX UX_RelationshipTypes_Active_Name
    ON RelationshipTypes (Name)
    WHERE IsDeleted = 0;


-- ============================================================
-- MediaRelationships
-- ============================================================

CREATE INDEX IX_MediaRelationships_RelatedMediaID
    ON MediaRelationships (RelatedMediaID);

CREATE INDEX IX_MediaRelationships_RelationshipTypeID
    ON MediaRelationships (RelationshipTypeID);


-- ============================================================
-- MediaTypeAttributes
-- ============================================================

CREATE UNIQUE INDEX UX_MediaTypeAttributes_Active_Name
    ON MediaTypeAttributes (MediaTypeID, Name)
    WHERE IsDeleted = 0;


-- ============================================================
-- UserMediaAttributeValues
-- ============================================================

CREATE INDEX IX_UserMediaAttributeValues_AttributeID
    ON UserMediaAttributeValues (AttributeID);


COMMIT;
