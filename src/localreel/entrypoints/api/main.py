import tomllib
from pathlib import Path

from fastapi import FastAPI

from localreel.containers import Container
from localreel.entrypoints.api.exceptions import register_exception_handlers
from localreel.entrypoints.api.routers import health, videos


def create_app(container: Container | None = None) -> FastAPI:
    container = container or Container()
    container.wire(modules=[health, videos])

    # The project isn't installed as a package (package = false), so there is
    # no package metadata to ask; the image keeps pyproject.toml too.
    with (Path(__file__).parents[4] / "pyproject.toml").open("rb") as file:
        version = tomllib.load(file)["project"]["version"]

    app = FastAPI(
        title="localreel",
        version=version,
        openapi_url="/api/openapi.json",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
    )
    app.include_router(health.router, prefix="/api")
    app.include_router(videos.router, prefix="/api")
    register_exception_handlers(app)
    return app
