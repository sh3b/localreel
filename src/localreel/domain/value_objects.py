import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, ClassVar
from urllib.parse import parse_qs, urlsplit

from localreel.domain.exceptions import InvalidTag, UnsupportedSource


class VideoShape(StrEnum):
    PORTRAIT = "portrait"
    SQUARE = "square"
    LANDSCAPE = "landscape"

    @classmethod
    def of(cls, width: int | None, height: int | None) -> VideoShape:
        """More than 1.1 times as wide as tall is landscape, at least 0.9 is
        square. A video of unknown size counts as portrait: most are tall."""
        if not width or not height:
            return cls.PORTRAIT
        ratio = width / height
        if ratio > 1.1:
            return cls.LANDSCAPE
        if ratio >= 0.9:
            return cls.SQUARE
        return cls.PORTRAIT


class VideoStatus(StrEnum):
    PENDING = "PENDING"
    DOWNLOADING = "DOWNLOADING"
    READY = "READY"
    FAILED = "FAILED"
    REMOVED = "REMOVED"


class VideoSource(StrEnum):
    YOUTUBE = "YOUTUBE"
    TIKTOK = "TIKTOK"
    FACEBOOK = "FACEBOOK"
    INSTAGRAM = "INSTAGRAM"

    @classmethod
    def from_url(cls, url: str) -> VideoSource:
        # The parsed host, not substrings: whatever passes here is fetched
        # from inside the server's network.
        parts = urlsplit(url)
        try:
            port = parts.port
        except ValueError as exc:
            raise UnsupportedSource(f"Unsupported video source: {url}") from exc
        host = parts.hostname or ""
        # No userinfo: URL parsers disagree on where the host starts around "@".
        if (
            parts.scheme in ("http", "https")
            and "@" not in parts.netloc
            and port in (None, 80 if parts.scheme == "http" else 443)
        ):
            for source in cls:
                if any(host == d or host.endswith("." + d) for d in source.domains):
                    return source
        raise UnsupportedSource(f"Unsupported video source: {url}")

    @property
    def domains(self) -> tuple[str, ...]:
        """Hosts yt-dlp has a dedicated extractor for. No fb.watch: only
        yt-dlp's generic extractor follows those short links."""
        match self:
            case VideoSource.YOUTUBE:
                return ("youtube.com", "youtu.be", "youtube-nocookie.com")
            case VideoSource.TIKTOK:
                return ("tiktok.com",)
            case VideoSource.FACEBOOK:
                return ("facebook.com",)
            case VideoSource.INSTAGRAM:
                return ("instagram.com",)


@dataclass(frozen=True)
class SourceURL:
    """A submitted URL plus the key that identifies its video: two URLs with
    the same key are the same video."""

    url: str
    source: VideoSource
    key: str

    _YOUTUBE_ID: ClassVar[re.Pattern[str]] = re.compile(r"[A-Za-z0-9_-]{11}")
    _YOUTUBE_PATH_PREFIXES: ClassVar[tuple[str, ...]] = ("shorts", "embed", "live", "v")
    _INSTAGRAM_ID: ClassVar[re.Pattern[str]] = re.compile(r"[A-Za-z0-9_-]+")
    _INSTAGRAM_PATH_PREFIXES: ClassVar[tuple[str, ...]] = ("p", "reel", "reels", "tv")

    @classmethod
    def parse(cls, url: str) -> SourceURL:
        source = VideoSource.from_url(url)
        parts = urlsplit(url)
        if source is VideoSource.YOUTUBE:
            key = f"youtube:{cls._youtube_id(url)}"
        elif source is VideoSource.INSTAGRAM:
            key = f"instagram:{cls._instagram_id(url)}"
        else:
            host = (parts.hostname or "").removeprefix("www.").removeprefix("m.")
            query = f"?{parts.query}" if parts.query else ""
            key = f"https://{host}{parts.path}{query}"
        return cls(url=url, source=source, key=key)

    @classmethod
    def _youtube_id(cls, url: str) -> str:
        # Rejects channels, playlists and the like: they aren't one video.
        parts = urlsplit(url)
        segments = [s for s in parts.path.split("/") if s]
        candidate = ""
        if parts.hostname == "youtu.be" and segments:
            candidate = segments[0]
        elif segments == ["watch"]:
            candidate = parse_qs(parts.query).get("v", [""])[0]
        elif len(segments) >= 2 and segments[0] in cls._YOUTUBE_PATH_PREFIXES:
            candidate = segments[1]
        if not cls._YOUTUBE_ID.fullmatch(candidate):
            raise UnsupportedSource(f"Not a YouTube video URL: {url}")
        return candidate

    @classmethod
    def _instagram_id(cls, url: str) -> str:
        # A post, reel or video, also under its author's name
        # (/<name>/reel/<id>). Rejects profiles, stories and share links:
        # yt-dlp fetches none of them as one video.
        segments = [s for s in urlsplit(url).path.split("/") if s]
        if (
            len(segments) >= 3
            and segments[0] != "share"
            and segments[1] in cls._INSTAGRAM_PATH_PREFIXES
        ):
            segments = segments[1:]
        candidate = ""
        if len(segments) >= 2 and segments[0] in cls._INSTAGRAM_PATH_PREFIXES:
            candidate = segments[1]
        if not cls._INSTAGRAM_ID.fullmatch(candidate):
            raise UnsupportedSource(f"Not an Instagram video URL: {url}")
        return candidate


@dataclass(frozen=True)
class SourceMetadata:
    title: str | None
    description: str | None
    uploader: str | None
    uploader_url: str | None
    uploader_id: str | None
    # The site's own keywords, as given: offered as suggestions, never the
    # video's tags.
    tags: tuple[str, ...]
    view_count: int | None
    duration_sec: int | None
    width: int | None
    height: int | None
    raw: dict[str, Any]


@dataclass(frozen=True)
class Tag:
    """A word the owner gives a video (0006): lowercase, letters of any
    alphabet with their marks (Hindi and Arabic need them), digits, "-" and
    "_", at most 40."""

    name: str

    @classmethod
    def parse(cls, word: str) -> Tag:
        """One word, without a leading "#": "#Cooking" is cooking."""
        name = word.removeprefix("#").lower()
        allowed = all(
            char.isalnum() or char in "-_" or unicodedata.category(char).startswith("M")
            for char in name
        )
        if not name or len(name) > 40 or not allowed:
            raise InvalidTag(
                f"Not a tag: {word!r}. Use letters, digits, - and _, at most 40."
            )
        return cls(name)

    @classmethod
    def parse_all(cls, texts: Iterable[str]) -> frozenset[Tag]:
        """Every tag in typed texts: "cooking #Pasta" is cooking and pasta."""
        return frozenset(cls.parse(word) for text in texts for word in text.split())
