"""UI language detection on Linux and how i18n uses it."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from oh_my_batteries import i18n  # noqa: E402
from oh_my_batteries.system import linux  # noqa: E402

LOCALE_VARS = ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE")


def env(**values):
    base = {k: v for k, v in os.environ.items() if k not in LOCALE_VARS}
    return mock.patch.dict(os.environ, {**base, **values}, clear=True)


class LinuxLanguage(unittest.TestCase):
    def test_linux_pt_br_locale_gives_pt(self):
        with env(LANG="pt_BR.UTF-8"):
            self.assertEqual(linux.ui_language(), "pt")

    def test_linux_unknown_locale_gives_en(self):
        with env(LANG="de_DE.UTF-8"):
            self.assertEqual(linux.ui_language(), "en")

    def test_linux_unset_gives_en(self):
        with env():
            self.assertEqual(linux.ui_language(), "en")

    def test_linux_lc_all_wins_over_lang(self):
        with env(LC_ALL="pt_PT.UTF-8", LANG="en_US.UTF-8"):
            self.assertEqual(linux.ui_language(), "pt")

    def test_linux_c_locale_falls_through_to_lang(self):
        with env(LC_ALL="C", LANG="pt_BR.UTF-8"):
            self.assertEqual(linux.ui_language(), "pt")


class AutoLanguage(unittest.TestCase):
    def tearDown(self):
        i18n.set_language("en")

    def test_auto_uses_the_system_language(self):
        with mock.patch.object(i18n.system, "ui_language", return_value="pt"):
            self.assertEqual(i18n.set_language("auto"), "pt")
