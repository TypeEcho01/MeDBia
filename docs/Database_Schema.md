# MeDBia — Database Schema Specification

**Document:** `Database_Schema.md`  
**Project:** MeDBia  
**Database:** SQLite  
**Status:** Current schema specification  
**Version:** 2.1

---

## 1. Purpose and Scope

MeDBia is a personal media catalog and collection manager. It allows users to catalog video games, books, movies,
television shows, podcasts, and other media; associate creators and genres with personal media entries; track progress;
and organize media into collections.

The database supports:

- A shared media catalog and personal media libraries.
- Global and user-owned media types.
- Customized copies of global media types.
- Imported media types, creators, and genres.
- Personal ratings, statuses, notes, and progress tracking.
- Personal collections and media relationships.
- Custom media-type attributes and personal attribute values.
- Soft deletion, source unlinking, and controlled permanent cleanup.

### 1.1 Technology

| Component | Technology |
|---|---|
| Application language | Python |
| GUI | PySide6 |
| Database | SQLite |
| Database access | SQLAlchemy Core |
| Database inspection | DBeaver Community |

The database layer remains independent of the GUI.

### 1.2 Scope boundaries

The schema includes fields and database behavior that support importing records from other users. Complete automatic
synchronization, conflict resolution, and field-level synchronization remain application-level functionality.

The current application operates as a single-user application using the `Default` user. The database schema retains its
multi-user design.

---

## 2. Database Design Principles

### 2.1 Shared catalog and personal catalog

`Media` stores shared information about a media item, including its title, description, release date, and original media
type.

`UserMedia` connects a user to a shared media item and stores that user's personal information:

- Selected media type
- Status
- Rating
- Notes
- Favorite and wishlist flags
- Progress dates
- Archive state
- Deletion state

This separation allows multiple users to reference the same shared media record while maintaining independent personal
information.

### 2.2 User-owned classification data

Creators and genres can be global defaults or user-owned records.

- A global record has `UserID IS NULL`.
- A user-owned record has a non-NULL `UserID`.
- Users can associate global records and records they own with their personal media entries.
- Users cannot directly associate another user's record with their personal media entry.
- Public user-owned records can be imported as independent copies.

Creator and genre associations belong to `UserMedia`, not directly to shared `Media`. This allows different users to
maintain different creator and genre associations for the same shared media item.

### 2.3 Relational design

Separate tables represent entities and many-to-many relationships. Relational data is not stored as lists or arrays
inside individual columns.

### 2.4 Soft deletion

Soft deletion uses an `IsDeleted` flag and, where applicable, a `DeletedAt` timestamp.

Soft deletion hides records from normal application views while preserving references and dependent information.
Permanent deletion is a separate operation that must account for dependent records.

### 2.5 Database integrity

The schema uses:

- Primary keys
- Foreign keys
- Unique constraints and indexes
- CHECK constraints
- Triggers

Foreign-key enforcement must be enabled on every SQLite connection:

```sql
PRAGMA foreign_keys = ON;
```

The schema generally uses `ON DELETE RESTRICT` to prevent accidental destructive deletion. Dependent records should be
handled explicitly.

---

## 3. Table Overview

The database contains **14 tables**.

| Group | Tables |
|---|---|
| Core | `Users`, `MediaTypes`, `Media` |
| Personal catalog | `UserMedia`, `UserMediaAttributeValues` |
| Creators | `Creators`, `UserMediaCreators` |
| Genres | `Genres`, `UserMediaGenres` |
| Collections | `Collections`, `CollectionMedia` |
| Relationships | `RelationshipTypes`, `MediaRelationships` |
| Custom attributes | `MediaTypeAttributes` |

### 3.1 Table purposes

| Table | Purpose |
|---|---|
| `Users` | Stores application users. |
| `MediaTypes` | Stores global and user-owned media types, including customized and imported types. |
| `Media` | Stores shared media catalog records. |
| `UserMedia` | Connects users to shared media and stores personal tracking information. |
| `Creators` | Stores global and user-owned creators, including import provenance and synchronization-related fields. |
| `UserMediaCreators` | Associates creators with personal media entries, including role and credit order. |
| `Genres` | Stores global and user-owned genres, including import provenance and synchronization-related fields. |
| `UserMediaGenres` | Associates genres with personal media entries. |
| `Collections` | Stores collections owned by users. |
| `CollectionMedia` | Associates shared media items with collections. |
| `RelationshipTypes` | Defines categories of relationships between media items. |
| `MediaRelationships` | Connects related shared media items. |
| `MediaTypeAttributes` | Defines custom attributes belonging to media types. |
| `UserMediaAttributeValues` | Stores attribute values for individual users' media entries. |

### 3.2 Personal associations versus collections

`UserMediaCreators` and `UserMediaGenres` describe the creators and genres associated with a particular user's personal
media entry.

`CollectionMedia` instead connects shared media records to collections. A collection membership does not automatically
create a `UserMedia` entry.

---

# 4. Core Tables

## 4.1 Users

Stores application users.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `UserID` | INTEGER | PRIMARY KEY | Unique user identifier |
| `Username` | TEXT | NOT NULL | Username |
| `Email` | TEXT | NOT NULL | Email address |
| `CreatedAt` | TEXT | NULL | Account creation timestamp |
| `IsDeleted` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Soft-deletion flag |

### Rules

- Usernames are unique through `UX_Users_Username`.
- Email addresses are unique through `UX_Users_Email`.
- Soft deletion does not release a username or email address.
- Permanent deletion releases those unique values.
- Authentication information is outside the current database scope.

## 4.2 MediaTypes

Defines global media classifications and user-owned media types.

Examples include Video Game, Book, Movie, Television Show, Podcast, Song, Music Album, Video, Music Video, and
Audiobook.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `MediaTypeID` | INTEGER | PRIMARY KEY | Unique media type identifier |
| `UserID` | INTEGER | NULL, FK → Users | Owner; NULL identifies a global type |
| `BaseMediaTypeID` | INTEGER | NULL, self-FK | Global type being customized |
| `SourceMediaTypeID` | INTEGER | NULL, self-FK | Live link to imported source |
| `SourceUserID` | INTEGER | NULL | Historical source owner identifier |
| `SourceUserName` | TEXT | NULL | Historical source username |
| `SourceMediaTypeName` | TEXT | NULL | Historical source media type name |
| `Name` | TEXT | NOT NULL | Media type name |
| `Description` | TEXT | NULL | Description |
| `IsPublic` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Whether other users may discover and import the type |
| `CreatedAt` | TEXT | NULL | Creation timestamp |
| `UpdatedAt` | TEXT | NULL | Last modification timestamp |
| `IsDeleted` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Soft-deletion flag |

### Type origins

A media type represents one of four origins.

**Global type**

- `UserID` is NULL.
- `BaseMediaTypeID` and `SourceMediaTypeID` are NULL.
- `IsPublic` is 0.

**Standalone user type**

- `UserID` identifies the owner.
- Both lineage IDs are NULL.

**Customized global type**

- `UserID` identifies the owner.
- `BaseMediaTypeID` references the global type being customized.
- `SourceMediaTypeID` is NULL.

**Imported type**

- `UserID` identifies the importing user.
- `SourceMediaTypeID` references the imported source while it remains available.
- `BaseMediaTypeID` is NULL.
- Historical source identity and names are stored separately.

The table CHECK constraint restricts the permitted combinations. Triggers validate media type lineage and source
availability.

### Customization

Customizing a global type creates a separate user-owned record. It does not modify the global record.

A user may have only one active customization of a particular global type. The `UX_MediaTypes_User_Base` unique index
enforces this.

### Public and private types

- Private types are available only to their owners.
- Public user-owned types may be discovered and imported.
- Users import a separate record rather than directly selecting another user's type.
- Imported records are independently owned and editable.

When a source type becomes private or is soft-deleted, the unlinking trigger clears the live `SourceMediaTypeID`
reference. Historical source information remains.

### Historical import metadata

`SourceUserID`, `SourceUserName`, and `SourceMediaTypeName` preserve source information from import time.

These fields are historical snapshots, not live references to the current source user's username or media type name. The
live source link may be cleared when the source becomes unavailable.

### Uniqueness

- Active global media type names are unique.
- Active user-owned media type names are unique per user.
- A user can have only one active customization of a given global type.

## 4.3 Media

Stores shared media catalog records.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `MediaID` | INTEGER | PRIMARY KEY | Unique media identifier |
| `MediaTypeID` | INTEGER | NOT NULL, FK → MediaTypes | Original global media type |
| `Title` | TEXT | NOT NULL | Media title |
| `Description` | TEXT | NULL | Description or summary |
| `ReleaseDate` | TEXT | NULL | Original release date |
| `CreatedAt` | TEXT | NULL | Creation timestamp |
| `UpdatedAt` | TEXT | NULL | Last modification timestamp |
| `IsDeleted` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Soft-deletion flag |

### Rules

- `Media.MediaTypeID` references a media type.
- Shared media records are not duplicated for each user.
- Titles are not globally unique.
- User-specific information belongs in `UserMedia`.

Soft-deleting shared media hides it from the normal shared catalog. Existing personal entries remain stored.

---

# 5. Personal Catalog Tables

## 5.1 UserMedia

Connects users to shared media and stores personal tracking information.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `UserID` | INTEGER | NOT NULL, part of PK, FK → Users | Owner |
| `MediaID` | INTEGER | NOT NULL, part of PK, FK → Media | Shared media item |
| `MediaTypeID` | INTEGER | NOT NULL, FK → MediaTypes | Media type selected by the user |
| `Status` | TEXT | NOT NULL, CHECK | Personal status |
| `Rating` | REAL | NULL | Personal rating |
| `Notes` | TEXT | NULL | Personal notes |
| `IsFavorite` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Favorite flag |
| `IsWishlisted` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Wishlist flag |
| `DateAdded` | TEXT | NULL | Date added to personal catalog |
| `DateStarted` | TEXT | NULL | Date started |
| `DateFinished` | TEXT | NULL | Date finished |
| `IsDeleted` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Soft-deletion flag |
| `DeletedAt` | TEXT | NULL | Soft-deletion timestamp |
| `IsArchived` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Archive flag |

**Primary key:** `(UserID, MediaID)`

### Status values

The database permits:

- `Planned`
- `In Progress`
- `Completed`
- `On Hold`
- `Dropped`

### Personal media type selection

A user's selected media type may be global or owned by that user. It cannot directly reference another user's media
type.

### Personal information

- Ratings and notes belong to the user.
- Favorite and wishlist flags are independent of status.
- A user may wishlist an item without setting its status to Planned.
- Personal attribute values are stored in `UserMediaAttributeValues`.

### Archiving

Archiving is independent of deletion.

- `IsArchived = 1` marks the entry as archived.
- `IsArchived = 0` returns it to the normal active Library state.
- Archiving affects only the user's personal entry.
- An archived entry can also be soft-deleted.
- Restoring a deleted entry preserves its archive state.

### Soft deletion

When `IsDeleted` changes, a trigger updates `DeletedAt`:

- Setting `IsDeleted` to 1 records the deletion timestamp.
- Restoring the entry clears `DeletedAt`.

## 5.2 UserMediaAttributeValues

Stores custom attribute values for a user's personal media entry.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `UserID` | INTEGER | NOT NULL, part of PK | User |
| `MediaID` | INTEGER | NOT NULL, part of PK | Media item |
| `AttributeID` | INTEGER | NOT NULL, part of PK, FK → MediaTypeAttributes | Attribute |
| `Value` | TEXT | NULL | Stored attribute value |

**Primary key:** `(UserID, MediaID, AttributeID)`

**Composite foreign key:** `(UserID, MediaID)` references `UserMedia(UserID, MediaID)`.

### Rules

- Attribute values belong to a particular user's media entry.
- Each value references a media type attribute.
- A trigger validates that the attribute belongs to the media type currently selected by the user's active `UserMedia`
  entry.
- Values are stored as TEXT. The associated attribute's `DataType` determines how the application interprets and
  validates the value.

---

# 6. Creator Tables

## 6.1 Creators

Stores global and user-owned creator records.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `CreatorID` | INTEGER | PRIMARY KEY | Unique creator identifier |
| `UserID` | INTEGER | NULL, FK → Users | Owner; NULL identifies a global creator |
| `SourceCreatorID` | INTEGER | NULL, self-FK | Live link to imported source creator |
| `SourceUserID` | INTEGER | NULL | Historical source owner identifier |
| `SourceUserName` | TEXT | NULL | Historical source username |
| `SourceCreatorName` | TEXT | NULL | Historical source creator name |
| `Name` | TEXT | NOT NULL | Creator name |
| `Description` | TEXT | NULL | Description |
| `IsPublic` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Whether other users may discover and import the creator |
| `IsSyncEnabled` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Whether synchronization is enabled for this imported copy |
| `SyncedName` | TEXT | NULL | Name snapshot from the last successful synchronization |
| `SyncedDescription` | TEXT | NULL | Description snapshot from the last successful synchronization |
| `CreatedAt` | TEXT | NULL | Creation timestamp |
| `UpdatedAt` | TEXT | NULL | Last modification timestamp |
| `LastSyncedAt` | TEXT | NULL | Last synchronization timestamp |
| `DeletedAt` | TEXT | NULL | Soft-deletion timestamp |
| `IsDeleted` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Soft-deletion flag |

### Ownership and visibility

- A global creator has `UserID IS NULL`.
- A user-owned creator has a non-NULL `UserID`.
- Global creators cannot be public or imported from another creator.
- User-owned creators may be public or private.
- Users may associate global creators or their own creators with personal media entries.
- Public creators may be imported as independent user-owned copies.

### Import provenance

Imported creators retain source identifiers and historical source attribution.

The source validation triggers require a linked source to be active, public, and owned by another user.

When a source becomes private or is soft-deleted, the unlinking trigger:

- Clears `SourceCreatorID` on dependent imports.
- Sets `IsSyncEnabled` to 0.
- Preserves historical source information.

### Synchronization fields

`IsSyncEnabled`, `SyncedName`, `SyncedDescription`, and `LastSyncedAt` provide metadata for a synchronization workflow.

These fields do not, by themselves, implement a complete synchronization service. Application logic must define how
source changes are applied and how local edits are protected.

### Uniqueness

- Active global creator names are unique.
- Active user-owned creator names are unique per user.
- Active imports of the same source creator are restricted by the corresponding unique index.

## 6.2 UserMediaCreators

Connects creators to a user's personal media entry.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `UserID` | INTEGER | NOT NULL, part of PK | User |
| `MediaID` | INTEGER | NOT NULL, part of PK | Media item |
| `CreatorID` | INTEGER | NOT NULL, part of PK, FK → Creators | Creator |
| `Role` | TEXT | NOT NULL, part of PK | Creator's role |
| `CreditOrder` | INTEGER | NULL | Optional display order |

**Primary key:** `(UserID, MediaID, CreatorID, Role)`

**Composite foreign key:** `(UserID, MediaID)` references `UserMedia(UserID, MediaID)`.

### Rules

- A personal media entry can have multiple creators.
- A creator can be associated with multiple personal media entries.
- The same creator may have multiple roles for one entry.
- Roles are free-form text.
- `CreditOrder` controls presentation order when supplied.
- The creator must be active and either global or owned by the same user.
- The associated `UserMedia` entry must be active.

Examples of roles include Author, Director, Developer, Publisher, Composer, and Original Creator.

---

# 7. Genre Tables

## 7.1 Genres

Stores global and user-owned genres.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `GenreID` | INTEGER | PRIMARY KEY | Unique genre identifier |
| `UserID` | INTEGER | NULL, FK → Users | Owner; NULL identifies a global genre |
| `SourceGenreID` | INTEGER | NULL, self-FK | Live link to imported source genre |
| `SourceUserID` | INTEGER | NULL | Historical source owner identifier |
| `SourceUserName` | TEXT | NULL | Historical source username |
| `SourceGenreName` | TEXT | NULL | Historical source genre name |
| `Name` | TEXT | NOT NULL | Genre name |
| `Description` | TEXT | NULL | Description |
| `IsPublic` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Whether other users may import the genre |
| `IsSyncEnabled` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Whether synchronization is enabled for this imported copy |
| `SyncedName` | TEXT | NULL | Name snapshot from the last successful synchronization |
| `SyncedDescription` | TEXT | NULL | Description snapshot from the last successful synchronization |
| `CreatedAt` | TEXT | NULL | Creation timestamp |
| `UpdatedAt` | TEXT | NULL | Last modification timestamp |
| `LastSyncedAt` | TEXT | NULL | Last synchronization timestamp |
| `DeletedAt` | TEXT | NULL | Soft-deletion timestamp |
| `IsDeleted` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Soft-deletion flag |

### Ownership and visibility

- Global genres have `UserID IS NULL`.
- User-created genres have a non-NULL `UserID`.
- User-owned genres may be public or private.
- Users may associate global genres or their own genres with personal media entries.
- Public genres may be imported as independent copies.
- Another user's genre is not directly attached to a personal media entry.

### Import provenance and unlinking

Imported genres retain source IDs and historical source attribution.

The source validation triggers require a linked source to be active, public, and owned by another user.

When a source becomes private or is soft-deleted, the unlinking trigger clears `SourceGenreID` and disables
synchronization on dependent imports. Historical source information remains.

### Synchronization fields

The synchronization-related fields provide metadata for a future application-level synchronization workflow. They do not
constitute a complete synchronization service.

### Uniqueness

- Active global genre names are unique.
- Active user-owned genre names are unique per user.
- Active imports of the same source genre are restricted by the corresponding unique index.

## 7.2 UserMediaGenres

Connects genres to a user's personal media entry.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `UserID` | INTEGER | NOT NULL, part of PK | User |
| `MediaID` | INTEGER | NOT NULL, part of PK | Media item |
| `GenreID` | INTEGER | NOT NULL, part of PK, FK → Genres | Genre |

**Primary key:** `(UserID, MediaID, GenreID)`

**Composite foreign key:** `(UserID, MediaID)` references `UserMedia(UserID, MediaID)`.

### Rules

- A personal media entry may have multiple genres.
- A genre may be associated with multiple personal media entries.
- The genre must be active and either global or owned by the same user.
- The associated `UserMedia` entry must be active.

---

# 8. Custom Attribute Tables

## 8.1 MediaTypeAttributes

Defines attributes belonging to media types.

Examples include Platform, Developer, Publisher, Multiplayer, Page Count, ISBN, Runtime, and Language.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `AttributeID` | INTEGER | PRIMARY KEY | Unique attribute identifier |
| `MediaTypeID` | INTEGER | NOT NULL, FK → MediaTypes | Owning media type |
| `BaseAttributeID` | INTEGER | NULL | Attribute being customized from a base type |
| `BaseAttributeName` | TEXT | NULL | Historical base attribute name |
| `SourceAttributeID` | INTEGER | NULL | Live link to imported source attribute |
| `OriginalAttributeID` | INTEGER | NULL | Historical original attribute identifier |
| `OriginalAttributeName` | TEXT | NULL | Historical original attribute name |
| `SourceUserID` | INTEGER | NULL | Historical source owner identifier |
| `SourceUserName` | TEXT | NULL | Historical source username |
| `Name` | TEXT | NOT NULL | Attribute name |
| `Description` | TEXT | NULL | Attribute description |
| `DataType` | TEXT | NOT NULL, CHECK | Value data type |
| `IsRequired` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Whether a value is required |
| `DisplayOrder` | INTEGER | NOT NULL, DEFAULT 0 | Display ordering |
| `IsDeleted` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Soft-deletion flag |

### Supported data types

- `TEXT`
- `INTEGER`
- `REAL`
- `BOOLEAN`
- `DATE`
- `URL`

### Attribute lineage

An attribute may be:

- An original attribute defined for a media type.
- A customized attribute based on an attribute from a global base media type.
- An imported attribute copied from a source media type.

`BaseAttributeID` and `BaseAttributeName` identify the customized base attribute.

`SourceAttributeID` identifies a live imported source attribute.

`OriginalAttributeID` and `OriginalAttributeName` preserve historical original-attribute information.

The table CHECK constraint prevents an attribute from simultaneously having both a base attribute reference and a live
source attribute reference.

### Historical information

Historical IDs and names are retained separately from live source links.

Triggers validate attribute lineage and historical information. An imported attribute must retain an original attribute
name, a customized attribute must retain a base attribute name, and historical ID/name pairs must remain consistent.

When a source media type becomes private or is soft-deleted, the media-type unlinking trigger clears matching
`SourceAttributeID` references. Historical attribution remains.

### Rules

- Every attribute belongs to exactly one media type.
- Active attribute names are unique within their media type.
- Attributes can be copied when a media type is customized or imported.
- Copied attributes receive new IDs.
- Users can independently edit their copied attributes.
- Attribute values are stored separately for each user's media entry.
- Soft-deleting an attribute does not automatically delete existing values.

---

# 9. Collection Tables

## 9.1 Collections

Stores personal collections owned by users.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `CollectionID` | INTEGER | PRIMARY KEY | Unique collection identifier |
| `UserID` | INTEGER | NOT NULL, FK → Users | Owner |
| `Name` | TEXT | NOT NULL | Collection name |
| `Description` | TEXT | NULL | Description |
| `CreatedAt` | TEXT | NULL | Creation timestamp |
| `UpdatedAt` | TEXT | NULL | Last modification timestamp |
| `DeletedAt` | TEXT | NULL | Soft-deletion timestamp |
| `IsDeleted` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Soft-deletion flag |

### Rules

- Collections belong to individual users.
- Collections are private in the current design.
- Active collection names are unique per user.
- Different users may use the same collection name.
- Soft-deleting a collection preserves its memberships.
- A trigger maintains `DeletedAt` when `IsDeleted` changes.

## 9.2 CollectionMedia

Connects media items to collections.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `CollectionID` | INTEGER | NOT NULL, part of PK, FK → Collections | Collection |
| `MediaID` | INTEGER | NOT NULL, part of PK, FK → Media | Shared media item |
| `DisplayOrder` | INTEGER | NULL | Optional ordering |

**Primary key:** `(CollectionID, MediaID)`

Removing a membership deletes only the association. It does not delete the media item.

---

# 10. Media Relationship Tables

## 10.1 RelationshipTypes

Defines available relationship categories.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `RelationshipTypeID` | INTEGER | PRIMARY KEY | Unique relationship type identifier |
| `Name` | TEXT | NOT NULL | Relationship name |
| `Description` | TEXT | NULL | Explanation |
| `IsDeleted` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Soft-deletion flag |

Examples include Sequel, Prequel, Remake, Remaster, Adaptation, Spin-off, Part of Series, Track On, and Cover Of.

Active relationship type names are unique.

## 10.2 MediaRelationships

Connects related shared media items.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `MediaRelationshipID` | INTEGER | PRIMARY KEY | Unique relationship identifier |
| `MediaID` | INTEGER | NOT NULL, FK → Media | Source media |
| `RelatedMediaID` | INTEGER | NOT NULL, FK → Media | Target media |
| `RelationshipTypeID` | INTEGER | NOT NULL, FK → RelationshipTypes | Relationship type |

### Rules

- Relationships are directional.
- A media item cannot relate to itself.
- The same pair may have multiple relationship types.
- Duplicate relationships of the same type and direction are prohibited.
- Cycles are allowed in the general relationship graph.
- Application traversal should track visited media IDs to avoid repeatedly processing the same items.

The table has a unique constraint on `(MediaID, RelatedMediaID, RelationshipTypeID)` and a CHECK constraint preventing
self-relationships.

---

# 11. Cross-Table Integrity Rules

The database uses triggers for rules that cannot be expressed adequately through ordinary table constraints.

### 11.1 Media type lineage

- A customized type must reference an appropriate global base type.
- An imported type must reference an appropriate user-owned source type.
- Historical source information is stored separately from live source references.
- A source becoming private or soft-deleted unlinks dependent imports.
- Historical source information remains after unlinking.

### 11.2 Shared media type restriction

Shared `Media` records reference media types through `MediaTypeID`. The application and database integrity rules must
preserve the distinction between shared media types and user-owned media type customizations.

### 11.3 Personal media type ownership

`UserMedia.MediaTypeID` must reference an active global media type or a type owned by that user. Triggers validate the
applicable ownership restrictions.

### 11.4 Attribute ownership and lineage

- An attribute belongs to one media type.
- An attribute cannot be moved to another media type after creation.
- Base and source attributes must belong to the appropriate parent media types.
- Historical lineage information must remain consistent.
- Imported and customized attributes retain their respective historical names.

### 11.5 Attribute value validity

A newly inserted or updated attribute value must reference an active attribute belonging to the media type selected by
the user's active `UserMedia` entry.

Existing values are not automatically deleted when the selected media type changes.

### 11.6 Creator and genre ownership

A creator or genre association must reference an active global record or a record owned by the same user. Its
`UserMedia` parent entry must also be active.

### 11.7 Creator and genre imports

A linked imported creator or genre must reference an active, public record owned by another user.

When a source becomes private or is soft-deleted, dependent imports are unlinked and synchronization is disabled while
historical source attribution is retained.

### 11.8 Ownership immutability

Triggers prevent changing the owner of existing media types, creators, and genres.

---

# 12. Soft Deletion and Permanent Cleanup

## 12.1 General behavior

Soft deletion hides a record from normal application queries while preserving its references.

Where a table has a `DeletedAt` field, its trigger or application logic maintains the timestamp when the deletion state
changes.

Normal application queries must explicitly filter out deleted records.

## 12.2 Tables with soft deletion

- `Users`
- `MediaTypes`
- `Media`
- `UserMedia`
- `Collections`
- `Creators`
- `Genres`
- `RelationshipTypes`
- `MediaTypeAttributes`

Junction tables generally do not need `IsDeleted`. Removing an association can delete its junction row without deleting
either associated entity.

## 12.3 Permanent deletion

Permanent deletion is allowed only after dependent records have been addressed.

Foreign-key restrictions prevent deleting referenced records accidentally. The application should perform cleanup
explicitly and in a safe order.

## 12.4 Special behavior

**Shared media**

- Soft deletion hides the shared record.
- Personal entries and their personal data remain stored.

**User media entries**

- Soft deletion hides the user's entry.
- `DeletedAt` records when it was deleted.
- Restoring the entry clears `DeletedAt`.
- Archive state is independent and is preserved.

**Media types**

- Soft deletion prevents normal use of the type.
- Existing entries and attributes remain until explicitly reassigned or cleaned up.
- A source becoming private or deleted unlinks dependent imports.

**Creators and genres**

- Soft deletion hides the source record.
- Existing imported copies are unlinked from the source.
- Historical attribution is preserved.
- Dependent user associations remain unless explicitly removed.

**Attributes**

- Soft deletion hides the attribute from normal use.
- Existing values remain stored.

**Collections**

- Soft deletion hides the collection.
- Memberships remain until explicitly removed or the collection is permanently deleted.

**Users**

- Account cleanup must explicitly address the user's personal records and owned data before permanent deletion.

---

# 13. Indexes

Indexes are defined separately in `02_create_indexes.sql`.

They support lookup performance and enforce uniqueness rules.

The index definitions include:

- Unique username and email indexes.
- Unique active global and user-owned media type names.
- Unique active customized media types per user and base type.
- Unique active creator and genre names according to ownership.
- Unique active imported creator and genre source relationships.
- Unique active collection names per user.
- Unique active relationship type names.
- Unique active media type attribute names within each media type.
- Lookup indexes for media types, creators, genres, personal media, collections, relationships, and attribute values.

The SQL index file is authoritative for exact index names, expressions, and filtering conditions.

---

# 14. Triggers

Triggers are defined separately in `03_create_triggers.sql`.

They enforce rules that require checking related records or maintaining dependent information.

The current trigger set covers:

- Media type ownership and lineage validation.
- Media type source unlinking.
- Creator and genre ownership immutability.
- Creator and genre source validation and unlinking.
- Creator and genre soft-deletion timestamps.
- Personal media soft-deletion timestamps.
- Personal media type ownership validation.
- Collection soft-deletion timestamps.
- Media type attribute ownership and lineage validation.
- Historical attribute metadata consistency.
- Personal attribute value validation.
- Creator and genre association validation.

The SQL trigger file is authoritative for the exact conditions and error behavior.

---

# 15. Default Seed Data

Default records are inserted by `04_seed_defaults.sql`.

The seed script uses existence checks to avoid inserting duplicate active defaults when it is executed again.

## 15.1 Global media types

The seed script creates 10 global media types:

1. Video Game
2. Book
3. Movie
4. Television Show
5. Podcast
6. Song
7. Music Album
8. Video
9. Music Video
10. Audiobook

Global media types have `UserID IS NULL` and are not public user-owned records.

## 15.2 Relationship types

The seed script creates 14 global relationship types:

1. Sequel
2. Prequel
3. Remake
4. Remaster
5. Adaptation
6. Spin-off
7. Part of Series
8. Track On
9. Alternate Version Of
10. Cover Of
11. Sampled From
12. Remix Of
13. Part Of Compilation
14. Live Version Of

## 15.3 Global genres

The seed script creates 57 global genres across general media, video games, books, music, and podcasts.

Genres are global defaults and do not have user ownership columns in the current schema.

## 15.4 Default media type attributes

The seed script creates 41 optional attributes across the 10 global media types.

All default attributes have `IsRequired = 0`. Their `DisplayOrder` determines their presentation order.

| Media type | Attributes in display order |
|---|---|
| Video Game | Platform, Developer, Publisher, Engine, Multiplayer |
| Book | ISBN, Page Count, Publisher, Language, Edition |
| Movie | Runtime, Content Rating, Studio, Original Language |
| Television Show | Season Count, Episode Count, Network, Streaming Service |
| Podcast | Episode Count, Publisher, Language, Release Schedule |
| Song | ISRC, Duration, Record Label, Language |
| Music Album | Record Label, Track Count, Duration, Album Type |
| Video | Duration, Resolution, Platform |
| Music Video | Duration, Record Label, Resolution |
| Audiobook | ISBN, Narrator, Publisher, Duration, Language |

The data types are selected according to the attribute:

- Text-based attributes use `TEXT`.
- Counts and durations use `INTEGER`.
- Multiplayer uses `BOOLEAN`.

All default attributes are optional, allowing users to leave them blank.

## 15.5 Creators

No default creator records are inserted by the current seed script.

---

# 16. SQL Setup and File Organization

The database setup scripts are separated by responsibility.

| File | Responsibility |
|---|---|
| `01_create_tables.sql` | Creates the 14 database tables. |
| `02_create_indexes.sql` | Creates indexes and uniqueness rules. |
| `03_create_triggers.sql` | Creates database triggers. |
| `04_seed_defaults.sql` | Inserts global default records and media type attributes. |
| `migrations/` | Contains scripts for upgrading existing databases. |

### 16.1 New database setup

Execute the setup files in this order, against the same database:

1. `01_create_tables.sql`
2. `02_create_indexes.sql`
3. `03_create_triggers.sql`
4. `04_seed_defaults.sql`

Foreign-key enforcement must be enabled.

### 16.2 Existing databases

Existing databases must use the appropriate migration scripts rather than rerunning the table creation scripts.

Always make a separate backup before applying a migration.

After a migration, verify referential integrity:

```sql
PRAGMA foreign_key_check;
```

The query should return no rows.

---

# 17. Application-Level Design Notes

The database schema supports multiple users even though the current application uses only the `Default` user.

The application is responsible for:

- Obtaining or creating the `Default` user during startup.
- Passing the active `UserID` to database operations.
- Keeping user-specific queries scoped to that user.
- Filtering soft-deleted records from normal views.
- Interpreting and validating custom attribute values according to their data types.
- Managing synchronization behavior for imported creators, genres, media types, and attributes.
- Performing explicit cleanup before permanent deletion.

The schema provides the relational structure and integrity constraints for these operations. It does not imply that
every application-level workflow is already implemented.

---

# 18. Schema Maintenance

This document describes the current database schema and its intended behavior.

When the schema changes:

1. Update the corresponding SQL setup or migration scripts.
2. Update this specification to match the actual table definitions and constraints.
3. Update the entity-relationship diagram.
4. Update the README and setup instructions if the execution process changes.
5. Test table constraints, indexes, triggers, and foreign-key integrity.
6. Verify that existing application functionality continues to work.

The SQL files are authoritative for the exact database definitions. This document explains their structure, purpose, and
intended behavior.

---

**End of Database Schema Specification**
