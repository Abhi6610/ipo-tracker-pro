import React from "react";
import { LucideIcon } from "lucide-react";
import { Card } from "@/components/ui/card";
import { cn } from "@/utils/cn";

interface StatCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: LucideIcon;
  tone?: "default" | "positive" | "negative" | "info" | "warning";
}

export const StatCard: React.FC<StatCardProps> = ({ title, value, subtitle, icon: Icon, tone = "default" }) => {
  const iconTone = {
    default: "bg-primary/10 text-primary",
    positive: "bg-emerald-50 text-emerald-600 dark:bg-emerald-950/60 dark:text-emerald-400",
    negative: "bg-red-50 text-red-600 dark:bg-red-950/60 dark:text-red-400",
    info: "bg-sky-50 text-sky-600 dark:bg-sky-950/60 dark:text-sky-400",
    warning: "bg-amber-50 text-amber-600 dark:bg-amber-950/60 dark:text-amber-400",
  }[tone];

  const valTone =
    tone === "positive"
      ? "text-emerald-600 dark:text-emerald-400"
      : tone === "negative"
      ? "text-red-600 dark:text-red-400"
      : "text-foreground";

  return (
    <Card className="p-4 hover:shadow-card transition-shadow">
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="text-xs font-medium text-muted-foreground truncate">{title}</p>
          <p className={cn("mt-1.5 text-2xl font-bold tracking-tight tabular-nums", valTone)}>{value}</p>
          {subtitle && <p className="mt-1 text-[11px] text-muted-foreground truncate">{subtitle}</p>}
        </div>
        <div className={cn("flex h-9 w-9 shrink-0 items-center justify-center rounded-lg", iconTone)}>
          <Icon className="h-4 w-4" />
        </div>
      </div>
    </Card>
  );
};
