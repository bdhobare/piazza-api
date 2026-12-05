from datetime import datetime, timedelta


def create_post(client, token, clock, title: str, topic: list[str], expires_in):
    return client.post(
        "/posts",
        json={
            "title": title,
            "body": f"test body for {title}",
            "topics": topic,
            "expires_at": (clock() + timedelta(minutes=expires_in)).timestamp(),
        },
        headers=token,
    )


def test_tc04_to_tc07_create_posts_and_browse(client, clock, access_tokens):
    for name in ["Olga", "Nick", "Mary"]:
        response = create_post(
            client,
            access_tokens[name],
            clock,
            f"{name} post",
            topic=["Tech"],
            expires_in=30,
        )
        assert response.status_code == 201

    tech_posts = client.get("/posts?Topic=Tech", headers=access_tokens["Olga"])
    assert tech_posts.status_code == 200
    assert len(tech_posts.json()) == 3
    for post in tech_posts.json():
        assert post["comments"] == []
        assert post["like_count"] == 0
        assert post["dislike_count"] == 0


def test_tc08_to_tc11_reactions_and_reject_own_reaction(client, clock, access_tokens):
    mary_post = create_post(
        client,
        access_tokens["Mary"],
        clock,
        "Mary post",
        topic=["Tech"],
        expires_in=30,
    ).json()
    nick_post = create_post(
        client,
        access_tokens["Nick"],
        clock,
        "Nick post",
        topic=["Tech"],
        expires_in=30,
    ).json()

    for name in ["Nick", "Olga"]:
        response = client.put(
            f"/posts/{mary_post['id']}/reaction",
            json={"value": "like"},
            headers=access_tokens[name],
        )
        assert response.status_code == 200

    response = client.put(
        f"/posts/{nick_post['id']}/reaction",
        json={"value": "like"},
        headers=access_tokens["Nestor"],
    )
    assert response.status_code == 200
    response = client.put(
        f"/posts/{mary_post['id']}/reaction",
        json={"value": "dislike"},
        headers=access_tokens["Nestor"],
    )
    assert response.status_code == 200

    mary_result = client.get(f"/posts/{mary_post['id']}", headers=access_tokens["Olga"])
    assert mary_result.status_code == 200
    assert mary_result.json()["like_count"] == 2
    assert mary_result.json()["dislike_count"] == 1

    nick_result = client.get(f"/posts/{nick_post['id']}", headers=access_tokens["Olga"])
    assert nick_result.status_code == 200
    assert nick_result.json()["like_count"] == 1
    assert nick_result.json()["dislike_count"] == 0

    response = client.put(
        f"/posts/{mary_post['id']}/reaction",
        json={"value": "like"},
        headers=access_tokens["Mary"],
    )
    assert response.status_code == 403


def test_repeated_and_switched_reactions(client, clock, access_tokens):
    post = create_post(
        client,
        access_tokens["Mary"],
        clock,
        "Mary post",
        topic=["Tech"],
        expires_in=30,
    ).json()

    first_reaction = client.put(
        f"/posts/{post['id']}/reaction",
        json={"value": "like"},
        headers=access_tokens["Nick"],
    )
    assert first_reaction.status_code == 200
    original_updated_at = first_reaction.json()["updated_at"]
    assert first_reaction.json()["likes"] == 1
    assert first_reaction.json()["dislikes"] == 0

    clock.advance(minutes=1)
    repeated_reaction = client.put(
        f"/posts/{post['id']}/reaction",
        json={"value": "like"},
        headers=access_tokens["Nick"],
    )
    assert repeated_reaction.status_code == 200
    assert repeated_reaction.json()["updated_at"] == original_updated_at
    assert repeated_reaction.json()["likes"] == 1
    assert repeated_reaction.json()["dislikes"] == 0

    switched_reaction = client.put(
        f"/posts/{post['id']}/reaction",
        json={"value": "dislike"},
        headers=access_tokens["Nick"],
    )
    assert switched_reaction.status_code == 200
    assert switched_reaction.json()["updated_at"] != original_updated_at
    assert switched_reaction.json()["likes"] == 0
    assert switched_reaction.json()["dislikes"] == 1


def test_tc12_tc13_comments_are_returned_with_post(client, clock, access_tokens):
    mary_post = create_post(
        client,
        access_tokens["Mary"],
        clock,
        "Mary post",
        topic=["Tech"],
        expires_in=30,
    ).json()

    for name in ["Nick", "Olga"]:
        response = client.put(
            f"/posts/{mary_post['id']}/reaction",
            json={"value": "like"},
            headers=access_tokens[name],
        )
        assert response.status_code == 200
    response = client.put(
        f"/posts/{mary_post['id']}/reaction",
        json={"value": "dislike"},
        headers=access_tokens["Nestor"],
    )
    assert response.status_code == 200

    for name in ["Nick", "Olga"]:
        for idx in range(2):
            response = client.post(
                f"/posts/{mary_post['id']}/comments",
                json={"body": f"{name} comment #{idx + 1}"},
                headers=access_tokens[name],
            )
            assert response.status_code == 201

    result = client.get(f"/posts/{mary_post['id']}", headers=access_tokens["Nick"])
    assert result.status_code == 200
    assert len(result.json()["comments"]) == 4
    assert result.json()["like_count"] == 2
    assert result.json()["dislike_count"] == 1


def test_tc14_tc15_topic_filter_returns_posts(client, clock, access_tokens):
    health_post = create_post(
        client,
        access_tokens["Nestor"],
        clock,
        "Nestor post",
        topic=["Health"],
        expires_in=10,
    )
    assert health_post.status_code == 201

    health_posts = client.get("/posts?topic=Health", headers=access_tokens["Olga"])
    assert health_posts.status_code == 200
    assert len(health_posts.json()) == 1
    assert health_posts.json()[0]["author"]["name"] == "Nestor"
    assert health_posts.json()[0]["topics"] == ["Health"]


def test_tc16_to_tc18_expired_post_rejects_interactions_but_readable(
    client, clock, access_tokens
):
    health_post = create_post(
        client,
        access_tokens["Nestor"],
        clock,
        "Nestor post",
        topic=["Health"],
        expires_in=10,
    ).json()

    response = client.post(
        f"/posts/{health_post['id']}/comments",
        json={"body": "Mary comment"},
        headers=access_tokens["Mary"],
    )
    assert response.status_code == 201

    clock.advance(minutes=15)
    response = client.post(
        f"/posts/{health_post['id']}/comments",
        json={"body": "Mary comment after expiry"},
        headers=access_tokens["Mary"],
    )
    assert response.status_code == 409

    response = client.put(
        f"/posts/{health_post['id']}/reaction",
        json={"value": "like"},
        headers=access_tokens["Mary"],
    )
    assert response.status_code == 409

    result = client.get(f"/posts/{health_post['id']}", headers=access_tokens["Mary"])
    assert result.status_code == 200
    assert len(result.json()["comments"]) == 1
    assert result.json()["author"]["name"] == "Nestor"
    assert result.json()["topics"] == ["Health"]


def test_tc19_expired_topic_filter_returns_empty_list(client, access_tokens):
    result = client.get(
        "/posts?topic=Sport&status=Expired", headers=access_tokens["Mary"]
    )
    assert result.status_code == 200
    assert result.json() == []


def test_tc20_most_active_topic_post_ignores_expired_posts(
    client, clock, access_tokens
):
    mary_post = create_post(
        client,
        access_tokens["Mary"],
        clock,
        "Mary post",
        topic=["Tech"],
        expires_in=10,
    ).json()
    nick_post = create_post(
        client,
        access_tokens["Nick"],
        clock,
        "Nick post",
        topic=["Tech"],
        expires_in=10,
    ).json()
    olga_post = create_post(
        client,
        access_tokens["Olga"],
        clock,
        "Olga post",
        topic=["Tech"],
        expires_in=10,
    ).json()

    for name in ["Nick", "Olga", "Nestor"]:
        response = client.put(
            f"/posts/{mary_post['id']}/reaction",
            json={"value": "like"},
            headers=access_tokens[name],
        )
        assert response.status_code == 200

    response = client.put(
        f"/posts/{nick_post['id']}/reaction",
        json={"value": "like"},
        headers=access_tokens["Nestor"],
    )
    assert response.status_code == 200

    most_active = client.get("/topics/Tech/most-active", headers=access_tokens["Olga"])
    assert most_active.status_code == 200
    assert len(most_active.json()) == 1
    assert most_active.json()[0]["author"]["name"] == "Mary"

    live_posts = client.get(
        "/posts?topic=Tech&status=Live", headers=access_tokens["Olga"]
    )
    assert live_posts.status_code == 200
    assert {post["id"] for post in live_posts.json()} == {
        mary_post["id"],
        nick_post["id"],
        olga_post["id"],
    }

    clock.advance(minutes=11)
    most_active_after_expiry = client.get(
        "/topics/Tech/most-active", headers=access_tokens["Olga"]
    )
    assert most_active_after_expiry.status_code == 200
    assert most_active_after_expiry.json() == []

    tech_posts = client.get(
        "/posts?topic=Tech&status=Live", headers=access_tokens["Olga"]
    )
    assert tech_posts.status_code == 200
    assert tech_posts.json() == []

    expired_posts = client.get(
        "/posts?topic=Tech&status=Expired", headers=access_tokens["Olga"]
    )
    assert expired_posts.status_code == 200
    assert {post["id"] for post in expired_posts.json()} == {
        mary_post["id"],
        nick_post["id"],
        olga_post["id"],
    }


def test_live_post_expiry_serialization_is_timezone_aware(client, clock, access_tokens):
    response = create_post(
        client,
        access_tokens["Mary"],
        clock,
        "Mary post",
        topic=["Tech"],
        expires_in=30,
    )
    assert response.status_code == 201

    live_posts = client.get(
        "/posts?topic=Tech&status=Live", headers=access_tokens["Olga"]
    )
    assert live_posts.status_code == 200
    for post in live_posts.json():
        expiry = datetime.fromisoformat(post["expires_at"].replace("Z", "+00:00"))
        assert expiry > clock()
