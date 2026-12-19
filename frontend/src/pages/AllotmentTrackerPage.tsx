import React, { useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Clock, Edit3, ExternalLink, Info, XCircle } from "lucide-react";
import { endpoints } from "@/services/endpoints";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Label, Select, Textarea } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { StatCard } from "@/components/common/StatCard";
import { StatusBadge } from "@/components/common/StatusBadge";
import type { AllotmentRecord } from "@/types";
import { formatDateIST, formatINR } from "@/utils/format";

export const AllotmentTrackerPage: React.FC = () => {
  const qc = useQueryClient();
  const [statusFilter, setStatusFilter] = useState("");
  const [editing, setEditing] = useState<AllotmentRecord | null>(null);
  const [form, setForm] = useState({
    allotment_status: "PENDING",
    shares_allotted: "0",
    registrar_ref: "",
    notes: "",
  });

  const { data, isLoading } = useQuery({
    queryKey: ["allotments", statusFilter],
    queryFn: () => endpoints.listAllotments({ status: statusFilter || undefined }),
  });

  const updateMut = useMutation({
    mutationFn: () =>
      endpoints.updateAllotment(editing!.id, {
        allotment_status: form.allotment_status,
        shares_allotted: Number(form.shares_allotted),
        registrar_ref: form.registrar_ref || undefined,
        notes: form.notes || undefined,
        source: "MANUAL_ENTRY",
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["allotments"] });
      qc.invalidateQueries({ queryKey: ["applications"] });
      qc.invalidateQueries({ queryKey: ["dashboard-summary"] });
      setEditing(null);
    },
  });

  const openEdit = (rec: AllotmentRecord) => {
    setEditing(rec);
    setForm({
      allotment_status: rec.allotment_status,
      shares_allotted: String(rec.shares_allotted),
      registrar_ref: rec.registrar_ref || "",
      notes: rec.notes || "",
    });
  };

  const summary = data?.summary;
  const items = data?.items || [];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight sm:text-2xl">Allotment Tracker</h1>
          <p className="text-xs text-muted-foreground mt-0.5">
            Verify allotment status on official registrar websites and record verified outcomes manually.
          </p>
        </div>
        <Select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="w-44">
          <option value="">All Statuses</option>
          <option value="ALLOTTED">Allotted</option>
          <option value="PARTIALLY_ALLOTTED">Partially Allotted</option>
          <option value="NOT_ALLOTTED">Not Allotted</option>
          <option value="PENDING">Pending</option>
        </Select>
      </div>

      <div className="flex items-start gap-2 rounded-xl border border-border bg-muted/50 px-3.5 py-2.5 text-xs text-muted-foreground">
        <Info className="h-4 w-4 text-primary shrink-0 mt-0.5" />
        <span>
          {data?.disclaimer || "Manual verification only. We never claim automatic registrar allotment checking without an authorized integration."}
        </span>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Allotted" value={summary?.allotted ?? 0} icon={CheckCircle2} tone="positive" />
        <StatCard title="Not Allotted" value={summary?.not_allotted ?? 0} icon={XCircle} tone="negative" />
        <StatCard title="Pending" value={summary?.pending ?? 0} icon={Clock} tone="warning" />
        <StatCard title="Total Refunded" value={formatINR(summary?.total_refunded ?? 0)} subtitle={`Utilized: ${formatINR(summary?.total_utilized ?? 0)}`} icon={CheckCircle2} />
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
                    <th className="py-3 px-4 font-medium">IPO &amp; Registrar</th>
                    <th className="py-3 px-2 font-medium">Applicant (Masked)</th>
                    <th className="py-3 px-2 font-medium">Status</th>
                    <th className="py-3 px-2 text-right font-medium">Applied / Allotted</th>
                    <th className="py-3 px-2 text-right font-medium">Utilized</th>
                    <th className="py-3 px-2 text-right font-medium">Refunded</th>
                    <th className="py-3 px-2 font-medium">Allotment Date</th>
                    <th className="py-3 px-4 text-right font-medium">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {items.map((r) => (
                    <tr key={r.id} className="hover:bg-muted/40">
                      <td className="py-3 px-4">
                        <Link to={`/ipos/${r.ipo_slug}`} className="font-semibold text-foreground hover:text-primary">
                          {r.ipo_name}
                        </Link>
                        <div className="flex items-center gap-1.5 text-[10px] text-muted-foreground mt-0.5">
                          <span>{r.registrar_name || "Registrar TBA"}</span>
                          {r.registrar_url && (
                            <a href={r.registrar_url} target="_blank" rel="noreferrer" className="text-primary hover:underline inline-flex items-center gap-0.5">
                              Portal <ExternalLink className="h-2.5 w-2.5" />
                            </a>
                          )}
                        </div>
                      </td>
                      <td className="py-3 px-2">
                        <p className="font-medium">{r.applicant_name}</p>
                        <p className="text-[10px] font-mono text-muted-foreground">{r.pan_masked} · {r.broker_name}</p>
                      </td>
                      <td className="py-3 px-2"><StatusBadge status={r.allotment_status} /></td>
                      <td className="py-3 px-2 text-right tabular-nums">
                        {r.shares_applied} / <strong>{r.shares_allotted}</strong>
                      </td>
                      <td className="py-3 px-2 text-right tabular-nums">{formatINR(r.amount_utilized)}</td>
                      <td className="py-3 px-2 text-right tabular-nums">{formatINR(r.amount_refunded)}</td>
                      <td className="py-3 px-2 whitespace-nowrap">{formatDateIST(r.allotment_date)}</td>
                      <td className="py-3 px-4 text-right">
                        <Button variant="outline" size="sm" onClick={() => openEdit(r)}>
                          <Edit3 className="h-3 w-3" /> Update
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
        open={!!editing}
        onClose={() => setEditing(null)}
        title="Record Official Allotment Result"
        description={editing ? `${editing.ipo_name} · ${editing.applicant_name} (${editing.pan_masked})` : ""}
      >
        {editing && (
          <div className="space-y-4">
            <div className="space-y-1.5">
              <Label>Allotment Status</Label>
              <Select
                value={form.allotment_status}
                onChange={(e) => {
                  const st = e.target.value;
                  setForm((f) => ({
                    ...f,
                    allotment_status: st,
                    shares_allotted:
                      st === "ALLOTTED" ? String(editing.shares_applied) : st === "NOT_ALLOTTED" ? "0" : f.shares_allotted,
                  }));
                }}
              >
                <option value="PENDING">Pending</option>
                <option value="ALLOTTED">Allotted</option>
                <option value="PARTIALLY_ALLOTTED">Partially Allotted</option>
                <option value="NOT_ALLOTTED">Not Allotted</option>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>Shares Allotted (max {editing.shares_applied})</Label>
              <Input
                type="number"
                min={0}
                max={editing.shares_applied}
                value={form.shares_allotted}
                onChange={(e) => setForm((f) => ({ ...f, shares_allotted: e.target.value }))}
              />
            </div>
            <div className="space-y-1.5">
              <Label>Registrar Reference Number (Optional)</Label>
              <Input
                value={form.registrar_ref}
                onChange={(e) => setForm((f) => ({ ...f, registrar_ref: e.target.value }))}
                placeholder="e.g. KFIN-2026-XXXX"
              />
            </div>
            <div className="space-y-1.5">
              <Label>Notes</Label>
              <Textarea value={form.notes} onChange={(e) => setForm((f) => ({ ...f, notes: e.target.value }))} />
            </div>
            <Button className="w-full" onClick={() => updateMut.mutate()} disabled={updateMut.isPending}>
              {updateMut.isPending ? "Saving..." : "Save Allotment Result"}
            </Button>
          </div>
        )}
      </Modal>
    </div>
  );
};
