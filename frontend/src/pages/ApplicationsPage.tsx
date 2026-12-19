import React, { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Trash2, Edit3 } from "lucide-react";
import { endpoints } from "@/services/endpoints";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Label, Select, Textarea } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { StatCard } from "@/components/common/StatCard";
import { StatusBadge } from "@/components/common/StatusBadge";
import { FileText, Wallet, CheckCircle2 } from "lucide-react";
import type { IPOApplication } from "@/types";
import { formatDateIST, formatINR } from "@/utils/format";

const STATUS_OPTIONS = [
  "DRAFT",
  "SUBMITTED",
  "PENDING",
  "MANDATE_APPROVED",
  "MANDATE_PENDING",
  "MANDATE_EXPIRED",
  "REJECTED",
  "ALLOTTED",
  "PARTIALLY_ALLOTTED",
  "NOT_ALLOTTED",
];

export const ApplicationsPage: React.FC = () => {
  const qc = useQueryClient();
  const [searchParams] = useSearchParams();
  const [statusFilter, setStatusFilter] = useState("");
  const [applicantFilter, setApplicantFilter] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<IPOApplication | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  const [form, setForm] = useState({
    ipo_id: "",
    applicant_profile_id: "",
    demat_account_id: "",
    application_date: new Date().toISOString().slice(0, 10),
    investor_category: "RII",
    lots: "1",
    bid_price: "",
    upi_mandate_status: "PENDING",
    application_status: "SUBMITTED",
    exchange_ref_number: "",
    notes: "",
    allow_multiple_categories: false,
  });

  const { data: appsData, isLoading } = useQuery({
    queryKey: ["applications", statusFilter, applicantFilter],
    queryFn: () =>
      endpoints.listApplications({
        status: statusFilter || undefined,
        applicant_id: applicantFilter || undefined,
      }),
  });

  const { data: ipos = [] } = useQuery({
    queryKey: ["ipos-all"],
    queryFn: () => endpoints.listIpos({ limit: 100 }),
  });

  const { data: applicants = [] } = useQuery({
    queryKey: ["applicants"],
    queryFn: endpoints.listApplicants,
  });

  useEffect(() => {
    const ipoParam = searchParams.get("ipo");
    if (ipoParam && ipos.length > 0) {
      const target = ipos.find((i) => i.id === ipoParam);
      if (target) {
        setForm((f) => ({ ...f, ipo_id: target.id, bid_price: String(target.price_band_max) }));
        setModalOpen(true);
      }
    }
  }, [searchParams, ipos]);

  const selectedApplicant = applicants.find((a) => a.id === form.applicant_profile_id);
  const selectedIpo = ipos.find((i) => i.id === form.ipo_id);
  const previewShares = selectedIpo?.lot_size ? Number(form.lots || 0) * selectedIpo.lot_size : 0;
  const previewAmount = previewShares * Number(form.bid_price || 0);

  const saveMut = useMutation({
    mutationFn: () => {
      if (editing) {
        return endpoints.updateApplication(editing.id, {
          application_date: form.application_date,
          investor_category: form.investor_category,
          lots: Number(form.lots),
          bid_price: Number(form.bid_price),
          upi_mandate_status: form.upi_mandate_status,
          application_status: form.application_status,
          exchange_ref_number: form.exchange_ref_number || undefined,
          notes: form.notes || undefined,
        });
      }
      return endpoints.createApplication({
        ...form,
        lots: Number(form.lots),
        bid_price: Number(form.bid_price),
        exchange_ref_number: form.exchange_ref_number || undefined,
        notes: form.notes || undefined,
      });
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["applications"] });
      qc.invalidateQueries({ queryKey: ["allotments"] });
      qc.invalidateQueries({ queryKey: ["dashboard-summary"] });
      setModalOpen(false);
      setEditing(null);
      setFormError(null);
    },
    onError: (err) => setFormError(err instanceof Error ? err.message : "Failed to save application"),
  });

  const deleteMut = useMutation({
    mutationFn: (id: string) => endpoints.deleteApplication(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["applications"] });
      qc.invalidateQueries({ queryKey: ["allotments"] });
      qc.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  const openCreate = () => {
    setEditing(null);
    setFormError(null);
    const defaultIpo = ipos.find((i) => i.status === "ONGOING") || ipos[0];
    const defaultAp = applicants[0];
    setForm({
      ipo_id: defaultIpo?.id || "",
      applicant_profile_id: defaultAp?.id || "",
      demat_account_id: defaultAp?.demat_accounts[0]?.id || "",
      application_date: new Date().toISOString().slice(0, 10),
      investor_category: "RII",
      lots: "1",
      bid_price: defaultIpo?.price_band_max != null ? String(defaultIpo.price_band_max) : "",
      upi_mandate_status: "PENDING",
      application_status: "SUBMITTED",
      exchange_ref_number: "",
      notes: "",
      allow_multiple_categories: false,
    });
    setModalOpen(true);
  };

  const openEdit = (a: IPOApplication) => {
    setEditing(a);
    setFormError(null);
    setForm({
      ipo_id: a.ipo_id,
      applicant_profile_id: a.applicant_profile_id,
      demat_account_id: a.demat_account_id,
      application_date: a.application_date,
      investor_category: a.investor_category,
      lots: String(a.lots),
      bid_price: String(a.bid_price),
      upi_mandate_status: a.upi_mandate_status,
      application_status: a.application_status,
      exchange_ref_number: a.exchange_ref_number || "",
      notes: a.notes || "",
      allow_multiple_categories: false,
    });
    setModalOpen(true);
  };

  const summary = appsData?.summary;
  const items = appsData?.items || [];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight sm:text-2xl">My Applications</h1>
          <p className="text-xs text-muted-foreground mt-0.5">
            Manually record IPO applications across multiple family applicants. Duplicate same-category applications are prevented.
          </p>
        </div>
        <Button onClick={openCreate}>
          <Plus className="h-4 w-4" /> Record Application
        </Button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <StatCard title="Total Applications" value={summary?.total_count ?? 0} icon={FileText} />
        <StatCard title="Total Applied Value" value={formatINR(summary?.total_amount ?? 0)} subtitle={`Active Blocked: ${formatINR(summary?.blocked_amount ?? 0)}`} icon={Wallet} tone="warning" />
        <StatCard title="Allotted Applications" value={summary?.allotted_count ?? 0} icon={CheckCircle2} tone="positive" />
      </div>

      <Card className="p-3.5">
        <div className="flex flex-wrap gap-3">
          <Select value={applicantFilter} onChange={(e) => setApplicantFilter(e.target.value)} className="w-52">
            <option value="">All Applicants</option>
            {applicants.map((ap) => (
              <option key={ap.id} value={ap.id}>
                {ap.full_name} ({ap.relationship_label})
              </option>
            ))}
          </Select>
          <Select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="w-52">
            <option value="">All Statuses</option>
            {STATUS_OPTIONS.map((s) => (
              <option key={s} value={s}>{s.replace(/_/g, " ")}</option>
            ))}
          </Select>
        </div>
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
                    <th className="py-3 px-4 font-medium">IPO</th>
                    <th className="py-3 px-2 font-medium">Applicant</th>
                    <th className="py-3 px-2 font-medium">Demat / Broker</th>
                    <th className="py-3 px-2 font-medium">Category</th>
                    <th className="py-3 px-2 text-right font-medium">Lots (Shares)</th>
                    <th className="py-3 px-2 text-right font-medium">Amount</th>
                    <th className="py-3 px-2 font-medium">Mandate</th>
                    <th className="py-3 px-2 font-medium">Status</th>
                    <th className="py-3 px-4 text-right font-medium">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {items.map((a) => (
                    <tr key={a.id} className="hover:bg-muted/40">
                      <td className="py-3 px-4">
                        <Link to={`/ipos/${a.ipo_slug}`} className="font-semibold text-foreground hover:text-primary">{a.ipo_name}</Link>
                        <p className="text-[10px] text-muted-foreground">{formatDateIST(a.application_date)}</p>
                      </td>
                      <td className="py-3 px-2">
                        <p className="font-medium">{a.applicant_name}</p>
                        <p className="text-[10px] font-mono text-muted-foreground">{a.pan_masked}</p>
                      </td>
                      <td className="py-3 px-2">
                        <p className="font-medium">{a.broker_name}</p>
                        <p className="text-[10px] font-mono text-muted-foreground">{a.demat_masked}</p>
                      </td>
                      <td className="py-3 px-2 font-medium">{a.investor_category}</td>
                      <td className="py-3 px-2 text-right tabular-nums">{a.lots} ({a.shares_applied})</td>
                      <td className="py-3 px-2 text-right font-semibold tabular-nums">{formatINR(a.application_amount)}</td>
                      <td className="py-3 px-2"><StatusBadge status={a.upi_mandate_status} /></td>
                      <td className="py-3 px-2"><StatusBadge status={a.application_status} /></td>
                      <td className="py-3 px-4 text-right whitespace-nowrap">
                        <Button variant="ghost" size="icon" onClick={() => openEdit(a)} title="Edit">
                          <Edit3 className="h-3.5 w-3.5" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon"
                          className="text-red-600 hover:bg-red-50"
                          onClick={() => deleteMut.mutate(a.id)}
                          title="Delete"
                        >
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

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editing ? "Edit Application Record" : "Record IPO Application"}
        description="Manual tracking record — IPO Tracker Pro does not submit broker orders."
        size="lg"
      >
        <div className="space-y-4">
          {formError && (
            <div className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700 dark:bg-red-950/40 dark:text-red-400">
              {formError}
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div className="space-y-1.5 sm:col-span-2">
              <Label>IPO</Label>
              <Select
                disabled={!!editing}
                value={form.ipo_id}
                onChange={(e) => {
                  const chosen = ipos.find((i) => i.id === e.target.value);
                  setForm((f) => ({ ...f, ipo_id: e.target.value, bid_price: chosen ? String(chosen.price_band_max) : f.bid_price }));
                }}
              >
                <option value="">Select IPO...</option>
                {ipos.map((i) => (
                  <option key={i.id} value={i.id}>
                    {i.ipo_name} ({i.status} · Lot {i.lot_size})
                  </option>
                ))}
              </Select>
            </div>

            <div className="space-y-1.5">
              <Label>Applicant Profile</Label>
              <Select
                disabled={!!editing}
                value={form.applicant_profile_id}
                onChange={(e) => {
                  const ap = applicants.find((a) => a.id === e.target.value);
                  setForm((f) => ({
                    ...f,
                    applicant_profile_id: e.target.value,
                    demat_account_id: ap?.demat_accounts[0]?.id || "",
                  }));
                }}
              >
                <option value="">Select applicant...</option>
                {applicants.map((ap) => (
                  <option key={ap.id} value={ap.id}>
                    {ap.full_name} ({ap.pan_masked})
                  </option>
                ))}
              </Select>
            </div>

            <div className="space-y-1.5">
              <Label>Demat Account</Label>
              <Select
                disabled={!!editing}
                value={form.demat_account_id}
                onChange={(e) => setForm((f) => ({ ...f, demat_account_id: e.target.value }))}
              >
                {(selectedApplicant?.demat_accounts || []).map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.broker_name} · {d.demat_masked}
                  </option>
                ))}
              </Select>
            </div>

            <div className="space-y-1.5">
              <Label>Investor Category</Label>
              <Select value={form.investor_category} onChange={(e) => setForm((f) => ({ ...f, investor_category: e.target.value }))}>
                <option value="RII">Retail (RII)</option>
                <option value="SHNI">sHNI</option>
                <option value="BHNI">bHNI</option>
                <option value="NII">NII</option>
                <option value="QIB">QIB</option>
                <option value="EMPLOYEE">Employee</option>
                <option value="SHAREHOLDER">Shareholder</option>
              </Select>
            </div>

            <div className="space-y-1.5">
              <Label>Application Date</Label>
              <Input type="date" value={form.application_date} onChange={(e) => setForm((f) => ({ ...f, application_date: e.target.value }))} />
            </div>

            <div className="space-y-1.5">
              <Label>Number of Lots</Label>
              <Input type="number" min={1} value={form.lots} onChange={(e) => setForm((f) => ({ ...f, lots: e.target.value }))} />
            </div>

            <div className="space-y-1.5">
              <Label>Bid Price (₹)</Label>
              <Input type="number" step="0.05" value={form.bid_price} onChange={(e) => setForm((f) => ({ ...f, bid_price: e.target.value }))} />
            </div>

            <div className="space-y-1.5">
              <Label>UPI Mandate Status</Label>
              <Select value={form.upi_mandate_status} onChange={(e) => setForm((f) => ({ ...f, upi_mandate_status: e.target.value }))}>
                <option value="PENDING">Pending</option>
                <option value="APPROVED">Approved</option>
                <option value="EXPIRED">Expired</option>
                <option value="REJECTED">Rejected</option>
                <option value="ASBA">ASBA (Net Banking)</option>
              </Select>
            </div>

            <div className="space-y-1.5">
              <Label>Application Status</Label>
              <Select value={form.application_status} onChange={(e) => setForm((f) => ({ ...f, application_status: e.target.value }))}>
                {STATUS_OPTIONS.map((s) => (
                  <option key={s} value={s}>{s.replace(/_/g, " ")}</option>
                ))}
              </Select>
            </div>

            <div className="space-y-1.5 sm:col-span-2">
              <Label>Exchange Reference Number (Optional)</Label>
              <Input value={form.exchange_ref_number} onChange={(e) => setForm((f) => ({ ...f, exchange_ref_number: e.target.value }))} />
            </div>

            <div className="space-y-1.5 sm:col-span-2">
              <Label>Notes</Label>
              <Textarea value={form.notes} onChange={(e) => setForm((f) => ({ ...f, notes: e.target.value }))} />
            </div>

            {!editing && (
              <label className="sm:col-span-2 flex items-center gap-2 text-xs text-muted-foreground">
                <input
                  type="checkbox"
                  checked={form.allow_multiple_categories}
                  onChange={(e) => setForm((f) => ({ ...f, allow_multiple_categories: e.target.checked }))}
                />
                Allow separate valid category for same applicant (e.g., Shareholder / Employee)
              </label>
            )}
          </div>

          <div className="rounded-lg bg-muted/60 px-4 py-2.5 flex items-center justify-between text-xs">
            <span className="text-muted-foreground">Calculated Bid ({previewShares} shares):</span>
            <span className="text-base font-bold tabular-nums">{formatINR(previewAmount)}</span>
          </div>

          <Button className="w-full" onClick={() => saveMut.mutate()} disabled={saveMut.isPending || !form.ipo_id || !form.applicant_profile_id}>
            {saveMut.isPending ? "Saving..." : editing ? "Update Application" : "Save Application"}
          </Button>
        </div>
      </Modal>
    </div>
  );
};
