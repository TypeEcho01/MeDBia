# MeDBia — Database Schema Specification

**Document:** `Database_Schema.md`  
**Project:** MeDBia  
**Database:** SQLite  
**Status:** Initial schema specification  
**Version:** 1.0

---

## 1. Purpose and Scope

MeDBia is a personal media catalog and collection manager. It allows users to catalog media such as video games, books, films, television shows, and podcasts; associate creators and genres with media; track personal progress; and organize media into collections.

The database must support:

- A shared media catalog accessible to all users.
- Personal catalogs that reference shared media.
- Global default media types.
- User-created custom media types and attributes.
- Public and private custom media types.
- Independent copies of imported media types.
- Personal ratings, statuses, notes, and progress tracking.
- Personal collections.
- Relationships between media items.
- Soft deletion and safe permanent cleanup.
- Future extensibility without overcomplicating the initial implementation.

### 1.1 Initial technology

| Component | Technology |
|---|---|
| Application language | Python |
| GUI | PySide6 |
| Database | SQLite |
| Database access | SQLAlchemy Core |
| Database design and inspection | DBeaver Community |

The database layer must remain independent of the GUI.

### 1.2 Scope boundaries

The initial implementation will focus on the core catalog, personal tracking, custom media types, and database integrity.

The following are explicitly deferred:

- Automatic synchronization of imported media types.
- Synchronization conflict resolution.
- Claiming ownership of imported media types.
- Shared collections.
- User-defined global genres.
- Advanced authentication and account management.

The schema should leave room for future development without implementing these features prematurely.

---

## 2. Database Design Principles

### 2.1 Shared catalog and personal catalog separation

Media information is shared globally. Personal information belongs to individual users.

The `Media` table stores shared information, such as title, description, release date, and global media type.

The `UserMedia` table stores an individual's relationship with a media item, including their selected media type, status, rating, notes, and personal dates.

This separation prevents multiple users from having to create duplicate shared media records.

### 2.2 Relational design

Use separate tables for entities and many-to-many relationships.

For example, creators and media items are connected through `MediaCreators`, rather than storing multiple creator names in a single column.

Do not store lists or arrays of relational data in individual columns.

### 2.3 Soft deletion

Entity records should generally use an `IsDeleted` flag rather than being immediately removed.

Soft deletion:
- Hides the record from normal application views.
- Preserves references and dependent information.
- Allows restoration while the record still exists.
- Prevents accidental loss of information.

Permanent deletion is a separate cleanup operation.

### 2.4 Database integrity

Use:
- Primary keys.
- Foreign keys.
- Unique constraints and indexes.
- `CHECK` constraints.
- Triggers when a rule cannot be expressed through ordinary constraints.

Enable SQLite foreign-key enforcement on every database connection using `PRAGMA foreign_keys = ON`.

Prefer explicit deletion and cleanup logic over destructive cascading behavior.

---

## 3. Table Overview

The initial database consists of the following table groups.

| Group | Tables |
|---|---|
| Core | `Users`, `MediaTypes`, `Media` |
| Creators | `Creators`, `MediaCreators` |
| Genres | `Genres`, `MediaGenres` |
| Personal catalog | `UserMedia`, `UserMediaAttributeValues` |
| Collections | `Collections`, `CollectionMedia` |
| Relationships | `RelationshipTypes`, `MediaRelationships` |
| Custom attributes | `MediaTypeAttributes` |

There are **14 initial tables**.

## 3.1 Entity-Relationship Diagram

The following diagram provides a visual overview of the database
tables and their relationships.

The source diagram is maintained in
`docs/diagrams/Database_ERD.mmd`, with a rendered version available
in `docs/diagrams/Database_ERD.svg`.

## 3.2 Table Purposes and Relationships

Each table has a specific responsibility within the database. Some tables represent independent entities, while others connect entities or store information belonging to a particular user.

| Table | Purpose and Relationships |
|---|---|
| `Users` | Stores application users. Users own personal catalog entries, collections, and custom media types. |
| `MediaTypes` | Defines global media classifications and user-owned custom types. A media type can classify shared media or be selected independently by a user. |
| `Media` | Stores shared media catalog records. A media item can be associated with creators, genres, personal catalog entries, collections, and other media items. |
| `Creators` | Stores people and organizations associated with media. Creators are connected to media through `MediaCreators`. |
| `MediaCreators` | Connects media items to creators and records each creator's role. This supports the many-to-many relationship between media and creators. |
| `Genres` | Stores globally available genres that can be assigned to media items. |
| `MediaGenres` | Connects media items to genres, supporting a many-to-many relationship. |
| `UserMedia` | Connects an individual user to a shared media item and stores that user's personal tracking information, such as status, rating, notes, and selected media type. Each user can have one personal entry per media item. |
| `UserMediaAttributeValues` | Stores values for custom attributes belonging to a user's selected media type. Each value belongs to a specific user's personal media entry and an attribute definition. |
| `Collections` | Stores collections created and owned by individual users. A collection groups media items but does not represent the user's personal tracking status for those items. |
| `CollectionMedia` | Connects media items to collections, supporting the many-to-many relationship between collections and media. |
| `RelationshipTypes` | Defines categories of relationships between media items, such as sequels, prequels, and adaptations. |
| `MediaRelationships` | Connects related media items using a defined relationship type. Relationships are directional and can form cycles. |
| `MediaTypeAttributes` | Defines custom attributes belonging to media types. These definitions determine what additional information users can record for their personal media entries. |

### Personal Entries and Collections

`UserMedia` and `Collections` both relate to `Users`, but serve different purposes.

`UserMedia` represents a user's personal relationship with an individual media item. It stores information such as progress, status, rating, and notes.

`Collections` represents a user-created grouping of media items. A collection can contain multiple media items through `CollectionMedia`, and a media item can belong to multiple collections.

A media item does not need to belong to a collection to appear in a user's personal catalog. Similarly, adding a media item to a collection does not automatically create a `UserMedia` entry.

---

# 4. Core Tables

## 4.1 Users

Stores application users.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `UserID` | INTEGER | PRIMARY KEY | Unique user identifier |
| `Username` | TEXT | NOT NULL, UNIQUE | Username |
| `Email` | TEXT | NOT NULL, UNIQUE | Email address |
| `CreatedAt` | TEXT | NULL | Account creation timestamp |
| `IsDeleted` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Soft-deletion flag |

### Rules

- Usernames and email addresses are globally unique.
- Soft-deleting an account does not release its username or email address.
- A permanently deleted account releases those identifiers.
- Authentication information is outside the initial schema.

## 4.2 MediaTypes

Defines media classifications, including global defaults and user-created custom types.

Examples of global defaults:
- Video Game
- Book
- Film
- Television Show
- Podcast

Users can create custom types or customize an existing default.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `MediaTypeID` | INTEGER | PRIMARY KEY | Unique media type identifier |
| `UserID` | INTEGER | NULL, FK → Users | Owner; NULL indicates a global default |
| `BaseMediaTypeID` | INTEGER | NULL, FK → MediaTypes | Global default being customized |
| `SourceMediaTypeID` | INTEGER | NULL, FK → MediaTypes | Original type from which this was imported; active source link |
| `SourceUserID` | INTEGER | NULL | Historical original creator identifier |
| `SourceUserName` | TEXT | NULL | Historical creator name snapshot |
| `SourceMediaTypeName` | TEXT | NULL | Historical original type name snapshot |
| `Name` | TEXT | NOT NULL | Type name |
| `Description` | TEXT | NULL | Type description |
| `IsPublic` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Whether other users can discover it |
| `CreatedAt` | TEXT | NULL | Creation timestamp |
| `UpdatedAt` | TEXT | NULL | Last modification timestamp |
| `IsDeleted` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Soft-deletion flag |

### Type origins

A media type must represent exactly one of these origins:

**Global default**
- `UserID` is NULL.
- `BaseMediaTypeID` is NULL.
- `SourceMediaTypeID` is NULL.
- `IsPublic` must be 0.

**New custom type**
- `UserID` identifies its owner.
- `BaseMediaTypeID` is NULL.
- `SourceMediaTypeID` is NULL.

**Customized default**
- `UserID` identifies its owner.
- `BaseMediaTypeID` references the global default being customized.
- `SourceMediaTypeID` is NULL.

**Imported type**
- `UserID` identifies the importing user.
- `BaseMediaTypeID` is NULL.
- `SourceMediaTypeID` identifies the original while the source link remains active.
- Historical source attribution is preserved independently of that link.

The schema must enforce valid combinations of these fields.

### Customization and shadowing

When a user customizes a global default, the result is an ordinary user-owned custom type.

It is not a special override type.

- The customized type takes precedence over its global default for that user.
- Other users continue using the global default unless they have their own customized copy.
- A user may have only one active customized copy of a particular default.
- Deleting the customized copy restores the global default as that user's available choice.

### Public and private types

- Private types are visible only to their owner.
- Public types can be discovered and imported by other users.
- Other users cannot directly reference another user's type.
- Importing creates an independent copy owned by the importing user.
- Imported copies can be modified independently.

Making a public type private or soft-deleting it removes its availability as a source for future imports and unlinks existing imports from the source.

Deleting the source has the same unlinking effect.

Existing imported copies remain usable and retain their historical creator attribution.

### Import independence

Imported copies must not depend on the continued existence or visibility of their original source.

When an imported type is unlinked:
- Its `SourceMediaTypeID` is set to NULL.
- Historical creator and source-name information is retained.
- Its own definition and attributes remain intact.
- It can no longer receive future source updates.
- After unlinking, the imported type remains an independent
  user-owned type with its historical import attribution intact.

The historical source identifiers must not be cascading foreign keys.

### Uniqueness

- Global default names are unique among active global types.
- User-owned type names are unique among active types belonging to the same user.
- A user may have only one active shadow of a given global default.

Use separate partial unique indexes where necessary because SQLite treats NULL values specially in unique indexes.

## 4.3 Media

Stores shared media catalog records.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `MediaID` | INTEGER | PRIMARY KEY | Unique media identifier |
| `MediaTypeID` | INTEGER | NOT NULL, FK → MediaTypes | Global default media type |
| `Title` | TEXT | NOT NULL | Media title |
| `Description` | TEXT | NULL | Description or summary |
| `ReleaseDate` | TEXT | NULL | Original release date |
| `CreatedAt` | TEXT | NULL | Record creation timestamp |
| `UpdatedAt` | TEXT | NULL | Last modification timestamp |
| `IsDeleted` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Soft-deletion flag |

### Rules

- `Media.MediaTypeID` must reference a global default media type, not a user-owned custom type.
- Titles are not globally unique.
- Multiple records may share a title.
- Shared metadata is not duplicated for each user.

When a media record is soft-deleted:
- It disappears from the normal shared catalog.
- Existing personal catalog entries remain.
- Users retain their ratings, notes, progress, and personal attribute values.
- Personal catalog views can indicate that the shared media item is unavailable.

---

# 5. Creator Tables

## 5.1 Creators

Stores people and organizations associated with media.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `CreatorID` | INTEGER | PRIMARY KEY | Unique creator identifier |
| `Name` | TEXT | NOT NULL | Creator name |
| `Description` | TEXT | NULL | Optional description |
| `CreatedAt` | TEXT | NULL | Creation timestamp |
| `UpdatedAt` | TEXT | NULL | Last modification timestamp |
| `IsDeleted` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Soft-deletion flag |

### Rules

- People and organizations share this table.
- Creator names are not unique.
- Additional structured information can be added later.

## 5.2 MediaCreators

Connects creators to media items.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `MediaID` | INTEGER | NOT NULL, FK → Media | Media item |
| `CreatorID` | INTEGER | NOT NULL, FK → Creators | Creator |
| `Role` | TEXT | NOT NULL | Creator's role |
| `CreditOrder` | INTEGER | NULL | Optional display order |

**Primary key:** `(MediaID, CreatorID, Role)`

### Rules

- A media item can have multiple creators.
- A creator can be associated with multiple media items.
- The same creator can have multiple roles for the same media item.
- Roles are free-form text.

Examples:
- Author
- Director
- Developer
- Publisher
- Composer
- Original Creator

`CreditOrder` controls presentation order when provided.

---

# 6. Genre Tables

## 6.1 Genres

Stores globally available genres.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `GenreID` | INTEGER | PRIMARY KEY | Unique genre identifier |
| `Name` | TEXT | NOT NULL | Genre name |
| `Description` | TEXT | NULL | Optional description |
| `IsDeleted` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Soft-deletion flag |

### Rules

- Genres are global.
- Users cannot create custom genres in the initial implementation.
- Active genre names must be unique.
- Soft-deleted genre names may be reused.

## 6.2 MediaGenres

Connects media items to genres.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `MediaID` | INTEGER | NOT NULL, FK → Media | Media item |
| `GenreID` | INTEGER | NOT NULL, FK → Genres | Genre |

**Primary key:** `(MediaID, GenreID)`

A media item can have multiple genres, and each genre can apply to multiple media items.

---

# 7. Personal Catalog Tables

## 7.1 UserMedia

Connects users to media items and stores personal tracking information.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `UserID` | INTEGER | NOT NULL, FK → Users | Owner |
| `MediaID` | INTEGER | NOT NULL, FK → Media | Shared media item |
| `MediaTypeID` | INTEGER | NOT NULL, FK → MediaTypes | User's selected media type |
| `Status` | TEXT | NOT NULL, CHECK | Personal status |
| `Rating` | REAL | NULL | Personal rating |
| `Notes` | TEXT | NULL | Personal notes |
| `IsFavorite` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Favorite flag |
| `IsWishlisted` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Wishlist flag |
| `DateAdded` | TEXT | NULL | Date added to personal catalog |
| `DateStarted` | TEXT | NULL | Date started |
| `DateFinished` | TEXT | NULL | Date finished |
| `IsDeleted` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Soft-deletion flag |
| `DeletedAt` | TEXT | NULL | Timestamp when the personal entry was soft-deleted |
| `IsArchived` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Archive flag, independent of soft deletion |

**Primary key:** `(UserID, MediaID)`

### Status values

Initially supported statuses:

- Planned
- In Progress
- Completed
- On Hold
- Dropped

The database should enforce these values through a `CHECK` constraint.

### Personal media type selection

`UserMedia.MediaTypeID` may reference:

1. A global default media type.
2. A custom media type owned by the same user.

It must never reference another user's custom type directly.

Public types must be imported before they can be selected.

The user's selected media type is independent of the shared
media item's global media type.

This allows different users to classify the same shared media
item differently without modifying the shared catalog record.

Personal attribute values are associated with the user's
selected media type, not necessarily the shared media item's
global media type.

### Personal information

- Ratings and notes are private to the user.
- Favorite and wishlist flags are independent of status.
- A user can wishlist an item without marking it as Planned.
- Progress information is stored through custom attribute values rather than media-specific columns.

### Archiving

Archiving is a separate state from soft deletion. Setting `IsArchived` to `1` hides the personal entry from the normal Library view and makes it available in the user's Archives view. Setting it back to `0` restores the entry to the normal Library view.

Archiving affects only the user's `UserMedia` entry. It does not modify the shared `Media` record or another user's entry.

`IsArchived` and `IsDeleted` are independent flags. An archived entry can subsequently be soft-deleted. Restoring that entry from Recently Deleted clears its deletion state but preserves its archive state.

### Soft deletion

Soft-deleting a personal entry hides it from normal personal catalog views and records the deletion timestamp in `DeletedAt`.

It does not delete the shared media record or other users' entries. Soft deletion is independent of archiving.

## 7.2 UserMediaAttributeValues

Stores personal values for custom media type attributes.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `UserID` | INTEGER | NOT NULL | User |
| `MediaID` | INTEGER | NOT NULL | Media item |
| `AttributeID` | INTEGER | NOT NULL, FK → MediaTypeAttributes | Attribute definition |
| `Value` | TEXT | NULL | Stored value |

**Primary key:** `(UserID, MediaID, AttributeID)`

**Foreign key:** `(UserID, MediaID)` references `UserMedia(UserID, MediaID)`.

### Rules

- Attribute values are personal.
- One user cannot see another user's attribute values.
- Values are stored as TEXT initially.
- The application's data layer validates values according to the attribute's declared data type.
- Existing values are retained when a user changes their selected media type.
- Values for inactive attributes are not shown in the normal interface.
- If the user switches back to the previous type, the old values become visible again.

When writing a new value, the application must ensure that the attribute belongs to the media type currently selected for that user's entry.

A database trigger can enforce this rule for inserts and updates to attribute values.

Changing `UserMedia.MediaTypeID` must not automatically delete or invalidate previously stored values.

---

# 8. Custom Attribute Tables

## 8.1 MediaTypeAttributes

Defines attributes belonging to media types.

Examples:

**Video Game**
- Platform
- Developer
- Publisher
- Multiplayer
- Engine

**Board Game**
- Player Count
- Minimum Age
- Play Time

**Book**
- Page Count
- ISBN
- Language

| Column | Type | Constraints | Description |
|---|---|---|---|
| `AttributeID` | INTEGER | PRIMARY KEY | Unique attribute identifier |
| `MediaTypeID` | INTEGER | NOT NULL, FK → MediaTypes | Owning media type |
| `BaseAttributeID` | INTEGER | NULL | Default attribute being customized |
| `BaseAttributeName` | TEXT | NULL | Historical name of the customized base attribute |
| `SourceAttributeID` | INTEGER | NULL | Original imported attribute |
| `SourceUserID` | INTEGER | NULL | Historical original creator identifier |
| `SourceUserName` | TEXT | NULL | Historical original creator name snapshot |
| `OriginalAttributeID` | INTEGER | NULL | Historical identifier of the original attribute |
| `OriginalAttributeName` | TEXT | NULL | Historical name of the original attribute
| `Name` | TEXT | NOT NULL | Attribute name |
| `Description` | TEXT | NULL | Attribute description |
| `DataType` | TEXT | NOT NULL, CHECK | Value data type |
| `IsRequired` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Whether a value is required |
| `DisplayOrder` | INTEGER | NOT NULL, DEFAULT 0 | Display ordering |
| `IsDeleted` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Soft-deletion flag |

### Supported data types

Initially:

- TEXT
- INTEGER
- REAL
- BOOLEAN
- DATE
- URL

The application validates values according to these definitions.

### Rules

- Every attribute belongs to exactly one media type.
- Active attribute names must be unique within their media type.
- Attributes are copied when a media type is imported.
- Copied attributes receive new IDs.
- Users can independently edit their copied attributes.
- Private media types and their attributes remain private.
- Imported attribute definitions retain historical source attribution where available.
- Attribute values are not deleted merely because an attribute definition is soft-deleted.

---

# 9. Collection Tables

## 9.1 Collections

Stores user-created personal collections.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `CollectionID` | INTEGER | PRIMARY KEY | Unique collection identifier |
| `UserID` | INTEGER | NOT NULL, FK → Users | Owner |
| `Name` | TEXT | NOT NULL | Collection name |
| `Description` | TEXT | NULL | Optional description |
| `CreatedAt` | TEXT | NULL | Creation timestamp |
| `UpdatedAt` | TEXT | NULL | Last modification timestamp |
| `IsDeleted` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Soft-deletion flag |

### Rules

- Collections belong to individual users.
- Collections are private in the initial implementation.
- Active collection names must be unique per user.
- Different users can have collections with identical names.
- Soft-deleting a collection preserves its memberships.

## 9.2 CollectionMedia

Connects media items to collections.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `CollectionID` | INTEGER | NOT NULL, FK → Collections | Collection |
| `MediaID` | INTEGER | NOT NULL, FK → Media | Media item |
| `DisplayOrder` | INTEGER | NULL | Optional ordering |

**Primary key:** `(CollectionID, MediaID)`

### Rules

- A collection can contain multiple media items.
- A media item can belong to multiple collections.
- Removing a media item from a collection deletes only the association.
- It does not delete the media item itself.

---

# 10. Media Relationship Tables

## 10.1 RelationshipTypes

Defines available relationship categories.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `RelationshipTypeID` | INTEGER | PRIMARY KEY | Unique relationship type |
| `Name` | TEXT | NOT NULL | Relationship name |
| `Description` | TEXT | NULL | Explanation |
| `IsDeleted` | INTEGER | NOT NULL, DEFAULT 0, CHECK | Soft-deletion flag |

Examples:

- Sequel
- Prequel
- Remake
- Remaster
- Adaptation
- Spin-off
- Part of Series

Active relationship type names must be unique.

## 10.2 MediaRelationships

Connects related media items.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `MediaRelationshipID` | INTEGER | PRIMARY KEY | Unique relationship |
| `MediaID` | INTEGER | NOT NULL, FK → Media | Source media |
| `RelatedMediaID` | INTEGER | NOT NULL, FK → Media | Target media |
| `RelationshipTypeID` | INTEGER | NOT NULL, FK → RelationshipTypes | Relationship type |

### Rules

- Relationships are directional.
- Each relationship is stored once.
- The application can interpret the inverse relationship when necessary.
- A media item cannot relate to itself.
- The same pair of media items may have multiple relationship types.
- Duplicate relationships of the same type and direction are prohibited.

Use a unique constraint on:

`(MediaID, RelatedMediaID, RelationshipTypeID)`

### Cycles

Cycles are allowed in the general relationship graph.

Application traversal must track visited media IDs to avoid repeatedly processing the same items.

If a future relationship type requires a strict hierarchy, additional cycle prevention can be introduced for that type.

---

# 11. Cross-Table Integrity Rules

Some rules involve multiple tables and cannot be enforced by ordinary column constraints alone.

The database and application must enforce the following.

## 11.1 Global media type restriction

`Media.MediaTypeID` must reference a global media type.

A trigger should reject attempts to assign a user-owned type to shared media.

## 11.2 Personal media type ownership

`UserMedia.MediaTypeID` must reference either:

- A global type, where `MediaTypes.UserID IS NULL`.
- A type owned by the same user, where `MediaTypes.UserID = UserMedia.UserID`.

A trigger should enforce this rule when inserting or changing a `UserMedia` entry.

## 11.3 Attribute value validity

A newly inserted or modified attribute value must reference an attribute belonging to the user's currently selected media type.

Use a trigger to validate new assignments.

Do not apply this validation retroactively when a user's selected media type changes, because existing values must remain stored for possible future reuse.

## 11.4 Imported type independence

Imported media types and attributes must not have cascading dependencies on their original source records.

When a source becomes private or is soft-deleted:
- Unlink imported copies.
- Preserve historical attribution.
- Preserve imported definitions and values.
- Disable future synchronization if synchronization is eventually implemented.

## 11.5 Soft deletion

Soft deletion must not break foreign keys or automatically remove dependent data.

Permanent deletion must be explicitly checked against all dependent records.

---

# 12. Soft Deletion and Permanent Cleanup

## 12.1 General behavior

Entity tables use:

`IsDeleted INTEGER NOT NULL DEFAULT 0 CHECK (IsDeleted IN (0, 1))`

When a record is soft-deleted:

1. Set `IsDeleted` to `1`.
2. Hide it from normal application queries.
3. Preserve its existing references.
4. Retain it while dependent records exist.
5. Allow restoration while the record remains present.

Normal queries should explicitly filter out deleted records.

## 12.2 Tables with soft deletion

- Users
- MediaTypes
- Media
- Creators
- Genres
- Collections
- RelationshipTypes
- MediaTypeAttributes

Junction tables generally do not need `IsDeleted`. Removing an association can physically delete its junction row without deleting either associated entity.

`MediaRelationships` is an entity-like association with its own primary key; whether individual relationships need soft deletion can be revisited if the application needs restoration of removed relationships. The initial design does not require it.

## 12.3 Permanent deletion

Permanent deletion is permitted only when dependent records have been addressed.

Use foreign-key restrictions to prevent accidental deletion of referenced records.

The application should perform cleanup explicitly and in a safe order.

## 12.4 Special deletion behavior

**Shared media**
- Soft deletion hides the shared record.
- Personal catalog entries and personal information remain.
- Permanent deletion waits until all references have been addressed.

**Custom media types**
- Soft deletion prevents new selection.
- Existing personal catalog entries may continue referencing the type.
- The type and its attributes remain available to preserve existing data.
- Reassignment is necessary before permanent deletion when references remain.

**Attributes**
- Soft deletion hides the attribute from normal use.
- Existing values remain stored.
- Restoring the attribute makes its previous values available again.

**Collections**
- Soft deletion hides the collection.
- Membership records remain until the collection is permanently deleted or memberships are explicitly removed.

**Users**
When an account is permanently deleted, remove that user's personal data, including:
- Their `UserMedia` entries.
- Their personal attribute values.
- Their collections and collection memberships.
- Their owned custom media types and associated attribute definitions.

Do not delete shared media, creators, genres, or relationship types simply because a user account is deleted.

Do not delete other users' imported copies.

---

# 13. Foreign-Key Deletion Policy

Use `ON DELETE RESTRICT` for ordinary entity relationships unless a specific exception is deliberately documented.

This ensures that physical deletion cannot silently destroy dependent records.

Examples:

| Parent | Child | Policy |
|---|---|---|
| Users | UserMedia | RESTRICT |
| Users | Collections | RESTRICT |
| Users | MediaTypes | RESTRICT |
| Media | UserMedia | RESTRICT |
| Media | MediaCreators | RESTRICT |
| Media | MediaGenres | RESTRICT |
| Media | CollectionMedia | RESTRICT |
| Media | MediaRelationships | RESTRICT |
| Creators | MediaCreators | RESTRICT |
| Genres | MediaGenres | RESTRICT |
| Collections | CollectionMedia | RESTRICT |
| MediaTypes | MediaTypeAttributes | RESTRICT |
| MediaTypes | UserMedia | RESTRICT |
| MediaTypes | Media | RESTRICT |
| MediaTypes | MediaTypes | RESTRICT |
| MediaTypeAttributes | UserMediaAttributeValues | RESTRICT |
| UserMedia | UserMediaAttributeValues | RESTRICT |
| RelationshipTypes | MediaRelationships | RESTRICT |

Active source relationships and historical attribution are handled
separately.

`MediaTypes.SourceMediaTypeID` is an active foreign key. When its
source becomes private or is soft-deleted, a trigger unlinks the
imported copies by setting this field to NULL.

Historical attribution fields, including source-user and
original-attribute identifiers, are not ordinary foreign keys.
This allows imported definitions to retain their historical
information independently of their original sources.

---

# 14. Uniqueness Rules

Use ordinary unique constraints or partial unique indexes as appropriate.

| Table | Uniqueness rule |
|---|---|
| Users | Username globally unique |
| Users | Email globally unique |
| MediaTypes | Active global names unique |
| MediaTypes | Active user-owned names unique per user |
| MediaTypes | One active shadow per user per default |
| MediaTypeAttributes | Active names unique per media type |
| Genres | Active names globally unique |
| RelationshipTypes | Active names globally unique |
| Collections | Active names unique per user |
| MediaCreators | `(MediaID, CreatorID, Role)` |
| MediaGenres | `(MediaID, GenreID)` |
| UserMedia | `(UserID, MediaID)` |
| UserMediaAttributeValues | `(UserID, MediaID, AttributeID)` |
| CollectionMedia | `(CollectionID, MediaID)` |
| MediaRelationships | `(MediaID, RelatedMediaID, RelationshipTypeID)` |

Soft-deleted entity names may generally be reused, except for usernames and email addresses, which remain reserved until permanent account deletion.

Media titles and creator names are not unique.

---

# 15. Indexing Strategy

SQLite automatically creates indexes for primary keys and unique constraints, but it does not automatically index every foreign-key column.

Create indexes for frequently searched, joined, and filtered columns.

Initial candidates:

| Table                  | Index                      |
|------------------------|----------------------------|
| Collections            | UserID                     |
| Creators               | Active creator name        |
| Media                  | Active media title         |
| Media                  | Media type ID              |
| MediaCreators          | Creator ID                 |
| MediaGenres            | Genre ID                   |
| MediaRelationships     | RelatedMediaID             |
| MediaRelationships     | RelationshipTypeID         |
| MediaTypes             | Source media type ID       |
| MediaTypeAttributes    | MediaTypeID                |
| UserMedia              | Media ID                   |
| UserMedia              | User ID and Status         |
| UserMedia              | Active wishlisted entries  |
| UserMedia              | Active archived entries    |
| UserMediaAttributeValues | AttributeID              |
| CollectionMedia        | Media ID                   |

Use partial indexes for active records where appropriate.

Avoid creating indexes that duplicate the coverage of existing primary-key or unique indexes.

Indexes may be adjusted after implementation based on actual query patterns and performance.

---

# 16. Date and Time Storage

SQLite does not have a dedicated DATE or DATETIME storage class.

Store dates and timestamps as ISO 8601 TEXT values.

| Kind | Format | Example |
|---|---|---|
| Date | `YYYY-MM-DD` | `2026-11-30` |
| UTC timestamp | `	YYYY-MM-DDTHH:MM:SSZ` | `2026-11-30T23:30:00Z` |

### Rules

- Store timestamps in UTC.
- Convert timestamps to the user's local time for display.
- Use Python date/datetime objects in application logic.
- `ReleaseDate` is a date, not necessarily a timestamp.
- `CreatedAt` may be NULL for preloaded records or records whose creation time was not recorded.
- `UpdatedAt` remains NULL until the record is modified.
- NULL timestamps do not, by themselves, establish whether a record is a default or custom record.

The exact default behavior for `DateAdded` should be finalized during implementation. The intended meaning is the date the user added the item to their personal catalog.

---

# 17. Initial Default Data

The database will include predefined global data.

Initial default media types should include at least:

- Video Game
- Book
- Film
- Television Show
- Podcast

Initial relationship types should include:

- Sequel
- Prequel
- Remake
- Remaster
- Adaptation
- Spin-off
- Part of Series

Initial genres will be global and predefined.

Default records should have NULL creation timestamps when no meaningful creation timestamp is available.

When default data is introduced, it should be handled by a separate SQL script.

---

# 18. Database Script Organization

SQL scripts are the authoritative source of truth for the database schema.

DBeaver is used to execute scripts, inspect tables and constraints, and generate ER diagrams. It is not the authoritative definition of the schema.

### Current Script Organization

The initial database implementation uses a single schema script:

```text
database/
└── scripts/
    └── 01_create_tables.sql
```

**01_create_tables.sql**
- Create tables.
- Define primary keys and foreign keys.
- Define constraints.
- Create indexes.
- Define triggers.

### Future Script Organization

Additional scripts may be introduced as the project grows.

Potential additions include:

- `02_insert_default_data.sql` — Insert predefined global media types, relationship types, and genres.
- Separate test scripts — Test database constraints, triggers, and other integrity rules.
- Migration scripts — Apply changes to an existing database schema.

Scripts should be separated when doing so provides a practical organizational or maintenance benefit.

### General Rules

- SQL scripts remain the authoritative database definition.
- Changes to the database schema must be reflected in the appropriate SQL scripts.
- Testing operations should remain separate from schema creation.
- Database migrations should preserve existing user data whenever possible.

---

# 19. Application Architecture

The application should follow this general structure:

```text
PySide6 GUI
    |
    v
Application Logic
    |
    v
Database Access Layer
    |
    v
SQLite Database
```

### GUI

Responsible for:
- Displaying catalog information.
- Accepting user input.
- Showing personal tracking information.
- Managing collections and custom media types.

### Application logic

Responsible for:
- Validating user operations.
- Enforcing application-level business rules.
- Managing imports and copies.
- Handling soft deletion and cleanup workflows.
- Coordinating database transactions.

### Database layer

Responsible for:
- Executing SQL operations.
- Managing database connections and transactions.
- Providing structured access to database records.
- Relying on SQLite to enforce database constraints.

The database layer must not depend on PySide6.

### Validation

Use database constraints whenever possible.

Use application-level validation for rules involving dynamic metadata, such as validating an attribute value against its declared `DataType`.

Critical cross-table rules should be enforced by the database as well where practical, so invalid data cannot enter through a different database access path.

Database triggers should handle cross-table integrity rules that cannot be adequately enforced using ordinary constraints.

---

# 20. Deferred Features

The following features are intentionally excluded from the initial implementation.

## 20.1 Imported media type synchronization

Imported types are independent copies.

Future synchronization may support:
- Defining the default synchronization behavior for imported types.
- Updating fields that the importing user has not modified.
- Protecting locally modified fields.
- Turning synchronization off.
- Resetting individual fields to their source values.
- Automatically disabling synchronization when the original source is deleted or made private.

Synchronization should be implemented as a later milestone.

The initial schema preserves enough source attribution and separation to support future development, but does not include synchronization tables or logic.

## 20.2 Claiming ownership of imported types

A future feature may allow a user to claim an imported copy as their own original work after it has been unlinked from its source.

This is not required for the initial implementation.

## 20.3 Other future extensions

Potential future additions include:
- Shared collections.
- Custom genres.
- More detailed creator information.
- Additional media-specific data types.
- More advanced account and authentication support.
- More sophisticated media relationship rules.

These features should not complicate the initial schema unnecessarily.

---

# 21. Development and Implementation Rules

This document is the reference for database and application development.

Follow these rules:

1. Design database tables according to this specification.
2. Write SQL scripts as the authoritative schema definition.
3. Use DBeaver to execute and inspect those scripts.
4. Keep the database layer independent of the GUI.
5. Enforce data integrity through foreign keys, database constraints, and triggers.
6. Preserve user data when shared records are soft-deleted.
7. Do not introduce cascading deletion that contradicts the deletion policy.
8. Keep imported media types independent of their sources.
9. Keep synchronization out of the initial implementation.
10. Update this document whenever an approved design decision changes.

If implementation reveals a problem with the specification, stop and resolve the design issue before silently changing the schema.

---

# 22. Remaining Decisions

The core relational design and database schema have been established. The following details remain open for future implementation or review:

- **DateAdded:** Finalize its default behavior when a user adds media to their personal catalog.
- **Initial genres:** Determine the predefined global genre list.
- **Media relationship deletion:** Reconsider whether individual relationships need soft deletion if restoration becomes necessary.
- **Index selection:** Review actual application queries and adjust indexes based on usage and performance.

### Testing

Database triggers are implemented in the schema. Trigger testing should use a separate test database to avoid modifying production data.

Testing should use transactions and `ROLLBACK` where appropriate. Production triggers should remain enabled.

These remaining decisions do not prevent implementation from proceeding.

---

**End of Database Schema Specification**
