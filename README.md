# MeDBia

**A personal media catalog and collection manager.**

MeDBia is a desktop application for organizing and tracking a personal media library. It brings different types of media
together in one place, allowing users to manage their collections, track their progress, and keep useful information
about the media they enjoy.

## Features

- **Media Library** — Catalog books, movies, video games, television shows, podcasts, and other media.
- **Personal Tracking** — Track progress with statuses, ratings, notes, favorites, and wishlists.
- **Creators** — Associate creators with media and organize their contributions by role.
- **Genres** — Categorize media using a shared genre catalog.
- **Custom Media Types** — Organize media using media types and their associated attributes.
- **Collections** — Group media into user-defined collections.
- **Archives** — Keep completed or otherwise archived entries separate from the active library.
- **Recently Deleted** — Restore soft-deleted records or permanently remove them.
- **Media Details** — View and edit detailed information about catalog entries.

## Technology

| Component | Technology |
|---|---|
| Programming Language | Python |
| Desktop GUI | PySide6 |
| Database | SQLite |
| Database Access | SQLAlchemy Core |
| Database Design and Inspection | DBeaver Community |

The application uses a layered architecture that separates the graphical interface, application logic, and database
access. The database layer is independent of the GUI.

## Getting Started

### Requirements

- Python
- pip
- The project dependencies
- DBeaver Community (for database setup and inspection)

### Installation

1. Clone or download the project.
2. Open the project directory.
3. Create and activate a Python virtual environment.
4. Install the required dependencies.
5. Initialize the SQLite database using the SQL setup scripts.
6. Launch the application using its configured entry point.

### Database Setup

The database schema is defined by the SQL scripts in `database/scripts/`.

For a new database, execute the following scripts in order, using the same SQLite database connection:

1. `01_create_tables.sql` — Creates the database tables and constraints.
2. `02_create_indexes.sql` — Creates indexes.
3. `03_create_triggers.sql` — Creates database triggers.
4. `04_seed_defaults.sql` — Inserts the default media types, genres, relationship types, and media-type attributes.

Each script manages its own transaction. Execute each complete file as a script rather than executing individual
statements.

For detailed setup instructions, see [`database/scripts/README.md`](database/scripts/README.md).

### Default User

The current application operates in single-user mode. It automatically creates or reuses a user named `Default` when the
application starts.

The underlying database schema retains support for multiple users, but user management is not currently exposed through
the application.

## Project Structure

The project is organized into the following main areas:

```text
MeDBia/
├── database/
│   └── scripts/
│       ├── 01_create_tables.sql
│       ├── 02_create_indexes.sql
│       ├── 03_create_triggers.sql
│       ├── 04_seed_defaults.sql
│       └── README.md
├── docs/
│   └── milestones/
├── src/
│   └── medbia/
│       ├── services/
│       └── ui/
│           ├── dialogs/
│           └── pages/
└── tests/
```

## Documentation

Additional project documentation is available in the repository:

- **[Database Schema](Database_Schema.md)** — Describes the database design, tables, relationships, constraints, and
  implementation details.
- **[Database Setup Guide](database/scripts/README.md)** — Explains database initialization, SQL script execution, and
  migrations.
- **Milestone Documentation** — Contains project progress and milestone deliverables in `docs/milestones/`.

## Testing

The project includes automated tests for database functionality and application services.

Run the test suite from the project root using:

```bash
python -m unittest discover -s tests -v
```

## Project Status

MeDBia is a coursework project focused on building a functional desktop media catalog with a relational database.

The current implementation includes the core media-management workflow, personal tracking, collections, creator and
genre management, custom media types, database integrity rules, and soft-deletion workflows.

Some database structures provide groundwork for future capabilities that are not yet fully implemented. These are
documented in the database specification.

## License

This project was developed for educational purposes.
