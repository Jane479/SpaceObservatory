"""Translations for the two supported interface languages."""

from utils.english import MESSAGES


LANGUAGES = {"zh-CN": "简体中文", "en": "English"}
DEFAULT_LANGUAGE = "zh-CN"
_language = DEFAULT_LANGUAGE


def set_language(language: str) -> None:
    global _language
    _language = language if language in LANGUAGES else DEFAULT_LANGUAGE


def current_language() -> str:
    return _language


def tr(message: str, *values, language: str | None = None) -> str:
    if (language or _language) == "en":
        message = MESSAGES.get(message, message)
    return message.format(*values) if values else message
