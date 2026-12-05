"""
Menu bar for the GSM / LTE Smart Card Emulator GUI (PySide6).

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

from typing import TYPE_CHECKING

from PySide6.QtGui import QAction, QActionGroup

from lang.language_manager import AVAILABLE_LANGUAGES, LanguageManager

if TYPE_CHECKING:
    from gui import EmulatorGUI

_LANGUAGE_NAMES = {"en": "English", "it": "Italiano"}


def build_menu(app: "EmulatorGUI") -> None:
    """Build the application menu bar on the main window.

    Args:
        app: the main GUI object (provides lang and callbacks)
    """
    lang: LanguageManager = app.lang
    menubar = app.menuBar()
    menubar.clear()

    file_menu = menubar.addMenu(lang.t("menu_file"))
    load_action = QAction(lang.t("menu_load_config"), app)
    load_action.triggered.connect(app.load_config)
    file_menu.addAction(load_action)
    save_action = QAction(lang.t("menu_save_config"), app)
    save_action.triggered.connect(app.save_config)
    file_menu.addAction(save_action)
    file_menu.addSeparator()
    exit_action = QAction(lang.t("menu_exit"), app)
    exit_action.triggered.connect(app.close)
    file_menu.addAction(exit_action)

    lang_menu = menubar.addMenu(lang.t("menu_language"))
    lang_group = QActionGroup(app)
    lang_group.setExclusive(True)
    for code in AVAILABLE_LANGUAGES:
        action = QAction(_LANGUAGE_NAMES.get(code, code), app, checkable=True)
        action.setChecked(code == lang.language)
        action.triggered.connect(lambda checked=False, c=code: app.set_language(c))
        lang_group.addAction(action)
        lang_menu.addAction(action)

    help_menu = menubar.addMenu(lang.t("menu_help"))
    help_action = QAction(lang.t("menu_help_contents"), app)
    help_action.triggered.connect(app.show_help)
    help_menu.addAction(help_action)
    about_action = QAction(lang.t("menu_about"), app)
    about_action.triggered.connect(app.show_about)
    help_menu.addAction(about_action)
    sponsor_action = QAction(lang.t("menu_sponsor"), app)
    sponsor_action.triggered.connect(app.show_sponsor)
    help_menu.addAction(sponsor_action)
