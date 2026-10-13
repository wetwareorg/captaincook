"""BIO ruling 1/4: flowsheet guard + welcome safety text."""

from __future__ import annotations

import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from telegram.ext import ApplicationHandlerStop

from src import annotate as annotate_mod
from src import bot
from src import flowsheet_guard as g

FLOWSHEET = "MRN\ttime\tHR\tSBP\nSYNTH-1\t08:00\t72\t120\nSYNTH-1\t09:00\t75\t118\nSYNTH-1\t10:00\t80\t121"


def msg(text=None, document=None, photo=None, caption=None):
    return SimpleNamespace(text=text, document=document, photo=photo, caption=caption,
                           reply_text=AsyncMock())


def run(m, user_data=None):
    upd = SimpleNamespace(effective_message=m)
    ctx = SimpleNamespace(user_data=user_data or {})
    try:
        asyncio.run(bot.flowsheet_guard_handler(upd, ctx))
    except ApplicationHandlerStop:
        return True
    return False


class TestGuard(unittest.TestCase):
    def assertRefused(self, m, ud=None):
        self.assertTrue(run(m, ud))
        m.reply_text.assert_awaited_once_with(g.INCIDENT_MESSAGE)

    def assertPasses(self, m, ud=None):
        self.assertFalse(run(m, ud))
        m.reply_text.assert_not_awaited()

    def test_flowsheet_paste_refused(self):
        self.assertRefused(msg(text=FLOWSHEET))

    def test_photo_refused(self):
        self.assertRefused(msg(photo=[object()], caption="ward obs"))

    def test_random_document_refused(self):
        self.assertRefused(msg(document=SimpleNamespace(file_name="notes.pdf")))

    def test_annotate_upload_passes(self):
        ud = {}
        ud[annotate_mod.ANNOTATE_KEY] = True
        self.assertTrue(annotate_mod.is_armed(ud))
        self.assertPasses(msg(document=SimpleNamespace(file_name="x.vcf")), ud)

    def test_measure_line_passes(self):
        self.assertPasses(msg(text="HR 72, BP 120/80"))

    def test_chat_passes(self):
        self.assertPasses(msg(text="Can you summarise the latest KRAS preprints?"))

    def test_incident_wording(self):
        self.assertTrue(g.INCIDENT_MESSAGE.startswith("Refused"))
        self.assertTrue(g.INCIDENT_MESSAGE.endswith("I won't keep or use it."))
        self.assertNotIn("unread", g.INCIDENT_MESSAGE.lower())
        self.assertNotIn("delet", g.INCIDENT_MESSAGE.lower())


class TestWelcome(unittest.TestCase):
    def test_welcome_text(self):
        self.assertEqual(
            bot.WELCOME_SAFETY_HTML,
            "<b>Log your own readings only, never someone else's.</b> Telegram keeps everything "
            "you send here. Nobody watches these readings, so a worrying result won't bring help. "
            "If you feel unwell or a reading worries you, call your doctor, or your local emergency number in an emergency.",
        )


if __name__ == "__main__":
    unittest.main()
