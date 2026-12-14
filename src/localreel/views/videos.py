from contextlib import suppress
from typing import Any, ClassVar, get_args
from uuid import UUID

from sqlalchemy import ColumnElement, Row, Select, case, func, select
from sqlalchemy.orm import Session, sessionmaker

from localreel.adapters.orm import VideoORM
from localreel.domain.exceptions import InvalidTag
from localreel.domain.value_objects import Tag, VideoShape, VideoSource, VideoStatus
from localreel.views.dtos import (
    QueueItem,
    QueuePage,
    QueueStatus,
    QueueTotals,
    SavedLink,
    TagCount,
    TagCounts,
    VideoCard,
    VideoKind,
    VideoPage,
    VideoSort,
)


class VideoView:
    _MEDIA_URL_PREFIX: ClassVar[str] = "/media/"

    _TITLE: ClassVar[ColumnElement[str | None]] = case(
        (
            VideoORM.source.in_((VideoSource.FACEBOOK, VideoSource.INSTAGRAM)),
            func.coalesce(VideoORM.source_description, VideoORM.source_title),
        ),
        else_=func.coalesce(VideoORM.source_title, VideoORM.source_description),
    )

    _OTHER_ORDER: ClassVar[dict[VideoSort, VideoSort]] = {
        VideoSort.NEWEST: VideoSort.OLDEST,
        VideoSort.OLDEST: VideoSort.NEWEST,
    }

    # Downloading and failed first: the video to watch and the ones to act on.
    # A limit then cuts off waiting videos before any failed one.
    _QUEUE_ORDER: ClassVar[ColumnElement[int]] = case(
        {VideoStatus.DOWNLOADING: 0, VideoStatus.FAILED: 1},
        value=VideoORM.status,
        else_=2,
    )

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def _card_query(self) -> Select[tuple[Any, ...]]:
        return select(
            VideoORM.id,
            self._TITLE.label("title"),
            VideoORM.source_uploader,
            VideoORM.source_uploader_url,
            VideoORM.source_uploader_id,
            VideoORM.tags,
            VideoORM.source_tags,
            VideoORM.source_duration_sec,
            VideoORM.source_width,
            VideoORM.source_height,
            VideoORM.shape,
            VideoORM.source,
            VideoORM.source_url,
            VideoORM.file_path,
            VideoORM.thumbnail_path,
            VideoORM.created_at,
        ).where(VideoORM.status == VideoStatus.READY)

    def _card(self, row: Row[tuple[Any, ...]]) -> VideoCard:
        thumbnail_url = None
        if row.thumbnail_path is not None:
            thumbnail_url = self._MEDIA_URL_PREFIX + row.thumbnail_path
        # A keyword of several words is offered as one tag ("15 minute lunch"
        # as 15-minute-lunch); one that cannot be a tag is not offered.
        source_tags: list[str] = []
        for keyword in row.source_tags or ():
            with suppress(InvalidTag):
                name = Tag.parse("-".join(keyword.split())).name
                if name not in source_tags:
                    source_tags.append(name)
        return VideoCard(
            id=row.id,
            title=row.title,
            uploader=row.source_uploader,
            uploader_url=row.source_uploader_url,
            uploader_id=row.source_uploader_id,
            tags=row.tags,
            source_tags=source_tags,
            duration_sec=row.source_duration_sec,
            width=row.source_width,
            height=row.source_height,
            shape=row.shape,
            source=row.source,
            source_url=row.source_url,
            saved_at=row.created_at,
            playback_url=self._MEDIA_URL_PREFIX + row.file_path,
            thumbnail_url=thumbnail_url,
        )

    def get_video(self, video_id: UUID) -> VideoCard | None:
        query = self._card_query().where(VideoORM.id == video_id)

        with self._session_factory() as session:
            row = session.execute(query).one_or_none()

        return None if row is None else self._card(row)

    def list_videos(
        self,
        *,
        sort: VideoSort,
        after: UUID | None,
        before: UUID | None,
        limit: int,
        source: VideoSource | None,
        uploader_id: str | None,
        tags: frozenset[Tag],
        untagged: bool,
        kind: VideoKind | None,
    ) -> VideoPage:
        query = self._filtered(
            self._card_query(),
            source=source,
            uploader_id=uploader_id,
            tags=tags,
            untagged=untagged,
            kind=kind,
        )
        if before is None:
            return self._page(query, sort=sort, after=after, limit=limit)
        # The page before a video is the page after it in the other order,
        # flipped. Its cursor goes on backwards.
        page = self._page(
            query, sort=self._OTHER_ORDER[sort], after=before, limit=limit
        )
        return VideoPage(items=page.items[::-1], next_cursor=page.next_cursor)

    # One uploader's videos (source with uploader_id), the ones carrying every
    # tag given, or the untagged ones, and Shorts or Videos; the list and the
    # counts alike.
    @staticmethod
    def _filtered(
        query: Select[tuple[Any, ...]],
        *,
        source: VideoSource | None,
        uploader_id: str | None,
        tags: frozenset[Tag],
        untagged: bool,
        kind: VideoKind | None,
    ) -> Select[tuple[Any, ...]]:
        if source is not None:
            query = query.where(VideoORM.source == source)
        if uploader_id is not None:
            query = query.where(VideoORM.source_uploader_id == uploader_id)
        if tags:
            names = sorted(tag.name for tag in tags)
            query = query.where(VideoORM.tags.contains(names))
        if untagged:
            query = query.where(func.cardinality(VideoORM.tags) == 0)
        if kind is VideoKind.VIDEO:
            query = query.where(VideoORM.shape == VideoShape.LANDSCAPE)
        elif kind is VideoKind.SHORT:
            query = query.where(VideoORM.shape != VideoShape.LANDSCAPE)
        return query

    def _page(
        self,
        query: Select[tuple[Any, ...]],
        *,
        sort: VideoSort,
        after: UUID | None,
        limit: int,
    ) -> VideoPage:
        query = query.limit(limit + 1)
        if sort is VideoSort.NEWEST:
            query = query.order_by(VideoORM.id.desc())
            if after is not None:
                query = query.where(VideoORM.id < after)
        else:
            query = query.order_by(VideoORM.id.asc())
            if after is not None:
                query = query.where(VideoORM.id > after)

        with self._session_factory() as session:
            rows = session.execute(query).all()

        next_cursor = None
        if len(rows) > limit:
            rows = rows[:limit]
            next_cursor = rows[-1].id

        return VideoPage(
            items=[self._card(row) for row in rows], next_cursor=next_cursor
        )

    def tag_counts(
        self,
        *,
        source: VideoSource | None,
        uploader_id: str | None,
        tags: frozenset[Tag],
        untagged: bool,
        kind: VideoKind | None,
    ) -> TagCounts:
        def ready(query: Select[tuple[Any, ...]]) -> Select[tuple[Any, ...]]:
            return self._filtered(
                query.where(VideoORM.status == VideoStatus.READY),
                source=source,
                uploader_id=uploader_id,
                tags=tags,
                untagged=untagged,
                kind=kind,
            )

        names = ready(select(func.unnest(VideoORM.tags).label("name"))).subquery()
        count = func.count().label("count")
        tags_query = (
            select(names.c.name, count)
            .group_by(names.c.name)
            .order_by(count.desc(), names.c.name)
        )
        totals_query = ready(
            select(
                func.count().label("videos"),
                func.count()
                .filter(func.cardinality(VideoORM.tags) == 0)
                .label("untagged"),
            )
        )

        with self._session_factory() as session:
            tag_rows = session.execute(tags_query).all()
            totals = session.execute(totals_query).one()

        return TagCounts(
            tags=[TagCount(name=row.name, count=row.count) for row in tag_rows],
            videos=totals.videos,
            untagged=totals.untagged,
        )

    def list_queue(self, *, limit: int) -> QueuePage:
        # Window functions run before the limit, so every row carries the
        # totals of the whole queue, read in the same snapshot as the rows.
        def total(status: VideoStatus) -> ColumnElement[int]:
            return func.count().filter(VideoORM.status == status).over()

        query = (
            select(
                VideoORM.id,
                VideoORM.status,
                VideoORM.source_url,
                VideoORM.error,
                VideoORM.created_at,
                func.extract("epoch", func.now() - VideoORM.download_started_at).label(
                    "downloading_for"
                ),
                total(VideoStatus.PENDING).label("pending"),
                total(VideoStatus.DOWNLOADING).label("downloading"),
                total(VideoStatus.FAILED).label("failed"),
            )
            .where(VideoORM.status.in_(get_args(QueueStatus)))
            .order_by(self._QUEUE_ORDER, VideoORM.id.desc())
            .limit(limit)
        )

        with self._session_factory() as session:
            rows = session.execute(query).all()

        if not rows:
            return QueuePage(
                items=[], totals=QueueTotals(pending=0, downloading=0, failed=0)
            )
        items = [
            QueueItem(
                id=row.id,
                status=row.status,
                source_url=row.source_url,
                error=row.error,
                saved_at=row.created_at,
                # The worker's clock set the start: never below zero.
                downloading_for_sec=(
                    max(0, round(row.downloading_for))
                    if row.downloading_for is not None
                    else None
                ),
            )
            for row in rows
        ]
        totals = QueueTotals(
            pending=rows[0].pending,
            downloading=rows[0].downloading,
            failed=rows[0].failed,
        )
        return QueuePage(items=items, totals=totals)

    def saved_links(self, source_keys: list[str]) -> dict[str, SavedLink]:
        query = select(
            VideoORM.source_key, VideoORM.id, VideoORM.status, VideoORM.error
        ).where(
            VideoORM.source_key.in_(source_keys),
            # A REMOVED video waiting for cleanup is not what the link is now.
            VideoORM.status != VideoStatus.REMOVED,
        )

        with self._session_factory() as session:
            rows = session.execute(query).all()

        return {
            row.source_key: SavedLink(id=row.id, status=row.status, error=row.error)
            for row in rows
        }
