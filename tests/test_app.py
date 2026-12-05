from fastapi.testclient import TestClient
from datetime import timedelta


def test_data_survives_new_application(app_factory, test_users, clock):
    with TestClient(app_factory()) as first:
        for user in test_users.values():
            assert first.post("/auth/register", json=user).status_code == 201
        login = first.post("/auth/login", json=test_users["Mary"])
        assert login.status_code == 200
        test_post = {
            "title": "first post",
            "body": "test body",
            "topics": ["Sport"],
            "expires_at": (clock() + timedelta(minutes=5)).timestamp(),
        }
        first_post = first.post(
            "/posts",
            json=test_post,
            headers={"Authorization": f"Bearer {login.json()["access_token"]}"},
        )
        assert first_post.status_code == 201
    # A second app and new sessions use the same file within this test.
    with TestClient(app_factory()) as restarted:
        login_olga = first.post("/auth/login", json=test_users["Olga"])
        assert login_olga.status_code == 200
        restarted_post = restarted.get(
            f"/posts/{first_post.json()['id']}",
            headers={"Authorization": f"Bearer {login_olga.json()["access_token"]}"},
        )
        assert restarted_post.status_code == 200
        assert restarted_post.json()["id"] == first_post.json()["id"]
