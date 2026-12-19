import React, { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ExternalLink, Info } from "lucide-react";
import { endpoints } from "@/services/endpoints";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Select } from "@/components/ui/input";
import { StatusBadge } from "@/components/common/StatusBadge";
import { LiveSyncBanner } from "@/components/common/LiveSyncBanner";
import { SubscriptionCategoryBarChart, SubscriptionDayWiseChart } from "@/charts/SubscriptionBarChart";
import type { IPOSummary } from "@/types";
import { formatDateTimeIST, formatRelativeTime, formatSharesIndian } from "@/utils/format";

export const SubscriptionTrackerPage: React.FC = () => {
  const [category, setCategory] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [selected, setSelected] = useState<IPOSummary | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: ["subscriptions", category, statusFilter],
    queryFn: () =>
      endpoints.listSubscriptions({
        category: category || undefined,
        status: statusFilter || undefined,
      }),
    refetchInterval: 60_000,
  });

  const items = data?.items || [];
  const active = selected || items.find((i) => (i.subscription_history?.length || 0) > 0) || items[0];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight sm:text-2xl">IPO Subscription Tracker</h1>
          <p className="text-xs text-muted-foreground mt-0.5">
            Category-wise and day-wise subscription multiples across RII, NII, QIB, Employee &amp; Shareholder quotas.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Select value={category} onChange={(e) => setCategory(e.target.value)} className="w-36">
            <option value="">All Categories</option>
            <option value="MAINBOARD">Mainboard</option>
            <option value="SME">SME</option>
          </Select>
          <Select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="w-36">
            <option value="">All Statuses</option>
            <option value="ONGOING">Ongoing</option>
            <option value="UPCOMING">Upcoming</option>
            <option value="CLOSED">Closed</option>
            <option value="LISTED">Listed</option>
          </Select>
        </div>
      </div>

      <LiveSyncBanner dataStatus={data?.data_status} />

      <div className="flex items-center gap-2 rounded-xl border border-border bg-muted/50 px-3.5 py-2.5 text-xs text-muted-foreground">
        <Info className="h-4 w-4 text-primary shrink-0" />
        <span>{data?.source_note || "Showing stored database records. Automated refresh activates only when an authorized feed is configured."}</span>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Category-Wise Comparison</CardTitle>
            <CardDescription>RII vs NII vs QIB multiples across top issues</CardDescription>
          </CardHeader>
          <CardContent>
            <SubscriptionCategoryBarChart items={items} height={250} />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>{active ? `${active.ipo_name} — Day-Wise Demand` : "Day-Wise Demand"}</CardTitle>
            <CardDescription>Click any row below to inspect its day-by-day progression</CardDescription>
          </CardHeader>
          <CardContent>
            <SubscriptionDayWiseChart data={active?.subscription_history || []} height={250} />
          </CardContent>
        </Card>
      </div>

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
                    <th className="py-3 px-2 text-right font-medium">RII</th>
                    <th className="py-3 px-2 text-right font-medium">NII</th>
                    <th className="py-3 px-2 text-right font-medium">QIB</th>
                    <th className="py-3 px-2 text-right font-medium">Employee</th>
                    <th className="py-3 px-2 text-right font-medium">Total</th>
                    <th className="py-3 px-2 text-right font-medium">Shares Bid / Offered</th>
                    <th className="py-3 px-4 font-medium">Source / Updated</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {items.map((row) => (
                    <tr
                      key={row.id}
                      onClick={() => setSelected(row)}
                      className={`cursor-pointer hover:bg-muted/40 ${active?.id === row.id ? "bg-primary/5" : ""}`}
                    >
                      <td className="py-3 px-4">
                        <Link
                          to={`/ipos/${row.slug}`}
                          onClick={(e) => e.stopPropagation()}
                          className="font-semibold text-foreground hover:text-primary"
                        >
                          {row.ipo_name}
                        </Link>
                        <div className="mt-0.5 flex items-center gap-1.5 text-[10px] text-muted-foreground">
                          <span>{row.category}</span>
                          {row.nse_info_url && (
                            <a
                              href={row.nse_info_url}
                              target="_blank"
                              rel="noreferrer"
                              onClick={(e) => e.stopPropagation()}
                              className="inline-flex items-center gap-0.5 text-primary hover:underline"
                            >
                              NSE <ExternalLink className="h-2.5 w-2.5" />
                            </a>
                          )}
                          {row.bse_info_url && (
                            <a
                              href={row.bse_info_url}
                              target="_blank"
                              rel="noreferrer"
                              onClick={(e) => e.stopPropagation()}
                              className="inline-flex items-center gap-0.5 text-primary hover:underline"
                            >
                              BSE <ExternalLink className="h-2.5 w-2.5" />
                            </a>
                          )}
                        </div>
                      </td>
                      <td className="py-3 px-2"><StatusBadge status={row.status} /></td>
                      <td className="py-3 px-2 text-right tabular-nums">{row.rii_subscription != null ? `${row.rii_subscription.toFixed(2)}x` : "—"}</td>
                      <td className="py-3 px-2 text-right tabular-nums">{row.nii_subscription != null ? `${row.nii_subscription.toFixed(2)}x` : "—"}</td>
                      <td className="py-3 px-2 text-right tabular-nums">{row.qib_subscription != null ? `${row.qib_subscription.toFixed(2)}x` : "—"}</td>
                      <td className="py-3 px-2 text-right tabular-nums text-muted-foreground">
                        {row.employee_subscription != null ? `${row.employee_subscription.toFixed(2)}x` : "—"}
                      </td>
                      <td className="py-3 px-2 text-right font-bold tabular-nums text-primary">
                        {row.total_subscription != null ? `${row.total_subscription.toFixed(2)}x` : "Unavailable"}
                      </td>
                      <td className="py-3 px-2 text-right tabular-nums text-[11px] text-muted-foreground whitespace-nowrap">
                        {row.shares_bid != null && row.shares_offered != null
                          ? `${formatSharesIndian(row.shares_bid)} / ${formatSharesIndian(row.shares_offered)}`
                          : "—"}
                      </td>
                      <td className="py-3 px-4 text-[11px] text-muted-foreground whitespace-nowrap">
                        <p>{row.subscription_source || row.data_source}</p>
                        <p className="text-[10px]">
                          {row.subscription_updated_at
                            ? `${formatRelativeTime(row.subscription_updated_at)} · ${formatDateTimeIST(row.subscription_updated_at)}`
                            : "Data unavailable"}
                        </p>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};
