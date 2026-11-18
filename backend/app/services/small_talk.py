"""Small talk (PRD appendix D, contract rule 8.17): a fixed reply instead of the engine.

The engine has no relevance gate, so "xin chào" would retrieve passages and the LLM would summarise them. Only a whole
message matches (after dropping tone marks, punctuation and filler words at both ends): "xin chào, cho hỏi mức phạt..."
still goes to the engine.
"""

import re
import unicodedata

EXAMPLE_QUESTIONS = (
    "“Dữ liệu cá nhân nhạy cảm gồm những gì?”",
    "“Doanh nghiệp phải thông báo vi phạm dữ liệu cá nhân trong bao lâu?”",
)
# Words dropped from the end ("chào bạn ơi", "bạn là ai vậy ạ", "chào LegalQA") and the start ("ê bot ơi"),
# written without tone marks.
_TRAILING = {"a", "ah", "oi", "vay", "the", "nhe", "nha", "nhi", "ne", "ad", "admin", "legalqa", "bot"}
_LEADING = {"oi", "e", "ad", "admin"}
_PHRASES = {
    "greeting": {
        "xin chao",
        "chao",
        "chao ban",
        "xin chao ban",
        "chao em",
        "chao anh",
        "chao chi",
        "hello",
        "hello ban",
        "helo",
        "hi",
        "hi ban",
        "hey",
        "alo",
        "chao buoi sang",
        "chao buoi chieu",
        "chao buoi toi",
    },
    "about": {
        "ban la ai",
        "ban la gi",
        "ban ten gi",
        "ban ten la gi",
        "legalqa la gi",
        "day la gi",
        "gioi thieu ve ban",
        "gioi thieu ban than",
        "ban lam duoc gi",
        "ban lam gi",
        "ban co the lam gi",
        "ban giup duoc gi",
        "ban co the giup gi",
        "ban giup gi duoc",
        "ban giup duoc gi cho toi",
        "ban co the giup gi cho toi",
        "huong dan su dung",
        "cach su dung",
        "ban co phai luat su khong",
        "ban la luat su",
        "ban co phai la luat su khong",
        "ban la nguoi that",
        "ban co phai nguoi that khong",
        "ban la nguoi hay may",
        "ban la chatbot",
        "ban co phai chatbot khong",
    },
    "thanks": {
        "cam on",
        "cam on ban",
        "cam on nhieu",
        "cam on ban nhieu",
        "xin cam on",
        "thanks",
        "thank you",
        "thank",
        "tks",
        "thanks ban",
        "ok cam on",
        "ok thanks",
        "ok",
        "oke",
        "okay",
        "ok ban",
    },
    "goodbye": {"tam biet", "tam biet ban", "bye", "bye bye", "goodbye", "hen gap lai", "chao tam biet"},
}

_GREETING = (
    "Xin chào! Tôi là LegalQA, trợ lý tra cứu pháp luật Việt Nam về bảo vệ dữ liệu cá nhân và an ninh mạng. "
    f"Bạn hãy đặt câu hỏi cụ thể, ví dụ: {EXAMPLE_QUESTIONS[0]} hoặc {EXAMPLE_QUESTIONS[1]}"
)
_ABOUT = (
    "Tôi là LegalQA, hệ thống tra cứu pháp luật Việt Nam về bảo vệ dữ liệu cá nhân và an ninh mạng. "
    "Tôi là một hệ thống máy, không phải luật sư. "
    "Tôi trả lời dựa trên {documents} văn bản đang có hiệu lực, gồm Luật Bảo vệ dữ liệu cá nhân 2025, "
    'Luật An ninh mạng 2025 và các nghị định, thông tư hướng dẫn; danh sách đầy đủ có ở mục "Văn bản". '
    "Mỗi ý trả lời đều kèm điều, khoản làm căn cứ để bạn đối chiếu. "
    'Câu hỏi ngoài phạm vi này sẽ nhận câu trả lời "Không tìm thấy căn cứ".\n\n{disclaimer}'
)
_THANKS = "Rất vui được giúp bạn. Nếu còn thắc mắc về bảo vệ dữ liệu cá nhân hoặc an ninh mạng, bạn cứ hỏi tiếp."
_GOODBYE = "Tạm biệt bạn! Khi cần tra cứu, bạn cứ quay lại nhé."
_EMPTY = (
    "Tôi chưa hiểu câu hỏi. Bạn hãy viết câu hỏi về bảo vệ dữ liệu cá nhân hoặc an ninh mạng, "
    f"ví dụ: {EXAMPLE_QUESTIONS[0]}"
)


def _words(text: str) -> list[str]:
    """Lower case, no tone marks (đ → d), letters and digits only."""
    plain = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return re.findall(r"[a-z0-9]+", "".join(c for c in plain if not unicodedata.combining(c)))


def classify(text: str) -> str | None:
    """Small-talk group of the whole message, or None for anything else (it goes to the engine)."""
    words = _words(text)
    if not words:
        return "empty"
    while words and words[-1] in _TRAILING:
        words.pop()
    while words and words[0] in _LEADING:
        words.pop(0)
    phrase = " ".join(words)
    if not phrase:  # only filler words: "ơi", "ê bot ơi"
        return "greeting"
    return next((group for group, phrases in _PHRASES.items() if phrase in phrases), None)


class SmallTalk:
    def __init__(self, documents_with_text: int, disclaimer: str) -> None:
        self._replies = {
            "greeting": _GREETING,
            "about": _ABOUT.format(documents=documents_with_text, disclaimer=disclaimer),
            "thanks": _THANKS,
            "goodbye": _GOODBYE,
            "empty": _EMPTY,
        }

    def reply(self, text: str) -> str | None:
        group = classify(text)
        return None if group is None else self._replies[group]
