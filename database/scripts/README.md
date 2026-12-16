# MeDBia SQL setup and migration package

## New database from scratch

Run these files in order against the same new SQLite database and the same connection:

1. `01_create_tables.sql`
2. `02_create_indexes.sql`
3. `03_create_triggers.sql`
4. `04_seed_defaults.sql`

Each file contains its own transaction. Do not wrap the files in an additional transaction.

### DBeaver execution

Use **Execute SQL Script** (normally `Alt+X`) for each complete file, not **Execute SQL Statement** (`Ctrl+Enter`). The trigger definitions contain internal semicolons inside `BEGIN ... END` blocks, so executing only a statement selection can produce an `incomplete input` error. Make sure no other transaction is already open before running a file.

The seed file is a template: the source schema did not provide an approved list of default Creator or Genre records. Add the project's approved global defaults there before release. Global Creator and Genre records use `UserID = NULL` and `IsPublic = 0`.

## Existing database migration

The one-time migration is `migrations/001_user_owned_creators_genres.sql`. It rebuilds the Creator/Genre and association tables, treats existing Creator and Genre records as global defaults, and copies old associations to each matching user's `UserMedia` row. It preserves creator roles and credit order.

Before running it:

1. Close MeDBia and make a separate database backup.
2. Ensure DBeaver is in auto-commit mode and there is no open transaction.
3. Run the migration once, as a complete SQL script.
4. Run `PRAGMA foreign_key_check;` and confirm it returns no rows.
5. Do not run the migration again.

## Import and synchronization design

Creator and Genre imports are independent copies by default. Source IDs and historical source attribution are retained. `SyncedName` and `SyncedDescription` are snapshots used by the future application sync service to detect local edits. The schema and triggers preserve the relationship and disable sync when a source becomes private or is soft-deleted; they do not themselves perform field synchronization.

## Integrity checks

After a fresh setup, run:

```sql
PRAGMA foreign_key_check;

SELECT name
FROM sqlite_master
WHERE type = 'table'
  AND name NOT LIKE 'sqlite_%'
ORDER BY name;

SELECT COUNT(*) AS TriggerCount
FROM sqlite_master
WHERE type = 'trigger';
```

The setup creates 14 application tables and 36 triggers. The seed template inserts no rows until approved defaults are added.
