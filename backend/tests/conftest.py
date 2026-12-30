import os

os.environ["BATABASE_URL"] = "sqlite:///./test.db"

import pytest
from fastapi.testclient import TestClient
# test client lets you send http req without starting real server

from app.database import Base, engine
from app.main import app

@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    return TestClient(app)



