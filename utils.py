from datetime import datetime, timezone
from sqlalchemy.types import TypeDecorator
from sqlalchemy import DateTime

class AwareDateTime(TypeDecorator):
    '''
    Stores datetimes as naive UTC and returns them tz-aware (UTC).
    SQLite drops tzinfo on read, so we normalise both directions here.
    '''
    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("Naive datetimes are not allowed; use a timezone-aware datetime.")
        return value.astimezone(timezone.utc).replace(tzinfo=None)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return value.replace(tzinfo=timezone.utc)


class RealClock:
    def __call__(self) -> datetime:
        return datetime.now(timezone.utc)

def get_clock() -> RealClock:
    return RealClock()