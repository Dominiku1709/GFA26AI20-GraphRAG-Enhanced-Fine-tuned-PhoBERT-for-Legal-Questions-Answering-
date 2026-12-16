// All query keys in one place (PRD_FRONTEND 10.2); add keys here as screens start using them.
export const queryKeys = {
  me: ["me"] as const,
  meta: ["meta"] as const,
  health: ["health"] as const,
  conversations: ["conversations"] as const,
  conversation: (id: string) => ["conversation", id] as const,
  messages: (conversationId: string) => ["messages", conversationId] as const,
  debug: (messageId: string) => ["debug", messageId] as const,
  documents: ["documents"] as const,
  outline: (docId: string) => ["outline", docId] as const,
  unit: (id: string) => ["unit", id] as const,
  articleOf: (unitId: string) => ["articleOf", unitId] as const,
  attachments: (conversationId: string) => ["attachments", conversationId] as const,
  attachmentText: (attachmentId: string) => ["attachmentText", attachmentId] as const,
};
