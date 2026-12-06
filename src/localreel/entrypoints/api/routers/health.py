from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, Response, status

from localreel.containers import Container
from localreel.views.dtos import Health
from localreel.views.health import HealthView

router = APIRouter()


# For Docker's health check (the Dockerfile) and any monitor. A worker that
# crashes stops the whole container (start.sh), so the database is what's left
# to check.
@router.get(
    "/health",
    responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": Health}},
)
@inject
def health(
    response: Response,
    view: Annotated[HealthView, Depends(Provide[Container.health_view])],
) -> Health:
    if view.database_answers():
        return Health(status="ok", database="ok")
    response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return Health(status="unhealthy", database="unreachable")
