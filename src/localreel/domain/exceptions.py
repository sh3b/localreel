class DomainError(Exception):
    pass


class UnsupportedSource(DomainError):
    """The submitted URL is not from a supported platform."""


class DuplicateVideo(DomainError):
    """A video with the same source key exists."""


class VideoNotFound(DomainError):
    """No video has the given id."""


class InvalidTag(DomainError):
    """A word that cannot be a tag: a character other than a letter, a digit,
    - or _, or more than 40 of them."""


class InvalidStatusTransition(DomainError):
    """The video's current status does not allow this step."""


class DownloadFailed(DomainError):
    """The site refused the video: unavailable, private, blocked."""
