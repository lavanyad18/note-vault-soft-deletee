
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Note, User
from app.schemas import NoteCreate, NoteUpdate


# Get a note only if it belongs to the user and is active.
def get_owned_note(db: Session, user: User, note_id: int) -> Note:
    stmt = select(Note).where(
        Note.id == note_id,
        Note.user_id == user.id,
        Note.deleted_at.is_(None),
    )

    note = db.scalar(stmt)

    if note is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Note not found",
        )

    return note


# Get a note whether it is active or in trash.
# Used for restore and permanent deletion.
def get_owned_note_any_status(db: Session, user: User, note_id: int) -> Note:
    stmt = select(Note).where(
        Note.id == note_id,
        Note.user_id == user.id,
    )

    note = db.scalar(stmt)

    if note is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Note not found",
        )

    return note


# List only active notes belonging to the user.
def list_notes(db: Session, user: User) -> list[Note]:
    stmt = (
        select(Note)
        .where(
            Note.user_id == user.id,
            Note.deleted_at.is_(None),
        )
        .order_by(Note.is_pinned.desc(), Note.updated_at.desc())
    )

    return list(db.scalars(stmt))


# Create a new note.
def create_note(db: Session, user: User, payload: NoteCreate) -> Note:
    note = Note(**payload.model_dump(), user_id=user.id)

    db.add(note)
    db.commit()
    db.refresh(note)

    return note


# Update only active notes.
def update_note(
    db: Session,
    user: User,
    note_id: int,
    payload: NoteUpdate,
) -> Note:
    note = get_owned_note(db, user, note_id)

    changes = payload.model_dump(exclude_unset=True, exclude_none=True)

    for field, value in changes.items():
        setattr(note, field, value)

    db.commit()
    db.refresh(note)

    return note


# Move a note to trash instead of permanently deleting it.
def delete_note(db: Session, user: User, note_id: int) -> None:
    note = get_owned_note(db, user, note_id)

    note.deleted_at = datetime.now(timezone.utc)

    db.commit()


# List all trashed notes belonging to the user.
# Show the most recently deleted notes first.
def list_trash(db: Session, user: User) -> list[Note]:
    stmt = (
        select(Note)
        .where(
            Note.user_id == user.id,
            Note.deleted_at.is_not(None),
        )
        .order_by(Note.deleted_at.desc())
    )

    return list(db.scalars(stmt))


# Restore a trashed note.
def restore_note(db: Session, user: User, note_id: int) -> Note:
    note = get_owned_note_any_status(db, user, note_id)

    if note.deleted_at is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Note is already active",
        )

    note.deleted_at = None

    db.commit()
    db.refresh(note)

    return note


# Permanently delete a note only if it is already in trash.
def permanently_delete_note(
    db: Session,
    user: User,
    note_id: int,
) -> None:
    note = get_owned_note_any_status(db, user, note_id)

    if note.deleted_at is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Active notes cannot be permanently deleted",
        )

    db.delete(note)
    db.commit()


# Permanently delete all trashed notes belonging to the user.
def empty_trash(db: Session, user: User) -> None:
    stmt = select(Note).where(
        Note.user_id == user.id,
        Note.deleted_at.is_not(None),
    )

    trashed_notes = list(db.scalars(stmt))

    for note in trashed_notes:
        db.delete(note)

    db.commit()
