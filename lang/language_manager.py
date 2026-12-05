"""
Language manager for the GSM / LTE Smart Card Emulator GUI.

Usage:
    lang = LanguageManager("it")
    text = lang.t("start")

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

from lang.translations import TRANSLATIONS

DEFAULT_LANGUAGE = "en"
AVAILABLE_LANGUAGES = sorted(TRANSLATIONS.keys())


class LanguageManager:
    """Simple translation lookup with language switching."""

    def __init__(self, language: str = DEFAULT_LANGUAGE) -> None:
        """Initialize the manager.

        Args:
            language: ISO language code (falls back to English if unknown)
        """
        self._language = language if language in TRANSLATIONS else DEFAULT_LANGUAGE

    @property
    def language(self) -> str:
        """Current language code."""
        return self._language

    def set_language(self, language: str) -> bool:
        """Switch the active language.

        Args:
            language: ISO language code

        Returns:
            True if the language exists and was set, False otherwise.
        """
        if language not in TRANSLATIONS:
            return False
        self._language = language
        return True

    def t(self, key: str, **kwargs: object) -> str:
        """Translate a key into the current language.

        Falls back to English, then to the key itself. Supports
        str.format placeholders via keyword arguments.

        Args:
            key: translation key defined in translations.py
            kwargs: values for ``{placeholder}`` formatting

        Returns:
            Translated (and formatted) string.
        """
        text = TRANSLATIONS.get(self._language, {}).get(key)
        if text is None:
            text = TRANSLATIONS[DEFAULT_LANGUAGE].get(key, key)
        return text.format(**kwargs) if kwargs else text
