import React from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { IPOSummary, SubscriptionHistoryPoint } from "@/types";

export const SubscriptionCategoryBarChart: React.FC<{ items: IPOSummary[]; height?: number }> = ({
  items,
  height = 260,
}) => {
  const data = items
    .filter((i) => i.total_subscription != null || i.rii_subscription != null)
    .slice(0, 6)
    .map((i) => ({
      name: i.logo_initials + " · " + i.company_name.split(" ")[0],
      RII: i.rii_subscription ?? 0,
      NII: i.nii_subscription ?? 0,
      QIB: i.qib_subscription ?? 0,
      Total: i.total_subscription ?? 0,
    }));

  if (!data.length) {
    return <p className="py-10 text-center text-xs text-muted-foreground">Subscription data unavailable.</p>;
  }

  const hasBreakdown = items.some((i) => i.rii_subscription != null || i.nii_subscription != null || i.qib_subscription != null);

  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} margin={{ top: 10, right: 12, left: -12, bottom: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" vertical={false} />
        <XAxis dataKey="name" tick={{ fontSize: 11, fill: "hsl(var(--muted-foreground))" }} axisLine={false} tickLine={false} />
        <YAxis tick={{ fontSize: 11, fill: "hsl(var(--muted-foreground))" }} axisLine={false} tickLine={false} tickFormatter={(v) => `${v}x`} />
        <Tooltip
          contentStyle={{
            backgroundColor: "hsl(var(--card))",
            borderColor: "hsl(var(--border))",
            borderRadius: "0.5rem",
            fontSize: "12px",
          }}
          formatter={(val: number) => [`${val.toFixed(2)}x`, ""]}
        />
        <Legend wrapperStyle={{ fontSize: "11px" }} />
        {hasBreakdown ? (
          <>
            <Bar dataKey="RII" fill="#2563EB" radius={[4, 4, 0, 0]} />
            <Bar dataKey="NII" fill="#7C3AED" radius={[4, 4, 0, 0]} />
            <Bar dataKey="QIB" fill="#059669" radius={[4, 4, 0, 0]} />
          </>
        ) : (
          <Bar dataKey="Total" name="Total Subscription" fill="#2563EB" radius={[4, 4, 0, 0]} />
        )}
      </BarChart>
    </ResponsiveContainer>
  );
};

export const SubscriptionDayWiseChart: React.FC<{ data: SubscriptionHistoryPoint[]; height?: number }> = ({
  data,
  height = 240,
}) => {
  if (!data.length) {
    return <p className="py-10 text-center text-xs text-muted-foreground">No subscription history recorded yet.</p>;
  }

  const hasBreakdown = data.some((d) => d.rii != null || d.nii != null || d.qib != null);

  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} margin={{ top: 10, right: 12, left: -12, bottom: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" vertical={false} />
        <XAxis dataKey="day_label" tick={{ fontSize: 11, fill: "hsl(var(--muted-foreground))" }} axisLine={false} tickLine={false} />
        <YAxis tick={{ fontSize: 11, fill: "hsl(var(--muted-foreground))" }} axisLine={false} tickLine={false} tickFormatter={(v) => `${v}x`} />
        <Tooltip
          contentStyle={{
            backgroundColor: "hsl(var(--card))",
            borderColor: "hsl(var(--border))",
            borderRadius: "0.5rem",
            fontSize: "12px",
          }}
          formatter={(val: number) => [`${val.toFixed(2)}x`, ""]}
        />
        <Legend wrapperStyle={{ fontSize: "11px" }} />
        {hasBreakdown && (
          <>
            <Bar dataKey="rii" name="RII" fill="#2563EB" radius={[4, 4, 0, 0]} />
            <Bar dataKey="nii" name="NII" fill="#7C3AED" radius={[4, 4, 0, 0]} />
            <Bar dataKey="qib" name="QIB" fill="#059669" radius={[4, 4, 0, 0]} />
          </>
        )}
        <Bar dataKey="total" name="Total" fill="#0F172A" radius={[4, 4, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
};
