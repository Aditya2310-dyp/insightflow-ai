
import { useEffect, useState } from "react";
import {
  Bot,
  MessageSquare,
  Send,
  Plus,
  LoaderCircle,
  Database,
  AlertCircle,
} from "lucide-react";

import { getDatasets } from "../../lib/datasets";
import {
  createConversation,
  getConversations,
  getConversation,
  sendConversationMessage,
} from "../../lib/conversations";

import type { Dataset } from "../datasets/types";
import type {
  ChatMessage,
  Conversation,
  ConversationChatResponse,
} from "../../lib/conversations";



export default function AIAnalystPage() {
    
    
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState("");
  const [activeConversation, setActiveConversation] =
    useState<Conversation | null>(null);

  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [, setLatestResponse] =
    useState<ConversationChatResponse | null>(null);

  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadInitialData() {
      try {
        setLoading(true);
        setError("");

        const [datasetResponse, conversationResponse] =
          await Promise.all([getDatasets(), getConversations()]);

        setDatasets(datasetResponse.datasets);
        setConversations(conversationResponse.conversations);

        if (datasetResponse.datasets.length > 0) {
          setSelectedDatasetId(datasetResponse.datasets[0].id);
        }
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "Could not load AI Analyst data."
        );
      } finally {
        setLoading(false);
      }
    }

    loadInitialData();
  }, []);

  function startNewChat() {
    setActiveConversation(null);
    setMessages([]);
    setLatestResponse(null);
    setQuestion("");
    setError("");
  }

  async function openConversation(conversationId: string) {
    try {
      setError("");
      setLoading(true);

      const conversation = await getConversation(conversationId);

      setActiveConversation(conversation);
      setSelectedDatasetId(conversation.dataset_id);
      setMessages(conversation.messages ?? []);
      setLatestResponse(null);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not load this conversation."
      );
    } finally {
      setLoading(false);
    }
  }

  async function handleSendQuestion() {
    const trimmedQuestion = question.trim();

    if (!trimmedQuestion || sending) {
      return;
    }

    if (!selectedDatasetId && !activeConversation) {
      setError("Please select a dataset first.");
      return;
    }

    try {
      setSending(true);
      setError("");
      setLatestResponse(null);

      let conversation = activeConversation;

      if (!conversation) {
        conversation = await createConversation({
          dataset_id: selectedDatasetId,
          question: trimmedQuestion,
        });

        setActiveConversation(conversation);
        setMessages(conversation.messages ?? []);
      }

      const response = await sendConversationMessage(
        conversation.conversation_id,
        {
          question: trimmedQuestion,
        }
      );

      console.log(
        "AI RESULT",
        JSON.stringify(response.result,null,2)
    );
      

      setLatestResponse(response);

      if (response.messages?.length > 0) {
        setMessages(response.messages);
      } else {
        setMessages((current) => [
          ...current,
          {
            role: "user",
            content: trimmedQuestion,
            timestamp: new Date().toISOString(),
          },
          {
            role: "assistant",
            content:
              response.explanation ||
              response.clarification_question ||
              "Analysis completed.",
            timestamp: new Date().toISOString(),
          },
        ]);
      }

      setQuestion("");

      const conversationResponse = await getConversations();
      setConversations(conversationResponse.conversations);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not send your question."
      );
    } finally {
      setSending(false);
    }
  }

  if (loading && datasets.length === 0 && conversations.length === 0) {
    return (
      <div className="flex min-h-[400px] items-center justify-center text-slate-400">
        <LoaderCircle className="mr-2 animate-spin" size={20} />
        Loading AI Analyst...
      </div>
    );
  }

  return (
    <div className="mx-auto flex max-w-[1500px] flex-col gap-5 p-5 md:p-8">
      <div>
        <h1 className="text-2xl font-semibold text-white">
          AI Analyst
        </h1>
        <p className="mt-2 text-sm text-slate-400">
          Ask questions about your dataset and get AI-powered analysis.
        </p>
      </div>

      <div className="grid min-h-[650px] gap-5 lg:grid-cols-[280px_minmax(0,1fr)]">
        {/* Conversation history */}
        <aside className="rounded-2xl border border-slate-800 bg-slate-900/60 p-4">
          <button
            onClick={startNewChat}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-blue-600 px-4 py-3 text-sm font-medium text-white transition hover:bg-blue-500"
          >
            <Plus size={17} />
            New conversation
          </button>

          <div className="mt-5">
            <p className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-500">
              Recent conversations
            </p>

            {conversations.length === 0 ? (
              <p className="text-sm text-slate-500">
                No conversations yet.
              </p>
            ) : (
              <div className="space-y-2">
                {conversations.map((conversation) => {
                  const firstUserMessage =
                    conversation.messages?.find(
                      (message) => message.role === "user"
                    )?.content || "Untitled conversation";

                  const isActive =
                    activeConversation?.conversation_id ===
                    conversation.conversation_id;

                  return (
                    <button
                      key={conversation.conversation_id}
                      onClick={() =>
                        openConversation(
                          conversation.conversation_id
                        )
                      }
                      className={`w-full rounded-xl p-3 text-left transition ${
                        isActive
                          ? "border border-blue-500/40 bg-blue-500/10"
                          : "border border-transparent hover:bg-slate-800"
                      }`}
                    >
                      <div className="flex items-start gap-2">
                        <MessageSquare
                          size={16}
                          className="mt-0.5 shrink-0 text-slate-500"
                        />
                        <div className="min-w-0">
                          <p className="line-clamp-2 text-sm text-slate-200">
                            {firstUserMessage}
                          </p>
                          <p className="mt-1 truncate text-xs text-slate-500">
                            {conversation.dataset_name}
                          </p>
                        </div>
                      </div>
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        </aside>

        {/* Chat workspace */}
        <section className="flex min-h-[650px] flex-col overflow-hidden rounded-2xl border border-slate-800 bg-slate-900/60">
          <div className="flex items-center gap-3 border-b border-slate-800 p-4">
            <div className="rounded-xl bg-blue-500/10 p-2.5">
              <Bot size={20} className="text-blue-400" />
            </div>

            <div>
              <h2 className="text-sm font-semibold text-white">
                Data Assistant
              </h2>
              <p className="text-xs text-slate-500">
                InsightFlow AI
              </p>
            </div>
          </div>

          {!activeConversation && (
            <div className="border-b border-slate-800 p-4">
              <label className="mb-2 flex items-center gap-2 text-xs font-medium text-slate-400">
                <Database size={14} />
                Dataset
              </label>

              <select
                value={selectedDatasetId}
                onChange={(event) =>
                  setSelectedDatasetId(event.target.value)
                }
                disabled={datasets.length === 0 || sending}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-3 text-sm text-slate-200 outline-none focus:border-blue-500"
              >
                {datasets.length === 0 ? (
                  <option value="">Upload a dataset first</option>
                ) : (
                  datasets.map((dataset) => (
                    <option key={dataset.id} value={dataset.id}>
                      {dataset.name}
                    </option>
                  ))
                )}
              </select>
            </div>
          )}

          <div className="flex-1 space-y-4 overflow-y-auto p-4">
            {messages.length === 0 ? (
              <div className="flex min-h-[300px] flex-col items-center justify-center text-center">
                <div className="rounded-2xl bg-slate-800 p-4">
                  <Bot size={28} className="text-blue-400" />
                </div>
                <h3 className="mt-4 text-lg font-medium text-slate-200">
                  What would you like to analyze?
                </h3>
                <p className="mt-2 max-w-md text-sm text-slate-500">
                  Ask about trends, missing values, comparisons,
                  summaries, or patterns in your data.
                </p>
              </div>
            ) : (
              messages.map((message, index) => (
                <div
                  key={`${message.timestamp}-${index}`}
                  className={`flex ${
                    message.role === "user"
                      ? "justify-end"
                      : "justify-start"
                  }`}
                >
                  <div
                    className={`max-w-[85%] whitespace-pre-wrap rounded-2xl px-4 py-3 text-sm leading-6 ${
                      message.role === "user"
                        ? "bg-blue-600 text-white"
                        : "border border-slate-800 bg-slate-800/80 text-slate-200"
                    }`}
                  >
                    {message.content}
                  </div>
                </div>
              ))
            )}

            {sending && (
              <div className="flex items-center gap-2 text-sm text-slate-400">
                <LoaderCircle size={16} className="animate-spin" />
                Analyzing your question...
              </div>
            )}

            {/* {latestResponse?.result !== undefined &&
              latestResponse.result !== null && (
                <div className="rounded-xl border border-slate-700 bg-slate-950/70 p-4">
                  <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
                    Analysis result
                  </p>
                  <pre className="overflow-x-auto whitespace-pre-wrap break-words text-xs leading-5 text-slate-300">
                    {typeof latestResponse.result === "string"
                      ? latestResponse.result
                      : JSON.stringify(
                          latestResponse.result,
                          null,
                          2
                        )}
                  </pre>
                </div>
              )} */}
          </div>

          {error && (
            <div className="mx-4 mb-3 flex items-start gap-2 rounded-xl border border-red-500/20 bg-red-500/10 p-3 text-sm text-red-300">
              <AlertCircle size={16} className="mt-0.5 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form
            onSubmit={(event) => {
              event.preventDefault();
              handleSendQuestion();
            }}
            className="border-t border-slate-800 p-4"
          >
            <div className="flex items-end gap-3 rounded-xl border border-slate-700 bg-slate-950 p-2 focus-within:border-blue-500">
              <textarea
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter" && !sending) {
                    event.preventDefault();

                    if (question.trim() && !sending) {
                      handleSendQuestion();
                    }
                  }
                }}
                placeholder="Ask a question about your dataset..."
                rows={2}
                disabled={sending || datasets.length === 0}
                className="max-h-32 min-h-[48px] flex-1 resize-y bg-transparent px-2 py-2 text-sm text-slate-200 outline-none placeholder:text-slate-600"
              />

              <button
                type="submit"
                disabled={
                  sending ||
                  !question.trim() ||
                  (!activeConversation && !selectedDatasetId)
                }
                className="rounded-lg bg-blue-600 p-3 text-white transition hover:bg-blue-500 disabled:cursor-not-allowed disabled:opacity-40"
                aria-label="Send question"
              >
                {sending ? (
                  <LoaderCircle size={18} className="animate-spin" />
                ) : (
                  <Send size={18} />
                )}
              </button>
            </div>

            <p className="mt-2 text-xs text-slate-600">
              AI-generated analysis may need verification.
            </p>
          </form>
        </section>
      </div>
    </div>
  );
}
