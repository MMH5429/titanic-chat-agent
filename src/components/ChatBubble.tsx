import React from "react";
import ReactMarkdown from "react-markdown";
import ChartRenderer from "./ChartRenderer";
import type { QueryResult } from "@/lib/queryEngine";
import { Ship, User } from "lucide-react";

export interface ChatMessage {
  id: string;
  role: "user" | "bot";
  content: string;
  queryResult?: QueryResult;
  timestamp: Date;
}

interface ChatBubbleProps {
  message: ChatMessage;
}

const ChatBubble = ({ message }: ChatBubbleProps) => {
  const isUser = message.role === "user";

  return (
    <div className={`flex gap-3 fade-in ${isUser ? "flex-row-reverse" : "flex-row"}`}>
      {/* Avatar */}
      <div
        className={`flex-shrink-0 w-8 h-8 rounded-lg flex items-center justify-center ${
          isUser ? "bg-secondary" : "bg-primary/20 glow-border border"
        }`}
      >
        {isUser ? (
          <User className="w-4 h-4 text-secondary-foreground" />
        ) : (
          <Ship className="w-4 h-4 text-primary" />
        )}
      </div>

      {/* Bubble */}
      <div
        className={`max-w-[85%] rounded-xl px-4 py-3 ${
          isUser
            ? "bg-chat-user text-foreground"
            : "bg-chat-bot border border-border text-foreground"
        }`}
      >
        {isUser ? (
          <p className="text-sm leading-relaxed">{message.content}</p>
        ) : (
          <div className="text-sm leading-relaxed">
            <div className="prose prose-invert prose-sm max-w-none [&_table]:text-foreground [&_th]:text-primary [&_th]:border-border [&_td]:border-border [&_h2]:text-primary [&_h2]:text-base [&_strong]:text-primary [&_a]:text-primary [&_li]:marker:text-primary">
              <ReactMarkdown>{message.content}</ReactMarkdown>
            </div>
            {message.queryResult && <ChartRenderer result={message.queryResult} />}
          </div>
        )}
        <p className="text-[10px] text-muted-foreground mt-2 opacity-50">
          {message.timestamp.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
        </p>
      </div>
    </div>
  );
};

export default ChatBubble;
