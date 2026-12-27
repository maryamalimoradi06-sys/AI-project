"""Repeatable technical probes and unit tests (not a human blind test)."""
from pathlib import Path
import unittest

from chatbot import Echo
from study import balanced, summary

FORBIDDEN_IMPORTS = (
    "openai", "anthropic", "transformers", "torch",
    "langchain", "google.genai", "ollama", "nltk", "spacy",
)


def probe():
    bot = Echo(7)
    cases = [
        ("سلام", ("سلام",)),
        ("اسمم نیما است", ("نیما",)),
        ("فردا امتحان دارم", ("امتحان", "درس")),
        ("اسمم چی بود؟", ("نیما",)),
        ("درباره چی حرف زدیم؟", ("امتحان",)),
        ("از امتحان خودم حرف نزدم، دوستم فردا امتحان داره", ("دوست",)),
        ("دوستم مراقب امتحان است", ("مراقب",)),
        ("یک مهرهٔ قرمز توی جعبه گذاشتم", None),
        ("مهره چه رنگیه؟", ("قرمز",)),
        ("فرض کن نوبَر یعنی کسی که کتاب می‌خرد. سارا برای نیما کتاب خرید؛ نوبَر کیست؟", ("سارا",)),
    ]
    for message, expected in cases:
        answer = bot.reply(message)
        passed = None if expected is None else any(k in answer for k in expected)
        yield message, answer, expected, passed


class Tests(unittest.TestCase):
    def test_isolation(self):
        a, b = Echo(1), Echo(2)
        a.reply("اسمم بهار است")
        self.assertIn("بهار", a.reply("اسمم چی بود؟"))
        self.assertNotIn("بهار", b.reply("اسمم چی بود؟"))

    def test_reset(self):
        a = Echo(1)
        a.reply("اسمم بهار است")
        a.reply("از امتحان میترسم")
        a.reply("فراموش کن")
        self.assertFalse(a.name or a.topics)

    def test_names_and_normalization(self):
        a = Echo(1)
        a.reply("اسم من سارا است")
        self.assertIn("سارا", a.reply("اسمم چي بود؟"))
        self.assertIn("سارا", a.reply("سلام"))
        b = Echo(1)
        b.reply("اسمم نیماست")
        self.assertEqual(b.name, "نیما")

    def test_negation(self):
        self.assertIn("حالت", Echo(1).reply("من نگران نیستم"))

    def test_third_person_exam_fix(self):
        reply = Echo(1).reply("از امتحان خودم حرف نزدم، دوستم فردا امتحان داره")
        self.assertIn("دوست", reply)

    def test_no_bot_name_leak(self):
        reply = Echo(1).reply("اسمت چیه؟")
        self.assertNotIn("پژواک", reply)
        self.assertNotIn("ربات", reply)

    def test_reflection(self):
        reply = Echo(1).reply("فکر می‌کنم خودم اشتباه کردم")
        self.assertIn("خودت اشتباه کردی", reply)

    def test_no_repeat(self):
        a = Echo(7)
        self.assertNotEqual(a.reply("خسته‌ام"), a.reply("خیلی خسته‌ام"))

    def test_typo_and_delay(self):
        a = Echo(7)
        original = "بیشتر نگران نتیجه‌ای یا خود امتحان؟"
        sent, corr = a.maybe_typo(original, prob=1.0)
        self.assertNotEqual(sent, original)
        self.assertIsNotNone(corr)
        self.assertTrue(corr.startswith("*"))
        delay = a.estimate_delay(original)
        self.assertTrue(1.0 <= delay <= 3.4)

    def test_handbook_constraints(self):
        src = Path(__file__).with_name("chatbot.py").read_text(encoding="utf-8")
        lines = src.splitlines()
        self.assertTrue(100 <= len(lines) <= 200, f"Line count {len(lines)} outside 100-200")
        for pkg in FORBIDDEN_IMPORTS:
            self.assertNotIn(f"import {pkg}", src)
            self.assertNotIn(f"from {pkg}", src)

    def test_study_balanced_and_metrics(self):
        for _ in range(10):
            self.assertEqual(sorted(balanced()), list("bbbhhh"))
        rows = [
            {"actual": "b", "guess": "h", "reason": "<script>alert(1)</script>"},
            {"actual": "h", "guess": "h", "reason": ""},
        ]
        html = summary(rows)
        self.assertIn("1 از 2 (50.0٪)", html)
        self.assertIn("1 از 1 (100.0٪)", html)
        self.assertIn("0 از 1 (0.0٪)", html)
        self.assertNotIn("<script>", html)
        self.assertIn("هیچ داده‌ای", summary([]))


if __name__ == "__main__":
    print("=== گفت‌وگوی فنی بازتولیدپذیر (seed=7) ===")
    for q, a, key, ok in probe():
        print(f"{q}\n  ← {a}  │ انتظار: {key} │ نتیجه: {ok}")
    print("\n=== اجرای آزمون‌های واحد ===")
    unittest.main(verbosity=2)