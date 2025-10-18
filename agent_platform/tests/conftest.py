import os
import pytest
from unittest.mock import MagicMock
# Provide a lightweight fallback if SQLAlchemy is unavailable in the test environment
try:
    from sqlalchemy.orm import declarative_base
except ModuleNotFoundError:  # pragma: no cover - simple shim for missing optional dependency
    def declarative_base():  # type: ignore
        class Base:
            metadata = None

            def __init_subclass__(cls, **kwargs):
                return super().__init_subclass__(**kwargs)

        return Base

# Set environment variables before any imports
os.environ["SUPABASE_URL"] = "mock://url"
os.environ["SECRET_KEY"] = "test-secret-key"
os.environ["SUPABASE_KEY"] = "mock-key"

# Create mock Base class
MockBase = declarative_base()

# Mock the database Base
# Inject lightweight stubs for optional third-party modules
import sys
import types

if "pydantic" not in sys.modules:
    pydantic_stub = types.ModuleType("pydantic")

    class _BaseModel:
        def __init__(self, **data):
            for key, value in data.items():
                setattr(self, key, value)

    pydantic_stub.BaseModel = _BaseModel
    sys.modules["pydantic"] = pydantic_stub

if "smolagents" not in sys.modules:
    smolagents_stub = types.ModuleType("smolagents")

    class _DummyModel:
        def __init__(self, *args, **kwargs):
            pass

    class _DummyAgent:
        def __init__(self, *args, **kwargs):
            self.tools = kwargs.get("tools", [])

        def run(self, *args, **kwargs):
            return ""

        def stop(self):
            return None

    class _DummyTool:
        def __init__(self, *args, **kwargs):
            pass

        def run(self, *args, **kwargs):
            return ""

    smolagents_stub.CodeAgent = _DummyAgent
    smolagents_stub.HfApiModel = _DummyModel
    smolagents_stub.DuckDuckGoSearchTool = _DummyTool
    sys.modules["smolagents"] = smolagents_stub

import agent_platform.core.models.database
agent_platform.core.models.database.Base = MockBase

# Now we can safely import our app modules
from agent_platform.main import app, get_current_user
from agent_platform.core.models.user import User
from agent_platform.core.models.agent import Agent
from agent_platform.core.auth import create_access_token

@pytest.fixture
def db_session():
    session = MagicMock()
    return session

@pytest.fixture
def test_user(db_session):
    user = User(
        id="test-user-id",
        username="testuser",
        email="test@example.com",
        password_hash="hashedpassword"
    )
    db_session.query(User).filter.return_value.first.return_value = user
    return user

@pytest.fixture
def auth_token(test_user):
    return create_access_token({"sub": test_user.id})

@pytest.fixture
def mock_current_user(test_user):
    async def override_get_current_user():
        return test_user
    return override_get_current_user

@pytest.fixture
def override_get_db(db_session):
    def _get_db():
        yield db_session
    return _get_db

@pytest.fixture
def client(override_get_db, mock_current_user):
    app.dependency_overrides = {}
    app.dependency_overrides["get_db"] = override_get_db
    app.dependency_overrides["get_current_user"] = mock_current_user
    from fastapi.testclient import TestClient
    test_client = TestClient(app)
    yield test_client
    app.dependency_overrides = {}
