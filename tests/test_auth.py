from datetime import datetime, timedelta, timezone

import jwt

from security import ALGORITHM, SECRET_KEY


def test_tc01_tc02_register_and_login_users(client, test_users, clock):
    for user in test_users.values():
        assert client.post("/auth/register", json=user).status_code == 201
    for user in test_users.values():
        login =  client.post("/auth/login", json=user)
        assert login.status_code == 200
        token = login.json()["access_token"]
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"verify_exp": False},
        )
        assert payload["sub"] == user["email"]
        assert payload["exp"] > clock().timestamp()

def test_tc03_no_token_rejected(client, clock):
    test_post = {
        'title': 'test post',
        'body': 'test body',
        'topics': ['Tech'],
        'expires_at': clock.advance(minutes=10)
    }
    assert client.post("/posts", json=test_post).status_code == 401