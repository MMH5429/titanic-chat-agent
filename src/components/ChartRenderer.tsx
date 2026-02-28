import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, Legend } from "recharts";
import type { QueryResult } from "@/lib/queryEngine";

const COLORS = [
  "hsl(174, 72%, 50%)",
  "hsl(199, 72%, 55%)",
  "hsl(142, 60%, 50%)",
  "hsl(38, 92%, 60%)",
  "hsl(0, 72%, 55%)",
  "hsl(262, 60%, 60%)",
];

interface ChartRendererProps {
  result: QueryResult;
}

const ChartRenderer = ({ result }: ChartRendererProps) => {
  if (result.chartType === "none" || !result.chartData.length) return null;

  const keys = result.chartKeys;
  if (!keys) return null;

  if (result.chartType === "pie") {
    return (
      <div className="mt-4 w-full h-64 fade-in">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={result.chartData}
              dataKey={keys.y}
              nameKey={keys.x}
              cx="50%"
              cy="50%"
              outerRadius={90}
              innerRadius={40}
              strokeWidth={2}
              stroke="hsl(220, 20%, 7%)"
              label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(1)}%`}
            >
              {result.chartData.map((_, idx) => (
                <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
              ))}
            </Pie>
            <Tooltip
              contentStyle={{
                backgroundColor: "hsl(220, 18%, 12%)",
                border: "1px solid hsl(220, 14%, 22%)",
                borderRadius: "8px",
                color: "hsl(210, 20%, 92%)",
                fontSize: "13px",
              }}
            />
            <Legend
              wrapperStyle={{ fontSize: "13px", color: "hsl(210, 20%, 72%)" }}
            />
          </PieChart>
        </ResponsiveContainer>
      </div>
    );
  }

  // Bar and Histogram
  return (
    <div className="mt-4 w-full h-64 fade-in">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={result.chartData} margin={{ top: 5, right: 20, left: 0, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="hsl(220, 14%, 18%)" />
          <XAxis
            dataKey={keys.x}
            tick={{ fill: "hsl(215, 12%, 50%)", fontSize: 11 }}
            axisLine={{ stroke: "hsl(220, 14%, 22%)" }}
            tickLine={{ stroke: "hsl(220, 14%, 22%)" }}
            angle={result.chartType === "histogram" ? -30 : 0}
            textAnchor={result.chartType === "histogram" ? "end" : "middle"}
            height={result.chartType === "histogram" ? 60 : 30}
          />
          <YAxis
            tick={{ fill: "hsl(215, 12%, 50%)", fontSize: 11 }}
            axisLine={{ stroke: "hsl(220, 14%, 22%)" }}
            tickLine={{ stroke: "hsl(220, 14%, 22%)" }}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "hsl(220, 18%, 12%)",
              border: "1px solid hsl(220, 14%, 22%)",
              borderRadius: "8px",
              color: "hsl(210, 20%, 92%)",
              fontSize: "13px",
            }}
          />
          <Bar dataKey={keys.y} fill={COLORS[0]} radius={[4, 4, 0, 0]} />
          {/* Render additional numeric keys if present */}
          {result.chartData.length > 0 &&
            Object.keys(result.chartData[0])
              .filter(k => k !== keys.x && k !== keys.y && typeof result.chartData[0][k] === "number" && k !== "Percentage" && k !== "Rate (%)")
              .map((k, i) => (
                <Bar key={k} dataKey={k} fill={COLORS[(i + 1) % COLORS.length]} radius={[4, 4, 0, 0]} />
              ))}
          <Legend wrapperStyle={{ fontSize: "13px", color: "hsl(210, 20%, 72%)" }} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
};

export default ChartRenderer;
