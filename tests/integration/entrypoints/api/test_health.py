from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from localreel.containers import Container
from localreel.views.health import HealthView


def test_answers_ok_when_the_database_answers(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_answers_503_when_the_database_cannot_be_reached(
    client: TestClient, container: Container
) -> None:
    # Port 1: nothing listens there, so connecting is refused at once.
    engine = create_engine("postgresql+psycopg://localreel:x@127.0.0.1:1/localreel")
    with container.health_view.override(HealthView(sessionmaker(engine))):
        response = client.get("/api/health")

    assert response.status_code == 503
    assert response.json() == {"status": "unhealthy", "database": "unreachable"}
