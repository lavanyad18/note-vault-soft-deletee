# README – Soft Delete for Notes

## 1. Overview

This assignment implements a Soft Delete feature in the NoteVault API using FastAPI, SQLAlchemy, Alembic and MySQL.

Instead of permanently deleting a note immediately, the application moves it to Trash. The `deleted_at` column stores the deletion timestamp.

- `deleted_at = NULL`: The note is active.
- `deleted_at` contains a timestamp: The note is in Trash.

## 2. Design Decisions

- Added a nullable `deleted_at` column with no default value, so existing notes remain active.
- Added an index on `deleted_at` to support filtering.
- Used UTC time when moving notes to Trash.
- Kept the soft-delete, restore and permanent-delete logic in `note_service.py`.
- Used a separate lookup function for restore and permanent deletion because normal note lookups must exclude deleted notes.
- Added `NoteTrashRead` to include `deleted_at` in Trash responses.
- Kept ownership checks in database queries so users can access only their own notes.

## 3. Relationship Leak Considerations

The `User.notes` and `Tag.notes` SQLAlchemy relationships can load deleted notes because relationship loading does not automatically apply the active-note filter.

The normal note list, get and update operations use service-layer queries that filter with `deleted_at IS NULL`. The current note API routes do not return notes through serialized `User.notes` or `Tag.notes` relationships.

If future API endpoints expose these relationships, they must also apply the active-note filter to avoid showing trashed notes.

## 4. API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/notes` | List active notes |
| POST | `/notes` | Create a note |
| GET | `/notes/{id}` | Get an active note |
| PATCH | `/notes/{id}` | Update an active note |
| DELETE | `/notes/{id}` | Move a note to Trash |
| GET | `/notes/trash` | List trashed notes |
| POST | `/notes/{id}/restore` | Restore a note |
| DELETE | `/notes/{id}/permanent` | Permanently delete a trashed note |
| DELETE | `/notes/trash` | Empty the user's Trash |

## 5. Status Codes

- `200 OK`: Successful retrieval, update or restore.
- `201 Created`: Note created.
- `204 No Content`: Delete operation successful.
- `404 Not Found`: Note does not exist, is not owned by the user, or is unavailable in the requested operation.
- `409 Conflict`: Restore or permanent deletion is not allowed for the note's current status.

## 6. Migration

Apply the migration:

```bash
uv run alembic upgrade head
```

Check the current migration:

```bash
uv run alembic current
```

The migration adds the nullable `deleted_at` column and its index. Downgrading removes both.

## 7. Automated Tests

The automated tests use Pytest and HTTPX with a separate MySQL database named `notes_test`. They cover soft deletion, Trash listing, restoration, permanent deletion, ownership checks, status codes and active-note filtering.

Run the tests:

```bash
python -m pytest -v
```

## 8. Run the Application

```bash
uv run uvicorn app.main:app --reload
```

Open Swagger UI at `http://127.0.0.1:8000/docs` to explore and test the API.
