import pytest

from app.core.config import BACKEND_DIR, Settings
from app.core.errors import ApiError
from app.services.pagination import decode_cursor, encode_cursor


def test_cursor_roundtrip() -> None:
    payload = {"u": "2026-10-01T09:00:00+00:00", "i": "abc", "s": 3}
    cursor = encode_cursor(payload)
    assert "=" not in cursor
    assert decode_cursor(cursor) == payload


@pytest.mark.parametrize("cursor", ["%%%", "bm90IGpzb24", "WzFd"])  # bad base64, not JSON, JSON list
def test_cursor_invalid(cursor: str) -> None:
    with pytest.raises(ApiError) as exc:
        decode_cursor(cursor)
    assert exc.value.code == "VALIDATION_ERROR"


def test_settings_parsing() -> None:
    settings = Settings(_env_file=None, frontend_origins="http://a, http://b ,", data_dir="../data")  # type: ignore[call-arg]
    assert settings.frontend_origins == ["http://a", "http://b"]
    assert settings.data_dir == (BACKEND_DIR / "../data").resolve()
    assert settings.questions_per_minute == 10


def test_mock_scenarios_only_in_dev_mock() -> None:
    assert Settings(_env_file=None, app_env="dev", qa_mode="mock").mock_scenarios_enabled  # type: ignore[call-arg]
    assert not Settings(_env_file=None, app_env="demo", qa_mode="mock").mock_scenarios_enabled  # type: ignore[call-arg]
