import React from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { IPOFinancial } from "@/types";
import { formatINR } from "@/utils/format";

export const FinancialsChart: React.FC<{ data: IPOFinancial[]; height?: number }> = ({ data, height = 260 }) => {
  if (!data.length) {
    return <p className="py-10 text-center text-xs text-muted-foreground">No financials available.</p>;
  }

  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} margin={{ top: 10, right: 12, left: -8, bottom: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" vertical={false} />
        <XAxis dataKey="fiscal_year" tick={{ fontSize: 11, fill: "hsl(var(--muted-foreground))" }} axisLine={false} tickLine={false} />
        <YAxis tick={{ fontSize: 11, fill: "hsl(var(--muted-foreground))" }} axisLine={false} tickLine={false} tickFormatter={(v) => `₹${v}`} />
        <Tooltip
          contentStyle={{
            backgroundColor: "hsl(var(--card))",
            borderColor: "hsl(var(--border))",
            borderRadius: "0.5rem",
            fontSize: "12px",
          }}
          formatter={(val: number) => [`₹${val.toFixed(1)} Cr`, ""]}
        />
        <Legend wrapperStyle={{ fontSize: "11px" }} />
        <Bar dataKey="revenue_cr" name="Revenue (₹ Cr)" fill="#2563EB" radius={[4, 4, 0, 0]} />
        <Bar dataKey="ebitda_cr" name="EBITDA (₹ Cr)" fill="#7C3AED" radius={[4, 4, 0, 0]} />
        <Bar dataKey="pat_cr" name="PAT (₹ Cr)" fill="#059669" radius={[4, 4, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
};

export const PnLBarChart: React.FC<{
  data: Array<{ name: string; value: number }>;
  height?: number;
  unit?: "inr" | "pct";
}> = ({ data, height = 250, unit = "inr" }) => {
  if (!data.length) {
    return <p className="py-10 text-center text-xs text-muted-foreground">No performance data yet.</p>;
  }

  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} margin={{ top: 10, right: 12, left: 0, bottom: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" vertical={false} />
        <XAxis dataKey="name" tick={{ fontSize: 11, fill: "hsl(var(--muted-foreground))" }} axisLine={false} tickLine={false} />
        <YAxis
          tick={{ fontSize: 11, fill: "hsl(var(--muted-foreground))" }}
          axisLine={false}
          tickLine={false}
          tickFormatter={(v) => (unit === "pct" ? `${v}%` : `₹${v}`)}
        />
        <Tooltip
          contentStyle={{
            backgroundColor: "hsl(var(--card))",
            borderColor: "hsl(var(--border))",
            borderRadius: "0.5rem",
            fontSize: "12px",
          }}
          formatter={(val: number) => [unit === "pct" ? `${val.toFixed(2)}%` : formatINR(val), unit === "pct" ? "Listing Gain" : "Net P&L"]}
        />
        <Bar dataKey="value" radius={[4, 4, 0, 0]}>
          {data.map((entry, idx) => (
            <Cell key={`c-${idx}`} fill={entry.value >= 0 ? "#059669" : "#DC2626"} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
};
