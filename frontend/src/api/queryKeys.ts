// All query keys in one place (PRD_FRONTEND 10.2); add keys here as screens start using them.
export const queryKeys = {
  me: ["me"] as const,
  meta: ["meta"] as const,
  health: ["health"] as const,
  conversations: ["conversations"] as const,
  conversation: (id: string) => ["conversation", id] as const,
  messages: (conversationId: string) => ["messages", conversationId] as const,
};
