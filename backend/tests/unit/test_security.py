import pytest

from app.errors import NotAuthenticated
from app.security import create_token, hash_password, read_token, verify_password


def test_hash_is_not_the_password():
    assert hash_password("password") != "password"


def test_verify_password_accepts_correct_password():
    assert verify_password("password", hash_password("password")) is True


def test_verify_password_rejects_wrong_password():
    assert verify_password("wrong", hash_password("password")) is False


def test_verify_password_rejects_password_over_72_bytes():
    assert verify_password("x" * 73, hash_password("x" * 72)) is False


def test_read_token_returns_user_id():
    assert read_token(create_token(123)) == 123


def test_read_token_rejects_tampered_token():
    with pytest.raises(NotAuthenticated):
        read_token(create_token(123) + "invalid")


def test_read_token_rejects_garbage():
    with pytest.raises(NotAuthenticated):
        read_token("abc")


def test_read_token_rejects_expired_token(monkeypatch):
    monkeypatch.setattr("app.security.TOKEN_EXPIRE_MINUTES", -1)
    token = create_token(123)

    with pytest.raises(NotAuthenticated):
        read_token(token)
