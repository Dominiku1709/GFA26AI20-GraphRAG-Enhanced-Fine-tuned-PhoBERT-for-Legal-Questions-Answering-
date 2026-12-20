// Contract examples used by the mock (validated against openapi.yaml by contract/validate_examples.py, so cast).
import type {
  AdminFeedbackPage,
  AdminMe,
  AdminStats,
  AssistantMessage,
  Attachment,
  AttachmentText,
  DocumentList,
  DocumentOutline,
  ErrorResponse,
  Health,
  Meta,
  Unit,
} from "@/api/types";

import adminFeedbackPage from "../../../contract/examples/admin_feedback_page.json";
import adminMe from "../../../contract/examples/admin_me.json";
import adminStats from "../../../contract/examples/admin_stats.json";
import attachmentFailed from "../../../contract/examples/attachment_failed.json";
import attachmentReady from "../../../contract/examples/attachment_ready.json";
import attachmentText from "../../../contract/examples/attachment_text.json";
import attachmentWarning from "../../../contract/examples/attachment_warning.json";
import answered from "../../../contract/examples/assistant_message_answered.json";
import caseAnswered from "../../../contract/examples/assistant_message_case_answered.json";
import caseFallback from "../../../contract/examples/assistant_message_case_fallback.json";
import caseOutOfScope from "../../../contract/examples/assistant_message_case_out_of_scope.json";
import docCheck from "../../../contract/examples/assistant_message_doc_check.json";
import chitchat from "../../../contract/examples/assistant_message_chitchat.json";
import failed from "../../../contract/examples/assistant_message_failed.json";
import fallbackDebug from "../../../contract/examples/assistant_message_fallback_debug.json";
import llmUnavailable from "../../../contract/examples/assistant_message_llm_unavailable.json";
import partialRefusal from "../../../contract/examples/assistant_message_partial_refusal.json";
import refused from "../../../contract/examples/assistant_message_refused.json";
import documentOutline from "../../../contract/examples/document_outline.json";
import documents from "../../../contract/examples/documents.json";
import errorAttachmentExpired from "../../../contract/examples/error_attachment_expired.json";
import errorAttachmentFailed from "../../../contract/examples/error_attachment_failed.json";
import errorAttachmentNotAllowed from "../../../contract/examples/error_attachment_not_allowed.json";
import errorAttachmentNotReady from "../../../contract/examples/error_attachment_not_ready.json";
import errorAttachmentRequired from "../../../contract/examples/error_attachment_required.json";
import errorAttachmentType from "../../../contract/examples/error_attachment_type.json";
import errorBusy from "../../../contract/examples/error_busy.json";
import errorEngineNotReady from "../../../contract/examples/error_engine_not_ready.json";
import errorInputTooLong from "../../../contract/examples/error_input_too_long.json";
import errorInvalidCredentials from "../../../contract/examples/error_invalid_credentials.json";
import errorInvalidState from "../../../contract/examples/error_invalid_state.json";
import errorNotFound from "../../../contract/examples/error_not_found.json";
import errorRateLimited from "../../../contract/examples/error_rate_limited.json";
import errorUnauthorized from "../../../contract/examples/error_unauthorized.json";
import errorUsernameTaken from "../../../contract/examples/error_username_taken.json";
import errorValidation from "../../../contract/examples/error_validation.json";
import healthMock from "../../../contract/examples/health_mock.json";
import meta from "../../../contract/examples/meta.json";
import unit from "../../../contract/examples/unit.json";
import sseAnswered from "../../../contract/examples/sse_answered.txt?raw";
import sseCaseAnswered from "../../../contract/examples/sse_case_answered.txt?raw";
import sseChitchat from "../../../contract/examples/sse_chitchat.txt?raw";
import sseError from "../../../contract/examples/sse_error.txt?raw";
import sseFallback from "../../../contract/examples/sse_fallback.txt?raw";

export const examples = {
  answered: answered as AssistantMessage,
  caseAnswered: caseAnswered as AssistantMessage,
  caseFallback: caseFallback as AssistantMessage,
  caseOutOfScope: caseOutOfScope as AssistantMessage,
  chitchat: chitchat as AssistantMessage,
  docCheck: docCheck as AssistantMessage,
  failed: failed as AssistantMessage,
  fallbackDebug: fallbackDebug as AssistantMessage,
  llmUnavailable: llmUnavailable as AssistantMessage,
  partialRefusal: partialRefusal as AssistantMessage,
  refused: refused as AssistantMessage,
  documents: documents as DocumentList,
  documentOutline: documentOutline as DocumentOutline,
  unit: unit as Unit,
  health: healthMock as Health,
  meta: meta as Meta,
  adminMe: adminMe as AdminMe,
  adminFeedbackPage: adminFeedbackPage as AdminFeedbackPage,
  adminStats: adminStats as AdminStats,
  attachmentReady: attachmentReady as Attachment,
  attachmentWarning: attachmentWarning as Attachment,
  attachmentFailed: attachmentFailed as Attachment,
  attachmentText: attachmentText as AttachmentText,
};

/** Vietnamese messages of the contract errors, so the mock says exactly what the backend says. */
export const errorMessages = Object.fromEntries(
  (
    [
      errorAttachmentExpired,
      errorAttachmentFailed,
      errorAttachmentNotAllowed,
      errorAttachmentNotReady,
      errorAttachmentRequired,
      errorAttachmentType,
      errorBusy,
      errorEngineNotReady,
      errorInputTooLong,
      errorInvalidCredentials,
      errorInvalidState,
      errorNotFound,
      errorRateLimited,
      errorUnauthorized,
      errorUsernameTaken,
      errorValidation,
    ] as ErrorResponse[]
  ).map((e) => [e.error.code, e.error.message]),
) as Partial<Record<ErrorResponse["error"]["code"], string>>;

export const sseText = {
  answered: sseAnswered,
  fallback: sseFallback,
  error: sseError,
  chitchat: sseChitchat,
  caseAnswered: sseCaseAnswered,
};
