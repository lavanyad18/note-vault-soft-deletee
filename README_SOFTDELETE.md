# NoteVault – Soft Delete for Notes

## 1. Overview

This project implements a Soft Delete feature for the NoteVault application using FastAPI, SQLAlchemy, Alembic, MySQL and JWT authentication.

When a user deletes a note, it is moved to Trash instead of being permanently removed from the database.

A new `deleted_at` column is added to the notes table:

- `NULL` means the note is active.
- A timestamp means the note is in Trash.

Users can view, restore and permanently delete their trashed notes.

## 2. Technologies Used

- Python
- FastAPI
- SQLAlchemy
- Alembic
- MySQL
- Pydantic
- JWT Authentication
- Pytest
- HTTPX

## 3. Database Changes

The `notes` table includes a nullable `deleted_at` column.

An index is created on this column to support filtering notes by deletion status.

The Alembic migration supports both upgrade and downgrade operations.

## 4. API Endpoints

All note endpoints require JWT authentication.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/notes` | List active notes |
| POST | `/notes` | Create a note |
| GET | `/notes/{id}` | Get an active note |
| PATCH | `/notes/{id}` | Update an active note |
| DELETE | `/notes/{id}` | Move a note to Trash |
| GET | `/notes/trash` | List trashed notes |
| POST | `/notes/{id}/restore` | Restore a trashed note |
| DELETE | `/notes/{id}/permanent` | Permanently delete a trashed note |
| DELETE | `/notes/trash` | Permanently delete all trashed notes |

## 5. HTTP Status Codes

- `200 OK` – Request successful.
- `201 Created` – Note created successfully.
- `204 No Content` – Delete operation successful.
- `404 Not Found` – Note not found or not accessible to the user.
- `409 Conflict` – Operation is not allowed for the note's current status.

## 6. Soft Delete Behaviour

- Normal note listing displays only active notes.
- Trashed notes cannot be viewed or updated through normal note endpoints.
- Deleted notes remain in the database until permanently deleted.
- Restoring a note sets `deleted_at` to `NULL`.
- Users can access only their own notes.
- Permanent deletion is allowed only for notes already in Trash.
- Empty Trash permanently deletes only the authenticated user's trashed notes. Active notes remain unaffected.

## 7. Database Migration

Apply the migration:

```bash
uv run alembic upgrade head
```

Check the current migration:

```bash
uv run alembic current
```

Roll back the latest migration when required:

```bash
uv run alembic downgrade -1
```

Note: Downgrading removes the `deleted_at` column and its index.

## 8. Automated Testing

The project uses Pytest and HTTPX for automated API testing.

Run the test suite:

```bash
python -m pytest -v
```

The tests cover:

1. Moving a note to Trash.
2. Preventing repeated soft deletion.
3. Restoring a trashed note.
4. Preventing restoration of an active note.
5. Preventing permanent deletion of an active note.
6. Permanently deleting a trashed note.
7. User isolation.
8. Emptying Trash without deleting active notes.
9. Preventing updates to trashed notes.

The tests use a separate MySQL database named `notes_test`.

Make sure this database exists and the configured MySQL user has permission to access it.

## 9. Running the Application

Start the development server:

```bash
uv run uvicorn app.main:app --reload
```

Application URL:

`http://127.0.0.1:8000`

Swagger UI:

`http://127.0.0.1:8000/docs`

Register and log in to obtain a JWT token before accessing protected note endpoints.

## 10. Deliverables

- Updated Note model.
- Alembic migration.
- Note service-layer implementation.
- Updated FastAPI routes.
- Trash response schema.
- Automated test cases.
- README documentation.
