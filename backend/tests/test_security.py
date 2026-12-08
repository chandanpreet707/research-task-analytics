from fastapi.testclient import TestClient


def _auth_headers(client: TestClient, email: str, password: str = "StrongPass123!") -> dict:
    client.post("/api/auth/register", json={"email": email, "password": password})
    login = client.post("/api/auth/login", json={"email": email, "password": password})
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_unauthenticated_task_requests_return_401(client: TestClient) -> None:
    assert client.get("/api/tasks").status_code == 401
    assert client.post("/api/tasks", json={"title": "Blocked"}).status_code == 401


def test_user_b_cannot_retrieve_modify_or_delete_user_a_task(client: TestClient) -> None:
    headers_a = _auth_headers(client, "user_a@example.com")
    headers_b = _auth_headers(client, "user_b@example.com")

    # User A creates a task
    create_resp = client.post(
        "/api/tasks",
        headers=headers_a,
        json={
            "title": "User A confidential experiment",
            "description": "Private notes",
            "status": "todo",
            "priority": "high",
        },
    )
    assert create_resp.status_code == 201
    task_a_id = create_resp.json()["id"]

    # User B's task list must not contain User A's task
    list_b = client.get("/api/tasks", headers=headers_b)
    assert list_b.status_code == 200
    assert list_b.json() == []

    # User B cannot GET User A's task
    get_b = client.get(f"/api/tasks/{task_a_id}", headers=headers_b)
    assert get_b.status_code == 404

    # User B cannot PATCH User A's task
    patch_b = client.patch(
        f"/api/tasks/{task_a_id}",
        headers=headers_b,
        json={"title": "Tampered by User B", "status": "done"},
    )
    assert patch_b.status_code == 404

    # User B cannot DELETE User A's task
    delete_b = client.delete(f"/api/tasks/{task_a_id}", headers=headers_b)
    assert delete_b.status_code == 404

    # Verify User A's task remains intact
    verify_a = client.get(f"/api/tasks/{task_a_id}", headers=headers_a)
    assert verify_a.status_code == 200
    assert verify_a.json()["title"] == "User A confidential experiment"
    assert verify_a.json()["status"] == "todo"