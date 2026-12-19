import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Database, RefreshCw, ShieldCheck } from "lucide-react";
import { endpoints } from "@/services/endpoints";
import { useAuth } from "@/context/AuthContext";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Label, Select } from "@/components/ui/input";
import { StatusBadge } from "@/components/common/StatusBadge";
import { StatCard } from "@/components/common/StatCard";
import { formatDateTimeIST } from "@/utils/format";

export const AdminPage: React.FC = () => {
  const { user } = useAuth();
  const qc = useQueryClient();
  const [selectedIpo, setSelectedIpo] = useState("");
  const [gmpVal, setGmpVal] = useState("");
  const [subForm, setSubForm] = useState({ day_label: "Day 3", rii: "0", nii: "0", qib: "0", total: "0" });
  const [msg, setMsg] = useState<string | null>(null);

  const { data: overview } = useQuery({ queryKey: ["admin-overview"], queryFn: endpoints.adminOverview, enabled: !!user?.is_admin });
  const { data: ipos = [] } = useQuery({ queryKey: ["ipos-all"], queryFn: () => endpoints.listIpos({ limit: 100 }), enabled: !!user?.is_admin });
  const { data: sources = [] } = useQuery({ queryKey: ["admin-sources"], queryFn: endpoints.adminDataSources, enabled: !!user?.is_admin });
  const { data: syncLogs = [] } = useQuery({ queryKey: ["admin-sync-logs"], queryFn: () => endpoints.adminSyncLogs(), enabled: !!user?.is_admin });
  const { data: auditLogs = [] } = useQuery({ queryKey: ["admin-audit-logs"], queryFn: endpoints.adminAuditLogs, enabled: !!user?.is_admin });

  const gmpMut = useMutation({
    mutationFn: () => endpoints.adminAddGmp(selectedIpo, { gmp_value: Number(gmpVal), source: "ADMIN_MANUAL (Unofficial)" }),
    onSuccess: () => {
      setMsg("GMP updated & broadcast via WebSocket.");
      qc.invalidateQueries({ queryKey: ["admin-audit-logs"] });
      qc.invalidateQueries({ queryKey: ["dashboard-summary"] });
      setGmpVal("");
    },
  });

  const subMut = useMutation({
    mutationFn: () =>
      endpoints.adminAddSubscription(selectedIpo, {
        day_label: subForm.day_label,
        rii: Number(subForm.rii),
        nii: Number(subForm.nii),
        qib: Number(subForm.qib),
        total: Number(subForm.total),
        source: "ADMIN_MANUAL",
      }),
    onSuccess: () => {
      setMsg("Subscription updated & broadcast via WebSocket.");
      qc.invalidateQueries({ queryKey: ["admin-audit-logs"] });
    },
  });

  const syncMut = useMutation({
    mutationFn: (key: string) => endpoints.adminTriggerSync(key, true),
    onSuccess: (res: unknown) => {
      const r = res as { status?: string; message?: string };
      setMsg(`Sync ${r.status || "complete"}: ${r.message || ""}`);
      qc.invalidateQueries({ queryKey: ["admin-sync-logs"] });
      qc.invalidateQueries({ queryKey: ["admin-sources"] });
      qc.invalidateQueries({ queryKey: ["admin-audit-logs"] });
      qc.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  const testMut = useMutation({
    mutationFn: (key: string) => endpoints.adminTestProvider(key),
    onSuccess: (res) => {
      setMsg(`[${res.provider_key}] ${res.is_live ? "LIVE" : "UNCONFIGURED/FAILED"} — ${res.message}${res.error ? ` (${res.error})` : ""}`);
    },
  });

  if (!user?.is_admin) {
    return (
      <Card className="p-8 text-center">
        <ShieldCheck className="mx-auto h-8 w-8 text-red-500" />
        <p className="mt-2 font-semibold">Administrator Access Required</p>
        <p className="mt-1 text-xs text-muted-foreground">Sign in with an admin account to manage IPOs, data providers, and audit logs.</p>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold tracking-tight sm:text-2xl">Admin Dashboard</h1>
        <p className="text-xs text-muted-foreground mt-0.5">Manage IPO records, GMP/subscription updates, data sources, sync status &amp; audit logs.</p>
      </div>

      {msg && <div className="rounded-lg bg-emerald-50 border border-emerald-200 px-3 py-2 text-xs text-emerald-800">{msg}</div>}

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Total IPOs" value={overview?.counts?.ipos ?? 0} icon={Database} />
        <StatCard title="Registered Users" value={overview?.counts?.users ?? 0} icon={ShieldCheck} />
        <StatCard title="Data Sources" value={overview?.counts?.data_sources ?? 0} icon={RefreshCw} />
        <StatCard title="Audit Entries" value={overview?.counts?.audit_logs ?? 0} icon={ShieldCheck} />
      </div>

      {/* Live Manual Updates */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Update Unofficial GMP</CardTitle>
            <CardDescription>Logs history, evaluates user alerts, and broadcasts via WebSocket.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="space-y-1.5">
              <Label>Select IPO</Label>
              <Select value={selectedIpo} onChange={(e) => setSelectedIpo(e.target.value)}>
                <option value="">Choose IPO...</option>
                {ipos.map((i) => <option key={i.id} value={i.id}>{i.ipo_name}</option>)}
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>New GMP Value (₹)</Label>
              <Input type="number" value={gmpVal} onChange={(e) => setGmpVal(e.target.value)} placeholder="e.g. 125" />
            </div>
            <Button disabled={!selectedIpo || gmpVal === "" || gmpMut.isPending} onClick={() => gmpMut.mutate()}>
              Publish GMP Update
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Update Subscription Snapshot</CardTitle>
            <CardDescription>Record verified day-wise subscription figures.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
              <div><Label>Day</Label><Input value={subForm.day_label} onChange={(e) => setSubForm((f) => ({ ...f, day_label: e.target.value }))} /></div>
              <div><Label>RII (x)</Label><Input type="number" step="0.01" value={subForm.rii} onChange={(e) => setSubForm((f) => ({ ...f, rii: e.target.value }))} /></div>
              <div><Label>NII (x)</Label><Input type="number" step="0.01" value={subForm.nii} onChange={(e) => setSubForm((f) => ({ ...f, nii: e.target.value }))} /></div>
              <div><Label>QIB (x)</Label><Input type="number" step="0.01" value={subForm.qib} onChange={(e) => setSubForm((f) => ({ ...f, qib: e.target.value }))} /></div>
              <div><Label>Total (x)</Label><Input type="number" step="0.01" value={subForm.total} onChange={(e) => setSubForm((f) => ({ ...f, total: e.target.value }))} /></div>
            </div>
            <Button disabled={!selectedIpo || subMut.isPending} onClick={() => subMut.mutate()}>
              Publish Subscription Update
            </Button>
          </CardContent>
        </Card>
      </div>

      {/* Data Sources */}
      <Card>
        <CardHeader>
          <CardTitle>Data Providers &amp; Sync Status</CardTitle>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="border-b border-border text-left text-muted-foreground">
                <th className="py-2 pr-3 font-medium">Provider</th>
                <th className="py-2 px-2 font-medium">Domain</th>
                <th className="py-2 px-2 font-medium">Mode</th>
                <th className="py-2 px-2 font-medium">Status</th>
                <th className="py-2 px-2 font-medium">Last Sync</th>
                <th className="py-2 pl-2 text-right font-medium">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {sources.map((s) => (
                <tr key={String(s.id)}>
                  <td className="py-2.5 pr-3 font-semibold">{String(s.name)}</td>
                  <td className="py-2.5 px-2">{String(s.domain)}</td>
                  <td className="py-2.5 px-2">{String(s.mode)}</td>
                  <td className="py-2.5 px-2"><StatusBadge status={String(s.status)} /></td>
                  <td className="py-2.5 px-2 text-muted-foreground">{formatDateTimeIST(s.last_sync_at ? String(s.last_sync_at) : null)}</td>
                  <td className="py-2.5 pl-2 text-right whitespace-nowrap space-x-1">
                    <Button variant="ghost" size="sm" onClick={() => testMut.mutate(String(s.provider_key))}>
                      Test
                    </Button>
                    <Button variant="outline" size="sm" onClick={() => syncMut.mutate(String(s.provider_key))}>
                      <RefreshCw className="h-3 w-3" /> Sync Now
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>

      {/* Audit & Sync Logs */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <Card>
          <CardHeader><CardTitle>Synchronization Logs</CardTitle></CardHeader>
          <CardContent className="space-y-2 max-h-72 overflow-y-auto text-xs">
            {syncLogs.map((l) => (
              <div key={String(l.id)} className="rounded-lg border border-border p-2.5">
                <div className="flex justify-between">
                  <span className="font-semibold">{String(l.provider_key)}</span>
                  <StatusBadge status={String(l.status)} />
                </div>
                <p className="mt-1 text-muted-foreground">{String(l.message)}</p>
                <p className="mt-1 text-[10px] text-muted-foreground">{formatDateTimeIST(String(l.started_at))}</p>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Administrative Audit Log</CardTitle></CardHeader>
          <CardContent className="space-y-2 max-h-72 overflow-y-auto text-xs">
            {auditLogs.map((a) => (
              <div key={String(a.id)} className="rounded-lg border border-border p-2.5">
                <div className="flex justify-between">
                  <span className="font-semibold">{String(a.action)}</span>
                  <span className="text-[10px] text-muted-foreground">{formatDateTimeIST(String(a.created_at))}</span>
                </div>
                <p className="text-muted-foreground mt-0.5">{String(a.actor_email)} · {String(a.entity_type)}</p>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};
