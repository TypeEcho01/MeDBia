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
    FOREIGN KEY (MediaID)
        REFERENCES Media (MediaID)
        ON DELETE RESTRICT,
    FOREIGN KEY (CreatorID)
        REFERENCES Creators (CreatorID)
        ON DELETE RESTRICT
);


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


-- ============================================================
-- MediaGenres
-- ============================================================

CREATE TABLE MediaGenres
(
    MediaID INTEGER NOT NULL,
    GenreID INTEGER NOT NULL,
    PRIMARY KEY (MediaID, GenreID),
    FOREIGN KEY (MediaID)
        REFERENCES Media (MediaID)
        ON DELETE RESTRICT,
    FOREIGN KEY (GenreID)
        REFERENCES Genres (GenreID)
        ON DELETE RESTRICT
);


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
    FOREIGN KEY (UserID)
        REFERENCES Users (UserID)
        ON DELETE RESTRICT,
    FOREIGN KEY (MediaID)
        REFERENCES Media (MediaID)
        ON DELETE RESTRICT,
    FOREIGN KEY (MediaTypeID)
        REFERENCES MediaTypes (MediaTypeID)
        ON DELETE RESTRICT
);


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
    FOREIGN KEY (UserID)
        REFERENCES Users (UserID)
        ON DELETE RESTRICT
);


-- ============================================================
-- CollectionMedia
-- ============================================================

CREATE TABLE CollectionMedia
(
    CollectionID INTEGER NOT NULL,
    MediaID INTEGER NOT NULL,
    DisplayOrder INTEGER,
    PRIMARY KEY (CollectionID, MediaID),
    FOREIGN KEY (CollectionID)
        REFERENCES Collections (CollectionID)
        ON DELETE RESTRICT,
    FOREIGN KEY (MediaID)
        REFERENCES Media (MediaID)
        ON DELETE RESTRICT
);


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


-- ============================================================
-- MediaRelationships
-- ============================================================

CREATE TABLE MediaRelationships
(
    MediaRelationshipID INTEGER PRIMARY KEY,
    MediaID INTEGER NOT NULL,
    RelatedMediaID INTEGER NOT NULL,
    RelationshipTypeID INTEGER NOT NULL,
    CHECK (MediaID <> RelatedMediaID),
    FOREIGN KEY (MediaID)
        REFERENCES Media (MediaID)
        ON DELETE RESTRICT,
    FOREIGN KEY (RelatedMediaID)
        REFERENCES Media (MediaID)
        ON DELETE RESTRICT,
    FOREIGN KEY (RelationshipTypeID)
        REFERENCES RelationshipTypes (RelationshipTypeID)
        ON DELETE RESTRICT,
    UNIQUE (MediaID, RelatedMediaID, RelationshipTypeID)
);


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
    FOREIGN KEY (MediaTypeID)
        REFERENCES MediaTypes (MediaTypeID)
        ON DELETE RESTRICT,
    CHECK (BaseAttributeID IS NULL OR SourceAttributeID IS NULL)
);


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
        REFERENCES UserMedia (UserID, MediaID)
        ON DELETE RESTRICT,
    FOREIGN KEY (AttributeID)
        REFERENCES MediaTypeAttributes (AttributeID)
        ON DELETE RESTRICT
);


COMMIT;
