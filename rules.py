from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class ReactionTransition:
    likes: int
    dislikes: int
    changed: bool


def transition_reaction(
    likes: int,
    dislikes: int,
    previous_reaction: str | None,
    requested_reaction: str,
) -> ReactionTransition:
    if previous_reaction == requested_reaction:
        return ReactionTransition(likes, dislikes, changed=False)

    if previous_reaction == "like":
        likes -= 1
    elif previous_reaction == "dislike":
        dislikes -= 1

    if requested_reaction == "like":
        likes += 1
    else:
        dislikes += 1

    return ReactionTransition(likes, dislikes, changed=True)


def is_expired(expires_at: datetime, now: datetime) -> bool:
    """Both times should share the same timezone."""
    return now >= expires_at
