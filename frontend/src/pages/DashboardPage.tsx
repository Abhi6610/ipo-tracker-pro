import React from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  ArrowRight,
  Award,
  CheckCircle2,
  Clock,
  FileText,
  IndianRupee,
  Percent,
  TrendingUp,
  Wallet,
} from "lucide-react";
import { endpoints } from "@/services/endpoints";
import { LiveSyncBanner } from "@/components/common/LiveSyncBanner";
import { StatCard } from "@/components/common/StatCard";
import { StatusBadge, GmpValueChip } from "@/components/common/StatusBadge";
import { IpoCard } from "@/components/ipo/IpoCard";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { SubscriptionCategoryBarChart } from "@/charts/SubscriptionBarChart";
import { formatDateIST, formatDateTimeIST, formatINR, formatPct, formatRelativeTime, formatSignedINR } from "@/utils/format";

export const DashboardPage: React.FC = () => {
  const qc = useQueryClient();

  const { data, isLoading, error } = useQuery({
    queryKey: ["dashboard-summary"],
    queryFn: endpoints.dashboardSummary,
    refetchInterval: 60_000,
  });

  const watchlistMut = useMutation({
    mutationFn: (ipoId: string) => endpoints.toggleWatchlist(ipoId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["dashboard-summary"] }),
  });

  if (isLoading) {
    return (
      <div className="space-y-4">
        <div className="h-8 w-56 rounded-lg bg-muted animate-pulse" />
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {Array.from({ length: 8 }).map((_, i) => (
            <div key={i} className="h-24 rounded-xl bg-muted animate-pulse" />
          ))}
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <Card className="p-6 text-center text-sm text-red-600">
        Failed to load dashboard summary. Verify backend API is running on port 8000.
      </Card>
    );
  }

  const { cards, market_overview } = data;

  return (
    <div className="space-y-6">
      {/* Heading */}
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-foreground sm:text-2xl">IPO Dashboard</h1>
          <p className="text-xs text-muted-foreground mt-0.5">
            Personal overview of Indian Mainboard &amp; SME IPOs, applications, allotments &amp; listing P&amp;L.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Link
            to="/applications"
            className="inline-flex h-9 items-center gap-1.5 rounded-lg bg-primary px-4 text-xs font-medium text-primary-foreground shadow-sm hover:bg-primary/90"
          >
            <FileText className="h-3.5 w-3.5" /> Record Application
          </Link>
        </div>
      </div>

      {/* Live Sync Status Bar */}
      <LiveSyncBanner dataStatus={data.data_status} />

      {/* 8 Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Upcoming IPOs" value={cards.upcoming_ipos} subtitle="Mainboard & SME pipeline" icon={Clock} tone="info" />
        <StatCard title="Currently Open IPOs" value={cards.currently_open_ipos} subtitle="Accepting bids now" icon={Activity} tone="positive" />
        <StatCard title="Total Applications" value={cards.total_applications} subtitle="Across all family Demats" icon={FileText} />
        <StatCard title="Total Amount Blocked" value={formatINR(cards.total_amount_blocked)} subtitle="Active ASBA / UPI mandates" icon={Wallet} tone="warning" />
        <StatCard title="Total Allotments" value={cards.total_allotments} subtitle="Verified manual entries" icon={Award} tone="positive" />
        <StatCard title="Successful Applications" value={cards.successful_applications} subtitle="Allotted / partial" icon={CheckCircle2} tone="positive" />
        <StatCard
          title="Total Listing Profit/Loss"
          value={formatSignedINR(cards.total_listing_pnl)}
          subtitle="Net realized + unrealized"
          icon={IndianRupee}
          tone={cards.total_listing_pnl >= 0 ? "positive" : "negative"}
        />
        <StatCard
          title="Average Listing Gain"
          value={cards.avg_listing_gain_pct != null ? formatPct(cards.avg_listing_gain_pct) : "Data unavailable"}
          subtitle={cards.avg_listing_gain_pct != null ? "Recently listed IPOs" : "Needs listing price feed"}
          icon={Percent}
          tone={cards.avg_listing_gain_pct != null && cards.avg_listing_gain_pct >= 0 ? "positive" : cards.avg_listing_gain_pct != null ? "negative" : "default"}
        />
      </div>

      {/* A. IPO Market Overview */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {[
          { label: "Upcoming", count: market_overview.upcoming, to: "/upcoming", color: "border-l-sky-500" },
          { label: "Ongoing", count: market_overview.ongoing, to: "/ongoing", color: "border-l-emerald-500" },
          { label: "Recently Closed", count: market_overview.closed, to: "/closed", color: "border-l-amber-500" },
          { label: "Recently Listed", count: market_overview.listed, to: "/closed?status=LISTED", color: "border-l-violet-500" },
        ].map((item) => (
          <Link key={item.label} to={item.to}>
            <Card className={`border-l-4 ${item.color} p-3.5 hover:bg-muted/40 transition-colors flex items-center justify-between`}>
              <div>
                <p className="text-[11px] font-medium text-muted-foreground">{item.label}</p>
                <p className="text-lg font-bold tabular-nums">{item.count}</p>
              </div>
              <ArrowRight className="h-4 w-4 text-muted-foreground" />
            </Card>
          </Link>
        ))}
      </div>

      {/* B. Upcoming IPOs */}
      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-base font-semibold text-foreground">Upcoming IPOs</h2>
            <p className="text-xs text-muted-foreground">Watchlist promising issues and review price bands early.</p>
          </div>
          <Link to="/upcoming" className="text-xs font-medium text-primary hover:underline flex items-center gap-1">
            View all <ArrowRight className="h-3 w-3" />
          </Link>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {data.upcoming_ipos.map((ipo) => (
            <IpoCard key={ipo.id} ipo={ipo} onToggleWatchlist={(id) => watchlistMut.mutate(id)} />
          ))}
        </div>
      </section>

      {/* C. Live GMP Tracker + D. Subscription Tracker */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <Card>
          <CardHeader className="flex flex-row items-start justify-between space-y-0">
            <div>
              <CardTitle className="flex items-center gap-2">
                <TrendingUp className="h-4 w-4 text-emerald-600" /> Live GMP Tracker
              </CardTitle>
              <CardDescription className="mt-1">
                {data.data_status?.gmp_feed_configured
                  ? "Unofficial & speculative market information"
                  : "GMP data currently unavailable — configure IPOALERTS_ENABLE_GMP=true with Pro API key"}
              </CardDescription>
            </div>
            <Link to="/gmp" className="text-xs font-medium text-primary hover:underline">
              Full tracker
            </Link>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b border-border text-left text-muted-foreground">
                    <th className="py-2 pr-3 font-medium">IPO</th>
                    <th className="py-2 px-2 font-medium text-right">Sub</th>
                    <th className="py-2 px-2 font-medium text-right">GMP</th>
                    <th className="py-2 px-2 font-medium text-right">Est. List</th>
                    <th className="py-2 px-2 font-medium text-right">Est. Gain</th>
                    <th className="py-2 pl-2 font-medium text-right">Profit/Lot</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {data.gmp_tracker.length === 0 && (
                    <tr>
                      <td colSpan={6} className="py-8 text-center text-muted-foreground">
                        GMP data currently unavailable.
                      </td>
                    </tr>
                  )}
                  {data.gmp_tracker.map((row) => (
                    <tr key={row.id} className="hover:bg-muted/40">
                      <td className="py-2.5 pr-3">
                        <Link to={`/ipos/${row.slug}`} className="font-medium text-foreground hover:text-primary">
                          {row.ipo_name}
                        </Link>
                        <p className="text-[10px] text-muted-foreground">
                          {row.gmp_updated_at
                            ? `GMP ${formatRelativeTime(row.gmp_updated_at)} · ${formatDateTimeIST(row.gmp_updated_at)}`
                            : row.last_synced_at
                            ? `Synced ${formatRelativeTime(row.last_synced_at)} · GMP unavailable`
                            : "GMP data currently unavailable"}
                        </p>
                      </td>
                      <td className="py-2.5 px-2 text-right font-semibold tabular-nums text-primary">
                        {row.total_subscription != null ? `${row.total_subscription.toFixed(2)}x` : "—"}
                      </td>
                      <td className="py-2.5 px-2 text-right">
                        <GmpValueChip gmp={row.current_gmp} />
                      </td>
                      <td className="py-2.5 px-2 text-right font-medium tabular-nums">
                        {row.estimated_listing_price != null ? formatINR(row.estimated_listing_price) : "—"}
                      </td>
                      <td
                        className={`py-2.5 px-2 text-right font-semibold tabular-nums ${
                          row.gmp_percent != null && row.gmp_percent > 0
                            ? "text-emerald-600 dark:text-emerald-400"
                            : row.gmp_percent != null && row.gmp_percent < 0
                            ? "text-red-600 dark:text-red-400"
                            : "text-muted-foreground"
                        }`}
                      >
                        {row.gmp_percent != null ? formatPct(row.gmp_percent) : "—"}
                      </td>
                      <td className="py-2.5 pl-2 text-right font-semibold tabular-nums">
                        {row.estimated_lot_profit != null ? formatSignedINR(row.estimated_lot_profit) : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-start justify-between space-y-0">
            <div>
              <CardTitle>Subscription Tracker (Category-wise)</CardTitle>
              <CardDescription className="mt-1">RII, NII &amp; QIB multiples across active/recent issues</CardDescription>
            </div>
            <Link to="/subscriptions" className="text-xs font-medium text-primary hover:underline">
              Full view
            </Link>
          </CardHeader>
          <CardContent className="space-y-4">
            <SubscriptionCategoryBarChart items={data.subscription_tracker} height={220} />
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b border-border text-left text-muted-foreground">
                    <th className="py-1.5 pr-2 font-medium">IPO</th>
                    <th className="py-1.5 px-2 text-right font-medium">RII</th>
                    <th className="py-1.5 px-2 text-right font-medium">NII</th>
                    <th className="py-1.5 px-2 text-right font-medium">QIB</th>
                    <th className="py-1.5 pl-2 text-right font-medium">Total</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {data.subscription_tracker.slice(0, 4).map((s) => (
                    <tr key={s.id}>
                      <td className="py-2 pr-2 font-medium truncate max-w-[160px]">
                        <Link to={`/ipos/${s.slug}`} className="hover:text-primary">{s.ipo_name}</Link>
                      </td>
                      <td className="py-2 px-2 text-right tabular-nums">{s.rii_subscription != null ? `${s.rii_subscription.toFixed(2)}x` : "—"}</td>
                      <td className="py-2 px-2 text-right tabular-nums">{s.nii_subscription != null ? `${s.nii_subscription.toFixed(2)}x` : "—"}</td>
                      <td className="py-2 px-2 text-right tabular-nums">{s.qib_subscription != null ? `${s.qib_subscription.toFixed(2)}x` : "—"}</td>
                      <td className="py-2 pl-2 text-right font-bold tabular-nums text-primary">
                        {s.total_subscription != null ? `${s.total_subscription.toFixed(2)}x` : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* E. My Recent Applications */}
      <Card>
        <CardHeader className="flex flex-row items-start justify-between space-y-0">
          <div>
            <CardTitle>My Recent Applications</CardTitle>
            <CardDescription className="mt-1">Unified view across all family applicant profiles &amp; Demat accounts</CardDescription>
          </div>
          <Link to="/applications" className="text-xs font-medium text-primary hover:underline">
            Manage all
          </Link>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-border text-left text-muted-foreground">
                  <th className="py-2 pr-3 font-medium">Applicant</th>
                  <th className="py-2 px-2 font-medium">IPO</th>
                  <th className="py-2 px-2 font-medium">Demat Account</th>
                  <th className="py-2 px-2 text-right font-medium">Lots</th>
                  <th className="py-2 px-2 text-right font-medium">Amount</th>
                  <th className="py-2 px-2 font-medium">App Date</th>
                  <th className="py-2 px-2 font-medium">Allotment</th>
                  <th className="py-2 pl-2 font-medium">Listing Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {data.recent_applications.length === 0 && (
                  <tr>
                    <td colSpan={8} className="py-8 text-center text-muted-foreground">
                      No applications recorded yet.
                    </td>
                  </tr>
                )}
                {data.recent_applications.map((a) => (
                  <tr key={a.id} className="hover:bg-muted/40">
                    <td className="py-2.5 pr-3">
                      <p className="font-medium text-foreground">{a.applicant_name}</p>
                      <p className="text-[10px] text-muted-foreground">{a.relationship_label} · {a.pan_masked}</p>
                    </td>
                    <td className="py-2.5 px-2">
                      <Link to={`/ipos/${a.ipo_slug}`} className="font-medium hover:text-primary">{a.ipo_name}</Link>
                    </td>
                    <td className="py-2.5 px-2">
                      <p className="font-medium">{a.broker_name}</p>
                      <p className="text-[10px] font-mono text-muted-foreground">{a.demat_masked}</p>
                    </td>
                    <td className="py-2.5 px-2 text-right tabular-nums">{a.lots} ({a.shares_applied})</td>
                    <td className="py-2.5 px-2 text-right font-semibold tabular-nums">{formatINR(a.application_amount)}</td>
                    <td className="py-2.5 px-2 whitespace-nowrap">{formatDateIST(a.application_date)}</td>
                    <td className="py-2.5 px-2">
                      <StatusBadge status={a.allotment_status || a.application_status} />
                    </td>
                    <td className="py-2.5 pl-2">
                      <StatusBadge status={a.ipo_status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};
