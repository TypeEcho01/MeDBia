# MeDBia — Milestone 3

**Project:** MeDBia  
**Milestone:** 3  
**Status:** Completed

---

## 1. Overview

MeDBia is a desktop personal media catalog and collection management application. It allows users to organize different
types of media, track their personal progress, manage creators and genres, and organize media into collections.

The third milestone focuses on completing the application's core functionality, integrating the graphical interface with
the database, improving the user experience, and verifying that the application behaves correctly.

The application is built using Python, PySide6, SQLite, and SQLAlchemy Core.

## 2. Technologies

| Component | Technology |
|---|---|
| Programming Language | Python |
| Graphical Interface | PySide6 |
| Database | SQLite |
| Database Access | SQLAlchemy Core |
| Database Management | DBeaver Community |
| Testing | Python testing tools and manual application testing |

The application follows a layered architecture that separates the graphical interface, application logic, and database
operations.

```text
PySide6 Graphical Interface
          |
          v
Application Logic and Services
          |
          v
Database Access Layer
          |
          v
SQLite Database
```

The database layer does not depend on PySide6, allowing database operations to remain independent of the graphical
interface.

## 3. Implemented Features

### 3.1 Media Library

The Library is the primary area for managing personal media.

Implemented functionality includes:

- Adding new media.
- Editing existing media.
- Viewing media details.
- Searching and browsing the library.
- Assigning media types.
- Managing creators and their roles.
- Assigning genres.
- Recording release dates.
- Tracking personal media status.
- Assigning ratings.
- Recording personal notes.
- Managing wishlist entries.
- Deleting media from the active library.

The application supports the following personal media statuses:

- Planned
- In Progress
- Completed
- On Hold
- Dropped

Ratings support values from 0 to 10 in increments of 0.5. Ratings can be assigned when initially adding media or when
editing an existing entry.

The media details view and editing view are accessible from the media interface, allowing users to switch between
viewing information and modifying it.

### 3.2 Collections

Users can organize media into personal collections.

Implemented functionality includes:

- Creating collections.
- Editing collection information.
- Adding media to collections.
- Removing media from collections.
- Viewing collection contents.
- Managing collections through context menus.
- Soft-deleting collections.
- Restoring deleted collections.
- Permanently deleting collections.

Collections provide an additional organizational layer beyond the main media library.

### 3.3 Creators

The Creators page provides functionality for managing creators associated with media.

Implemented functionality includes:

- Viewing creators.
- Searching and browsing creators.
- Adding and editing creator information.
- Managing creator associations.
- Soft-deleting creators.
- Restoring deleted creators.
- Permanently deleting creators.

Creator associations support the relationship between media and the people or organizations responsible for creating it.

### 3.4 Genres

The Genres page provides functionality for managing the genres assigned to media.

Implemented functionality includes:

- Viewing genres.
- Searching and browsing genres.
- Adding and editing genre information.
- Managing genre associations.
- Soft-deleting genres.
- Restoring deleted genres.
- Permanently deleting genres.

Genres provide a consistent way to categorize media across the library.

### 3.5 Media Types and Attributes

MeDBia supports different media types, allowing the application to accommodate media with different metadata
requirements.

Each media type can define its own attributes, including the attribute name, description, data type, and display order.

Default media types include:

- Video Game
- Book
- Movie
- Television Show
- Podcast
- Song
- Music Album
- Video
- Music Video
- Audiobook

The default media types are populated with 41 predefined attributes.

Examples include:

| Media Type | Attributes |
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

Attributes are optional by default and have an explicit display order so that the most important information appears
first.

### 3.6 Archives

The Archives page provides a separate view of archived media.

Archiving allows users to retain media records without keeping them in the normal active library view.

Archived entries remain available for later reference and management.

### 3.7 Recently Deleted

MeDBia uses soft deletion to protect user data from accidental removal.

Deleted records are retained and displayed in the Recently Deleted area rather than being immediately removed from the
database.

Implemented functionality includes:

- Viewing deleted entries.
- Restoring deleted media.
- Permanently deleting media.
- Restoring deleted creators.
- Permanently deleting creators.
- Restoring deleted genres.
- Permanently deleting genres.
- Restoring deleted collections.
- Permanently deleting collections.

Context menus provide access to relevant actions throughout the application.

Permanent deletion is handled separately from ordinary deletion, helping prevent accidental data loss.

### 3.8 Application Interface

The graphical interface uses a consistent dark theme and a sidebar-based navigation layout.

The main navigation provides access to the application's primary pages, while the toolbar provides application-wide
actions.

Implemented interface features include:

- Consistent page layouts.
- Shared styling and page helpers.
- Search fields for browsing records.
- Context menus for common operations.
- Dialogs for adding and editing information.
- Media details and notes views.
- Application-wide Add Media and Refresh actions.

The interface is designed to keep common operations accessible while maintaining a consistent appearance across pages.

## 4. Database Implementation

The database uses SQLite and a relational design consisting of 14 tables.

The schema separates shared media information from personal user-media information and uses dedicated relationship
tables for many-to-many associations.

The database supports:

- Media records and media types.
- Creators and creator associations.
- Genres and genre associations.
- Personal media tracking.
- Ratings and notes.
- Collections and collection membership.
- Media relationships.
- Custom media type attributes.
- Attribute values associated with personal media entries.

### 4.1 Data Integrity

Database integrity is enforced through:

- Primary keys.
- Foreign keys.
- Unique indexes.
- Partial indexes.
- Check constraints.
- Database triggers.

Triggers enforce important cross-table rules that cannot be adequately handled through ordinary constraints alone.

The application also performs validation before executing operations that modify database records.

Soft deletion is used where appropriate to preserve records and their dependent information.

### 4.2 Single-User Application Behavior

Although the database retains its multi-user-oriented structure, the current application operates as a single-user
application.

The application automatically locates or creates the `Default` user when starting.

All application operations use that user's ID. User management is not exposed through the graphical interface, and the
`Default` user is protected against deletion.

This approach avoids unnecessary account-management functionality while retaining the existing database structure.

## 5. SQL Script Organization

The database setup scripts were separated into individual files to improve organization and maintainability.

The setup directory uses the following structure:

```text
database/
└── scripts/
    ├── 01_create_tables.sql
    ├── 02_create_indexes.sql
    ├── 03_create_triggers.sql
    ├── 04_seed_defaults.sql
    └── migrations/
```

Each script has a distinct responsibility:

| File | Responsibility |
|---|---|
| `01_create_tables.sql` | Creates database tables and their constraints. |
| `02_create_indexes.sql` | Creates indexes used for uniqueness and query performance. |
| `03_create_triggers.sql` | Creates database triggers for integrity and maintenance. |
| `04_seed_defaults.sql` | Inserts predefined global default data. |
| `migrations/` | Contains scripts for updating existing database structures. |

The four setup scripts must be executed in order against the same database.

A README file documents the setup process and the distinction between creating a new database and updating an existing
one.

### 5.1 Default Data

The default data script populates the database with:

- 10 global media types.
- 14 global relationship types.
- 57 global genres.
- 41 media type attributes.

The seed script uses existence checks to avoid inserting duplicate active default records when it is executed again.

## 6. Testing and Verification

Testing was performed throughout development to verify both database behavior and application functionality.

### 6.1 Database Testing

Database testing included verification of:

- Table creation.
- Foreign-key relationships.
- Unique constraints and indexes.
- Trigger behavior.
- Soft-deletion behavior.
- Data validation rules.
- Default data insertion.

The database was also checked using:

```sql
PRAGMA foreign_key_check;
```

The check returned no rows after the database setup and default data insertion, indicating that no foreign-key
violations were detected.

### 6.2 Application Testing

The application was manually tested after implementation and integration of its major features.

Testing covered the primary workflows, including:

- Adding media.
- Editing media.
- Viewing media details.
- Assigning ratings and personal information.
- Managing creators and genres.
- Organizing media into collections.
- Managing archives.
- Using context menus.
- Restoring deleted records.
- Permanently deleting records.
- Navigating between application pages.
- Refreshing application views.

An issue involving ratings not being saved when initially adding media was identified and corrected by passing the
selected rating to the database service and including it in the `UserMedia` insertion.

The application was tested again after this correction, and the tested workflows behaved as expected.

### 6.3 Default Data Verification

The default media attributes were verified by querying the database.

The resulting query returned all 41 expected attributes across the 10 default media types.

The verification confirmed that:

- Every default media type received its expected attributes.
- All attributes were optional.
- Display orders were assigned correctly.
- The specified data types were accepted by the database.

## 7. Known Limitations and Future Improvements

The current version focuses on the core functionality of a personal media catalog.

Potential future improvements include:

- More advanced media-specific metadata.
- Additional customization of media types and attributes.
- More sophisticated media relationship management.
- Improved filtering and sorting.
- More advanced creator and genre management.
- Synchronization of imported records.
- Additional account and authentication functionality.

Some database structures provide groundwork for future functionality, but the existence of those structures does not
mean the corresponding application behavior has been implemented.

The current application does not implement a complete synchronization system for imported records.

## 8. Conclusion

Milestone 3 completes the core implementation of MeDBia as a functional desktop media catalog and collection management
application.

The project now includes a graphical interface for managing media, creators, genres, collections, archives, and deleted
records. It also supports personal tracking information, ratings, notes, and customizable media-specific attributes.

The database has been organized into separate setup scripts, populated with predefined default data, and protected
through relational constraints, indexes, and triggers.

Testing confirmed that the main application workflows function as expected and that the database setup completed without
detected foreign-key violations.

The resulting application provides a foundation for future improvements while maintaining a clear separation between the
graphical interface, application logic, and database layer.

---

**End of Milestone 3 Report**