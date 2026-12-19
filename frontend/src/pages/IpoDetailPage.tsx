import React, { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  BellPlus,
  Bookmark,
  ExternalLink,
  FileText,
  Plus,
  AlertTriangle,
} from "lucide-react";
import { endpoints } from "@/services/endpoints";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Label, Select } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { StatusBadge, GmpValueChip } from "@/components/common/StatusBadge";
import { GmpHistoryChart } from "@/charts/GmpHistoryChart";
import { SubscriptionDayWiseChart } from "@/charts/SubscriptionBarChart";
import { FinancialsChart } from "@/charts/FinancialsChart";
import { formatCrores, formatDateIST, formatDateTimeIST, formatINR, formatPct } from "@/utils/format";

export const IpoDetailPage: React.FC = () => {
  const { slug } = useParams<{ slug: string }>();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [alertOpen, setAlertOpen] = useState(false);
  const [alertType, setAlertType] = useState("GMP_ABOVE");
  const [threshold, setThreshold] = useState("50");
  const [alertMsg, setAlertMsg] = useState<string | null>(null);

  const { data: ipo, isLoading, error } = useQuery({
    queryKey: ["ipo-detail", slug],
    queryFn: () => endpoints.getIpoDetail(slug!),
    enabled: !!slug,
  });

  const watchlistMut = useMutation({
    mutationFn: (id: string) => endpoints.toggleWatchlist(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["ipo-detail", slug] }),
  });

  const alertMut = useMutation({
    mutationFn: () =>
      endpoints.createAlert({
        ipo_id: ipo!.id,
        alert_type: alertType,
        threshold_value: Number(threshold),
        notes: `${alertType} ${threshold} for ${ipo!.ipo_name}`,
      }),
    onSuccess: () => {
      setAlertMsg("Alert created! You'll be notified inside the app when triggered.");
      setTimeout(() => {
        setAlertOpen(false);
        setAlertMsg(null);
      }, 900);
    },
  });

  if (isLoading) return <div className="h-96 rounded-xl bg-muted animate-pulse" />;
  if (error || !ipo) {
    return (
      <Card className="p-8 text-center">
        <p className="text-sm text-red-600">IPO not found.</p>
        <Button variant="outline" className="mt-4" onClick={() => navigate(-1)}>
          Go back
        </Button>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex items-start gap-3">
          <Link to="/" className="mt-1 rounded-lg border border-border p-1.5 hover:bg-muted">
            <ArrowLeft className="h-4 w-4" />
          </Link>
          <div
            className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl text-sm font-bold text-white shadow-sm"
            style={{ backgroundColor: ipo.logo_color }}
          >
            {ipo.logo_initials}
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-xl font-bold tracking-tight sm:text-2xl">{ipo.company_name}</h1>
              <StatusBadge status={ipo.category} />
              <StatusBadge status={ipo.status} />
            </div>
            <p className="mt-0.5 text-xs text-muted-foreground">
              {ipo.industry} · Exchanges: {ipo.exchanges.join(", ")} {ipo.symbol_nse ? `· NSE: ${ipo.symbol_nse}` : ""} · Source: {ipo.data_source}
            </p>
          </div>
        </div>

        {/* G. Personal Actions */}
        <div className="flex flex-wrap items-center gap-2">
          <Button variant="outline" size="sm" onClick={() => watchlistMut.mutate(ipo.id)}>
            <Bookmark className="h-3.5 w-3.5" fill={ipo.is_watchlisted ? "currentColor" : "none"} />
            {ipo.is_watchlisted ? "Watchlisted" : "Add to Watchlist"}
          </Button>
          <Button variant="outline" size="sm" onClick={() => setAlertOpen(true)}>
            <BellPlus className="h-3.5 w-3.5" /> Set Alert
          </Button>
          <Button size="sm" onClick={() => navigate(`/applications?ipo=${ipo.id}`)}>
            <Plus className="h-3.5 w-3.5" /> Add Application
          </Button>
        </div>
      </div>

      {/* Key Metrics Bar */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        {[
          {
            label: "Price Band",
            value:
              ipo.price_band_min != null && ipo.price_band_max != null
                ? `${formatINR(ipo.price_band_min)}–${formatINR(ipo.price_band_max)}`
                : "TBA",
          },
          { label: "Lot Size", value: ipo.lot_size != null ? `${ipo.lot_size} shares` : "Data unavailable" },
          { label: "Min Investment", value: ipo.min_investment != null ? formatINR(ipo.min_investment) : "Data unavailable" },
          { label: "Issue Size", value: ipo.total_issue_size_cr != null ? formatCrores(ipo.total_issue_size_cr) : "Data unavailable" },
          { label: "Unofficial GMP", value: <GmpValueChip gmp={ipo.current_gmp} change={ipo.gmp_change} /> },
          { label: "Total Sub.", value: ipo.total_subscription != null ? `${ipo.total_subscription.toFixed(2)}x` : "Data unavailable" },
        ].map((m) => (
          <Card key={m.label} className="p-3">
            <p className="text-[10px] uppercase tracking-wider text-muted-foreground">{m.label}</p>
            <div className="mt-1 text-sm font-bold tabular-nums">{m.value}</div>
          </Card>
        ))}
      </div>

      {/* A. Company Information & B. IPO Information */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Company Information</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-xs">
            <p className="text-muted-foreground leading-relaxed">{ipo.description}</p>
            {ipo.business_model && (
              <div>
                <p className="font-semibold text-foreground">Business Model</p>
                <p className="text-muted-foreground mt-0.5">{ipo.business_model}</p>
              </div>
            )}
            <div className="grid grid-cols-2 gap-3 pt-2 border-t border-border">
              <div>
                <p className="text-muted-foreground">Registrar</p>
                <p className="font-medium mt-0.5">{ipo.registrar_name || "TBA"}</p>
              </div>
              <div>
                <p className="text-muted-foreground">Website</p>
                {ipo.website ? (
                  <a href={ipo.website} target="_blank" rel="noreferrer" className="font-medium text-primary hover:underline inline-flex items-center gap-1 mt-0.5">
                    Visit <ExternalLink className="h-3 w-3" />
                  </a>
                ) : (
                  <p className="font-medium mt-0.5">—</p>
                )}
              </div>
              <div>
                <p className="text-muted-foreground">Promoters</p>
                <p className="font-medium mt-0.5">{ipo.promoters.join(", ") || "—"}</p>
              </div>
              <div>
                <p className="text-muted-foreground">Lead Managers</p>
                <p className="font-medium mt-0.5">{ipo.lead_managers.join(", ") || "—"}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>IPO Issue &amp; Timeline</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 gap-x-6 gap-y-2.5 text-xs">
              {[
                ["Issue Type", ipo.issue_type],
                ["Face Value", ipo.face_value != null ? `₹${ipo.face_value} per share` : "Data unavailable"],
                ["Fresh Issue", ipo.fresh_issue_cr != null ? formatCrores(ipo.fresh_issue_cr) : "Data unavailable"],
                ["Offer for Sale (OFS)", ipo.ofs_cr != null ? formatCrores(ipo.ofs_cr) : "Data unavailable"],
                ["Open Date", formatDateIST(ipo.open_date)],
                ["Close Date", formatDateIST(ipo.close_date)],
                ["Allotment Date", formatDateIST(ipo.allotment_date)],
                ["Refund Date", formatDateIST(ipo.refund_date)],
                ["Listing Date", formatDateIST(ipo.listing_date)],
                ["Listing Price", ipo.listing_price ? `${formatINR(ipo.listing_price)} (${formatPct(ipo.listing_gain_pct)})` : "Pending / unavailable"],
              ].map(([k, v]) => (
                <div key={String(k)} className="flex justify-between border-b border-border/60 pb-1.5">
                  <span className="text-muted-foreground">{k}</span>
                  <span className="font-medium text-right tabular-nums">{v}</span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* C. GMP Analysis & D. Subscription Analysis */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>GMP Analysis</CardTitle>
            <CardDescription className="flex items-center gap-1.5 text-amber-700 dark:text-amber-400">
              <AlertTriangle className="h-3.5 w-3.5" /> Unofficial &amp; speculative market information — not a guaranteed listing price.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-3 gap-3 text-center">
              <div className="rounded-lg bg-muted/60 p-2.5">
                <p className="text-[10px] text-muted-foreground">Current GMP</p>
                <p className="text-base font-bold mt-0.5"><GmpValueChip gmp={ipo.current_gmp} change={ipo.gmp_change} /></p>
              </div>
              <div className="rounded-lg bg-muted/60 p-2.5">
                <p className="text-[10px] text-muted-foreground">Est. Listing Price</p>
                <p className="text-base font-bold mt-0.5 tabular-nums">
                  {ipo.estimated_listing_price != null ? formatINR(ipo.estimated_listing_price) : "—"}
                </p>
              </div>
              <div className="rounded-lg bg-muted/60 p-2.5">
                <p className="text-[10px] text-muted-foreground">Est. Gain %</p>
                <p className={`text-base font-bold mt-0.5 tabular-nums ${ipo.gmp_percent != null && ipo.gmp_percent >= 0 ? "text-emerald-600" : ipo.gmp_percent != null ? "text-red-600" : "text-muted-foreground"}`}>
                  {ipo.gmp_percent != null ? formatPct(ipo.gmp_percent) : "—"}
                </p>
              </div>
            </div>
            {ipo.current_gmp == null ? (
              <p className="rounded-lg border border-dashed border-border py-8 text-center text-xs text-muted-foreground">
                GMP data currently unavailable. Configure an authorized GMP feed in <code>.env</code> or record manually in Admin.
              </p>
            ) : (
              <GmpHistoryChart data={ipo.gmp_history} />
            )}
            <p className="text-[10px] text-muted-foreground">
              {ipo.gmp_updated_at ? `Last updated: ${formatDateTimeIST(ipo.gmp_updated_at)}` : "No GMP timestamp available"}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Day-Wise Subscription Analysis</CardTitle>
            <CardDescription>Source: {ipo.data_source} · Updated: {formatDateTimeIST(ipo.subscription_updated_at)}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-4 gap-2 text-center text-xs">
              {[
                ["RII", ipo.rii_subscription],
                ["NII", ipo.nii_subscription],
                ["QIB", ipo.qib_subscription],
                ["Total", ipo.total_subscription],
              ].map(([lbl, val]) => (
                <div key={String(lbl)} className="rounded-lg bg-muted/60 p-2">
                  <p className="text-[10px] text-muted-foreground">{lbl}</p>
                  <p className="text-sm font-bold tabular-nums">{val != null ? `${Number(val).toFixed(2)}x` : "—"}</p>
                </div>
              ))}
            </div>
            <SubscriptionDayWiseChart data={ipo.subscription_history} />
          </CardContent>
        </Card>
      </div>

      {/* E. Company Financials */}
      <Card>
        <CardHeader>
          <CardTitle>Company Financials (₹ Crores)</CardTitle>
          <CardDescription>Verified restated financial comparison from DRHP/RHP filings or authorized financial API</CardDescription>
        </CardHeader>
        <CardContent className="space-y-5">
          {ipo.financials.length === 0 ? (
            <p className="rounded-lg border border-dashed border-border py-10 text-center text-xs text-muted-foreground">
              Data unavailable — financial statements have not yet been imported for this IPO. Configure <code>AUTHORIZED_FINANCIALS_API_URL</code> or add verified RHP figures via Admin.
            </p>
          ) : (
            <>
              <FinancialsChart data={ipo.financials} />
              <div className="overflow-x-auto">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="border-b border-border text-left text-muted-foreground">
                      <th className="py-2 pr-3 font-medium">Year</th>
                      <th className="py-2 px-2 text-right font-medium">Revenue</th>
                      <th className="py-2 px-2 text-right font-medium">EBITDA</th>
                      <th className="py-2 px-2 text-right font-medium">PAT</th>
                      <th className="py-2 px-2 text-right font-medium">EPS (₹)</th>
                      <th className="py-2 px-2 text-right font-medium">Net Worth</th>
                      <th className="py-2 px-2 text-right font-medium">Assets</th>
                      <th className="py-2 px-2 text-right font-medium">Debt</th>
                      <th className="py-2 px-2 text-right font-medium">ROE %</th>
                      <th className="py-2 px-2 text-right font-medium">ROCE %</th>
                      <th className="py-2 pl-2 text-right font-medium">P/E</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border tabular-nums">
                    {ipo.financials.map((f) => (
                      <tr key={f.id}>
                        <td className="py-2 pr-3 font-semibold">{f.fiscal_year}</td>
                        <td className="py-2 px-2 text-right">₹{f.revenue_cr.toFixed(1)}</td>
                        <td className="py-2 px-2 text-right">₹{f.ebitda_cr.toFixed(1)}</td>
                        <td className="py-2 px-2 text-right font-semibold">₹{f.pat_cr.toFixed(1)}</td>
                        <td className="py-2 px-2 text-right">{f.eps?.toFixed(1) ?? "—"}</td>
                        <td className="py-2 px-2 text-right">{f.net_worth_cr ? `₹${f.net_worth_cr.toFixed(1)}` : "—"}</td>
                        <td className="py-2 px-2 text-right">{f.total_assets_cr ? `₹${f.total_assets_cr.toFixed(1)}` : "—"}</td>
                        <td className="py-2 px-2 text-right">{f.debt_cr ? `₹${f.debt_cr.toFixed(1)}` : "—"}</td>
                        <td className="py-2 px-2 text-right">{f.roe_pct?.toFixed(1) ?? "—"}%</td>
                        <td className="py-2 px-2 text-right">{f.roce_pct?.toFixed(1) ?? "—"}%</td>
                        <td className="py-2 pl-2 text-right">{f.pe_ratio?.toFixed(1) ?? "—"}x</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </CardContent>
      </Card>

      {/* F. Documents */}
      <Card>
        <CardHeader>
          <CardTitle>IPO Documents &amp; Official Links</CardTitle>
        </CardHeader>
        <CardContent className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {ipo.documents.map((d) => (
            <a
              key={d.id}
              href={d.url}
              target="_blank"
              rel="noreferrer"
              className="flex items-start gap-2.5 rounded-lg border border-border p-3 text-xs hover:border-primary/50 hover:bg-muted/50 transition-colors"
            >
              <FileText className="h-4 w-4 text-primary shrink-0 mt-0.5" />
              <div className="min-w-0">
                <p className="font-semibold text-foreground">{d.doc_type}</p>
                <p className="text-[11px] text-muted-foreground line-clamp-2 mt-0.5">{d.title}</p>
              </div>
            </a>
          ))}
        </CardContent>
      </Card>

      {/* Alert Modal */}
      <Modal open={alertOpen} onClose={() => setAlertOpen(false)} title="Create Custom IPO Alert" description={`Set an in-app alert for ${ipo.ipo_name}`}>
        <div className="space-y-4">
          {alertMsg && <p className="rounded-lg bg-emerald-50 p-2.5 text-xs text-emerald-700">{alertMsg}</p>}
          <div className="space-y-1.5">
            <Label>Alert Condition</Label>
            <Select value={alertType} onChange={(e) => setAlertType(e.target.value)}>
              <option value="GMP_ABOVE">Unofficial GMP crosses above (₹)</option>
              <option value="GMP_BELOW">Unofficial GMP drops below (₹)</option>
              <option value="SUB_ABOVE">Total Subscription crosses above (x)</option>
            </Select>
          </div>
          <div className="space-y-1.5">
            <Label>Threshold Value</Label>
            <Input type="number" value={threshold} onChange={(e) => setThreshold(e.target.value)} />
          </div>
          <Button className="w-full" onClick={() => alertMut.mutate()} disabled={alertMut.isPending}>
            {alertMut.isPending ? "Saving..." : "Save Alert"}
          </Button>
        </div>
      </Modal>
    </div>
  );
};
