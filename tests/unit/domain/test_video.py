from collections.abc import Callable
from uuid import uuid7

import pytest

from localreel.domain.events import VideoFailed
from localreel.domain.exceptions import InvalidStatusTransition, InvalidTag
from localreel.domain.models.video import Video
from localreel.domain.value_objects import SourceURL, Tag, VideoSource, VideoStatus
from tests.factories import STARTED, SourceMetadataFactory, VideoFactory


class TestCreate:
    def test_starts_pending_with_its_source(self) -> None:
        video_id = uuid7()

        video = Video.create(
            id=video_id,
            source_url=SourceURL.parse("https://youtu.be/jNQXAC9IVRw"),
            tags=(),
        )

        assert video.id == video_id
        assert video.source is VideoSource.YOUTUBE
        assert video.source_url == "https://youtu.be/jNQXAC9IVRw"
        assert video.source_key == "youtube:jNQXAC9IVRw"
        assert video.status is VideoStatus.PENDING
        assert video.attempts == 0
        assert video.tags == frozenset()

    def test_starts_with_the_tags_given(self) -> None:
        video = Video.create(
            id=uuid7(),
            source_url=SourceURL.parse("https://youtu.be/jNQXAC9IVRw"),
            tags=["cooking #Pasta"],
        )

        assert video.tags == {Tag("cooking"), Tag("pasta")}

    def test_refuses_a_word_that_cannot_be_a_tag(self) -> None:
        with pytest.raises(InvalidTag):
            Video.create(
                id=uuid7(),
                source_url=SourceURL.parse("https://youtu.be/jNQXAC9IVRw"),
                tags=["c++"],
            )


class TestDownloadTransitions:
    def test_start_download_moves_pending_to_downloading(self) -> None:
        video = VideoFactory.build()

        video.start_download(at=STARTED)

        assert video.status is VideoStatus.DOWNLOADING
        assert video.attempts == 1
        assert video.download_started_at == STARTED

    @pytest.mark.parametrize(
        "leave",
        [
            lambda video: video.mark_ready(
                file_path="a.webm",
                thumbnail_path=None,
                metadata=SourceMetadataFactory.build(),
            ),
            lambda video: video.mark_failed("Video unavailable"),
            lambda video: video.reset_download(),
        ],
        ids=["ready", "failed", "reset"],
    )
    def test_leaving_downloading_clears_when_it_started(
        self, leave: Callable[[Video], None]
    ) -> None:
        video = VideoFactory.build()
        video.start_download(at=STARTED)

        leave(video)

        assert video.download_started_at is None

    def test_mark_ready_keeps_the_download_result(self) -> None:
        video = VideoFactory.build()
        video.start_download(at=STARTED)
        metadata = SourceMetadataFactory.build()

        video.mark_ready(file_path="a.webm", thumbnail_path="a.webp", metadata=metadata)

        assert video.status is VideoStatus.READY
        assert video.file_path == "a.webm"
        assert video.thumbnail_path == "a.webp"
        assert video.source_metadata == metadata

    def test_mark_failed_keeps_the_reason(self) -> None:
        video = VideoFactory.build()
        video.start_download(at=STARTED)

        video.mark_failed("Video unavailable")

        assert video.status is VideoStatus.FAILED
        assert video.error == "Video unavailable"
        assert video.events == [VideoFailed(video.id)]

    def test_a_download_that_succeeds_registers_no_event(self) -> None:
        video = VideoFactory.build()

        video.start_download(at=STARTED)
        video.mark_ready(
            file_path="a.webm",
            thumbnail_path=None,
            metadata=SourceMetadataFactory.build(),
        )

        assert video.events == []

    def test_start_download_rejects_a_video_that_is_not_pending(self) -> None:
        video = VideoFactory.build()
        video.start_download(at=STARTED)

        with pytest.raises(InvalidStatusTransition):
            video.start_download(at=STARTED)

    def test_mark_ready_rejects_a_video_that_is_not_downloading(self) -> None:
        video = VideoFactory.build()

        with pytest.raises(InvalidStatusTransition):
            video.mark_ready(
                file_path="a.webm",
                thumbnail_path=None,
                metadata=SourceMetadataFactory.build(),
            )

        assert video.status is VideoStatus.PENDING
        assert video.source_metadata is None
        assert video.events == []

    def test_mark_failed_rejects_a_video_that_is_not_downloading(self) -> None:
        video = VideoFactory.build()

        with pytest.raises(InvalidStatusTransition):
            video.mark_failed("Video unavailable")

        assert video.status is VideoStatus.PENDING
        assert video.events == []


class TestResetDownload:
    def test_puts_an_interrupted_video_back_to_pending(self) -> None:
        video = VideoFactory.build()
        video.start_download(at=STARTED)

        video.reset_download()

        assert video.status is VideoStatus.PENDING
        assert video.attempts == 1
        assert video.events == []

    def test_fails_the_video_once_its_attempts_are_used_up(self) -> None:
        video = VideoFactory.build()
        for _ in range(2):
            video.start_download(at=STARTED)
            video.reset_download()
        video.start_download(at=STARTED)

        video.reset_download()

        assert video.status is VideoStatus.FAILED
        assert video.error == "Download interrupted 3 times"
        assert video.events == [VideoFailed(video.id)]

    def test_rejects_a_video_that_is_not_downloading(self) -> None:
        video = VideoFactory.build()

        with pytest.raises(InvalidStatusTransition):
            video.reset_download()

        assert video.status is VideoStatus.PENDING
        assert video.events == []


class TestRetry:
    def test_puts_a_failed_video_back_to_pending_with_fresh_attempts(self) -> None:
        video = VideoFactory.build()
        for _ in range(3):
            video.start_download(at=STARTED)
            video.reset_download()
        video.collect_events()

        video.retry()

        assert video.status is VideoStatus.PENDING
        assert video.attempts == 0
        assert video.error is None
        assert video.events == []

    def test_rejects_a_video_that_has_not_failed(self) -> None:
        video = VideoFactory.build()

        with pytest.raises(InvalidStatusTransition):
            video.retry()

        assert video.status is VideoStatus.PENDING


class TestRemove:
    def test_removes_a_pending_video(self) -> None:
        video = VideoFactory.build()

        video.remove()

        assert video.status is VideoStatus.REMOVED
        assert video.events == []

    def test_removes_a_failed_video(self) -> None:
        video = VideoFactory.build()
        video.start_download(at=STARTED)
        video.mark_failed("Video unavailable")
        video.collect_events()

        video.remove()

        assert video.status is VideoStatus.REMOVED

    def test_removes_a_ready_video(self) -> None:
        video = VideoFactory.build()
        video.start_download(at=STARTED)
        video.mark_ready(
            file_path="a.webm",
            thumbnail_path=None,
            metadata=SourceMetadataFactory.build(),
        )

        video.remove()

        assert video.status is VideoStatus.REMOVED

    def test_removing_a_removed_video_changes_nothing(self) -> None:
        video = VideoFactory.build()
        video.remove()

        video.remove()

        assert video.status is VideoStatus.REMOVED

    def test_rejects_a_downloading_video(self) -> None:
        video = VideoFactory.build()
        video.start_download(at=STARTED)

        with pytest.raises(InvalidStatusTransition):
            video.remove()

        assert video.status is VideoStatus.DOWNLOADING


class TestPurge:
    def test_marks_a_removed_video_for_deletion(self) -> None:
        video = VideoFactory.build()
        video.remove()

        video.purge()

        assert video.purged is True

    def test_rejects_a_video_that_is_not_removed(self) -> None:
        video = VideoFactory.build()

        with pytest.raises(InvalidStatusTransition):
            video.purge()

        assert video.purged is False


class TestCollectEvents:
    def test_hands_over_the_events_once(self) -> None:
        video = VideoFactory.build()
        video.start_download(at=STARTED)
        video.mark_failed("Video unavailable")

        assert video.collect_events() == [VideoFailed(video.id)]
        assert video.collect_events() == []


class TestTags:
    def test_add_tags_keeps_the_ones_it_has(self) -> None:
        video = VideoFactory.build()
        video.add_tags(["cooking"])

        video.add_tags(["#Pasta", "cooking"])

        assert video.tags == {Tag("cooking"), Tag("pasta")}

    def test_remove_tags_leaves_the_others(self) -> None:
        video = VideoFactory.build()
        video.add_tags(["cooking pasta"])

        video.remove_tags(["#Pasta", "baking"])

        assert video.tags == {Tag("cooking")}

    def test_a_word_that_cannot_be_a_tag_changes_nothing(self) -> None:
        video = VideoFactory.build()
        video.add_tags(["cooking"])

        with pytest.raises(InvalidTag):
            video.add_tags(["pasta", "c++"])

        assert video.tags == {Tag("cooking")}
