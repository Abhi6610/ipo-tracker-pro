import React from "react";
import { useQuery } from "@tanstack/react-query";
import { endpoints } from "@/services/endpoints";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { PnLBarChart } from "@/charts/FinancialsChart";
import { formatINR, formatSignedINR } from "@/utils/format";

export const AnalyticsPage: React.FC = () => {
  const { data, isLoading } = useQuery({ queryKey: ["analytics"], queryFn: endpoints.getAnalytics });

  if (isLoading || !data) return <div className="h-80 rounded-xl bg-muted animate-pulse" />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold tracking-tight sm:text-2xl">IPO Analytics</h1>
        <p className="text-xs text-muted-foreground mt-0.5">
          Applicant-wise allotment hit rates, listed IPO gain comparisons, and portfolio P&amp;L attribution.
        </p>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Listed IPO Gain Comparison (%)</CardTitle>
            <CardDescription>Issue price vs actual listing day price (requires listing price feed)</CardDescription>
          </CardHeader>
          <CardContent>
            <PnLBarChart
              unit="pct"
              data={data.listed_performance.map((l) => ({ name: l.ipo_name.split(" ")[0], value: l.listing_gain_pct }))}
            />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Personal P&amp;L by IPO (₹)</CardTitle>
            <CardDescription>Combined realized net &amp; unrealized mark-to-market</CardDescription>
          </CardHeader>
          <CardContent>
            <PnLBarChart
              unit="inr"
              data={data.pnl_by_ipo.map((p) => ({ name: p.ipo_name.split(" ")[0], value: p.total_pnl }))}
            />
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Family Applicant Hit-Rate Analysis</CardTitle>
          <CardDescription>Track which applicant profiles have won allotments across decided issues</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-border text-left text-muted-foreground">
                  <th className="py-2 pr-3 font-medium">Applicant</th>
                  <th className="py-2 px-2 font-medium">Relationship</th>
                  <th className="py-2 px-2 text-right font-medium">Applications</th>
                  <th className="py-2 px-2 text-right font-medium">Decided</th>
                  <th className="py-2 px-2 text-right font-medium">Allotted</th>
                  <th className="py-2 px-2 text-right font-medium">Hit Rate</th>
                  <th className="py-2 pl-2 text-right font-medium">Total Applied Value</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border tabular-nums">
                {data.applicant_stats.map((st) => (
                  <tr key={st.applicant_id}>
                    <td className="py-2.5 pr-3 font-semibold">{st.applicant_name}</td>
                    <td className="py-2.5 px-2 text-muted-foreground">{st.relationship}</td>
                    <td className="py-2.5 px-2 text-right">{st.total_applications}</td>
                    <td className="py-2.5 px-2 text-right">{st.decided_applications}</td>
                    <td className="py-2.5 px-2 text-right font-semibold text-emerald-600">{st.allotted_count}</td>
                    <td className="py-2.5 px-2 text-right font-bold">{st.hit_rate_pct.toFixed(1)}%</td>
                    <td className="py-2.5 pl-2 text-right">{formatINR(st.total_applied_amount)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>P&amp;L Breakdown Summary</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-border text-left text-muted-foreground">
                  <th className="py-2 pr-3 font-medium">IPO</th>
                  <th className="py-2 px-2 text-right font-medium">Investment</th>
                  <th className="py-2 px-2 text-right font-medium">Realized</th>
                  <th className="py-2 px-2 text-right font-medium">Unrealized</th>
                  <th className="py-2 pl-2 text-right font-medium">Total Net P&amp;L</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border tabular-nums">
                {data.pnl_by_ipo.map((p) => (
                  <tr key={p.ipo_name}>
                    <td className="py-2.5 pr-3 font-semibold">{p.ipo_name}</td>
                    <td className="py-2.5 px-2 text-right">{formatINR(p.investment)}</td>
                    <td className={`py-2.5 px-2 text-right ${p.realized_pnl >= 0 ? "text-emerald-600" : "text-red-600"}`}>{formatSignedINR(p.realized_pnl)}</td>
                    <td className={`py-2.5 px-2 text-right ${p.unrealized_pnl >= 0 ? "text-emerald-600" : "text-red-600"}`}>{formatSignedINR(p.unrealized_pnl)}</td>
                    <td className={`py-2.5 pl-2 text-right font-bold ${p.total_pnl >= 0 ? "text-emerald-600" : "text-red-600"}`}>{formatSignedINR(p.total_pnl)}</td>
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
