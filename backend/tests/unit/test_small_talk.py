"""Small talk gets a fixed reply; anything else, including every DEV question, goes to the engine (PRD appendix D)."""

import json
from pathlib import Path

import pytest

from app.services.small_talk import SmallTalk, classify
from tests.helpers import example_json

QA_DEV = Path(__file__).resolve().parents[1] / "parity" / "qa_dev.jsonl"


@pytest.mark.parametrize(
    ("text", "group"),
    [
        ("xin chào", "greeting"),
        ("Xin chào!", "greeting"),
        ("chao ban", "greeting"),
        ("Chào bạn ơi 👋", "greeting"),
        ("Hello", "greeting"),
        ("hi", "greeting"),
        ("Chào LegalQA", "greeting"),
        ("ê bot ơi", "greeting"),
        ("bạn là ai", "about"),
        ("Bạn là ai vậy ạ?", "about"),
        ("ban la ai", "about"),
        ("LegalQA là gì?", "about"),
        ("Bạn có phải luật sư không?", "about"),
        ("bạn là người thật à", "about"),
        ("Bạn có thể giúp gì?", "about"),
        ("cảm ơn", "thanks"),
        ("Cám ơn bạn nhiều!", "thanks"),
        ("ok", "thanks"),
        ("thanks", "thanks"),
        ("Tạm biệt", "goodbye"),
        ("bye bye", "goodbye"),
        ("?", "empty"),
        ("...", "empty"),
        ("👍", "empty"),
    ],
)
def test_small_talk(text: str, group: str) -> None:
    assert classify(text) == group


@pytest.mark.parametrize(
    "text",
    [
        "Xin chào, cho tôi hỏi mức phạt khi làm lộ dữ liệu cá nhân?",
        "Cảm ơn. Vậy thời hạn thông báo vi phạm là bao lâu?",
        "Chào bán dữ liệu cá nhân có bị cấm không?",
        "Dữ liệu cá nhân là gì?",
        "hôm nay ăn gì",  # off-topic but not small talk: the engine decides (PRD D.6)
        "Điều 9",
    ],
)
def test_not_small_talk(text: str) -> None:
    assert classify(text) is None


def test_no_dev_question_is_small_talk() -> None:
    questions = [json.loads(line)["question"] for line in QA_DEV.read_text(encoding="utf-8").splitlines() if line]
    assert len(questions) == 50
    assert [q for q in questions if classify(q) is not None] == []


def test_replies() -> None:
    small_talk = SmallTalk(documents_with_text=12, disclaimer="Thông tin chỉ nhằm tra cứu.")
    assert small_talk.reply("xin chào") == example_json("assistant_message_chitchat.json")["content"]
    about = small_talk.reply("bạn là ai")
    assert about is not None and "12 văn bản" in about and about.endswith("Thông tin chỉ nhằm tra cứu.")
    assert small_talk.reply("Dữ liệu cá nhân là gì?") is None
