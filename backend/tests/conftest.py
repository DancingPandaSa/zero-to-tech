import pytest
from fastapi.testclient import TestClient

from main import app
from repositories.knowledge_repository import load_knowledge


@pytest.fixture
def client():
    with TestClient(app) as test_client:   # "with" runs startup, which validates the data files
        yield test_client


@pytest.fixture(scope="session")
def knowledge():
    return load_knowledge()
