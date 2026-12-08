import uuid

from fastapi.testclient import TestClient


def _auth_headers(client: TestClient, email: str, password: str = "StrongPass123!") -> dict:
    client.post("/api/auth/register", json={"email": email, "password": password})
    login = client.post("/api/auth/login", json={"email": email, "password": password})
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_task_crud_lifecycle(client: TestClient) -> None:
    headers = _auth_headers(client, "crud@example.com")

    # Create
    create_resp = client.post(
        "/api/tasks",
        headers=headers,
        json={
            "title": "Literature review",
            "description": "Summarize 10 papers",
            "status": "todo",
            "priority": "high",
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    task_id = created["id"]
    assert created["title"] == "Literature review"
    assert created["status"] == "todo"
    assert created["priority"] == "high"
    assert created["created_at"] is not None
    assert created["completed_at"] is None

    # Read single
    get_resp = client.get(f"/api/tasks/{task_id}", headers=headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == task_id

    # Update
    patch_resp = client.patch(
        f"/api/tasks/{task_id}",
        headers=headers,
        json={"title": "Updated literature review", "status": "in-progress"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["title"] == "Updated literature review"
    assert patch_resp.json()["status"] == "in-progress"
    assert patch_resp.json()["completed_at"] is None

    # Delete
    del_resp = client.delete(f"/api/tasks/{task_id}", headers=headers)
    assert del_resp.status_code == 204

    # Verify deleted
    missing_resp = client.get(f"/api/tasks/{task_id}", headers=headers)
    assert missing_resp.status_code == 404


def test_completed_at_lifecycle_rules(client: TestClient) -> None:
    headers = _auth_headers(client, "lifecycle@example.com")

    # 1. Creating directly as 'done' sets completed_at server-side
    done_create = client.post(
        "/api/tasks",
        headers=headers,
        json={"title": "Already finished", "status": "done", "priority": "low"},
    )
    assert done_create.status_code == 201
    assert done_create.json()["completed_at"] is not None

    # 2. Transition todo -> done sets completed_at
    task = client.post(
        "/api/tasks",
        headers=headers,
        json={"title": "Data cleaning", "status": "todo", "priority": "medium"},
    ).json()
    task_id = task["id"]
    assert task["completed_at"] is None

    completed = client.patch(
        f"/api/tasks/{task_id}",
        headers=headers,
        json={"status": "done"},
    ).json()
    first_completed_at = completed["completed_at"]
    assert first_completed_at is not None

    # 3. Editing an already done task preserves completed_at
    edited = client.patch(
        f"/api/tasks/{task_id}",
        headers=headers,
        json={"title": "Data cleaning v2", "status": "done", "priority": "high"},
    ).json()
    assert edited["completed_at"] == first_completed_at

    # 4. Reopening a done task clears completed_at
    reopened = client.patch(
        f"/api/tasks/{task_id}",
        headers=headers,
        json={"status": "in-progress"},
    ).json()
    assert reopened["completed_at"] is None


def test_task_filtering_searching_and_sorting(client: TestClient) -> None:
    headers = _auth_headers(client, "filter@example.com")

    client.post(
        "/api/tasks",
        headers=headers,
        json={"title": "Alpha low", "status": "todo", "priority": "low"},
    )
    client.post(
        "/api/tasks",
        headers=headers,
        json={"title": "Beta high", "status": "done", "priority": "high"},
    )
    client.post(
        "/api/tasks",
        headers=headers,
        json={
            "title": "Gamma medium",
            "description": "Contains spectroscopy notes",
            "status": "in-progress",
            "priority": "medium",
        },
    )

    # Filter by status
    done_tasks = client.get("/api/tasks?status=done", headers=headers).json()
    assert len(done_tasks) == 1
    assert done_tasks[0]["title"] == "Beta high"

    # Filter by priority
    high_tasks = client.get("/api/tasks?priority=high", headers=headers).json()
    assert len(high_tasks) == 1
    assert high_tasks[0]["title"] == "Beta high"

    # Search in description
    search_tasks = client.get("/api/tasks?search=spectroscopy", headers=headers).json()
    assert len(search_tasks) == 1
    assert search_tasks[0]["title"] == "Gamma medium"

    # Sort by priority descending (high -> medium -> low)
    sorted_desc = client.get(
        "/api/tasks?sort_by=priority&sort_order=desc",
        headers=headers,
    ).json()
    assert [t["priority"] for t in sorted_desc] == ["high", "medium", "low"]

    # Sort by priority ascending (low -> medium -> high)
    sorted_asc = client.get(
        "/api/tasks?sort_by=priority&sort_order=asc",
        headers=headers,
    ).json()
    assert [t["priority"] for t in sorted_asc] == ["low", "medium", "high"]


def test_task_validation_rejects_invalid_inputs(client: TestClient) -> None:
    headers = _auth_headers(client, "validate@example.com")

    # Blank whitespace title
    blank = client.post("/api/tasks", headers=headers, json={"title": "   "})
    assert blank.status_code == 422

    # Invalid status enum
    bad_status = client.post(
        "/api/tasks",
        headers=headers,
        json={"title": "Valid", "status": "archived"},
    )
    assert bad_status.status_code == 422

    # Invalid priority enum
    bad_priority = client.post(
        "/api/tasks",
        headers=headers,
        json={"title": "Valid", "priority": "urgent"},
    )
    assert bad_priority.status_code == 422

    # Nonexistent task UUID returns 404
    missing = client.get(f"/api/tasks/{uuid.uuid4()}", headers=headers)
    assert missing.status_code == 404


def test_client_cannot_assign_task_to_another_user_or_spoof_timestamps(
    client: TestClient,
) -> None:
    headers_a = _auth_headers(client, "owner_a@example.com")
    me_a = client.get("/api/auth/me", headers=headers_a).json()

    spoofed_user_id = str(uuid.uuid4())
    resp = client.post(
        "/api/tasks",
        headers=headers_a,
        json={
            "title": "Server owned task",
            "user_id": spoofed_user_id,
            "completed_at": "2020-01-01T00:00:00Z",
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["user_id"] == me_a["id"]
    assert body["completed_at"] is None