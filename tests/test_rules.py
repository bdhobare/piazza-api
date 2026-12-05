from datetime import datetime, timezone, timedelta
import rules
import pytest


def test_is_expired():
    expires_at = datetime(2026, 12, 5, 18, 0, tzinfo=timezone.utc)

    # 1 second before expiry
    assert (
        rules.is_expired(expires_at=expires_at, now=expires_at - timedelta(seconds=1))
        is False
    )
    # Exactly at expiry timestamp -> expired
    assert rules.is_expired(expires_at=expires_at, now=expires_at) is True
    # 1 second after expiry -> expired
    assert (
        rules.is_expired(expires_at=expires_at, now=expires_at + timedelta(seconds=1))
        is True
    )


@pytest.mark.parametrize(
    ("likes", "dislikes", "previous", "requested", "expected"),
    [
        (0, 0, None, "like", rules.ReactionTransition(1, 0, True)),
        (0, 0, None, "dislike", rules.ReactionTransition(0, 1, True)),
        (2, 1, "like", "like", rules.ReactionTransition(2, 1, False)),
        (2, 0, "like", "dislike", rules.ReactionTransition(1, 1, True)),
        (0, 2, "dislike", "like", rules.ReactionTransition(1, 1, True)),
    ],
)
def test_transition_reaction(likes, dislikes, previous, requested, expected):
    assert rules.transition_reaction(likes, dislikes, previous, requested) == expected
