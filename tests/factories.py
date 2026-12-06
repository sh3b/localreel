from datetime import UTC, datetime
from typing import Any
from uuid import uuid7

import factory

from localreel.domain.models.video import Video
from localreel.domain.value_objects import SourceMetadata, SourceURL

# When a test's download starts: any fixed time.
STARTED = datetime(2026, 11, 1, 12, 0, tzinfo=UTC)


class VideoFactory(factory.Factory[Video]):
    """Use VideoFactory.build(): it is the form mypy types as Video."""

    class Meta:
        model = Video
        strategy = factory.BUILD_STRATEGY

    id = factory.LazyFunction(uuid7)
    source_url = "https://youtu.be/jNQXAC9IVRw"

    @classmethod
    def _build(cls, model_class: type[Video], *args: Any, **kwargs: Any) -> Video:
        # Through the domain's own constructor, so source and status are derived.
        return model_class.create(
            id=kwargs["id"], source_url=SourceURL.parse(kwargs["source_url"]), tags=()
        )


class SourceMetadataFactory(factory.Factory[SourceMetadata]):
    class Meta:
        model = SourceMetadata
        strategy = factory.BUILD_STRATEGY

    title = "Me at the zoo"
    description = "The first video on YouTube."
    uploader = "jawed"
    uploader_url = "https://www.youtube.com/@jawed"
    uploader_id = "UC4QobU6STFB0P71PMvOGN5A"
    tags = ("Me at the zoo", "elephants")
    view_count = 448473011
    duration_sec = 19
    width = 320
    height = 240
    raw = factory.LazyFunction(lambda: {"id": "jNQXAC9IVRw", "extractor": "youtube"})
