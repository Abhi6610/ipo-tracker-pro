import React, { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, BellPlus, Bookmark, ExternalLink, Search } from "lucide-react";
import { endpoints } from "@/services/endpoints";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Label, Select } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { StatusBadge, GmpValueChip } from "@/components/common/StatusBadge";
import { LiveSyncBanner } from "@/components/common/LiveSyncBanner";
import { GmpHistoryChart } from "@/charts/GmpHistoryChart";
import type { IPOSummary } from "@/types";
import {
  formatCrores,
  formatDateShortIST,
  formatDateTimeIST,
  formatINR,
  formatPct,
  formatRelativeTime,
  formatSharesIndian,
  formatSignedINR,
} from "@/utils/format";

const STATUS_TABS = [
  { key: "", label: "All" },
  { key: "ONGOING", label: "Open Now" },
  { key: "UPCOMING", label: "Upcoming" },
  { key: "CLOSED", label: "Closed" },
  { key: "LISTED", label: "Listed" },
];

export const GmpTrackerPage: React.FC = () => {
  const qc = useQueryClient();
  const [statusTab, setStatusTab] = useState("");
  const [watchlistOnly, setWatchlistOnly] = useState(false);
  const [category, setCategory] = useState("");
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState<IPOSummary | null>(null);
  const [alertTarget, setAlertTarget] = useState<IPOSummary | null>(null);
  const [threshold, setThreshold] = useState("50");

  const { data, isLoading } = useQuery({
    queryKey: ["gmp-tracker", category, watchlistOnly],
    queryFn: () => endpoints.listGmp({ category: category || undefined, watchlist_only: watchlistOnly }),
    refetchInterval: 60_000,
  });

  const watchlistMut = useMutation({
    mutationFn: (id: string) => endpoints.toggleWatchlist(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["gmp-tracker"] }),
  });

  const alertMut = useMutation({
    mutationFn: () =>
      endpoints.createAlert({
        ipo_id: alertTarget!.id,
        alert_type: "GMP_ABOVE",
        threshold_value: Number(threshold),
        notes: `Notify when ${alertTarget!.ipo_name} GMP crosses ₹${threshold}`,
      }),
    onSuccess: () => setAlertTarget(null),
  });

  const allItems = data?.items || [];

  const counts = useMemo(() => {
    return {
      total: allItems.length,
      ongoing: allItems.filter((i) => i.status === "ONGOING").length,
      upcoming: allItems.filter((i) => i.status === "UPCOMING").length,
      closed: allItems.filter((i) => i.status === "CLOSED").length,
      listed: allItems.filter((i) => i.status === "LISTED").length,
      withGmp: allItems.filter((i) => i.current_gmp != null).length,
    };
  }, [allItems]);

  const items = useMemo(() => {
    const q = search.trim().toLowerCase();
    return allItems.filter((row) => {
      if (statusTab && row.status !== statusTab) return false;
      if (q && !`${row.ipo_name} ${row.company_name} ${row.slug}`.toLowerCase().includes(q)) return false;
      return true;
    });
  }, [allItems, statusTab, search]);

  const chartIpo = selected || items.find((i) => i.current_gmp != null) || items[0] || null;

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight sm:text-2xl">Live IPO &amp; GMP Tracker</h1>
          <p className="text-xs text-muted-foreground mt-0.5">
            Side-by-side live view of price band, issue size, subscription demand, unofficial GMP, estimated listing price &amp; profit per lot.
          </p>
        </div>
        <Button
          variant={watchlistOnly ? "default" : "outline"}
          size="sm"
          onClick={() => setWatchlistOnly((w) => !w)}
        >
          <Bookmark className="h-3.5 w-3.5" /> GMP Watchlist
        </Button>
      </div>

      {/* Real-time Live Sync Bar */}
      <LiveSyncBanner dataStatus={data?.data_status} />

      {/* One-glance KPI Strip */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5">
        {[
          { label: "Total Tracked", value: counts.total, cls: "text-foreground" },
          { label: "Open Now", value: counts.ongoing, cls: "text-emerald-600 dark:text-emerald-400" },
          { label: "Upcoming", value: counts.upcoming, cls: "text-sky-600 dark:text-sky-400" },
          { label: "Closed", value: counts.closed, cls: "text-amber-600 dark:text-amber-400" },
          { label: "Listed", value: counts.listed, cls: "text-violet-600 dark:text-violet-400" },
          { label: "With GMP", value: counts.withGmp, cls: counts.withGmp > 0 ? "text-emerald-600 dark:text-emerald-400" : "text-muted-foreground" },
        ].map((k) => (
          <Card key={k.label} className="px-3.5 py-2.5">
            <p className="text-[10px] font-medium uppercase tracking-wide text-muted-foreground">{k.label}</p>
            <p className={`text-lg font-bold tabular-nums ${k.cls}`}>{k.value}</p>
          </Card>
        ))}
      </div>

      {/* Prominent Unofficial Disclaimer */}
      <div className="flex items-start gap-2.5 rounded-xl border border-amber-300/70 bg-amber-50 p-3 text-xs text-amber-900 dark:border-amber-900/60 dark:bg-amber-950/30 dark:text-amber-300">
        <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
        <p>
          <strong>Disclaimer:</strong> Grey Market Premium (GMP) is <strong>unofficial, unregulated, and speculative</strong> — never a guaranteed listing price.
          {data?.unavailable_message && (
            <span className="block mt-1 font-semibold">{data.unavailable_message}</span>
          )}
        </p>
      </div>

      {/* Filter Bar: Status Tabs + Search + Category */}
      <div className="flex flex-wrap items-center justify-between gap-2.5">
        <div className="flex flex-wrap items-center gap-1.5">
          {STATUS_TABS.map((tab) => {
            const active = statusTab === tab.key;
            return (
              <button
                key={tab.key || "all"}
                type="button"
                onClick={() => setStatusTab(tab.key)}
                className={`rounded-full px-3 py-1.5 text-xs font-medium transition-colors ${
                  active
                    ? "bg-primary text-primary-foreground shadow-sm"
                    : "border border-border bg-card text-muted-foreground hover:bg-muted/60 hover:text-foreground"
                }`}
              >
                {tab.label}
              </button>
            );
          })}
        </div>
        <div className="flex items-center gap-2">
          <div className="relative">
            <Search className="absolute left-2.5 top-2.5 h-3.5 w-3.5 text-muted-foreground" />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search IPO..."
              className="h-8 w-44 pl-8 text-xs"
            />
          </div>
          <Select value={category} onChange={(e) => setCategory(e.target.value)} className="h-8 w-36 text-xs">
            <option value="">All Categories</option>
            <option value="MAINBOARD">Mainboard</option>
            <option value="SME">SME</option>
          </Select>
        </div>
      </div>

      {/* Selected GMP History Chart */}
      {chartIpo && chartIpo.current_gmp != null && (
        <Card>
          <CardHeader>
            <CardTitle>{chartIpo.ipo_name} — Historical Unofficial GMP</CardTitle>
            <CardDescription>
              Current: ₹{chartIpo.current_gmp} · Est. Listing:{" "}
              {chartIpo.estimated_listing_price != null ? formatINR(chartIpo.estimated_listing_price) : "—"} (
              {chartIpo.gmp_percent != null ? formatPct(chartIpo.gmp_percent) : "—"}) · Est. Profit/Lot:{" "}
              {chartIpo.estimated_lot_profit != null ? formatSignedINR(chartIpo.estimated_lot_profit) : "—"}
            </CardDescription>
          </CardHeader>
          <CardContent>
            <GmpHistoryChart data={chartIpo.gmp_history || []} height={240} />
          </CardContent>
        </Card>
      )}

      {/* High-Clarity Comparison Table */}
      <Card>
        <CardContent className="p-0">
          {isLoading ? (
            <div className="h-56 animate-pulse bg-muted m-4 rounded-lg" />
          ) : items.length === 0 ? (
            <div className="py-12 text-center text-xs text-muted-foreground">
              No IPOs match the current filter.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b border-border bg-muted/40 text-left text-muted-foreground">
                    <th className="py-3 px-4 font-medium">IPO &amp; Exchange</th>
                    <th className="py-3 px-2 font-medium">Status &amp; Dates</th>
                    <th className="py-3 px-2 text-right font-medium">Price / Size</th>
                    <th className="py-3 px-2 text-right font-medium">Lot / Min Inv</th>
                    <th className="py-3 px-2 text-right font-medium">Subscription</th>
                    <th className="py-3 px-2 text-right font-medium">GMP ₹</th>
                    <th className="py-3 px-2 text-right font-medium">Est. Listing</th>
                    <th className="py-3 px-2 text-right font-medium">Profit / Lot</th>
                    <th className="py-3 px-2 font-medium">Updated &amp; Links</th>
                    <th className="py-3 px-4 text-right font-medium">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {items.map((row) => {
                    const priceBand =
                      row.price_band_min != null && row.price_band_max != null
                        ? row.price_band_min === row.price_band_max
                          ? formatINR(row.price_band_max)
                          : `₹${row.price_band_min.toFixed(0)}–₹${row.price_band_max.toFixed(0)}`
                        : "TBA";
                    const sourceLabel = row.gmp_source
                      ? "GMP Feed"
                      : row.data_source.includes("Preview")
                      ? "Preview"
                      : "Live";

                    return (
                      <tr
                        key={row.id}
                        onClick={() => setSelected(row)}
                        className={`cursor-pointer hover:bg-muted/40 ${chartIpo?.id === row.id ? "bg-primary/5" : ""}`}
                      >
                        <td className="py-3 px-4 min-w-[200px]">
                          <div className="flex items-start gap-2.5">
                            <span
                              className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg text-[10px] font-bold text-white"
                              style={{ backgroundColor: row.logo_color || "#2563EB" }}
                            >
                              {row.logo_initials}
                            </span>
                            <div className="min-w-0">
                              <Link
                                to={`/ipos/${row.slug}`}
                                onClick={(e) => e.stopPropagation()}
                                className="font-semibold text-foreground hover:text-primary line-clamp-1"
                              >
                                {row.ipo_name}
                              </Link>
                              <div className="mt-0.5 flex flex-wrap items-center gap-1">
                                <span
                                  className={`rounded px-1.5 py-0.5 text-[9px] font-semibold uppercase ${
                                    row.category === "SME"
                                      ? "bg-amber-500/15 text-amber-700 dark:text-amber-400"
                                      : "bg-violet-500/15 text-violet-700 dark:text-violet-400"
                                  }`}
                                >
                                  {row.category}
                                </span>
                                {(row.exchanges || []).map((ex) => (
                                  <span key={ex} className="rounded bg-muted px-1 py-0.5 text-[9px] font-medium text-muted-foreground">
                                    {ex}
                                  </span>
                                ))}
                              </div>
                            </div>
                          </div>
                        </td>

                        <td className="py-3 px-2 whitespace-nowrap">
                          <StatusBadge status={row.status} />
                          <p className="mt-1 text-[10px] text-muted-foreground">
                            {formatDateShortIST(row.open_date)} – {formatDateShortIST(row.close_date)}
                          </p>
                          {row.listing_date && (
                            <p className="text-[10px] text-muted-foreground">List: {formatDateShortIST(row.listing_date)}</p>
                          )}
                        </td>

                        <td className="py-3 px-2 text-right whitespace-nowrap tabular-nums">
                          <p className="font-semibold text-foreground">{priceBand}</p>
                          <p className="text-[10px] text-muted-foreground">
                            {row.total_issue_size_cr != null ? formatCrores(row.total_issue_size_cr) : "Size TBA"}
                          </p>
                        </td>

                        <td className="py-3 px-2 text-right whitespace-nowrap tabular-nums">
                          <p className="font-medium text-foreground">
                            {row.lot_size != null ? `${row.lot_size} sh` : "—"}
                          </p>
                          <p className="text-[10px] text-muted-foreground">
                            {row.min_investment != null ? formatINR(row.min_investment) : "—"}
                          </p>
                        </td>

                        <td className="py-3 px-2 text-right whitespace-nowrap tabular-nums">
                          {row.total_subscription != null ? (
                            <>
                              <p className="font-bold text-primary">{row.total_subscription.toFixed(2)}x</p>
                              {row.shares_bid != null && row.shares_offered != null ? (
                                <p className="text-[10px] text-muted-foreground">
                                  {formatSharesIndian(row.shares_bid)} / {formatSharesIndian(row.shares_offered)}
                                </p>
                              ) : row.subscription_updated_at ? (
                                <p className="text-[10px] text-muted-foreground">{formatRelativeTime(row.subscription_updated_at)}</p>
                              ) : null}
                            </>
                          ) : (
                            <span className="text-[11px] text-muted-foreground">—</span>
                          )}
                        </td>

                        <td className="py-3 px-2 text-right whitespace-nowrap">
                          <div>
                            <GmpValueChip gmp={row.current_gmp} />
                          </div>
                          {row.gmp_change != null && (
                            <p className="text-[10px]">
                              <GmpValueChip gmp={row.gmp_change} change={row.gmp_change} />
                            </p>
                          )}
                          {row.previous_gmp != null && (
                            <p className="text-[10px] text-muted-foreground">Prev: ₹{row.previous_gmp.toFixed(0)}</p>
                          )}
                        </td>

                        <td className="py-3 px-2 text-right whitespace-nowrap tabular-nums">
                          <p className="font-semibold">
                            {row.estimated_listing_price != null ? formatINR(row.estimated_listing_price) : "—"}
                          </p>
                          <p
                            className={`text-[10px] font-semibold ${
                              row.gmp_percent != null && row.gmp_percent > 0
                                ? "text-emerald-600 dark:text-emerald-400"
                                : row.gmp_percent != null && row.gmp_percent < 0
                                ? "text-red-600 dark:text-red-400"
                                : "text-muted-foreground"
                            }`}
                          >
                            {row.gmp_percent != null ? formatPct(row.gmp_percent) : "—"}
                          </p>
                        </td>

                        <td className="py-3 px-2 text-right whitespace-nowrap tabular-nums">
                          {row.estimated_lot_profit != null ? (
                            <span
                              className={`font-semibold ${
                                row.estimated_lot_profit > 0
                                  ? "text-emerald-600 dark:text-emerald-400"
                                  : row.estimated_lot_profit < 0
                                  ? "text-red-600 dark:text-red-400"
                                  : "text-muted-foreground"
                              }`}
                            >
                              {formatSignedINR(row.estimated_lot_profit)}
                            </span>
                          ) : (
                            <span className="text-muted-foreground">—</span>
                          )}
                        </td>

                        <td className="py-3 px-2 whitespace-nowrap" onClick={(e) => e.stopPropagation()}>
                          <p className="text-[10px] text-muted-foreground">
                            {row.gmp_updated_at
                              ? `${formatRelativeTime(row.gmp_updated_at)} · ${formatDateTimeIST(row.gmp_updated_at)}`
                              : row.last_synced_at
                              ? `Synced ${formatRelativeTime(row.last_synced_at)}`
                              : "Unavailable"}
                          </p>
                          <div className="mt-1 flex items-center gap-1.5">
                            <span className="rounded bg-muted px-1.5 py-0.5 text-[9px] font-medium text-muted-foreground">
                              {sourceLabel}
                            </span>
                            {row.nse_info_url && (
                              <a
                                href={row.nse_info_url}
                                target="_blank"
                                rel="noreferrer"
                                className="inline-flex items-center gap-0.5 text-[10px] font-medium text-primary hover:underline"
                              >
                                NSE <ExternalLink className="h-2.5 w-2.5" />
                              </a>
                            )}
                            {row.bse_info_url && (
                              <a
                                href={row.bse_info_url}
                                target="_blank"
                                rel="noreferrer"
                                className="inline-flex items-center gap-0.5 text-[10px] font-medium text-primary hover:underline"
                              >
                                BSE <ExternalLink className="h-2.5 w-2.5" />
                              </a>
                            )}
                            {row.prospectus_url && (
                              <a
                                href={row.prospectus_url}
                                target="_blank"
                                rel="noreferrer"
                                className="inline-flex items-center gap-0.5 text-[10px] font-medium text-primary hover:underline"
                              >
                                RHP <ExternalLink className="h-2.5 w-2.5" />
                              </a>
                            )}
                          </div>
                        </td>

                        <td className="py-3 px-4 text-right whitespace-nowrap" onClick={(e) => e.stopPropagation()}>
                          <div className="inline-flex items-center gap-1">
                            <Button variant="ghost" size="icon" onClick={() => watchlistMut.mutate(row.id)} title="Watchlist">
                              <Bookmark className="h-3.5 w-3.5" fill={row.is_watchlisted ? "currentColor" : "none"} />
                            </Button>
                            <Button
                              variant="ghost"
                              size="icon"
                              onClick={() => {
                                setAlertTarget(row);
                                setThreshold(String(Math.max(50, Math.round((row.current_gmp ?? 0) + 20))));
                              }}
                              title="Set GMP Alert"
                            >
                              <BellPlus className="h-3.5 w-3.5" />
                            </Button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      <Modal
        open={!!alertTarget}
        onClose={() => setAlertTarget(null)}
        title="Set GMP Alert"
        description={alertTarget ? `Notify me when ${alertTarget.ipo_name} unofficial GMP crosses:` : ""}
      >
        <div className="space-y-4">
          <div className="space-y-1.5">
            <Label>GMP Threshold (₹)</Label>
            <Input type="number" value={threshold} onChange={(e) => setThreshold(e.target.value)} />
          </div>
          <Button className="w-full" onClick={() => alertMut.mutate()} disabled={alertMut.isPending}>
            {alertMut.isPending ? "Creating..." : "Create Alert"}
          </Button>
        </div>
      </Modal>
    </div>
  );
};
