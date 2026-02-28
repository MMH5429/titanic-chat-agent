import { Ship, Database, BarChart3 } from "lucide-react";
import { getStats } from "@/data/titanic";

interface ChatHeaderProps {
  messageCount: number;
}

const ChatHeader = ({ messageCount }: ChatHeaderProps) => {
  const stats = getStats();

  return (
    <header className="border-b border-border bg-card/80 backdrop-blur-sm px-6 py-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-primary/20 glow-primary flex items-center justify-center border border-primary/30">
            <Ship className="w-5 h-5 text-primary" />
          </div>
          <div>
            <h1 className="text-lg font-semibold text-foreground tracking-tight">
              Titanic Data Explorer
            </h1>
            <p className="text-xs text-muted-foreground">
              Ask anything about the Titanic dataset
            </p>
          </div>
        </div>
        <div className="hidden sm:flex items-center gap-4 text-xs text-muted-foreground">
          <div className="flex items-center gap-1.5">
            <Database className="w-3.5 h-3.5 text-primary" />
            <span>{stats.total} records</span>
          </div>
          <div className="flex items-center gap-1.5">
            <BarChart3 className="w-3.5 h-3.5 text-primary" />
            <span>{messageCount} queries</span>
          </div>
          <div className="flex items-center gap-1.5">
            <div className="w-2 h-2 rounded-full bg-chart-3 animate-pulse" />
            <span>Online</span>
          </div>
        </div>
      </div>
    </header>
  );
};

export default ChatHeader;
