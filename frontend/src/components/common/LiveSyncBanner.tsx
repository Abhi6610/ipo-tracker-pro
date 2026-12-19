import React, { useEffect, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { RefreshCw, Radio, Info } from "lucide-react";
import { endpoints } from "@/services/endpoints";
import { connectLiveStream, type WSStatus } from "@/services/ws";
import { Button } from "@/components/ui/button";
import type { DataStatus } from "@/types";
import { formatDateTimeIST, formatRelativeTime } from "@/utils/format";

interface LiveSyncBannerProps {
  dataStatus?: DataStatus | null;
  compact?: boolean;
}

const SYNC_QUERY_KEYS = [
  ["dashboard-summary"],
  ["gmp-tracker"],
  ["subscriptions"],
  ["ipos"],
  ["calendar"],
  ["ipo-detail"],
];

export const LiveSyncBanner: React.FC<LiveSyncBannerProps> = ({ dataStatus, compact = false }) => {
  const qc = useQueryClient();
  const [wsStatus, setWsStatus] = useState<WSStatus>("reconnecting");
  const [feedback, setFeedback] = useState<string | null>(null);
  const [, setTick] = useState(0);

  // Refresh relative timestamp ("2m ago") every 30s
  useEffect(() => {
    const t = window.setInterval(() => setTick((n) => n + 1), 30_000);
    return () => window.clearInterval(t);
  }, []);

  // Listen to ALL live backend events including data_synced!
  useEffect(() => {
    return connectLiveStream(
      (event) => {
        if (event === "data_synced" || event === "gmp_updated" || event === "subscription_updated") {
          SYNC_QUERY_KEYS.forEach((key) => qc.invalidateQueries({ queryKey: key }));
          if (event === "data_synced") {
            setFeedback("Live update received — data synced.");
            window.setTimeout(() => setFeedback(null), 4000);
          }
        }
      },
      (status) => setWsStatus(status)
    );
  }, [qc]);

  const syncMut = useMutation({
    mutationFn: () => endpoints.syncNow(),
    onSuccess: (res) => {
      SYNC_QUERY_KEYS.forEach((key) => qc.invalidateQueries({ queryKey: key }));
      setFeedback(res.message);
      window.setTimeout(() => setFeedback(null), 5000);
    },
    onError: (err: Error) => {
      setFeedback(err.message || "Sync failed. Please retry.");
      window.setTimeout(() => setFeedback(null), 5000);
    },
  });

  const lastSync = dataStatus?.last_success_at;
  const isPreview = dataStatus?.is_preview_feed;
  const intervalMin = dataStatus?.sync_interval_minutes ?? 30;

  return (
    <div className="rounded-xl border border-border bg-card px-3.5 py-2.5 text-xs shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-2.5">
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5">
          <span
            className={`inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-[11px] font-medium ${
              wsStatus === "connected"
                ? "bg-emerald-500/10 text-emerald-700 dark:text-emerald-400"
                : "bg-amber-500/10 text-amber-700 dark:text-amber-400"
            }`}
          >
            <Radio className={`h-3 w-3 ${wsStatus === "connected" ? "animate-pulse" : ""}`} />
            {wsStatus === "connected" ? "Live Stream" : "Reconnecting"}
          </span>

          <span className="text-muted-foreground">
            Last synced:{" "}
            <strong className="text-foreground">
              {lastSync ? `${formatRelativeTime(lastSync)} (${formatDateTimeIST(lastSync)})` : "Pending"}
            </strong>
          </span>

          <span className="hidden sm:inline text-muted-foreground">· Auto-sync every {intervalMin}m</span>

          {dataStatus && (
            <span
              className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                isPreview
                  ? "bg-sky-500/10 text-sky-700 dark:text-sky-400"
                  : "bg-emerald-500/10 text-emerald-700 dark:text-emerald-400"
              }`}
            >
              {isPreview ? `Preview Feed (${dataStatus.total_ipos} real IPOs)` : `Live Feed (${dataStatus.total_ipos} IPOs)`}
            </span>
          )}
        </div>

        <Button
          variant="outline"
          size="sm"
          onClick={() => syncMut.mutate()}
          disabled={syncMut.isPending}
          className="h-8 gap-1.5 text-xs"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${syncMut.isPending ? "animate-spin" : ""}`} />
          {syncMut.isPending ? "Syncing..." : "Sync Now"}
        </Button>
      </div>

      {feedback && (
        <p className="mt-1.5 text-[11px] font-medium text-primary">{feedback}</p>
      )}

      {!compact && isPreview && (
        <div className="mt-2 flex items-start gap-1.5 border-t border-border/70 pt-2 text-[11px] text-muted-foreground">
          <Info className="h-3.5 w-3.5 shrink-0 text-sky-600 dark:text-sky-400 mt-0.5" />
          <span>
            Showing genuine exchange records from IPOAlerts.in preview feed (1 IPO per status). Missing GMP or RII/NII/QIB
            breakdowns are kept blank (never fabricated) until <code className="font-mono text-[10px]">IPOALERTS_API_KEY</code>
            {!dataStatus?.gmp_feed_configured && (
              <>
                {" "}
                + <code className="font-mono text-[10px]">IPOALERTS_ENABLE_GMP=true</code>
              </>
            )}{" "}
            or <code className="font-mono text-[10px]">NSE_API_KEY</code> is added on the backend.
          </span>
        </div>
      )}
    </div>
  );
};
