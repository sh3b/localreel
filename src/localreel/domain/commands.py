from dataclasses import dataclass
from uuid import UUID

from localreel.domain.messages import Command
from localreel.domain.value_objects import SourceMetadata, SourceURL


@dataclass(frozen=True)
class SubmitURL(Command):
    # The new video's id, if the link is new: the caller tells a link it added
    # from one saved already by it.
    video_id: UUID
    source_url: SourceURL
    tags: tuple[str, ...]


@dataclass(frozen=True)
class StartDownload(Command):
    video_id: UUID


@dataclass(frozen=True)
class ResetDownload(Command):
    video_id: UUID


@dataclass(frozen=True)
class MarkReady(Command):
    video_id: UUID
    file_path: str
    thumbnail_path: str | None
    metadata: SourceMetadata


@dataclass(frozen=True)
class MarkFailed(Command):
    video_id: UUID
    reason: str


@dataclass(frozen=True)
class RetryVideo(Command):
    video_id: UUID


@dataclass(frozen=True)
class RemoveVideo(Command):
    video_id: UUID


@dataclass(frozen=True)
class PurgeVideo(Command):
    video_id: UUID


@dataclass(frozen=True)
class ChangeTags(Command):
    video_id: UUID
    add: tuple[str, ...]
    remove: tuple[str, ...]
