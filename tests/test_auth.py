from datetime import datetime, timedelta, timezone

import jwt
import random
import string

from security import ALGORITHM, SECRET_KEY, create_access_token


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
        'expires_at': (clock() + timedelta(minutes=10)).timestamp()
    }
    assert client.post("/posts", json=test_post).status_code == 401


def test_duplicate_and_incorrect_registration(client, test_users):
    assert client.post("/auth/register", json=test_users['Olga']).status_code == 201
    duplicate =  client.post("/auth/register", json=test_users['Olga'])
    assert duplicate.status_code == 409
    assert 'already registered' in duplicate.json()['detail']
    # Try create an account without an email
    assert client.post("/auth/register", json={
        "name": "Nick",
        "password": "validpassword"
    }).status_code == 422 # Unprocessable Content

    # Try create an account with short password
    assert client.post("/auth/register", json={
        "name": "Nick",
        "email": "nick@example.com",
        "password": "123"
    }).status_code == 422

def test_incorrect_login(client, test_users):
    assert client.post("/auth/register", json=test_users['Mary']).status_code == 201
    random_password = ''.join(random.choices(string.ascii_letters + string.digits, k=6))
    response = client.post("/auth/login", json={
        "email": test_users['Mary']["email"],
        "password": random_password
    })
    assert response.status_code == 401
    assert 'Invalid email or password' in response.json()['detail']


def test_invalid_token_rejected(client, clock):
    invalid_token = jwt.encode(
        {
            "sub": "olga@example.com",
            "exp": clock().timestamp() + 60,
        },
        "incorrect-test-signing-key-123456789",
        algorithm=ALGORITHM,
    )

    response = client.get(
        "/posts",
        headers={"Authorization": f"Bearer {invalid_token}"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid token"


def test_expired_token_rejected(client, clock):
    token = create_access_token({"sub": "olga@example.com"}, now=clock())
    clock.advance(minutes=31)

    response = client.get(
        "/posts",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Token expired"