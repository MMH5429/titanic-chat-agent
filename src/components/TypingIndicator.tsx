const TypingIndicator = () => (
  <div className="flex gap-3 fade-in">
    <div className="flex-shrink-0 w-8 h-8 rounded-lg flex items-center justify-center bg-primary/20 glow-border border">
      <span className="text-primary text-xs font-mono">🚢</span>
    </div>
    <div className="bg-chat-bot border border-border rounded-xl px-4 py-3">
      <div className="flex gap-1.5 items-center h-5">
        <div className="w-2 h-2 rounded-full bg-primary typing-dot" />
        <div className="w-2 h-2 rounded-full bg-primary typing-dot" />
        <div className="w-2 h-2 rounded-full bg-primary typing-dot" />
      </div>
    </div>
  </div>
);

export default TypingIndicator;
