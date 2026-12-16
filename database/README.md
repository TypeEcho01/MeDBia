# MeDBia SQL Setup and Updates

## Existing Database

Use these instructions when upgrading a database that still uses the original media-level `MediaCreators` and
`MediaGenres` association tables.

1. Close MeDBia so no application connection is writing to the database.
2. Create a separate backup of the SQLite database file.
3. Run `migrations/001_user_owned_creators_genres.sql` **once**.
4. Run the following check:

   ```sql
   PRAGMA foreign_key_check;
   ```

   It should return no rows.
5. Do not run the migration a second time.

### Migration Behavior

The migration:

- Treats all pre-existing Creator and Genre records as global defaults.
- Introduces user ownership and source metadata for Creator and Genre records.
- Replaces the old media-level association tables with `UserMediaCreators` and `UserMediaGenres`.
- Copies each existing media-level association to every matching `UserMedia` row.
- Preserves creator roles and credit order.
- Removes the old association tables after migrating their data.

This is a one-time schema migration, not a database reset. It preserves existing users, media, library entries, and
other data.

**Important:** Do not run this migration against a database that has already been migrated.

## New Database from Scratch

To create a new database, run the following SQL files in order, against the same database:

1. `01_create_tables.sql`
2. `02_create_indexes.sql`
3. `03_create_triggers.sql`
4. `04_seed_defaults.sql`

The scripts are separated by responsibility:

| File | Purpose |
|---|---|
| `01_create_tables.sql` | Creates the database tables and their constraints. |
| `02_create_indexes.sql` | Creates indexes for uniqueness and query performance. |
| `03_create_triggers.sql` | Creates triggers for validation, ownership, lineage, and other database rules. |
| `04_seed_defaults.sql` | Inserts the application's default media types, genres, relationship types, and media type attributes. |

### Default Data

`04_seed_defaults.sql` includes the approved initial catalog:

- **10** global media types.
- **14** global relationship types.
- **57** global genres.
- **41** default media type attributes.

The default media type attributes are optional and have a defined display order. They provide useful starting metadata
fields for each media type.

The seed script uses existence checks to avoid duplicating active default records when it is executed again.

After setup, verify referential integrity:

```sql
PRAGMA foreign_key_check;
```

The command should return no rows.

## Creator and Genre Imports

Creators and Genres support global defaults, user-owned records, and independently owned imported copies.

Imported records retain source identifiers and historical source attribution, including source user and source record
names. This historical information is retained even when the original source record is no longer available.

The database also includes synchronization-related fields:

- `SyncedName`
- `SyncedDescription`
- `LastSyncedAt`
- `IsSyncEnabled`

These fields are intended to support synchronization and local-edit conflict detection.

### Current Synchronization Status

Automatic Creator/Genre synchronization is **not yet implemented**.

The database triggers currently enforce ownership and import-lineage rules. When a source record becomes private or is
soft-deleted, the relevant trigger clears the live source ID and disables synchronization while preserving historical
source attribution.

The intended synchronization behavior is:

- Store snapshots of source values after a successful synchronization.
- Only overwrite a local field when its current value still matches the previously stored snapshot.
- Treat a locally modified field as a potential conflict rather than silently overwriting it.
- Update the snapshots after a successful synchronization.

The application still needs the synchronization service and conflict-reporting behavior to implement this workflow.

## Important Notes

- Always back up an existing database before applying a migration.
- Migrations are intended to be executed once, in their documented order.
- Fresh database setup uses the four root-level SQL scripts in the specified order.
- Do not use the fresh database creation scripts as a substitute for an existing database migration.
- The database schema supports multiple users, even though the current MeDBia application operates using the
  automatically created or retrieved `Default` user.
