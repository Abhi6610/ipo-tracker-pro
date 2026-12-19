import React from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { GMPHistoryPoint } from "@/types";
import { formatDateIST } from "@/utils/format";

export const GmpHistoryChart: React.FC<{ data: GMPHistoryPoint[]; height?: number }> = ({
  data,
  height = 240,
}) => {
  const chartData = data.map((p) => ({
    date: formatDateIST(p.recorded_at),
    gmp: p.gmp_value,
    kostak: p.kostak_rate ?? 0,
  }));

  if (!chartData.length) {
    return <p className="py-10 text-center text-xs text-muted-foreground">No GMP history recorded yet.</p>;
  }

  const latest = chartData[chartData.length - 1].gmp;
  const stroke = latest >= 0 ? "#059669" : "#DC2626";

  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={chartData} margin={{ top: 10, right: 12, left: -12, bottom: 0 }}>
        <defs>
          <linearGradient id="gmpFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor={stroke} stopOpacity={0.22} />
            <stop offset="95%" stopColor={stroke} stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" vertical={false} />
        <XAxis dataKey="date" tick={{ fontSize: 11, fill: "hsl(var(--muted-foreground))" }} axisLine={false} tickLine={false} />
        <YAxis tick={{ fontSize: 11, fill: "hsl(var(--muted-foreground))" }} axisLine={false} tickLine={false} tickFormatter={(v) => `₹${v}`} />
        <Tooltip
          contentStyle={{
            backgroundColor: "hsl(var(--card))",
            borderColor: "hsl(var(--border))",
            borderRadius: "0.5rem",
            fontSize: "12px",
          }}
          formatter={(val: number) => [`₹${val}`, "Unofficial GMP"]}
        />
        <Area type="monotone" dataKey="gmp" stroke={stroke} strokeWidth={2} fill="url(#gmpFill)" />
      </AreaChart>
    </ResponsiveContainer>
  );
};
