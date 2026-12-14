from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid7

import pytest
from sqlalchemy.orm import Session

from localreel.adapters.orm import VideoORM
from localreel.adapters.repository import PostgresVideoRepository
from localreel.domain.models.video import Video
from localreel.domain.value_objects import (
    SourceMetadata,
    Tag,
    VideoShape,
    VideoSource,
    VideoStatus,
)
from localreel.views.dtos import (
    QueueTotals,
    SavedLink,
    TagCount,
    VideoCard,
    VideoKind,
    VideoPage,
    VideoSort,
)
from localreel.views.videos import VideoView
from tests.factories import STARTED, SourceMetadataFactory, VideoFactory


class TestListVideos:
    def test_returns_a_card_for_a_ready_video(
        self, session: Session, video_view: VideoView
    ) -> None:
        video = self._ready(session, "https://youtu.be/jNQXAC9IVRw")

        [card] = self._cards(video_view)

        assert card.id == video.id
        assert card.title == "Me at the zoo"
        assert card.uploader == "jawed"
        assert card.uploader_url == "https://www.youtube.com/@jawed"
        assert card.uploader_id == "UC4QobU6STFB0P71PMvOGN5A"
        assert card.duration_sec == 19
        assert (card.width, card.height) == (320, 240)
        assert card.source is VideoSource.YOUTUBE
        assert card.source_url == "https://youtu.be/jNQXAC9IVRw"
        assert card.saved_at == session.get_one(VideoORM, video.id).created_at
        assert card.playback_url == f"/media/{video.id}.webm"
        assert card.thumbnail_url == f"/media/{video.id}.webp"

    def test_a_card_carries_its_tags(
        self, session: Session, video_view: VideoView
    ) -> None:
        self._ready(session, "https://youtu.be/jNQXAC9IVRw", tags=["pasta cooking"])

        [card] = self._cards(video_view)

        assert card.tags == ["cooking", "pasta"]

    def test_offers_the_sites_tags_that_can_be_tags(
        self, session: Session, video_view: VideoView
    ) -> None:
        metadata = SourceMetadataFactory.build(
            tags=("15 Minute Lunch", "#Shorts", "c++", "kwo.owk", "15 minute lunch", "")
        )
        self._ready(session, "https://youtu.be/jNQXAC9IVRw", metadata=metadata)

        [card] = self._cards(video_view)

        assert card.source_tags == ["15-minute-lunch", "shorts"]

    def test_leaves_out_videos_that_are_not_ready(
        self, session: Session, video_view: VideoView
    ) -> None:
        repository = PostgresVideoRepository(session)
        repository.add(VideoFactory.build(source_url="https://youtu.be/dQw4w9WgXcQ"))
        downloading = VideoFactory.build(source_url="https://youtu.be/9bZkp7q19f0")
        repository.add(downloading)
        downloading.start_download(at=STARTED)
        repository.save(downloading)
        session.commit()

        assert self._cards(video_view) == []

    def test_lists_the_newest_first(
        self, session: Session, video_view: VideoView
    ) -> None:
        older = self._ready(session, "https://youtu.be/jNQXAC9IVRw")
        newer = self._ready(session, "https://youtu.be/dQw4w9WgXcQ")

        cards = self._cards(video_view)

        assert [card.id for card in cards] == [newer.id, older.id]

    def test_lists_the_oldest_first_when_asked(
        self, session: Session, video_view: VideoView
    ) -> None:
        older = self._ready(session, "https://youtu.be/jNQXAC9IVRw")
        newer = self._ready(session, "https://youtu.be/dQw4w9WgXcQ")

        cards = self._cards(video_view, sort=VideoSort.OLDEST)

        assert [card.id for card in cards] == [older.id, newer.id]

    def test_a_full_page_points_to_the_next_one(
        self, session: Session, video_view: VideoView
    ) -> None:
        self._ready(session, "https://youtu.be/jNQXAC9IVRw")
        middle = self._ready(session, "https://youtu.be/dQw4w9WgXcQ")
        newest = self._ready(session, "https://youtu.be/9bZkp7q19f0")

        page = video_view.list_videos(
            sort=VideoSort.NEWEST,
            after=None,
            before=None,
            limit=2,
            source=None,
            uploader_id=None,
            tags=frozenset(),
            untagged=False,
            kind=None,
        )

        assert [card.id for card in page.items] == [newest.id, middle.id]
        assert page.next_cursor == middle.id

    def test_the_last_page_has_no_cursor_even_when_full(
        self, session: Session, video_view: VideoView
    ) -> None:
        self._ready(session, "https://youtu.be/jNQXAC9IVRw")
        self._ready(session, "https://youtu.be/dQw4w9WgXcQ")

        page = video_view.list_videos(
            sort=VideoSort.NEWEST,
            after=None,
            before=None,
            limit=2,
            source=None,
            uploader_id=None,
            tags=frozenset(),
            untagged=False,
            kind=None,
        )

        assert len(page.items) == 2
        assert page.next_cursor is None

    def test_continues_after_the_cursor_newest_first(
        self, session: Session, video_view: VideoView
    ) -> None:
        oldest = self._ready(session, "https://youtu.be/jNQXAC9IVRw")
        middle = self._ready(session, "https://youtu.be/dQw4w9WgXcQ")
        self._ready(session, "https://youtu.be/9bZkp7q19f0")

        cards = self._cards(video_view, after=middle.id)

        assert [card.id for card in cards] == [oldest.id]

    def test_continues_after_the_cursor_oldest_first(
        self, session: Session, video_view: VideoView
    ) -> None:
        self._ready(session, "https://youtu.be/jNQXAC9IVRw")
        middle = self._ready(session, "https://youtu.be/dQw4w9WgXcQ")
        newest = self._ready(session, "https://youtu.be/9bZkp7q19f0")

        cards = self._cards(video_view, sort=VideoSort.OLDEST, after=middle.id)

        assert [card.id for card in cards] == [newest.id]

    def test_goes_back_from_the_cursor_newest_first(
        self, session: Session, video_view: VideoView
    ) -> None:
        self._ready(session, "https://youtu.be/jNQXAC9IVRw")
        middle = self._ready(session, "https://youtu.be/dQw4w9WgXcQ")
        newer = self._ready(session, "https://youtu.be/9bZkp7q19f0")
        newest = self._ready(session, "https://youtu.be/kJQP7kiw5Fk")

        cards = self._cards(video_view, before=middle.id)

        assert [card.id for card in cards] == [newest.id, newer.id]

    def test_goes_back_from_the_cursor_oldest_first(
        self, session: Session, video_view: VideoView
    ) -> None:
        oldest = self._ready(session, "https://youtu.be/jNQXAC9IVRw")
        older = self._ready(session, "https://youtu.be/dQw4w9WgXcQ")
        middle = self._ready(session, "https://youtu.be/9bZkp7q19f0")

        cards = self._cards(video_view, sort=VideoSort.OLDEST, before=middle.id)

        assert [card.id for card in cards] == [oldest.id, older.id]

    def test_a_full_page_back_points_to_the_one_before_it(
        self, session: Session, video_view: VideoView
    ) -> None:
        middle = self._ready(session, "https://youtu.be/jNQXAC9IVRw")
        newer = self._ready(session, "https://youtu.be/dQw4w9WgXcQ")
        self._ready(session, "https://youtu.be/9bZkp7q19f0")

        page = video_view.list_videos(
            sort=VideoSort.NEWEST,
            after=None,
            before=middle.id,
            limit=1,
            source=None,
            uploader_id=None,
            tags=frozenset(),
            untagged=False,
            kind=None,
        )

        assert [card.id for card in page.items] == [newer.id]
        assert page.next_cursor == newer.id

    def test_going_back_from_the_first_video_finds_nothing(
        self, session: Session, video_view: VideoView
    ) -> None:
        self._ready(session, "https://youtu.be/jNQXAC9IVRw")
        newest = self._ready(session, "https://youtu.be/dQw4w9WgXcQ")

        page = video_view.list_videos(
            sort=VideoSort.NEWEST,
            after=None,
            before=newest.id,
            limit=24,
            source=None,
            uploader_id=None,
            tags=frozenset(),
            untagged=False,
            kind=None,
        )

        assert page.items == []
        assert page.next_cursor is None

    def test_lists_only_the_videos_of_one_uploader(
        self, session: Session, video_view: VideoView
    ) -> None:
        jawed = self._ready(session, "https://youtu.be/jNQXAC9IVRw")
        self._ready(
            session,
            "https://youtu.be/dQw4w9WgXcQ",
            metadata=SourceMetadataFactory.build(
                uploader_id="UCuAXFkgsw1L7xaCfnd5JJOw"
            ),
        )
        # The same id on another site is someone else.
        self._ready(session, "https://www.instagram.com/reel/Chunk8-jurw/")

        cards = self._cards(
            video_view,
            source=VideoSource.YOUTUBE,
            uploader_id="UC4QobU6STFB0P71PMvOGN5A",
        )

        assert [card.id for card in cards] == [jawed.id]

    def test_continues_after_the_cursor_with_one_uploader(
        self, session: Session, video_view: VideoView
    ) -> None:
        oldest = self._ready(session, "https://youtu.be/jNQXAC9IVRw")
        self._ready(
            session,
            "https://youtu.be/dQw4w9WgXcQ",
            metadata=SourceMetadataFactory.build(
                uploader_id="UCuAXFkgsw1L7xaCfnd5JJOw"
            ),
        )
        newest = self._ready(session, "https://youtu.be/9bZkp7q19f0")

        cards = self._cards(
            video_view,
            after=newest.id,
            source=VideoSource.YOUTUBE,
            uploader_id="UC4QobU6STFB0P71PMvOGN5A",
        )

        assert [card.id for card in cards] == [oldest.id]

    def test_goes_back_from_the_cursor_with_one_uploader(
        self, session: Session, video_view: VideoView
    ) -> None:
        oldest = self._ready(session, "https://youtu.be/jNQXAC9IVRw")
        self._ready(
            session,
            "https://youtu.be/dQw4w9WgXcQ",
            metadata=SourceMetadataFactory.build(
                uploader_id="UCuAXFkgsw1L7xaCfnd5JJOw"
            ),
        )
        newest = self._ready(session, "https://youtu.be/9bZkp7q19f0")

        cards = self._cards(
            video_view,
            sort=VideoSort.OLDEST,
            before=newest.id,
            source=VideoSource.YOUTUBE,
            uploader_id="UC4QobU6STFB0P71PMvOGN5A",
        )

        assert [card.id for card in cards] == [oldest.id]

    def test_lists_only_the_videos_with_every_tag(
        self, session: Session, video_view: VideoView
    ) -> None:
        both = self._ready(
            session, "https://youtu.be/jNQXAC9IVRw", tags=["cooking pasta"]
        )
        self._ready(session, "https://youtu.be/dQw4w9WgXcQ", tags=["cooking"])
        self._ready(session, "https://youtu.be/9bZkp7q19f0")

        cards = self._cards(video_view, tags=frozenset({Tag("cooking"), Tag("pasta")}))

        assert [card.id for card in cards] == [both.id]

    @pytest.mark.parametrize(
        ("width", "height", "shape"),
        [
            (1080, 1920, VideoShape.PORTRAIT),
            (1080, 1080, VideoShape.SQUARE),
            (3840, 2160, VideoShape.LANDSCAPE),
        ],
    )
    def test_a_card_carries_its_shape(
        self,
        session: Session,
        video_view: VideoView,
        width: int,
        height: int,
        shape: VideoShape,
    ) -> None:
        metadata = SourceMetadataFactory.build(width=width, height=height)
        self._ready(session, "https://youtu.be/jNQXAC9IVRw", metadata=metadata)

        [card] = self._cards(video_view)

        assert card.shape is shape

    def test_shorts_are_tall_square_or_of_unknown_size(
        self, session: Session, video_view: VideoView
    ) -> None:
        def sized(url: str, width: int | None, height: int | None) -> Video:
            metadata = SourceMetadataFactory.build(width=width, height=height)
            return self._ready(session, url, metadata=metadata)

        tall = sized("https://youtu.be/jNQXAC9IVRw", 720, 1280)
        square = sized("https://youtu.be/dQw4w9WgXcQ", 1100, 1000)
        unknown = sized("https://youtu.be/9bZkp7q19f0", None, None)
        wide = sized("https://youtu.be/kJQP7kiw5Fk", 1101, 1000)

        shorts = self._cards(video_view, sort=VideoSort.OLDEST, kind=VideoKind.SHORT)
        videos = self._cards(video_view, kind=VideoKind.VIDEO)

        assert [card.id for card in shorts] == [tall.id, square.id, unknown.id]
        assert [card.id for card in videos] == [wide.id]

    def test_a_kind_and_a_tag_both_apply_across_pages(
        self, session: Session, video_view: VideoView
    ) -> None:
        tall = SourceMetadataFactory.build(width=720, height=1280)
        first = self._ready(
            session, "https://youtu.be/jNQXAC9IVRw", metadata=tall, tags=["cooking"]
        )
        self._ready(session, "https://youtu.be/dQw4w9WgXcQ", tags=["cooking"])
        self._ready(session, "https://youtu.be/9bZkp7q19f0", metadata=tall)
        second = self._ready(
            session, "https://youtu.be/kJQP7kiw5Fk", metadata=tall, tags=["cooking"]
        )

        def page(after: UUID | None) -> VideoPage:
            return video_view.list_videos(
                sort=VideoSort.OLDEST,
                after=after,
                before=None,
                limit=1,
                source=None,
                uploader_id=None,
                tags=frozenset({Tag("cooking")}),
                untagged=False,
                kind=VideoKind.SHORT,
            )

        one = page(None)
        two = page(one.next_cursor)

        assert [card.id for card in one.items] == [first.id]
        assert [card.id for card in two.items] == [second.id]
        assert two.next_cursor is None

    def test_lists_only_the_untagged_videos(
        self, session: Session, video_view: VideoView
    ) -> None:
        self._ready(session, "https://youtu.be/jNQXAC9IVRw", tags=["cooking"])
        untagged = self._ready(session, "https://youtu.be/dQw4w9WgXcQ")

        cards = self._cards(video_view, untagged=True)

        assert [card.id for card in cards] == [untagged.id]

    def test_a_tag_and_the_uploader_both_apply(
        self, session: Session, video_view: VideoView
    ) -> None:
        theirs = self._ready(session, "https://youtu.be/jNQXAC9IVRw", tags=["cooking"])
        self._ready(
            session,
            "https://youtu.be/dQw4w9WgXcQ",
            metadata=SourceMetadataFactory.build(
                uploader_id="UCuAXFkgsw1L7xaCfnd5JJOw"
            ),
            tags=["cooking"],
        )
        self._ready(session, "https://youtu.be/9bZkp7q19f0")

        cards = self._cards(
            video_view,
            source=VideoSource.YOUTUBE,
            uploader_id="UC4QobU6STFB0P71PMvOGN5A",
            tags=frozenset({Tag("cooking")}),
        )

        assert [card.id for card in cards] == [theirs.id]

    def test_continues_after_the_cursor_with_a_tag(
        self, session: Session, video_view: VideoView
    ) -> None:
        oldest = self._ready(session, "https://youtu.be/jNQXAC9IVRw", tags=["cooking"])
        self._ready(session, "https://youtu.be/dQw4w9WgXcQ")
        newest = self._ready(session, "https://youtu.be/9bZkp7q19f0", tags=["cooking"])

        cards = self._cards(
            video_view, after=newest.id, tags=frozenset({Tag("cooking")})
        )

        assert [card.id for card in cards] == [oldest.id]

    def test_goes_back_from_the_cursor_with_a_tag(
        self, session: Session, video_view: VideoView
    ) -> None:
        oldest = self._ready(session, "https://youtu.be/jNQXAC9IVRw", tags=["cooking"])
        self._ready(session, "https://youtu.be/dQw4w9WgXcQ")
        newest = self._ready(session, "https://youtu.be/9bZkp7q19f0", tags=["cooking"])

        cards = self._cards(
            video_view,
            sort=VideoSort.OLDEST,
            before=newest.id,
            tags=frozenset({Tag("cooking")}),
        )

        assert [card.id for card in cards] == [oldest.id]

    def test_facebook_titles_come_from_the_description(
        self, session: Session, video_view: VideoView
    ) -> None:
        self._ready(
            session,
            "https://www.facebook.com/watch/?v=10153231379946729",
            metadata=SourceMetadataFactory.build(
                title="Video", description="A caption worth reading"
            ),
        )

        [card] = self._cards(video_view)

        assert card.title == "A caption worth reading"

    def test_instagram_titles_come_from_the_description(
        self, session: Session, video_view: VideoView
    ) -> None:
        self._ready(
            session,
            "https://www.instagram.com/reel/Chunk8-jurw/",
            metadata=SourceMetadataFactory.build(
                title="Video by instagram", description="A caption worth reading"
            ),
        )

        [card] = self._cards(video_view)

        assert card.title == "A caption worth reading"

    def test_falls_back_to_the_description_without_a_title(
        self, session: Session, video_view: VideoView
    ) -> None:
        self._ready(
            session,
            "https://youtu.be/jNQXAC9IVRw",
            metadata=SourceMetadataFactory.build(title=None, description="Only this"),
        )

        [card] = self._cards(video_view)

        assert card.title == "Only this"

    def test_has_no_thumbnail_url_without_a_thumbnail(
        self, session: Session, video_view: VideoView
    ) -> None:
        self._ready(session, "https://youtu.be/jNQXAC9IVRw", thumbnail=False)

        [card] = self._cards(video_view)

        assert card.thumbnail_url is None

    @staticmethod
    def _cards(
        video_view: VideoView,
        sort: VideoSort = VideoSort.NEWEST,
        after: UUID | None = None,
        before: UUID | None = None,
        source: VideoSource | None = None,
        uploader_id: str | None = None,
        tags: frozenset[Tag] = frozenset(),
        untagged: bool = False,
        kind: VideoKind | None = None,
    ) -> list[VideoCard]:
        page = video_view.list_videos(
            sort=sort,
            after=after,
            before=before,
            limit=24,
            source=source,
            uploader_id=uploader_id,
            tags=tags,
            untagged=untagged,
            kind=kind,
        )
        return page.items

    @staticmethod
    def _ready(
        session: Session,
        source_url: str,
        metadata: SourceMetadata | None = None,
        thumbnail: bool = True,
        tags: Iterable[str] = (),
    ) -> Video:
        repository = PostgresVideoRepository(session)
        video = VideoFactory.build(source_url=source_url)
        video.add_tags(tags)
        repository.add(video)
        video.start_download(at=STARTED)
        video.mark_ready(
            file_path=f"{video.id}.webm",
            thumbnail_path=f"{video.id}.webp" if thumbnail else None,
            metadata=metadata or SourceMetadataFactory.build(),
        )
        repository.save(video)
        session.commit()
        return video


class TestGetVideo:
    def test_returns_the_card_of_a_ready_video(
        self, session: Session, video_view: VideoView
    ) -> None:
        video = TestListVideos._ready(session, "https://youtu.be/jNQXAC9IVRw")

        card = video_view.get_video(video.id)

        assert card is not None
        assert card == TestListVideos._cards(video_view)[0]

    def test_returns_nothing_for_a_video_that_is_not_ready(
        self, session: Session, video_view: VideoView
    ) -> None:
        video = VideoFactory.build()
        PostgresVideoRepository(session).add(video)
        session.commit()

        assert video_view.get_video(video.id) is None

    def test_returns_nothing_for_an_unknown_id(self, video_view: VideoView) -> None:
        assert video_view.get_video(uuid7()) is None


class TestTagCounts:
    def test_counts_the_tags_of_ready_videos_most_used_first(
        self, session: Session, video_view: VideoView
    ) -> None:
        TestListVideos._ready(
            session, "https://youtu.be/jNQXAC9IVRw", tags=["pasta cooking baking"]
        )
        TestListVideos._ready(session, "https://youtu.be/dQw4w9WgXcQ", tags=["cooking"])
        TestListVideos._ready(session, "https://youtu.be/9bZkp7q19f0")
        waiting = VideoFactory.build(source_url="https://youtu.be/kJQP7kiw5Fk")
        waiting.add_tags(["cooking"])
        PostgresVideoRepository(session).add(waiting)
        session.commit()

        counts = video_view.tag_counts(
            source=None,
            uploader_id=None,
            tags=frozenset(),
            untagged=False,
            kind=None,
        )

        assert counts.tags == [
            TagCount(name="cooking", count=2),
            TagCount(name="baking", count=1),
            TagCount(name="pasta", count=1),
        ]
        assert (counts.videos, counts.untagged) == (3, 1)

    def test_counts_only_the_kind_shown(
        self, session: Session, video_view: VideoView
    ) -> None:
        tall = SourceMetadataFactory.build(width=720, height=1280)
        TestListVideos._ready(
            session, "https://youtu.be/jNQXAC9IVRw", metadata=tall, tags=["cooking"]
        )
        TestListVideos._ready(session, "https://youtu.be/dQw4w9WgXcQ", tags=["pasta"])

        counts = video_view.tag_counts(
            source=None,
            uploader_id=None,
            tags=frozenset(),
            untagged=False,
            kind=VideoKind.SHORT,
        )

        assert counts.tags == [TagCount(name="cooking", count=1)]
        assert (counts.videos, counts.untagged) == (1, 0)

    def test_counts_within_the_filter(
        self, session: Session, video_view: VideoView
    ) -> None:
        TestListVideos._ready(
            session, "https://youtu.be/jNQXAC9IVRw", tags=["cooking pasta"]
        )
        TestListVideos._ready(
            session, "https://youtu.be/dQw4w9WgXcQ", tags=["cooking baking"]
        )
        TestListVideos._ready(session, "https://youtu.be/9bZkp7q19f0", tags=["pasta"])

        counts = video_view.tag_counts(
            source=None,
            uploader_id=None,
            tags=frozenset({Tag("cooking")}),
            untagged=False,
            kind=None,
        )

        assert counts.tags == [
            TagCount(name="cooking", count=2),
            TagCount(name="baking", count=1),
            TagCount(name="pasta", count=1),
        ]
        assert (counts.videos, counts.untagged) == (2, 0)


class TestListQueue:
    def test_says_how_long_the_download_has_been_running(
        self, session: Session, video_view: VideoView
    ) -> None:
        repository = PostgresVideoRepository(session)
        video = VideoFactory.build()
        repository.add(video)
        video.start_download(at=datetime.now(UTC) - timedelta(minutes=14))
        repository.save(video)
        session.commit()

        [item] = video_view.list_queue(limit=24).items

        assert item.downloading_for_sec is not None
        assert 14 * 60 <= item.downloading_for_sec <= 14 * 60 + 5

    def test_lists_downloading_then_failed_then_waiting_and_counts_them(
        self, session: Session, video_view: VideoView
    ) -> None:
        repository = PostgresVideoRepository(session)
        pending = VideoFactory.build(source_url="https://youtu.be/jNQXAC9IVRw")
        downloading = VideoFactory.build(source_url="https://youtu.be/dQw4w9WgXcQ")
        failed = VideoFactory.build(source_url="https://youtu.be/9bZkp7q19f0")
        ready = VideoFactory.build(source_url="https://youtu.be/kJQP7kiw5Fk")
        for video in (pending, downloading, failed, ready):
            repository.add(video)
        for video in (downloading, failed, ready):
            video.start_download(at=STARTED)
        failed.mark_failed("Video unavailable")
        ready.mark_ready(
            file_path="a.webm",
            thumbnail_path=None,
            metadata=SourceMetadataFactory.build(),
        )
        for video in (downloading, failed, ready):
            repository.save(video)
        session.commit()

        page = video_view.list_queue(limit=24)

        items = page.items
        assert [(item.id, item.status) for item in items] == [
            (downloading.id, VideoStatus.DOWNLOADING),
            (failed.id, VideoStatus.FAILED),
            (pending.id, VideoStatus.PENDING),
        ]
        # Only the download in progress says for how long.
        assert [item.downloading_for_sec is not None for item in items] == [
            True,
            False,
            False,
        ]
        assert items[1].source_url == "https://youtu.be/9bZkp7q19f0"
        assert items[1].error == "Video unavailable"
        assert items[1].saved_at == session.get_one(VideoORM, failed.id).created_at
        assert items[0].error is None
        assert page.totals == QueueTotals(pending=1, downloading=1, failed=1)

    def test_leaves_out_removed_videos(
        self, session: Session, video_view: VideoView
    ) -> None:
        kept = self._pending(session, "https://youtu.be/jNQXAC9IVRw")
        removed = self._pending(session, "https://youtu.be/dQw4w9WgXcQ")
        repository = PostgresVideoRepository(session)
        video = repository.get(removed.id, lock=False)
        video.remove()
        repository.save(video)
        session.commit()

        page = video_view.list_queue(limit=24)

        assert [item.id for item in page.items] == [kept.id]
        assert page.totals == QueueTotals(pending=1, downloading=0, failed=0)

    def test_lists_waiting_videos_newest_first(
        self, session: Session, video_view: VideoView
    ) -> None:
        older = self._pending(session, "https://youtu.be/jNQXAC9IVRw")
        newer = self._pending(session, "https://youtu.be/dQw4w9WgXcQ")

        items = video_view.list_queue(limit=24).items

        assert [item.id for item in items] == [newer.id, older.id]

    def test_the_limit_cuts_off_waiting_videos_not_a_failed_one(
        self, session: Session, video_view: VideoView
    ) -> None:
        failed = self._failed(session, "https://youtu.be/jNQXAC9IVRw")
        self._pending(session, "https://youtu.be/dQw4w9WgXcQ")
        newest = self._pending(session, "https://youtu.be/9bZkp7q19f0")

        page = video_view.list_queue(limit=2)

        assert [item.id for item in page.items] == [failed.id, newest.id]
        assert page.totals == QueueTotals(pending=2, downloading=0, failed=1)

    @staticmethod
    def _pending(session: Session, source_url: str) -> Video:
        video = VideoFactory.build(source_url=source_url)
        PostgresVideoRepository(session).add(video)
        session.commit()
        return video

    @staticmethod
    def _failed(session: Session, source_url: str) -> Video:
        repository = PostgresVideoRepository(session)
        video = VideoFactory.build(source_url=source_url)
        repository.add(video)
        video.start_download(at=STARTED)
        video.mark_failed("Video unavailable")
        repository.save(video)
        session.commit()
        return video


class TestSavedLinks:
    def test_returns_the_saved_videos_by_source_key(
        self, session: Session, video_view: VideoView
    ) -> None:
        repository = PostgresVideoRepository(session)
        video = VideoFactory.build(source_url="https://youtu.be/jNQXAC9IVRw")
        repository.add(video)
        video.start_download(at=STARTED)
        video.mark_failed("Video unavailable")
        repository.save(video)
        session.commit()

        saved = video_view.saved_links(["youtube:jNQXAC9IVRw", "youtube:dQw4w9WgXcQ"])

        assert saved == {
            "youtube:jNQXAC9IVRw": SavedLink(
                id=video.id, status=VideoStatus.FAILED, error="Video unavailable"
            )
        }

    def test_leaves_out_a_removed_video(
        self, session: Session, video_view: VideoView
    ) -> None:
        repository = PostgresVideoRepository(session)
        removed = VideoFactory.build(source_url="https://youtu.be/jNQXAC9IVRw")
        repository.add(removed)
        removed.remove()
        repository.save(removed)
        session.commit()

        assert video_view.saved_links(["youtube:jNQXAC9IVRw"]) == {}

    def test_skips_a_removed_video_and_finds_the_link_added_again(
        self, session: Session, video_view: VideoView
    ) -> None:
        repository = PostgresVideoRepository(session)
        removed = VideoFactory.build(source_url="https://youtu.be/jNQXAC9IVRw")
        repository.add(removed)
        removed.remove()
        repository.save(removed)
        again = VideoFactory.build(source_url="https://youtu.be/jNQXAC9IVRw")
        repository.add(again)
        session.commit()

        saved = video_view.saved_links(["youtube:jNQXAC9IVRw"])

        assert saved == {
            "youtube:jNQXAC9IVRw": SavedLink(
                id=again.id, status=VideoStatus.PENDING, error=None
            )
        }
