from contextlib import suppress
from typing import Annotated
from uuid import UUID, uuid7

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, Query, status
from fastapi.exceptions import RequestValidationError

from localreel.containers import Container
from localreel.domain.commands import ChangeTags, RemoveVideo, RetryVideo, SubmitURL
from localreel.domain.exceptions import (
    DuplicateVideo,
    InvalidStatusTransition,
    UnsupportedSource,
    VideoNotFound,
)
from localreel.domain.unit_of_work import AbstractUnitOfWork
from localreel.domain.value_objects import (
    SourceURL,
    Tag,
    VideoSource,
    VideoStatus,
)
from localreel.entrypoints.api.schemas.videos import (
    ChangeTagsRequest,
    SubmitOutcome,
    SubmitResult,
    SubmitURLRequest,
    SubmitURLsRequest,
)
from localreel.service_layer.message_bus import MessageBus
from localreel.views.dtos import (
    QueuePage,
    SavedLink,
    TagCounts,
    VideoCard,
    VideoKind,
    VideoPage,
    VideoSort,
)
from localreel.views.videos import VideoView

router = APIRouter()

OUTCOME_BY_STATUS: dict[VideoStatus, SubmitOutcome] = {
    VideoStatus.PENDING: "queued",
    VideoStatus.DOWNLOADING: "queued",
    VideoStatus.READY: "ready",
    VideoStatus.FAILED: "failed",
}


@router.post("/videos", status_code=status.HTTP_202_ACCEPTED)
@inject
def submit_url(
    body: SubmitURLRequest,
    uow: Annotated[AbstractUnitOfWork, Depends(Provide[Container.uow])],
    bus: Annotated[MessageBus, Depends(Provide[Container.message_bus])],
) -> None:
    source_url = SourceURL.parse(body.url)
    with uow:
        bus.handle(SubmitURL(video_id=uuid7(), source_url=source_url, tags=()))


@router.post("/videos/batch")
@inject
def submit_urls(
    body: SubmitURLsRequest,
    uow: Annotated[AbstractUnitOfWork, Depends(Provide[Container.uow])],
    bus: Annotated[MessageBus, Depends(Provide[Container.message_bus])],
    view: Annotated[VideoView, Depends(Provide[Container.video_view])],
) -> list[SubmitResult]:
    # 1. Parse: split the links into supported and unsupported. A word that
    # cannot be a tag is refused (422) before any link is saved.
    Tag.parse_all(body.tags)
    sources: dict[str, SourceURL] = {}
    unsupported: dict[str, str] = {}
    for url in body.urls:
        try:
            sources[url] = SourceURL.parse(url)
        except UnsupportedSource as exc:
            unsupported[url] = str(exc)

    # 2. Save: one transaction per link, so one bad link never undoes the others.
    # A new link becomes a video with the id sent; one saved already (before,
    # or earlier in this request) gets the tags. One saved by a request racing
    # this one raises DuplicateVideo, and its tags here are lost (0006).
    sent: set[UUID] = set()
    for source_url in sources.values():
        video_id = uuid7()
        sent.add(video_id)
        with suppress(DuplicateVideo):
            with uow:
                bus.handle(
                    SubmitURL(
                        video_id=video_id, source_url=source_url, tags=tuple(body.tags)
                    )
                )

    # 3. Read what each saved link is now.
    saved: dict[str, SavedLink] = view.saved_links(
        [source_url.key for source_url in sources.values()]
    )

    # 4. Answer every link, in the order sent.
    results = []
    for url in body.urls:
        if url in unsupported:
            results.append(
                SubmitResult(url=url, result="unsupported", reason=unsupported[url])
            )
            continue
        key = sources[url].key
        link = saved[key]
        # Only the first link to a video this request saved is "added": its
        # video has the id that link sent. A repeat of it in the same request
        # reports the video's status, like any link saved before.
        if link.id in sent:
            sent.remove(link.id)
            result: SubmitOutcome = "added"
        else:
            result = OUTCOME_BY_STATUS[link.status]
        results.append(
            SubmitResult(
                url=url,
                result=result,
                video_id=link.id,
                reason=link.error,
            )
        )
    return results


@router.post("/videos/{video_id}/retry", status_code=status.HTTP_202_ACCEPTED)
@inject
def retry_video(
    video_id: UUID,
    uow: Annotated[AbstractUnitOfWork, Depends(Provide[Container.uow])],
    bus: Annotated[MessageBus, Depends(Provide[Container.message_bus])],
) -> None:
    with uow:
        bus.handle(RetryVideo(video_id=video_id))


# Not /videos/failed/retry: /videos/{video_id}/retry would take that path.
@router.post("/videos/retry-failed", status_code=status.HTTP_202_ACCEPTED)
@inject
def retry_failed_videos(
    uow: Annotated[AbstractUnitOfWork, Depends(Provide[Container.uow])],
    bus: Annotated[MessageBus, Depends(Provide[Container.message_bus])],
) -> None:
    with uow(commit=False):
        video_ids = uow.videos.failed()
    for video_id in video_ids:
        with suppress(InvalidStatusTransition, VideoNotFound), uow:
            bus.handle(RetryVideo(video_id=video_id))


@router.post("/videos/tags", status_code=status.HTTP_204_NO_CONTENT)
@inject
def change_tags(
    body: ChangeTagsRequest,
    uow: Annotated[AbstractUnitOfWork, Depends(Provide[Container.uow])],
    bus: Annotated[MessageBus, Depends(Provide[Container.message_bus])],
) -> None:
    # One transaction per video; one removed meanwhile is skipped.
    for video_id in body.video_ids:
        with suppress(VideoNotFound), uow:
            bus.handle(
                ChangeTags(
                    video_id=video_id, add=tuple(body.add), remove=tuple(body.remove)
                )
            )


@router.delete("/videos/{video_id}", status_code=status.HTTP_204_NO_CONTENT)
@inject
def remove_video(
    video_id: UUID,
    uow: Annotated[AbstractUnitOfWork, Depends(Provide[Container.uow])],
    bus: Annotated[MessageBus, Depends(Provide[Container.message_bus])],
) -> None:
    with uow:
        bus.handle(RemoveVideo(video_id=video_id))


@router.get("/videos")
@inject
def list_videos(
    view: Annotated[VideoView, Depends(Provide[Container.video_view])],
    sort: VideoSort = VideoSort.NEWEST,
    after: UUID | None = None,
    before: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 24,
    # Together, one uploader's videos only.
    source: VideoSource | None = None,
    uploader_id: Annotated[str | None, Query(min_length=1)] = None,
    # Only the videos carrying every one.
    tag: Annotated[list[str] | None, Query()] = None,
    untagged: bool = False,
    # Shorts (tall or square) or Videos (wide); both when not given.
    kind: VideoKind | None = None,
) -> VideoPage:
    if after is not None and before is not None:
        # The shape of FastAPI's own 422, which the schema declares.
        raise RequestValidationError(
            [
                {
                    "type": "value_error",
                    "loc": ("query", "before"),
                    "msg": "Give after or before, not both",
                    "input": str(before),
                }
            ]
        )
    _check_filter(source, uploader_id, tag, untagged)
    return view.list_videos(
        sort=sort,
        after=after,
        before=before,
        limit=limit,
        source=source,
        uploader_id=uploader_id,
        tags=Tag.parse_all(tag or []),
        untagged=untagged,
        kind=kind,
    )


# The filters GET /videos and GET /tags share. The 422s are in the shape of
# FastAPI's own, which the schema declares.
def _check_filter(
    source: VideoSource | None,
    uploader_id: str | None,
    tag: list[str] | None,
    untagged: bool,
) -> None:
    if (source is None) != (uploader_id is None):
        raise RequestValidationError(
            [
                {
                    "type": "value_error",
                    "loc": ("query", "source" if source is None else "uploader_id"),
                    "msg": "Give source and uploader_id together",
                    "input": None,
                }
            ]
        )
    if tag and untagged:
        raise RequestValidationError(
            [
                {
                    "type": "value_error",
                    "loc": ("query", "untagged"),
                    "msg": "Give tag or untagged, not both",
                    "input": True,
                }
            ]
        )


@router.get("/videos/queue")
@inject
def list_queue(
    view: Annotated[VideoView, Depends(Provide[Container.video_view])],
    limit: Annotated[int, Query(ge=1, le=100)] = 24,
) -> QueuePage:
    return view.list_queue(limit=limit)


# After /videos/queue: this path would take that one.
@router.get("/videos/{video_id}")
@inject
def get_video(
    video_id: UUID,
    view: Annotated[VideoView, Depends(Provide[Container.video_view])],
) -> VideoCard:
    card = view.get_video(video_id)
    if card is None:
        raise VideoNotFound(f"Video {video_id} not found")
    return card


@router.get("/tags")
@inject
def tag_counts(
    view: Annotated[VideoView, Depends(Provide[Container.video_view])],
    # The same filters as GET /videos: the counts of the list it shows.
    source: VideoSource | None = None,
    uploader_id: Annotated[str | None, Query(min_length=1)] = None,
    tag: Annotated[list[str] | None, Query()] = None,
    untagged: bool = False,
    kind: VideoKind | None = None,
) -> TagCounts:
    _check_filter(source, uploader_id, tag, untagged)
    return view.tag_counts(
        source=source,
        uploader_id=uploader_id,
        tags=Tag.parse_all(tag or []),
        untagged=untagged,
        kind=kind,
    )
