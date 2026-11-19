"""Case-analysis engine output -> contract (PRD 8.7.6, appendix B.3). An unknown engine value raises KeyError: a
programming error caught by the tests, never guessed. Only closed values of the facts leave here (D25)."""

import re
from collections.abc import Callable
from datetime import date
from typing import Any

from app.services.engine_result import EngineAnswer
from app.services.lookup_engine import ISSUE_MESSAGES, WARNING_MESSAGES, map_analysis, map_citations, map_context

LABEL = {
    "vi_pham": "violation",
    "khong_vi_pham": "no_violation",
    "phai_thuc_hien": "obligation_required",
    "can_them_thong_tin": "needs_more_info",
    "ngoai_pham_vi": "out_of_scope",
    "khong_ket_luan": "no_conclusion",
}
VERDICT = {"ĐÁP ỨNG": "met", "KHÔNG ĐÁP ỨNG": "not_met", "CHƯA RÕ": "unclear"}
ROLE = {
    "ben_kiem_soat": "controller",
    "ben_xu_ly": "processor",
    "ben_thu_ba": "third_party",
    "co_quan_nha_nuoc": "state_agency",
    "chu_the_du_lieu": "data_subject",
    "khong_ro": "unknown",
}
DOMAIN = {
    "chung": "general",
    "quang_cao": "advertising",
    "lao_dong": "employment",
    "tuyen_dung": "recruitment",
    "suc_khoe_bao_hiem": "health_insurance",
    "tai_chinh_ngan_hang": "banking_finance",
    "mang_xa_hoi": "social_media",
    "dien_toan_dam_may": "cloud_computing",
    "tre_em": "children",
    "khac": "other",
}
DATA_TYPE = {
    "co_ban": "basic",
    "nhay_cam": "sensitive",
    "tre_em": "children",
    "sinh_trac_hoc": "biometric",
    "vi_tri": "location",
    "khong_ro": "unknown",
}
ACTION = {
    "thu_thap": "collection",
    "chia_se_cung_cap": "sharing_disclosure",
    "mua_ban": "trading",
    "chuyen_xuyen_bien_gioi": "cross_border_transfer",
    "lo_lot": "breach",
    "quang_cao": "advertising",
    "xoa_huy": "deletion",
    "tu_choi_yeu_cau": "request_refusal",
    "giam_sat": "monitoring",
    "luu_tru": "storage",
    "rut_lai_dong_y": "consent_withdrawal",
    "cham_diem_tin_dung": "credit_scoring",
    "xac_thuc_giay_to": "document_verification",
    "cong_khai": "public_disclosure",
}
CONSENT = {"co": "given", "khong": "not_given", "im_lang": "silence", "rut_lai": "withdrawn", "khong_ro": "unknown"}
FACT_FIELD = {
    "vai_tro": "role",
    "linh_vuc": "domain",
    "loai_du_lieu": "data_type",
    "hanh_vi": "actions",
    "dong_y": "consent",
    "co_thu_tien": "paid",
}
FACT_SOURCE = {"quy_tac": "rule", "llm": "llm", "quy_tac+llm": "rule_and_llm"}
SECTION = {"quy_dinh": "rules", "ap_dung": "application", "ket_luan": "conclusion"}
FORMAT_MESSAGES = {
    "F1": "Thiếu mục bắt buộc của khung IRAC",
    "F2": "Nhãn kết luận không hợp lệ",
    "F3": "Dòng QUY ĐỊNH không có mã căn cứ hoặc gần như chỉ có mã",
    "F4": "Dòng ÁP DỤNG sai dạng hoặc thiếu đánh giá",
    "LLM": "Lỗi khi gọi mô hình ngôn ngữ",
}
FORMAT_SECTION = {"F3": "rules", "F4": "application"}
FOLLOW_UP = re.compile(r"\s*Cần hỏi thêm\s*:.*$", re.I | re.S)


def _format_issue(item: tuple[Any, ...]) -> dict[str, Any]:
    code = item[0]
    section = SECTION.get(item[1]) if code == "F1" else FORMAT_SECTION.get(code)
    return {"code": code, "section": section, "message": FORMAT_MESSAGES[code]}


def _case_issue(item: tuple[Any, ...]) -> dict[str, Any]:
    """validate_irac keeps (code, section, value, extra) of check(): the sentence index is not kept -> 0."""
    code, section, value = item[0], item[1], item[2]
    score = float(value) if code in ("E6", "W2") else None
    target = item[3] if code == "W1" else None if code in ("E6", "W2", "W4") else str(value)
    return {
        "code": code,
        "section": SECTION[section],
        "sentence_index": 0,
        "target": target,
        "score": score,
        "message": ISSUE_MESSAGES[code],
    }


def map_case_check(rep: dict[str, Any]) -> dict[str, Any]:
    last = rep.get("lan_cuoi_llm")
    return {
        "passed": rep["dat"],
        "refused": rep.get("tu_choi", False),  # absent when the LLM call itself failed
        "format_issues": [_format_issue(x) for x in rep["dinh_dang"]],
        "errors": [_case_issue(x) for x in rep["loi"]],
        "warnings": [_case_issue(x) for x in rep["canh_bao"]],
        "cited_ids": list(rep["trich_dan"]),
        "last_llm_attempt": map_case_check(last) if last else None,
    }


def _facts(f: dict[str, Any]) -> dict[str, Any]:
    return {
        "role": ROLE[f.get("vai_tro", "khong_ro")],
        "domain": DOMAIN[f.get("linh_vuc", "chung")],
        "data_type": DATA_TYPE[f.get("loai_du_lieu", "khong_ro")],
        "actions": [ACTION[a] for a in f.get("hanh_vi", [])],
        "consent": CONSENT[f.get("dong_y", "khong_ro")],
        "paid": f.get("co_thu_tien"),
        "source": {FACT_FIELD[k]: FACT_SOURCE[v] for k, v in f["nguon"].items() if k in FACT_FIELD},
    }


def _follow_up(out: dict[str, Any]) -> list[str]:
    """The fallback frame asks the facts' `thong_tin_con_thieu`: kept only when the rules wrote it (fixed sentences);
    LLM-written ones are free text about the user's situation and never leave the engine (D25)."""
    p = out["irac"]
    if p.get("khung") and out["facts"]["nguon"].get("thong_tin_con_thieu") != "quy_tac":
        return []
    return list(p.get("hoi_lai", []))


def case_analysis(out: dict[str, Any]) -> dict[str, Any]:
    p = out["irac"]
    return {
        "label": LABEL[p["nhan"]],
        "facts": _facts(out["facts"]),
        "issue": p["van_de"],
        "rules": list(p["quy_dinh"]),
        "application": [
            {
                "line": it["dong"],
                "fact": it["tinh_tiet"],
                "condition": it["dieu_kien"],
                "verdict": VERDICT[it["danh_gia"]] if it["danh_gia"] else None,
                "citation_ids": list(it["ma"]),
            }
            for it in p["ap_dung_items"]
        ],
        "conclusion": FOLLOW_UP.sub("", p["ket_luan"]).strip(),
        "follow_up_questions": _follow_up(out),
        "is_fallback_frame": bool(p.get("khung")),
        "refused_by_rule": out.get("ly_do_tu_choi") == "ngoai_pham_vi_quy_tac",
        "check": map_case_check(out["check"]),
    }


def render_content(ca: dict[str, Any], effective_note: str, disclaimer: str, refused: bool) -> str:
    """PRD 8.7.6 (D27): plain text built from the parsed IRAC, citation markers kept for the frontend chips."""
    parts = [effective_note] if effective_note else []
    parts.append(f"Vấn đề: {ca['issue']}")
    if ca["rules"]:
        parts.append("Quy định:\n" + "\n".join(f"- {x}" for x in ca["rules"]))
    if ca["application"]:
        parts.append("Áp dụng:\n" + "\n".join(f"- {x['line']}" for x in ca["application"]))
    conclusion = f"Kết luận: {ca['conclusion']}"
    if ca["follow_up_questions"]:
        conclusion += "\nCần hỏi thêm: " + "; ".join(ca["follow_up_questions"])
    parts.append(conclusion)
    if not refused:
        parts.append(disclaimer)
    return "\n\n".join(parts)


def llm_warning(out: dict[str, Any]) -> str | None:
    """The case engine never raises on an LLM failure, it falls back to the rule-based frame (PRD 8.7.1)."""
    if any(e.startswith("loi goi LLM") for e in out["facts"].get("loi_llm", [])):
        return "LLM_UNAVAILABLE"  # the very first call (fact extraction) already failed
    attempt = out["check"].get("lan_cuoi_llm") or out["check"]
    return "LLM_FAILED" if any(x[0] == "LLM" for x in attempt["dinh_dang"]) else None


def to_case_answer(qa: Any, out: dict[str, Any], disclaimer: str) -> EngineAnswer:
    ca = case_analysis(out)
    refused = ca["label"] == "out_of_scope"
    status = "refused" if refused else "fallback" if ca["is_fallback_frame"] else "answered"
    usage = out["usage"]
    warning = llm_warning(out)
    return EngineAnswer(
        status=status,
        # 8.7.6: llm only when the IRAC LLM answered; an LLM failure leaves the rule-based frame (as lookup does)
        generator="llm" if out["tries"] and warning is None else "extractive",
        content=render_content(ca, out["luu_y_hieu_luc"], disclaimer, refused),
        citations=map_citations(qa, out),
        check=None,
        context=map_context(qa, out["context"]),
        analysis=map_analysis(out["analysis"]),
        first_draft=None,
        system_warnings=[{"code": warning, "message": WARNING_MESSAGES[warning]}] if warning else [],
        effective_note=out["luu_y_hieu_luc"],
        partial_refusal=False,
        as_of=date.fromisoformat(out["as_of"]),
        tries=out["tries"],
        fallback=out["fallback"],
        usage={
            "model": usage["model"] if usage["model"] != "none" else "extractive",
            "prompt_tokens": usage["in_tok"],
            "completion_tokens": usage["out_tok"],
            "llm_calls": len(usage["lan_goi"]),
        },
        retrieval_ms=out["ms"]["truy_hoi"],
        mode="case_analysis",
        case_analysis=ca,
        facts_ms=out["ms"]["trich_tinh_tiet"],
    )


def mask_case(ca: dict[str, Any], mask: Callable[[str], str]) -> dict[str, Any]:
    """Free text written by the LLM or the frame may echo the question: masked like the question (PRD 11.1)."""
    return {
        **ca,
        "issue": mask(ca["issue"]),
        "rules": [mask(x) for x in ca["rules"]],
        "application": [
            {
                **it,
                "line": mask(it["line"]),
                "fact": mask(it["fact"]) if it["fact"] else it["fact"],
                "condition": mask(it["condition"]) if it["condition"] else it["condition"],
            }
            for it in ca["application"]
        ],
        "conclusion": mask(ca["conclusion"]),
        "follow_up_questions": [mask(x) for x in ca["follow_up_questions"]],
    }
