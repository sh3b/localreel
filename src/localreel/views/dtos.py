from datetime import datetime
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

from localreel.domain.value_objects import VideoShape, VideoSource, VideoStatus


class VideoSort(StrEnum):
    NEWEST = "newest"
    OLDEST = "oldest"


class VideoKind(StrEnum):
    SHORT = "short"
    VIDEO = "video"


class VideoCard(BaseModel):
    id: UUID
    title: str | None
    uploader: str | None
    uploader_url: str | None
    # With source, who uploaded it: what the list filters on.
    uploader_id: str | None
    tags: list[str]
    # The site's keywords that can be tags, offered as suggestions.
    source_tags: list[str]
    duration_sec: int | None
    width: int | None
    height: int | None
    shape: VideoShape
    source: VideoSource
    source_url: str
    saved_at: datetime
    playback_url: str
    thumbnail_url: str | None


class TagCount(BaseModel):
    name: str
    count: int


# Of the ready videos: the ones the Library and the Feed show.
class TagCounts(BaseModel):
    # Most used first.
    tags: list[TagCount]
    videos: int
    untagged: int


class VideoPage(BaseModel):
    items: list[VideoCard]
    next_cursor: UUID | None


QueueStatus = Literal[VideoStatus.PENDING, VideoStatus.DOWNLOADING, VideoStatus.FAILED]


class QueueItem(BaseModel):
    id: UUID
    status: QueueStatus
    source_url: str
    error: str | None
    saved_at: datetime
    # While downloading: for how long, counted on the server, not by the
    # browser's clock. A stuck or very long download shows here.
    downloading_for_sec: int | None


class QueueTotals(BaseModel):
    pending: int
    downloading: int
    failed: int


class QueuePage(BaseModel):
    items: list[QueueItem]
    totals: QueueTotals


class SavedLink(BaseModel):
    id: UUID
    status: VideoStatus
    error: str | None


class Health(BaseModel):
    status: Literal["ok", "unhealthy"]
    database: Literal["ok", "unreachable"]
