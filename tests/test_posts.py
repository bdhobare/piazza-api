from datetime import datetime, timedelta


def test_tc04_to_tc15_create_post_success(client, clock, access_tokens):
    posts = {}
    for idx, name in enumerate(["Olga", "Nick", "Mary"]):
        response = client.post(
            "/posts",
            json={
                "title": f"{name} post",
                "body": f"test body for {name}",
                "topics": ["Tech"],
                "expires_at": (
                    clock() + timedelta(minutes=30 * (idx + 1))
                ).timestamp(),  # Add some extra minutes
            },
            headers=access_tokens[name],
        )
        assert response.status_code == 201
        posts[name] = response.json()

    ## TC07 - Browse as Olga
    all_posts = client.get("/posts", headers=access_tokens["Olga"])
    assert all_posts.status_code == 200
    assert len(all_posts.json()) == 3
    for post in all_posts.json():
        assert post["comments"] == []
        assert post["like_count"] == 0
        assert post["dislike_count"] == 0

    ## TC08 - Nick and Olga like Mary’s post
    for name in ["Nick", "Olga"]:
        response = client.put(
            f"posts/{posts['Mary']['id']}/reaction",
            json={"value": "like"},
            headers=access_tokens[name],
        )
        assert response.status_code == 200

    ## TC09 - Nestor likes Nick’s post and dislikes Mary’s post
    response = client.put(
        f"posts/{posts['Nick']['id']}/reaction",
        json={"value": "like"},
        headers=access_tokens["Nestor"],
    )
    assert response.status_code == 200
    response = client.put(
        f"posts/{posts['Mary']['id']}/reaction",
        json={"value": "dislike"},
        headers=access_tokens["Nestor"],
    )
    assert response.status_code == 200

    ## TC10 - Counts show Mary with two likes and one dislike, and Nick with one like
    ## Browse as Olga
    mary_post = client.get(
        f"/posts/{posts['Mary']['id']}", headers=access_tokens["Olga"]
    )
    assert mary_post.status_code == 200
    assert mary_post.json()["like_count"] == 2
    assert mary_post.json()["dislike_count"] == 1
    nick_post = client.get(
        f"/posts/{posts['Nick']['id']}", headers=access_tokens["Olga"]
    )
    assert nick_post.status_code == 200
    assert nick_post.json()["like_count"] == 1
    assert nick_post.json()["dislike_count"] == 0

    ## TC11 - Mary’s attempt to like her own post is rejected
    response = client.put(
        f"posts/{posts['Mary']['id']}/reaction",
        json={"value": "like"},
        headers=access_tokens["Mary"],
    )
    assert response.status_code == 403

    ## TC12 - Nick and Olga each add at least two comments to Mary’s post
    ## Nick's comments
    for idx in range(2):
        response = client.post(
            f"posts/{posts['Mary']['id']}/comments",
            json={"body": f"Nick comment #{idx + 1}"},
            headers=access_tokens["Nick"],
        )
        assert response.status_code == 201

    ## Olga's comments
    for idx in range(2):
        response = client.post(
            f"posts/{posts['Mary']['id']}/comments",
            json={"body": f"Olga comment #{idx + 1}"},
            headers=access_tokens["Olga"],
        )
        assert response.status_code == 201

    ## TC13 - Browsing returns the correct reaction counts and comments - Mary's post
    ## Browse as Nick
    mary_post = client.get(
        f"/posts/{posts['Mary']['id']}", headers=access_tokens["Nick"]
    )
    assert mary_post.status_code == 200
    assert len(mary_post.json()["comments"]) == 4
    assert mary_post.json()["like_count"] == 2
    assert mary_post.json()["dislike_count"] == 1

    ## TC14 - Nestor creates a Health post
    nestor_post = client.post(
        "/posts",
        json={
            "title": f"{name} post",
            "body": f"test body for {name}",
            "topics": ["Health"],
            "expires_at": (clock() + timedelta(minutes=10)).timestamp(),
        },
        headers=access_tokens["Nestor"],
    )
    assert nestor_post.status_code == 201

    ## TC15 - Health browsing returns the appropriate Health post
    health_posts = client.get("/posts?topic=Health", headers=access_tokens["Olga"])
    assert health_posts.status_code == 200
    assert len(health_posts.json()) == 1
    assert health_posts.json()[0]["author"]["name"] == "Nestor"
    assert health_posts.json()[0]["topics"][0] == "Health"

    ## TC16 - Mary comments on Nestor’s live Health post
    response = client.post(
        f"posts/{nestor_post.json()['id']}/comments",
        json={"body": f"Mary comment"},
        headers=access_tokens["Mary"],
    )
    assert response.status_code == 201

    # TC17 -  Mary’s attempted reaction and comment after its expiry is rejected
    # Advance the clock past Nestor's 10min expiring time but before tech expiry (30m)
    clock.advance(minutes=15)
    response = client.post(
        f"posts/{nestor_post.json()['id']}/comments",
        json={"body": f"Mary comment - expired"},
        headers=access_tokens["Mary"],
    )
    assert response.status_code == 409
    
    response = client.put(
        f"posts/{nestor_post.json()['id']}/reaction",
        json={"value": "like"},
        headers=access_tokens["Mary"],
    )
    assert response.status_code == 409

    ## TC18 - 	The expired Health post remains readable with its existing comment
    expired_nestor_post = client.get(
        f"/posts/{nestor_post.json()['id']}", headers=access_tokens["Mary"]
    )
    assert expired_nestor_post.status_code == 200
    assert len(expired_nestor_post.json()["comments"]) == 1
    assert expired_nestor_post.json()["author"]["name"] == "Nestor"
    assert expired_nestor_post.json()["topics"][0] == "Health"

    # TC19 - Expired-post browsing for Sport returns an empty list when none exist
    sports_posts = client.get("/posts?topic=Sport&status=Expired", headers=access_tokens["Mary"])
    assert sports_posts.status_code == 200
    assert len(sports_posts.json()) == 0

    ## TC20 - Mary’s post is the most-active Tech post while the relevant Tech posts remain live
    most_active = client.get("/topics/Tech/most-active", headers=access_tokens["Olga"])
    assert most_active.status_code == 200
    assert len(most_active.json()) == 1
    assert most_active.json()[0]["author"]["name"] == "Mary"

    # Other tech posts are still Live
    tech_posts = client.get("/posts?topic=Tech", headers=access_tokens["Olga"])
    assert tech_posts.status_code == 200
    # Posts are live if the expiry time hasn't arrived
    for post in tech_posts.json():
        expiry = datetime.fromisoformat(post["expires_at"].replace("Z", "+00:00"))
        assert expiry > clock()