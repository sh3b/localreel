import pytest

from localreel.domain.exceptions import InvalidTag, UnsupportedSource
from localreel.domain.value_objects import (
    SourceURL,
    Tag,
    VideoShape,
    VideoSource,
)


class TestVideoSourceFromUrl:
    @pytest.mark.parametrize(
        ("url", "source"),
        [
            ("https://www.youtube.com/watch?v=jNQXAC9IVRw", VideoSource.YOUTUBE),
            ("https://youtube.com/watch?v=jNQXAC9IVRw", VideoSource.YOUTUBE),
            ("https://youtu.be/jNQXAC9IVRw", VideoSource.YOUTUBE),
            ("https://m.youtube.com/shorts/abc", VideoSource.YOUTUBE),
            ("https://WWW.YOUTUBE.COM/watch?v=x", VideoSource.YOUTUBE),
            ("HTTPS://YOUTU.BE/DQW4W9WGXCQ", VideoSource.YOUTUBE),
            ("http://www.youtube.com/watch?v=x", VideoSource.YOUTUBE),
            ("https://www.youtube.com:443/watch?v=x", VideoSource.YOUTUBE),
            ("https://www.youtube-nocookie.com/embed/x", VideoSource.YOUTUBE),
            ("https://www.tiktok.com/@user/video/123", VideoSource.TIKTOK),
            ("https://vm.tiktok.com/abc/", VideoSource.TIKTOK),
            ("https://www.facebook.com/reel/123", VideoSource.FACEBOOK),
            ("https://www.facebook.com/watch?v=123", VideoSource.FACEBOOK),
            ("https://www.instagram.com/reel/Chunk8-jurw/", VideoSource.INSTAGRAM),
            ("https://instagram.com/p/Chunk8-jurw/", VideoSource.INSTAGRAM),
        ],
    )
    def test_detects_source(self, url: str, source: VideoSource) -> None:
        assert VideoSource.from_url(url) is source

    @pytest.mark.parametrize(
        "url",
        [
            "https://vimeo.com/12345",
            "http://169.254.169.254/latest/meta-data/?youtube.com",
            "http://db:5432/#youtu.be",
            "javascript:alert(1)//youtube.com",
            "https://notyoutube.com.evil.example/x.mp4",
            "https://notyoutube.com/watch?v=x",
            "https://youtube.com.evil.example/",
            "ftp://youtube.com/x",
            "https://youtube.com@evil.com/",
            "https://evil.com\\@youtube.com/",
            "https://youtube.com:8443/watch?v=x",
            "https://youtube.com:notaport/",
            "https://fb.watch/abc/",
            "youtube.com/watch?v=x",
            "",
        ],
    )
    def test_rejects_urls_not_on_a_supported_host(self, url: str) -> None:
        with pytest.raises(UnsupportedSource):
            VideoSource.from_url(url)


class TestSourceURLKey:
    @pytest.mark.parametrize(
        "url",
        [
            "https://www.youtube.com/watch?v=jNQXAC9IVRw",
            "https://youtu.be/jNQXAC9IVRw",
            "https://youtu.be/jNQXAC9IVRw?si=abc123",
            "https://m.youtube.com/watch?v=jNQXAC9IVRw&t=42s",
            "https://music.youtube.com/watch?v=jNQXAC9IVRw",
            "https://www.youtube.com/shorts/jNQXAC9IVRw",
            "https://www.youtube.com/live/jNQXAC9IVRw",
            "https://www.youtube-nocookie.com/embed/jNQXAC9IVRw",
        ],
    )
    def test_youtube_forms_share_one_key(self, url: str) -> None:
        assert SourceURL.parse(url).key == "youtube:jNQXAC9IVRw"

    @pytest.mark.parametrize(
        "url",
        [
            "https://www.youtube.com/@jawed",
            "https://www.youtube.com/playlist?list=PL123",
            "https://www.youtube.com/watch",
            "https://www.youtube.com/watch?v=short",
            "https://youtu.be/",
        ],
    )
    def test_rejects_youtube_urls_that_are_not_one_video(self, url: str) -> None:
        with pytest.raises(UnsupportedSource):
            SourceURL.parse(url)

    @pytest.mark.parametrize(
        "url",
        [
            "https://www.instagram.com/reel/Chunk8-jurw/",
            "https://www.instagram.com/reel/Chunk8-jurw/?igsh=MWQ1ZGUxMzBkMA==",
            "https://instagram.com/p/Chunk8-jurw/?utm_source=ig_web_copy_link",
            "https://www.instagram.com/reels/Chunk8-jurw/",
            "https://www.instagram.com/tv/Chunk8-jurw",
            "https://www.instagram.com/instagram/reel/Chunk8-jurw/",
        ],
    )
    def test_instagram_forms_share_one_key(self, url: str) -> None:
        assert SourceURL.parse(url).key == "instagram:Chunk8-jurw"

    @pytest.mark.parametrize(
        "url",
        [
            "https://www.instagram.com/instagram/",
            "https://www.instagram.com/stories/instagram/3412345678901234567/",
            "https://www.instagram.com/share/reel/BAHz1x2y3z/",
            "https://www.instagram.com/explore/",
            "https://www.instagram.com/reel/",
        ],
    )
    def test_rejects_instagram_urls_that_are_not_one_video(self, url: str) -> None:
        with pytest.raises(UnsupportedSource):
            SourceURL.parse(url)

    @pytest.mark.parametrize(
        ("url", "key"),
        [
            (
                "http://www.TikTok.com/@user/video/123#top",
                "https://tiktok.com/@user/video/123",
            ),
            (
                "https://m.facebook.com/watch?v=123",
                "https://facebook.com/watch?v=123",
            ),
        ],
    )
    def test_other_sources_key_on_the_cleaned_url(self, url: str, key: str) -> None:
        assert SourceURL.parse(url).key == key

    def test_keeps_the_url_as_submitted(self) -> None:
        url = "https://youtu.be/jNQXAC9IVRw?si=abc123"

        assert SourceURL.parse(url).url == url


class TestTagParse:
    @pytest.mark.parametrize(
        ("word", "tag"),
        [
            ("cooking", "cooking"),
            ("Cooking", "cooking"),
            ("#cooking", "cooking"),
            ("15-minute_lunch", "15-minute_lunch"),
            ("Café", "café"),
            ("قرآن", "قرآن"),
            ("قُرْآن", "قُرْآن"),
            ("हिंदी", "हिंदी"),
            ("a" * 40, "a" * 40),
        ],
    )
    def test_accepts_a_tag(self, word: str, tag: str) -> None:
        assert Tag.parse(word) == Tag(tag)

    @pytest.mark.parametrize(
        "word", ["c++", "kwo.owk", "two words", "#", "", "a" * 41, "##cooking"]
    )
    def test_refuses_what_cannot_be_a_tag(self, word: str) -> None:
        with pytest.raises(InvalidTag):
            Tag.parse(word)


class TestTagParseAll:
    def test_every_word_is_a_tag_once(self) -> None:
        tags = Tag.parse_all(["cooking #Pasta", "  ", "COOKING"])

        assert tags == {Tag("cooking"), Tag("pasta")}


class TestVideoShapeOf:
    @pytest.mark.parametrize(
        ("width", "height", "shape"),
        [
            (1080, 1920, VideoShape.PORTRAIT),
            (3840, 2160, VideoShape.LANDSCAPE),
            (1080, 1080, VideoShape.SQUARE),
            (1100, 1000, VideoShape.SQUARE),
            (1101, 1000, VideoShape.LANDSCAPE),
            (900, 1000, VideoShape.SQUARE),
            (899, 1000, VideoShape.PORTRAIT),
        ],
    )
    def test_tells_the_shapes_apart(
        self, width: int, height: int, shape: VideoShape
    ) -> None:
        assert VideoShape.of(width, height) is shape

    @pytest.mark.parametrize(
        ("width", "height"),
        [(None, None), (1920, None), (None, 1920), (0, 1920), (1920, 0)],
    )
    def test_an_unknown_size_is_portrait(
        self, width: int | None, height: int | None
    ) -> None:
        assert VideoShape.of(width, height) is VideoShape.PORTRAIT
