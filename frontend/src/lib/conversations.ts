
import { apiRequest } from "./api";

export type ChatMessage = {
  role: "user" | "assistant";
  content: string;
  timestamp: string;
};

export type Conversation = {
  conversation_id: string;
  dataset_id: string;
  dataset_name: string;
  messages: ChatMessage[];
  created_at?: string;
  updated_at?: string;
};

export type ConversationListResponse = {
  total: number;
  conversations: Conversation[];
};

export type ConversationCreateRequest = {
  dataset_id: string;
  question: string;
};

export type ConversationChatRequest = {
  question: string;
};

export type ConversationChatResponse = {
  conversation_id: string;
  dataset_id: string;
  dataset_name: string;
  status: "ready" | "clarification";
  operation?: string | null;
  result?: unknown;
  explanation?: string | null;
  clarification_question?: string | null;
  messages: ChatMessage[];
};

export function getConversations(): Promise<ConversationListResponse> {
  return apiRequest<ConversationListResponse>("/conversations");
}

export function getConversation(
  conversationId: string
): Promise<Conversation> {
  return apiRequest<Conversation>(
    `/conversations/${encodeURIComponent(conversationId)}`
  );
}

export function createConversation(
  request: ConversationCreateRequest
): Promise<Conversation> {
  return apiRequest<Conversation>("/conversations", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(request),
  });
}

export function sendConversationMessage(
  conversationId: string,
  request: ConversationChatRequest
): Promise<ConversationChatResponse> {
  return apiRequest<ConversationChatResponse>(
    `/conversations/${encodeURIComponent(conversationId)}/chat`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(request),
    }
  );
}
