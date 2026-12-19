import React, { useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Briefcase, IndianRupee, Layers, Percent, Plus, Trash2, TrendingUp } from "lucide-react";
import { endpoints } from "@/services/endpoints";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Label, Select, Textarea } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { StatCard } from "@/components/common/StatCard";
import { PnLBarChart } from "@/charts/FinancialsChart";
import { formatDateIST, formatINR, formatPct, formatSignedINR } from "@/utils/format";

export const PortfolioPage: React.FC = () => {
  const qc = useQueryClient();
  const [modalOpen, setModalOpen] = useState(false);
  const [formErr, setFormErr] = useState<string | null>(null);
  const [form, setForm] = useState({
    ipo_id: "",
    applicant_profile_id: "",
    allotted_shares: "29",
    sold_shares: "0",
    issue_price: "",
    listing_price: "",
    selling_price: "",
    purchase_date: new Date().toISOString().slice(0, 10),
    selling_date: "",
    brokerage: "20",
    taxes_and_charges: "0",
    notes: "",
  });

  const { data, isLoading } = useQuery({ queryKey: ["portfolio"], queryFn: endpoints.getPortfolio });
  const { data: ipos = [] } = useQuery({ queryKey: ["ipos-all"], queryFn: () => endpoints.listIpos({ limit: 100 }) });
  const { data: applicants = [] } = useQuery({ queryKey: ["applicants"], queryFn: endpoints.listApplicants });

  const createMut = useMutation({
    mutationFn: () =>
      endpoints.createTransaction({
        ipo_id: form.ipo_id,
        applicant_profile_id: form.applicant_profile_id || undefined,
        allotted_shares: Number(form.allotted_shares),
        sold_shares: Number(form.sold_shares || 0),
        issue_price: Number(form.issue_price),
        listing_price: form.listing_price ? Number(form.listing_price) : undefined,
        selling_price: form.selling_price ? Number(form.selling_price) : undefined,
        purchase_date: form.purchase_date,
        selling_date: form.selling_date || undefined,
        brokerage: Number(form.brokerage || 0),
        taxes_and_charges: Number(form.taxes_and_charges || 0),
        notes: form.notes || undefined,
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["portfolio"] });
      qc.invalidateQueries({ queryKey: ["dashboard-summary"] });
      setModalOpen(false);
      setFormErr(null);
    },
    onError: (e) => setFormErr(e instanceof Error ? e.message : "Failed to save transaction"),
  });

  const deleteMut = useMutation({
    mutationFn: (id: string) => endpoints.deleteTransaction(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["portfolio"] });
      qc.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  const s = data?.summary;
  const items = data?.items || [];

  // Preview calculation
  const allotted = Number(form.allotted_shares || 0);
  const sold = Number(form.sold_shares || 0);
  const issuePx = Number(form.issue_price || 0);
  const sellPx = Number(form.selling_price || 0);
  const charges = Number(form.brokerage || 0) + Number(form.taxes_and_charges || 0);
  const previewGrossInv = allotted * issuePx;
  const previewNetPnL = sold > 0 && sellPx > 0 ? sold * sellPx - sold * issuePx - charges : 0;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight sm:text-2xl">Personal IPO Portfolio</h1>
          <p className="text-xs text-muted-foreground mt-0.5">
            Record listing-day &amp; partial exits with brokerage/taxes to track true realized and unrealized P&amp;L.
          </p>
        </div>
        <Button
          onClick={() => {
            const firstIpo = ipos.find((i) => i.status === "LISTED") || ipos[0];
            setForm((f) => ({
              ...f,
              ipo_id: firstIpo?.id || "",
              allotted_shares: firstIpo ? String(firstIpo.lot_size) : "1",
              issue_price: firstIpo ? String(firstIpo.issue_price || firstIpo.price_band_max) : "",
              listing_price: firstIpo?.listing_price ? String(firstIpo.listing_price) : "",
            }));
            setFormErr(null);
            setModalOpen(true);
          }}
        >
          <Plus className="h-4 w-4" /> Record Listing Transaction
        </Button>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Total Investment" value={formatINR(s?.total_investment ?? 0)} subtitle={`${s?.total_shares_allotted ?? 0} allotted shares`} icon={Briefcase} />
        <StatCard
          title="Realized Net P&L"
          value={formatSignedINR(s?.realized_pnl ?? 0)}
          subtitle={`${s?.total_shares_sold ?? 0} shares sold`}
          icon={IndianRupee}
          tone={(s?.realized_pnl ?? 0) >= 0 ? "positive" : "negative"}
        />
        <StatCard
          title="Unrealized P&L"
          value={formatSignedINR(s?.unrealized_pnl ?? 0)}
          subtitle={`${s?.current_holdings_shares ?? 0} shares held`}
          icon={Layers}
          tone={(s?.unrealized_pnl ?? 0) >= 0 ? "positive" : "negative"}
        />
        <StatCard
          title="Overall Return %"
          value={formatPct(s?.overall_return_pct ?? 0)}
          subtitle={`Total P&L: ${formatSignedINR(s?.total_pnl ?? 0)}`}
          icon={Percent}
          tone={(s?.overall_return_pct ?? 0) >= 0 ? "positive" : "negative"}
        />
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2"><TrendingUp className="h-4 w-4 text-primary" /> Transaction-Wise Net P&amp;L</CardTitle>
          <CardDescription>Net P&amp;L = (Sold × Sell Price) − (Sold × Issue Price) − Brokerage − Taxes &amp; Charges</CardDescription>
        </CardHeader>
        <CardContent>
          <PnLBarChart
            data={items.map((i) => ({ name: i.ipo_name.split(" ")[0], value: i.total_pnl }))}
            height={230}
          />
        </CardContent>
      </Card>

      <Card>
        <CardContent className="p-0">
          {isLoading ? (
            <div className="h-56 animate-pulse bg-muted m-4 rounded-lg" />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b border-border bg-muted/40 text-left text-muted-foreground">
                    <th className="py-3 px-4 font-medium">IPO / Applicant</th>
                    <th className="py-3 px-2 text-right font-medium">Allotted / Sold / Held</th>
                    <th className="py-3 px-2 text-right font-medium">Issue / List / Sell</th>
                    <th className="py-3 px-2 text-right font-medium">Gross Inv.</th>
                    <th className="py-3 px-2 text-right font-medium">Charges</th>
                    <th className="py-3 px-2 text-right font-medium">Realized Net</th>
                    <th className="py-3 px-2 text-right font-medium">Unrealized</th>
                    <th className="py-3 px-2 text-right font-medium">Return %</th>
                    <th className="py-3 px-4 text-right font-medium">Del</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border tabular-nums">
                  {items.map((tx) => (
                    <tr key={tx.id} className="hover:bg-muted/40">
                      <td className="py-3 px-4">
                        <Link to={`/ipos/${tx.ipo_slug}`} className="font-semibold text-foreground hover:text-primary">{tx.ipo_name}</Link>
                        <p className="text-[10px] text-muted-foreground">{tx.applicant_name || "General"} · {formatDateIST(tx.purchase_date)}</p>
                      </td>
                      <td className="py-3 px-2 text-right">{tx.allotted_shares} / {tx.sold_shares} / <strong>{tx.remaining_shares}</strong></td>
                      <td className="py-3 px-2 text-right">
                        ₹{tx.issue_price} / {tx.listing_price ? `₹${tx.listing_price}` : "—"} / {tx.selling_price ? `₹${tx.selling_price}` : "—"}
                      </td>
                      <td className="py-3 px-2 text-right">{formatINR(tx.gross_investment)}</td>
                      <td className="py-3 px-2 text-right text-muted-foreground">{formatINR(tx.brokerage + tx.taxes_and_charges, true)}</td>
                      <td className={`py-3 px-2 text-right font-semibold ${tx.net_realized_pnl >= 0 ? "text-emerald-600" : "text-red-600"}`}>
                        {formatSignedINR(tx.net_realized_pnl)}
                      </td>
                      <td className={`py-3 px-2 text-right font-medium ${tx.unrealized_pnl >= 0 ? "text-emerald-600" : "text-red-600"}`}>
                        {formatSignedINR(tx.unrealized_pnl)}
                      </td>
                      <td className={`py-3 px-2 text-right font-bold ${tx.return_pct >= 0 ? "text-emerald-600" : "text-red-600"}`}>
                        {formatPct(tx.return_pct)}
                      </td>
                      <td className="py-3 px-4 text-right">
                        <Button variant="ghost" size="icon" className="text-red-600" onClick={() => deleteMut.mutate(tx.id)}>
                          <Trash2 className="h-3.5 w-3.5" />
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Record Listing Transaction / Exit" size="lg">
        <div className="space-y-4">
          {formErr && <p className="rounded-lg bg-red-50 p-2.5 text-xs text-red-700">{formErr}</p>}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label>IPO</Label>
              <Select value={form.ipo_id} onChange={(e) => setForm((f) => ({ ...f, ipo_id: e.target.value }))}>
                <option value="">Select IPO...</option>
                {ipos.map((i) => <option key={i.id} value={i.id}>{i.ipo_name}</option>)}
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>Applicant (Optional)</Label>
              <Select value={form.applicant_profile_id} onChange={(e) => setForm((f) => ({ ...f, applicant_profile_id: e.target.value }))}>
                <option value="">General</option>
                {applicants.map((a) => <option key={a.id} value={a.id}>{a.full_name}</option>)}
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>Allotted Shares</Label>
              <Input type="number" min={1} value={form.allotted_shares} onChange={(e) => setForm((f) => ({ ...f, allotted_shares: e.target.value }))} />
            </div>
            <div className="space-y-1.5">
              <Label>Sold Shares (0 if holding all)</Label>
              <Input type="number" min={0} value={form.sold_shares} onChange={(e) => setForm((f) => ({ ...f, sold_shares: e.target.value }))} />
            </div>
            <div className="space-y-1.5">
              <Label>Issue Price (₹)</Label>
              <Input type="number" step="0.05" value={form.issue_price} onChange={(e) => setForm((f) => ({ ...f, issue_price: e.target.value }))} />
            </div>
            <div className="space-y-1.5">
              <Label>Listing Price (₹)</Label>
              <Input type="number" step="0.05" value={form.listing_price} onChange={(e) => setForm((f) => ({ ...f, listing_price: e.target.value }))} />
            </div>
            <div className="space-y-1.5">
              <Label>Selling Price (₹)</Label>
              <Input type="number" step="0.05" value={form.selling_price} onChange={(e) => setForm((f) => ({ ...f, selling_price: e.target.value }))} />
            </div>
            <div className="space-y-1.5">
              <Label>Purchase Date</Label>
              <Input type="date" value={form.purchase_date} onChange={(e) => setForm((f) => ({ ...f, purchase_date: e.target.value }))} />
            </div>
            <div className="space-y-1.5">
              <Label>Brokerage (₹)</Label>
              <Input type="number" step="0.01" value={form.brokerage} onChange={(e) => setForm((f) => ({ ...f, brokerage: e.target.value }))} />
            </div>
            <div className="space-y-1.5">
              <Label>Taxes &amp; Other Charges (₹)</Label>
              <Input type="number" step="0.01" value={form.taxes_and_charges} onChange={(e) => setForm((f) => ({ ...f, taxes_and_charges: e.target.value }))} />
            </div>
            <div className="space-y-1.5 sm:col-span-2">
              <Label>Notes</Label>
              <Textarea value={form.notes} onChange={(e) => setForm((f) => ({ ...f, notes: e.target.value }))} />
            </div>
          </div>

          <div className="rounded-lg bg-muted/60 p-3 text-xs flex flex-wrap justify-between gap-2">
            <span>Gross Investment: <strong>{formatINR(previewGrossInv)}</strong></span>
            <span>Preview Realized Net P&amp;L: <strong className={previewNetPnL >= 0 ? "text-emerald-600" : "text-red-600"}>{formatSignedINR(previewNetPnL)}</strong></span>
          </div>

          <Button className="w-full" onClick={() => createMut.mutate()} disabled={createMut.isPending}>
            {createMut.isPending ? "Saving..." : "Save Portfolio Transaction"}
          </Button>
        </div>
      </Modal>
    </div>
  );
};
