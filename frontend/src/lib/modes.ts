// Which answer modes /meta offers (FD24; PRD backend E.9). Pure: used by ModeToggle and by sendQuestion.
import type { AnswerMode, Meta } from "@/api/types";

/** Document check needs both `doc_check` and `attachments` on, since files are its only input. While /meta loads only "Tra cứu". */
export function enabledModes(meta: Meta | undefined): AnswerMode[] {
  const modes: AnswerMode[] = ["lookup"];
  if (meta?.case_analysis?.enabled) modes.push("case_analysis");
  if (meta?.doc_check?.enabled && meta.attachments?.enabled) modes.push("doc_check");
  return modes;
}

/** The mode a question is sent with: the switch, unless that mode is off (a stale /meta: the server answers 409). */
export const effectiveMode = (chosen: AnswerMode, meta: Meta | undefined): AnswerMode =>
  enabledModes(meta).includes(chosen) ? chosen : "lookup";
