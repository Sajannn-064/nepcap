"""Our own error types, so the pipeline can tell "expected trouble" from real bugs.."""


class PipelineError(Exception):
    """Base class for every error the pipeline raises on purpose."""


class BadTaggedLines(PipelineError):
    """Gemini's answer was not in the format `number| speaker| text`."""


class QuotaExceeded(PipelineError):
    """The Gemini API said we are out of free requests (HTTP 429)."""


class FfmpegError(PipelineError):
    """FFmpeg is missing, lacks the subtitle filter, or failedf."""