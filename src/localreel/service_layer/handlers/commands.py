import logging
from datetime import UTC, datetime

from localreel.domain.commands import (
    ChangeTags,
    MarkFailed,
    MarkReady,
    PurgeVideo,
    RemoveVideo,
    ResetDownload,
    RetryVideo,
    StartDownload,
    SubmitURL,
)
from localreel.domain.models.video import Video
from localreel.domain.unit_of_work import AbstractUnitOfWork

logger = logging.getLogger(__name__)


class SubmitURLHandler:
    def __init__(self, uow: AbstractUnitOfWork) -> None:
        self._uow = uow

    def __call__(self, cmd: SubmitURL) -> None:
        # A link saved already gets the tags added, and keeps its own (0015).
        saved_id = self._uow.videos.id_by_source_key(cmd.source_url.key)
        if saved_id is None:
            video = Video.create(
                id=cmd.video_id, source_url=cmd.source_url, tags=cmd.tags
            )
            self._uow.videos.add(video)
        else:
            self._uow.videos.get(saved_id, lock=True).add_tags(cmd.tags)


class StartDownloadHandler:
    def __init__(self, uow: AbstractUnitOfWork) -> None:
        self._uow = uow

    def __call__(self, cmd: StartDownload) -> None:
        video = self._uow.videos.get(cmd.video_id, lock=True)
        video.start_download(at=datetime.now(UTC))
        logger.info(
            "video %s from %s is downloading, attempt %s",
            video.id,
            video.source_url,
            video.attempts,
        )


class ResetDownloadHandler:
    def __init__(self, uow: AbstractUnitOfWork) -> None:
        self._uow = uow

    def __call__(self, cmd: ResetDownload) -> None:
        video = self._uow.videos.get(cmd.video_id, lock=True)
        video.reset_download()
        logger.info(
            "video %s from %s was interrupted on attempt %s; now %s",
            video.id,
            video.source_url,
            video.attempts,
            video.status,
        )


class MarkReadyHandler:
    def __init__(self, uow: AbstractUnitOfWork) -> None:
        self._uow = uow

    def __call__(self, cmd: MarkReady) -> None:
        video = self._uow.videos.get(cmd.video_id, lock=True)
        video.mark_ready(
            file_path=cmd.file_path,
            thumbnail_path=cmd.thumbnail_path,
            metadata=cmd.metadata,
        )
        logger.info(
            "video %s from %s is ready at %s",
            video.id,
            video.source_url,
            video.file_path,
        )


class MarkFailedHandler:
    def __init__(self, uow: AbstractUnitOfWork) -> None:
        self._uow = uow

    def __call__(self, cmd: MarkFailed) -> None:
        video = self._uow.videos.get(cmd.video_id, lock=True)
        video.mark_failed(cmd.reason)


class RetryVideoHandler:
    def __init__(self, uow: AbstractUnitOfWork) -> None:
        self._uow = uow

    def __call__(self, cmd: RetryVideo) -> None:
        video = self._uow.videos.get(cmd.video_id, lock=True)
        video.retry()


class RemoveVideoHandler:
    def __init__(self, uow: AbstractUnitOfWork) -> None:
        self._uow = uow

    def __call__(self, cmd: RemoveVideo) -> None:
        video = self._uow.videos.get(cmd.video_id, lock=True)
        video.remove()


class PurgeVideoHandler:
    def __init__(self, uow: AbstractUnitOfWork) -> None:
        self._uow = uow

    def __call__(self, cmd: PurgeVideo) -> None:
        video = self._uow.videos.get(cmd.video_id, lock=True)
        video.purge()


class ChangeTagsHandler:
    def __init__(self, uow: AbstractUnitOfWork) -> None:
        self._uow = uow

    def __call__(self, cmd: ChangeTags) -> None:
        video = self._uow.videos.get(cmd.video_id, lock=True)
        video.add_tags(cmd.add)
        video.remove_tags(cmd.remove)
