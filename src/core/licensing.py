from datetime import datetime, date, timedelta, timezone
from pathlib import Path

from core.atlas import FileManager


# Configure one limit, or leave both as None to disable the limit.
LICENSE_EXPIRATION_DATE: str | None = None  # "YYYY-MM-DD", valid through this date
LICENSE_DURATION_DAYS: int | None = None  # Duration from the first launch


def _start_file_path() -> Path:
    return Path(
        FileManager(project_name="GravityEngine").user_data_path(
            "licensing/first_use.txt"
        )
    )


def _load_or_create_start_time(now: datetime) -> datetime:
    path = _start_file_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    try:
        with path.open("x", encoding="utf-8") as start_file:
            start_file.write(now.isoformat())
        return now
    except FileExistsError:
        try:
            start_time = datetime.fromisoformat(path.read_text(encoding="utf-8").strip())
        except ValueError as exc:
            raise ValueError(f"Invalid license start time in {path}") from exc

        if start_time.tzinfo is None:
            raise ValueError(f"License start time in {path} has no timezone")
        return start_time.astimezone(timezone.utc)


def check_license(now: datetime | None = None) -> bool:
    """Return whether the configured usage limit has not expired."""
    if LICENSE_EXPIRATION_DATE is not None and LICENSE_DURATION_DAYS is not None:
        raise ValueError(
            "Configure either LICENSE_EXPIRATION_DATE or LICENSE_DURATION_DAYS, not both"
        )

    if now is None:
        now = datetime.now(timezone.utc)
    elif now.tzinfo is None:
        raise ValueError("The 'now' datetime must include a timezone")
    else:
        now = now.astimezone(timezone.utc)

    if LICENSE_EXPIRATION_DATE is not None:
        try:
            expiration_date = date.fromisoformat(LICENSE_EXPIRATION_DATE)
        except ValueError as exc:
            raise ValueError("LICENSE_EXPIRATION_DATE must use YYYY-MM-DD format") from exc
        return now.astimezone().date() <= expiration_date

    if LICENSE_DURATION_DAYS is not None:
        if (
            isinstance(LICENSE_DURATION_DAYS, bool)
            or not isinstance(LICENSE_DURATION_DAYS, int)
            or LICENSE_DURATION_DAYS <= 0
        ):
            raise ValueError("LICENSE_DURATION_DAYS must be a positive integer")

        start_time = _load_or_create_start_time(now)
        return now < start_time + timedelta(days=LICENSE_DURATION_DAYS)

    return True
