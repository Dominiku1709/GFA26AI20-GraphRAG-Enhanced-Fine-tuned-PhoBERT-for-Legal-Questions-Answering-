import pytest

from app.core.privacy import mask_optional, mask_pii


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Email tôi là nguyen.van-a+qa@gmail.com nhé", "Email tôi là [EMAIL] nhé"),
        ("Gọi 0912345678 giúp", "Gọi [SĐT] giúp"),
        ("SĐT 0912 345 678.", "SĐT [SĐT]."),
        ("số 0912.345.678, cảm ơn", "số [SĐT], cảm ơn"),
        ("liên hệ +84912345678", "liên hệ [SĐT]"),
        ("CCCD 001203004567 bị lộ", "CCCD [SỐ GIẤY TỜ] bị lộ"),
        ("CMND số 123456789.", "CMND số [SỐ GIẤY TỜ]."),
        ("a@b.vn và 0987654321", "[EMAIL] và [SĐT]"),
    ],
)
def test_masks_pii(text: str, expected: str) -> None:
    assert mask_pii(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "Nghị định 13/2023/NĐ-CP còn hiệu lực không?",
        "Luật 91/2025/QH15 và NĐ 356/2025/NĐ-CP",
        "Theo [ND332_2026.D9.K5] và [L91_2025.D23.K1.Pa]",
        "Phạt từ 50.000.000 đồng đến 100.000.000 đồng",
        "phạt 100000000 đồng",
        "mức phạt 5% doanh thu, 123456789 VNĐ",
        "trong thời hạn 72 giờ kể từ ngày 01.01.2026",
        "Điều 9 khoản 5, năm 2025, 4.056 đoạn",
        "mã số thuế 0101234567-001",
    ],
)
def test_keeps_legal_numbers_and_money(text: str) -> None:
    assert mask_pii(text) == text


def test_mask_optional() -> None:
    assert mask_optional(None) is None
    assert mask_optional("x@y.com") == "[EMAIL]"
