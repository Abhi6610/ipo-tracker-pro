import React, { useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, BellPlus, Bookmark } from "lucide-react";
import { endpoints } from "@/services/endpoints";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Label, Select } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { StatusBadge, GmpValueChip } from "@/components/common/StatusBadge";
import { GmpHistoryChart } from "@/charts/GmpHistoryChart";
import type { IPOSummary } from "@/types";
import { formatDateTimeIST, formatINR, formatPct } from "@/utils/format";

export const GmpTrackerPage: React.FC = () => {
  const qc = useQueryClient();
  const [watchlistOnly, setWatchlistOnly] = useState(false);
  const [category, setCategory] = useState("");
  const [selected, setSelected] = useState<IPOSummary | null>(null);
  const [alertTarget, setAlertTarget] = useState<IPOSummary | null>(null);
  const [threshold, setThreshold] = useState("50");

  const { data, isLoading } = useQuery({
    queryKey: ["gmp-tracker", category, watchlistOnly],
    queryFn: () => endpoints.listGmp({ category: category || undefined, watchlist_only: watchlistOnly }),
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

  const items = data?.items || [];
  const chartIpo = selected || items[0] || null;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight sm:text-2xl">GMP Tracker</h1>
          <p className="text-xs text-muted-foreground mt-0.5">
            Track unofficial Grey Market Premium trends, estimated listing gains, and set custom threshold alerts.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Select value={category} onChange={(e) => setCategory(e.target.value)} className="w-36">
            <option value="">All Categories</option>
            <option value="MAINBOARD">Mainboard</option>
            <option value="SME">SME</option>
          </Select>
          <Button
            variant={watchlistOnly ? "default" : "outline"}
            size="sm"
            onClick={() => setWatchlistOnly((w) => !w)}
          >
            <Bookmark className="h-3.5 w-3.5" /> GMP Watchlist
          </Button>
        </div>
      </div>

      {/* Prominent Unofficial Disclaimer */}
      <div className="flex items-start gap-2.5 rounded-xl border border-amber-300/70 bg-amber-50 p-3.5 text-xs text-amber-900 dark:border-amber-900/60 dark:bg-amber-950/30 dark:text-amber-300">
        <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
        <p>
          <strong>Important Disclaimer:</strong> Grey Market Premium (GMP) is <strong>unofficial, unregulated, and speculative</strong>.
          It is NOT an actual NSE/BSE market price or a guaranteed listing price.
          {data?.unavailable_message && (
            <span className="block mt-1 font-semibold">{data.unavailable_message}</span>
          )}
        </p>
      </div>

      {/* Selected GMP History Chart */}
      {chartIpo && chartIpo.current_gmp != null && (
        <Card>
          <CardHeader>
            <CardTitle>{chartIpo.ipo_name} — Historical Unofficial GMP</CardTitle>
            <CardDescription>
              Current: ₹{chartIpo.current_gmp} · Estimated Listing: {chartIpo.estimated_listing_price != null ? formatINR(chartIpo.estimated_listing_price) : "—"} ({chartIpo.gmp_percent != null ? formatPct(chartIpo.gmp_percent) : "—"})
            </CardDescription>
          </CardHeader>
          <CardContent>
            <GmpHistoryChart data={chartIpo.gmp_history || []} height={240} />
          </CardContent>
        </Card>
      )}

      {/* GMP Comparison Table */}
      <Card>
        <CardContent className="p-0">
          {isLoading ? (
            <div className="h-56 animate-pulse bg-muted m-4 rounded-lg" />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b border-border bg-muted/40 text-left text-muted-foreground">
                    <th className="py-3 px-4 font-medium">IPO</th>
                    <th className="py-3 px-2 font-medium">Status</th>
                    <th className="py-3 px-2 text-right font-medium">Upper Band</th>
                    <th className="py-3 px-2 text-right font-medium">Current GMP</th>
                    <th className="py-3 px-2 text-right font-medium">Prev GMP</th>
                    <th className="py-3 px-2 text-right font-medium">Change</th>
                    <th className="py-3 px-2 text-right font-medium">Est. Listing</th>
                    <th className="py-3 px-2 text-right font-medium">Est. Gain %</th>
                    <th className="py-3 px-2 font-medium">Last Updated</th>
                    <th className="py-3 px-4 text-right font-medium">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {items.map((row) => (
                    <tr
                      key={row.id}
                      onClick={() => setSelected(row)}
                      className={`cursor-pointer hover:bg-muted/40 ${chartIpo?.id === row.id ? "bg-primary/5" : ""}`}
                    >
                      <td className="py-3 px-4">
                        <Link
                          to={`/ipos/${row.slug}`}
                          onClick={(e) => e.stopPropagation()}
                          className="font-semibold text-foreground hover:text-primary"
                        >
                          {row.ipo_name}
                        </Link>
                        <p className="text-[10px] text-muted-foreground">{row.category}</p>
                      </td>
                      <td className="py-3 px-2"><StatusBadge status={row.status} /></td>
                      <td className="py-3 px-2 text-right tabular-nums">{row.price_band_max != null ? formatINR(row.price_band_max) : "TBA"}</td>
                      <td className="py-3 px-2 text-right"><GmpValueChip gmp={row.current_gmp} /></td>
                      <td className="py-3 px-2 text-right tabular-nums text-muted-foreground">{row.previous_gmp != null ? `₹${row.previous_gmp.toFixed(0)}` : "—"}</td>
                      <td className="py-3 px-2 text-right"><GmpValueChip gmp={row.gmp_change} change={row.gmp_change} /></td>
                      <td className="py-3 px-2 text-right font-semibold tabular-nums">{row.estimated_listing_price != null ? formatINR(row.estimated_listing_price) : "—"}</td>
                      <td
                        className={`py-3 px-2 text-right font-semibold tabular-nums ${
                          row.gmp_percent != null && row.gmp_percent > 0 ? "text-emerald-600" : row.gmp_percent != null && row.gmp_percent < 0 ? "text-red-600" : "text-muted-foreground"
                        }`}
                      >
                        {row.gmp_percent != null ? formatPct(row.gmp_percent) : "—"}
                      </td>
                      <td className="py-3 px-2 text-[11px] text-muted-foreground whitespace-nowrap">
                        {row.gmp_updated_at ? formatDateTimeIST(row.gmp_updated_at) : "Unavailable"}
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
                  ))}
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
