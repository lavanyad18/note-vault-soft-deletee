from sqlalchemy import text
def create_note(client, headers, title="Test Note"):
    response = client.post(
        "/notes",
        headers=headers,
        json={
            "title": title,
            "content": "This is a test note",
            "is_pinned": False,
        },
    )
    assert response.status_code == 201
    return response.json()


def test_delete_note_moves_it_to_trash(client, create_user):
    user = create_user()
    headers = user["headers"]

    note = create_note(client, headers)

    delete_response = client.delete(
        f"/notes/{note['id']}",
        headers=headers,
    )
    assert delete_response.status_code == 204

    # Deleted note should not appear in the normal list.
    list_response = client.get("/notes", headers=headers)
    assert list_response.status_code == 200
    assert all(item["id"] != note["id"] for item in list_response.json())

    # Deleted note should not be accessible normally.
    get_response = client.get(
        f"/notes/{note['id']}",
        headers=headers,
    )
    assert get_response.status_code == 404

    # It should appear in trash.
    trash_response = client.get("/notes/trash", headers=headers)
    assert trash_response.status_code == 200

    trashed_note = next(
        item for item in trash_response.json()
        if item["id"] == note["id"]
    )
    assert trashed_note["deleted_at"] is not None


def test_deleting_already_trashed_note_returns_404(client, create_user):
    user = create_user()
    headers = user["headers"]

    note = create_note(client, headers)

    first_delete = client.delete(
        f"/notes/{note['id']}",
        headers=headers,
    )
    assert first_delete.status_code == 204

    second_delete = client.delete(
        f"/notes/{note['id']}",
        headers=headers,
    )
    assert second_delete.status_code == 404


def test_restore_note(client, create_user):
    user = create_user()
    headers = user["headers"]

    note = create_note(client, headers)

    client.delete(f"/notes/{note['id']}", headers=headers)

    restore_response = client.post(
        f"/notes/{note['id']}/restore",
        headers=headers,
    )
    assert restore_response.status_code == 200
    assert restore_response.json()["id"] == note["id"]

    # Restored note should appear in the normal list.
    list_response = client.get("/notes", headers=headers)
    assert any(item["id"] == note["id"] for item in list_response.json())

    # It should no longer appear in trash.
    trash_response = client.get("/notes/trash", headers=headers)
    assert all(item["id"] != note["id"] for item in trash_response.json())


def test_restoring_active_note_returns_409(client, create_user):
    user = create_user()
    headers = user["headers"]

    note = create_note(client, headers)

    response = client.post(
        f"/notes/{note['id']}/restore",
        headers=headers,
    )
    assert response.status_code == 409


def test_permanent_delete_active_note_returns_409(client, create_user):
    user = create_user()
    headers = user["headers"]

    note = create_note(client, headers)

    response = client.delete(
        f"/notes/{note['id']}/permanent",
        headers=headers,
    )
    assert response.status_code == 409

    # Active note must still exist.
    get_response = client.get(
        f"/notes/{note['id']}",
        headers=headers,
    )
    assert get_response.status_code == 200


def test_permanent_delete_trashed_note(client, create_user, test_engine):
    user = create_user()
    headers = user["headers"]

    note = create_note(client, headers)

    client.delete(f"/notes/{note['id']}", headers=headers)

    response = client.delete(
        f"/notes/{note['id']}/permanent",
        headers=headers,
    )
    assert response.status_code == 204

    trash_response = client.get("/notes/trash", headers=headers)
    assert all(item["id"] != note["id"] for item in trash_response.json())

        # Confirm that the note has also been removed from the database.
    with test_engine.connect() as connection:
        result = connection.execute(
            text("SELECT id FROM notes WHERE id = :note_id"),
            {"note_id": note["id"]},
        ).first()

    assert result is None


def test_user_cannot_access_another_users_trashed_note(client, create_user):
    user_a = create_user()
    user_b = create_user()

    headers_a = user_a["headers"]
    headers_b = user_b["headers"]

    note = create_note(client, headers_a)

    client.delete(
        f"/notes/{note['id']}",
        headers=headers_a,
    )

    # User B must not see User A's trashed note.
    trash_response = client.get("/notes/trash", headers=headers_b)
    assert all(item["id"] != note["id"] for item in trash_response.json())

    # User B must not restore User A's note.
    restore_response = client.post(
        f"/notes/{note['id']}/restore",
        headers=headers_b,
    )
    assert restore_response.status_code == 404

    # User B must not permanently delete User A's note.
    permanent_response = client.delete(
        f"/notes/{note['id']}/permanent",
        headers=headers_b,
    )
    assert permanent_response.status_code == 404

    # User A must still see the note in trash.
    owner_trash = client.get("/notes/trash", headers=headers_a)
    assert any(item["id"] == note["id"] for item in owner_trash.json())


def test_empty_trash_deletes_only_trashed_notes(client, create_user):
    user_a = create_user()
    user_b = create_user()

    headers_a = user_a["headers"]
    headers_b = user_b["headers"]

    trashed_note = create_note(client, headers_a, "Trashed Note")
    active_note = create_note(client, headers_a, "Active Note")
    other_user_note = create_note(client, headers_b, "Other User Note")

    client.delete(
        f"/notes/{trashed_note['id']}",
        headers=headers_a,
    )
    client.delete(
        f"/notes/{other_user_note['id']}",
        headers=headers_b,
    )

    response = client.delete("/notes/trash", headers=headers_a)
    assert response.status_code == 204

    # User A's trashed note should be permanently removed.
    trash_a = client.get("/notes/trash", headers=headers_a)
    assert all(item["id"] != trashed_note["id"] for item in trash_a.json())

    # User A's active note should remain.
    active_response = client.get(
        f"/notes/{active_note['id']}",
        headers=headers_a,
    )
    assert active_response.status_code == 200

    # User B's trashed note should remain untouched.
    trash_b = client.get("/notes/trash", headers=headers_b)
    assert any(item["id"] == other_user_note["id"] for item in trash_b.json())


def test_trashed_note_cannot_be_updated(client, create_user):
    user = create_user()
    headers = user["headers"]

    note = create_note(client, headers)

    client.delete(f"/notes/{note['id']}", headers=headers)

    response = client.patch(
        f"/notes/{note['id']}",
        headers=headers,
        json={"title": "Updated title"},
    )
    assert response.status_code == 404
