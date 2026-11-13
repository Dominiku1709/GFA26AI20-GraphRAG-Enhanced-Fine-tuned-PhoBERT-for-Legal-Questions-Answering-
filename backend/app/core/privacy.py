"""PII masking before anything is written to the database (PRD 11.1, contract section 2).

Masks e-mail addresses, Vietnamese phone numbers and ID card numbers (CMND 9 digits, CCCD 12 digits).
Legal document numbers (`13/2023/NĐ-CP`, `ND332_2026.D9.K5`) and amounts of money (`5.000.000 đồng`,
`100000000 đồng`) are left untouched.
"""

import re

EMAIL_MASK = "[EMAIL]"
PHONE_MASK = "[SĐT]"
ID_MASK = "[SỐ GIẤY TỜ]"

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# 0xxxxxxxxx or +84 / 84 followed by 9 digits; single spaces, dots or dashes allowed between digits.
_PHONE = re.compile(r"(?<![\w.,/-])(?:\+84|84|0)(?:[ .-]?\d){9}(?![\w/]|[.,-]\d)")
_MONEY_AFTER = r"\s*(?:đồng|đ\b|vnđ|vnd|usd|triệu|tỷ|nghìn|ngàn|%)"
_ID_NUMBER = re.compile(rf"(?<![\w.,/-])(?:\d{{12}}|\d{{9}})(?![\w/]|[.,-]\d)(?!{_MONEY_AFTER})", re.IGNORECASE)


def mask_pii(text: str) -> str:
    text = _EMAIL.sub(EMAIL_MASK, text)
    text = _PHONE.sub(PHONE_MASK, text)
    return _ID_NUMBER.sub(ID_MASK, text)


def mask_optional(text: str | None) -> str | None:
    return None if text is None else mask_pii(text)
