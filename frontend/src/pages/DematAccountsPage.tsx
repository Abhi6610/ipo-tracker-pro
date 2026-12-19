import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CreditCard, Plus, ShieldCheck, UserPlus, Power } from "lucide-react";
import { endpoints } from "@/services/endpoints";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Label, Select, Textarea } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { Badge } from "@/components/ui/badge";
import { StatusBadge } from "@/components/common/StatusBadge";

export const DematAccountsPage: React.FC = () => {
  const qc = useQueryClient();
  const [applicantModal, setApplicantModal] = useState(false);
  const [dematModalFor, setDematModalFor] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const [apForm, setApForm] = useState({ full_name: "", relationship_label: "Self", pan: "", notes: "" });
  const [dmForm, setDmForm] = useState({
    broker_name: "Zerodha",
    depository_type: "CDSL" as "CDSL" | "NSDL",
    dp_id: "",
    demat_number: "",
    upi_id: "",
    is_primary: true,
  });

  const { data: applicants = [], isLoading } = useQuery({
    queryKey: ["applicants"],
    queryFn: endpoints.listApplicants,
  });

  const { data: brokers = [] } = useQuery({
    queryKey: ["brokers"],
    queryFn: endpoints.listBrokers,
  });

  const addApplicantMut = useMutation({
    mutationFn: () => endpoints.createApplicant(apForm),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["applicants"] });
      setApplicantModal(false);
      setApForm({ full_name: "", relationship_label: "Self", pan: "", notes: "" });
      setErr(null);
    },
    onError: (e) => setErr(e instanceof Error ? e.message : "Failed to add applicant"),
  });

  const deactivateMut = useMutation({
    mutationFn: (id: string) => endpoints.deactivateApplicant(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["applicants"] }),
  });

  const addDematMut = useMutation({
    mutationFn: () =>
      endpoints.createDemat({
        applicant_profile_id: dematModalFor!,
        broker_name: dmForm.broker_name,
        depository_type: dmForm.depository_type,
        dp_id: dmForm.dp_id || undefined,
        demat_number: dmForm.demat_number,
        upi_id: dmForm.upi_id || undefined,
        is_primary: dmForm.is_primary,
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["applicants"] });
      setDematModalFor(null);
      setDmForm({ broker_name: "Zerodha", depository_type: "CDSL", dp_id: "", demat_number: "", upi_id: "", is_primary: true });
      setErr(null);
    },
    onError: (e) => setErr(e instanceof Error ? e.message : "Failed to add Demat account"),
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight sm:text-2xl">Applicant Profiles &amp; Demat Accounts</h1>
          <p className="text-xs text-muted-foreground mt-0.5">
            Manage family applicant profiles (Self, Father, Mother, Sister) and NSDL/CDSL Demat accounts safely.
          </p>
        </div>
        <Button onClick={() => { setErr(null); setApplicantModal(true); }}>
          <UserPlus className="h-4 w-4" /> Add Applicant Profile
        </Button>
      </div>

      <div className="flex items-start gap-2.5 rounded-xl border border-emerald-200 bg-emerald-50/70 p-3.5 text-xs text-emerald-900 dark:border-emerald-900/50 dark:bg-emerald-950/30 dark:text-emerald-300">
        <ShieldCheck className="h-4 w-4 shrink-0 mt-0.5" />
        <p>
          <strong>Privacy Guarantee:</strong> PAN, Demat BO/Client IDs, and optional UPI IDs are encrypted at rest and always{" "}
          <strong>masked in API responses &amp; UI</strong>. We <strong>never</strong> ask for or store broker passwords, UPI PINs, or banking credentials.
        </p>
      </div>

      {isLoading ? (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="h-48 rounded-xl bg-muted animate-pulse" />
          <div className="h-48 rounded-xl bg-muted animate-pulse" />
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {applicants.map((ap) => (
            <Card key={ap.id} className={!ap.is_active ? "opacity-60" : ""}>
              <CardHeader className="flex flex-row items-start justify-between space-y-0">
                <div>
                  <div className="flex items-center gap-2">
                    <CardTitle>{ap.full_name}</CardTitle>
                    <Badge variant="secondary">{ap.relationship_label}</Badge>
                    <StatusBadge status={ap.is_active ? "ACTIVE" : "DISABLED"} />
                  </div>
                  <CardDescription className="mt-1 font-mono">
                    PAN: {ap.pan_masked} · {ap.application_count} applications
                  </CardDescription>
                </div>
                <div className="flex gap-1">
                  <Button variant="outline" size="sm" onClick={() => { setErr(null); setDematModalFor(ap.id); }}>
                    <Plus className="h-3 w-3" /> Demat
                  </Button>
                  {ap.is_active && (
                    <Button variant="ghost" size="icon" title="Deactivate profile" onClick={() => deactivateMut.mutate(ap.id)}>
                      <Power className="h-3.5 w-3.5 text-muted-foreground" />
                    </Button>
                  )}
                </div>
              </CardHeader>
              <CardContent className="space-y-2.5">
                {ap.demat_accounts.length === 0 ? (
                  <p className="rounded-lg border border-dashed border-border p-3 text-xs text-muted-foreground">
                    No Demat account linked yet. Click "+ Demat" to add one.
                  </p>
                ) : (
                  ap.demat_accounts.map((d) => (
                    <div key={d.id} className="flex items-center justify-between gap-3 rounded-lg border border-border bg-muted/40 p-3 text-xs">
                      <div className="flex items-start gap-2.5">
                        <CreditCard className="h-4 w-4 text-primary shrink-0 mt-0.5" />
                        <div>
                          <div className="flex items-center gap-1.5">
                            <span className="font-semibold text-foreground">{d.broker_name}</span>
                            <Badge variant="outline">{d.depository_type}</Badge>
                            {d.is_primary && <Badge variant="success">Primary</Badge>}
                          </div>
                          <p className="mt-0.5 font-mono text-[11px] text-muted-foreground">
                            BO/ID: {d.demat_masked} {d.dp_id ? `· DP: ${d.dp_id}` : ""}
                          </p>
                          {d.upi_id_masked && (
                            <p className="text-[11px] text-muted-foreground">UPI (masked): {d.upi_id_masked}</p>
                          )}
                        </div>
                      </div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {/* Add Applicant Modal */}
      <Modal open={applicantModal} onClose={() => setApplicantModal(false)} title="Add Family Applicant Profile">
        <div className="space-y-4">
          {err && <p className="rounded-lg bg-red-50 p-2.5 text-xs text-red-700">{err}</p>}
          <div className="space-y-1.5">
            <Label>Applicant Full Name</Label>
            <Input value={apForm.full_name} onChange={(e) => setApForm((f) => ({ ...f, full_name: e.target.value }))} placeholder="e.g. Rajesh Mehta" />
          </div>
          <div className="space-y-1.5">
            <Label>Relationship</Label>
            <Select value={apForm.relationship_label} onChange={(e) => setApForm((f) => ({ ...f, relationship_label: e.target.value }))}>
              <option value="Self">Self</option>
              <option value="Father">Father</option>
              <option value="Mother">Mother</option>
              <option value="Spouse">Spouse</option>
              <option value="Sister">Sister</option>
              <option value="Brother">Brother</option>
              <option value="Other">Other Family Member</option>
            </Select>
          </div>
          <div className="space-y-1.5">
            <Label>PAN Number (Encrypted &amp; Masked)</Label>
            <Input value={apForm.pan} onChange={(e) => setApForm((f) => ({ ...f, pan: e.target.value.toUpperCase() }))} placeholder="ABCDE1234F" maxLength={10} />
          </div>
          <div className="space-y-1.5">
            <Label>Notes (Optional)</Label>
            <Textarea value={apForm.notes} onChange={(e) => setApForm((f) => ({ ...f, notes: e.target.value }))} />
          </div>
          <Button className="w-full" onClick={() => addApplicantMut.mutate()} disabled={addApplicantMut.isPending}>
            {addApplicantMut.isPending ? "Saving..." : "Create Applicant Profile"}
          </Button>
        </div>
      </Modal>

      {/* Add Demat Modal */}
      <Modal open={!!dematModalFor} onClose={() => setDematModalFor(null)} title="Add Demat Account" description="Never enter broker passwords or UPI PINs.">
        <div className="space-y-4">
          {err && <p className="rounded-lg bg-red-50 p-2.5 text-xs text-red-700">{err}</p>}
          <div className="space-y-1.5">
            <Label>Broker</Label>
            <Select
              value={dmForm.broker_name}
              onChange={(e) => {
                const br = brokers.find((b) => b.name === e.target.value);
                setDmForm((f) => ({
                  ...f,
                  broker_name: e.target.value,
                  depository_type: br?.default_depository || f.depository_type,
                }));
              }}
            >
              {brokers.map((b) => (
                <option key={b.id} value={b.name}>{b.name}</option>
              ))}
              <option value="Other Broker">Other Broker</option>
            </Select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label>Depository</Label>
              <Select
                value={dmForm.depository_type}
                onChange={(e) => setDmForm((f) => ({ ...f, depository_type: e.target.value as "CDSL" | "NSDL" }))}
              >
                <option value="CDSL">CDSL</option>
                <option value="NSDL">NSDL</option>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>DP ID (Optional)</Label>
              <Input value={dmForm.dp_id} onChange={(e) => setDmForm((f) => ({ ...f, dp_id: e.target.value.toUpperCase() }))} placeholder="12081600 / IN303028" />
            </div>
          </div>
          <div className="space-y-1.5">
            <Label>Demat Account / BO ID (Masked on save)</Label>
            <Input value={dmForm.demat_number} onChange={(e) => setDmForm((f) => ({ ...f, demat_number: e.target.value.toUpperCase() }))} placeholder="16-digit BO ID" />
          </div>
          <div className="space-y-1.5">
            <Label>UPI ID (Optional, stored encrypted &amp; masked)</Label>
            <Input value={dmForm.upi_id} onChange={(e) => setDmForm((f) => ({ ...f, upi_id: e.target.value }))} placeholder="name@okaxis" />
          </div>
          <label className="flex items-center gap-2 text-xs text-muted-foreground">
            <input type="checkbox" checked={dmForm.is_primary} onChange={(e) => setDmForm((f) => ({ ...f, is_primary: e.target.checked }))} />
            Set as primary Demat for this applicant
          </label>
          <Button className="w-full" onClick={() => addDematMut.mutate()} disabled={addDematMut.isPending}>
            {addDematMut.isPending ? "Saving..." : "Save Demat Account"}
          </Button>
        </div>
      </Modal>
    </div>
  );
};
