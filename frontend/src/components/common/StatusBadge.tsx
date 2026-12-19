import React from "react";
import { Badge } from "@/components/ui/badge";
import { humanizeStatus } from "@/utils/format";

export const StatusBadge: React.FC<{ status: string }> = ({ status }) => {
  const s = (status || "").toUpperCase();
  let variant: "success" | "danger" | "warning" | "info" | "purple" | "secondary" | "outline" = "secondary";

  if (["ONGOING", "OPEN", "ALLOTTED", "MANDATE_APPROVED", "APPROVED", "ACTIVE", "SUCCESS"].includes(s)) {
    variant = "success";
  } else if (["NOT_ALLOTTED", "REJECTED", "MANDATE_EXPIRED", "FAILED", "DISABLED"].includes(s)) {
    variant = "danger";
  } else if (["PENDING", "MANDATE_PENDING", "PARTIALLY_ALLOTTED", "PRE-OPEN", "UNCONFIGURED", "DEGRADED"].includes(s)) {
    variant = "warning";
  } else if (["UPCOMING", "SUBMITTED", "INFO"].includes(s)) {
    variant = "info";
  } else if (["LISTED", "MAINBOARD"].includes(s)) {
    variant = "purple";
  } else if (["CLOSED", "DRAFT"].includes(s)) {
    variant = "outline";
  } else if (s === "SME") {
    variant = "warning";
  }

  return <Badge variant={variant}>{humanizeStatus(status)}</Badge>;
};

export const GmpValueChip: React.FC<{ gmp: number | null | undefined; change?: number | null }> = ({ gmp, change }) => {
  if (gmp === null || gmp === undefined) {
    return <span className="text-[11px] text-muted-foreground">Unavailable</span>;
  }
  const dir = change !== undefined && change !== null ? change : gmp;
  const color =
    dir > 0
      ? "text-emerald-600 dark:text-emerald-400"
      : dir < 0
      ? "text-red-600 dark:text-red-400"
      : "text-slate-500 dark:text-slate-400";
  const sign = gmp > 0 ? "+" : "";
  return (
    <span className={`font-semibold tabular-nums ${color}`}>
      {sign}₹{gmp.toFixed(0)}
    </span>
  );
};
