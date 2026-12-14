"""Validate every file in contract/examples/ against contract/openapi.yaml.
Usage (from repo root): python contract/validate_examples.py .
Requires: pip install pyyaml jsonschema rfc3339-validator
*.json -> schema by file name; sse_*.txt -> each SSE event payload against its Sse* schema."""
import json, sys, yaml
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker
B = Path(sys.argv[1]) / "contract"
spec = yaml.safe_load((B / "openapi.yaml").read_text(encoding="utf-8"))
root = {"components": spec["components"]}
def v(name):
    return Draft202012Validator({**root, "$ref": f"#/components/schemas/{name}"}, format_checker=FormatChecker())
MAP = {
 "meta.json": "Meta", "health_ok.json": "Health", "health_degraded.json": "Health", "health_mock.json": "Health",
 "auth_register_request.json": "RegisterRequest", "auth_login_request.json": "LoginRequest",
 "auth_token.json": "AuthToken", "user.json": "User",
 "documents.json": "DocumentList", "document_outline.json": "DocumentOutline", "unit.json": "Unit",
 "conversation_create_request.json": "ConversationCreate",
 "conversation.json": "Conversation", "conversation_page.json": "ConversationPage",
 "conversation_update_request.json": "ConversationUpdate", "send_message_request.json": "SendMessageRequest",
 "send_message_request_case.json": "SendMessageRequest",
 "send_message_request_doc_check.json": "SendMessageRequest",
 "attachment_ready.json": "Attachment", "attachment_warning.json": "Attachment",
 "attachment_failed.json": "Attachment", "attachment_text.json": "AttachmentText",
 "user_message.json": "UserMessage", "message_page.json": "MessagePage",
 "feedback_request.json": "FeedbackRequest", "feedback.json": "Feedback",
 "admin_login_request.json": "AdminLoginRequest", "admin_token.json": "AdminToken", "admin_me.json": "AdminMe",
 "admin_feedback_page.json": "AdminFeedbackPage", "admin_stats.json": "AdminStats",
}
SSE = {"message.created": "SseMessageCreated", "status": "SseStatus", "answer": "AssistantMessage",
       "done": "SseDone", "error": "SseError"}
bad = 0; n = 0
for f in sorted((B / "examples").iterdir()):
    if f.suffix == ".json":
        name = MAP.get(f.name) or ("AssistantMessage" if f.name.startswith("assistant_message") else
                                   "ErrorResponse" if f.name.startswith("error_") else None)
        assert name, f.name
        errs = list(v(name).iter_errors(json.loads(f.read_text(encoding="utf-8"))))
        n += 1
    else:
        errs = []
        for frame in f.read_text(encoding="utf-8").split("\n\n"):
            if not frame.strip() or frame.startswith(":"):
                continue
            ev, data = frame.split("\n", 1)
            ev = ev.removeprefix("event: "); data = json.loads(data.removeprefix("data: "))
            errs += list(v(SSE[ev]).iter_errors(data)); n += 1
    for e in errs:
        bad += 1; print("FAIL", f.name, list(e.absolute_path), e.message[:200])
print(f"validated {n} payloads, {bad} errors")
sys.exit(1 if bad else 0)
