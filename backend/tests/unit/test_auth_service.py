from unittest.mock import Mock

import pytest
from sqlalchemy.exc import IntegrityError

from app.errors import Conflict
from app.routes import auth
from app.schemas import RegisterRequest

def test_register_rolls_back_when_email_is_taken():
    db = Mock()
    db.commit.side_effect = IntegrityError("insert", {}, Exception("duplicate"))

    with pytest.raises(Conflict):
        register_req = RegisterRequest(email="a@example.com", password="password")
        auth.register(register_req, db)

    db.rollback.assert_called_once()

def test_register_saves_user_without_rollback():
    db = Mock()
    register_req = RegisterRequest(email="a@example.com", password="password")

    user = auth.register(register_req, db)

    db.add.assert_called_once_with(user)
    db.commit.assert_called_once()
    db.rollback.assert_not_called()
