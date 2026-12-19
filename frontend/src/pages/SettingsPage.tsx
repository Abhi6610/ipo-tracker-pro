import React, { useState } from "react";
import { useAuth } from "@/context/AuthContext";
import { useTheme } from "@/context/ThemeContext";
import { endpoints } from "@/services/endpoints";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Label } from "@/components/ui/input";

export const SettingsPage: React.FC = () => {
  const { user, refreshUser } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [phone, setPhone] = useState(user?.phone || "");
  const [prefs, setPrefs] = useState<Record<string, boolean>>(user?.notification_preferences || {});
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [pwForm, setPwForm] = useState({ current: "", next: "" });
  const [pwMsg, setPwMsg] = useState<string | null>(null);

  const saveProfile = async () => {
    setStatusMsg(null);
    try {
      await endpoints.updateMe({ full_name: fullName, phone, notification_preferences: prefs });
      await refreshUser();
      setStatusMsg("Profile and notification preferences saved.");
    } catch (e) {
      setStatusMsg(e instanceof Error ? e.message : "Failed to save settings.");
    }
  };

  const handlePasswordChange = async () => {
    setPwMsg(null);
    try {
      await endpoints.changePassword(pwForm.current, pwForm.next);
      setPwMsg("Password updated successfully.");
      setPwForm({ current: "", next: "" });
    } catch (e) {
      setPwMsg(e instanceof Error ? e.message : "Failed to update password.");
    }
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-xl font-bold tracking-tight sm:text-2xl">Settings</h1>
        <p className="text-xs text-muted-foreground mt-0.5">Manage your profile, theme, alert preferences, and account security.</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Profile &amp; Appearance</CardTitle>
          <CardDescription>Signed in as {user?.email} · Timezone: Asia/Kolkata</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {statusMsg && <p className="rounded-lg bg-emerald-50 p-2.5 text-xs text-emerald-700">{statusMsg}</p>}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <Label>Full Name</Label>
              <Input value={fullName} onChange={(e) => setFullName(e.target.value)} />
            </div>
            <div className="space-y-1.5">
              <Label>Phone</Label>
              <Input value={phone} onChange={(e) => setPhone(e.target.value)} />
            </div>
          </div>

          <div className="flex items-center justify-between rounded-lg border border-border p-3 text-xs">
            <div>
              <p className="font-medium text-foreground">Appearance Theme</p>
              <p className="text-muted-foreground">Currently using {theme} mode</p>
            </div>
            <Button variant="outline" size="sm" onClick={toggleTheme}>
              Switch to {theme === "dark" ? "Light" : "Dark"} Mode
            </Button>
          </div>

          <div className="space-y-2 pt-2 border-t border-border">
            <p className="text-xs font-semibold">Notification Preferences</p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
              {[
                ["new_ipo", "New IPO announced"],
                ["opening_tomorrow", "IPO opening tomorrow"],
                ["closing_tomorrow", "IPO closing tomorrow"],
                ["gmp_changed", "GMP changed"],
                ["subscription_updated", "Subscription updated"],
                ["allotment_available", "Allotment result available"],
                ["ipo_listed", "IPO listed"],
                ["listing_pnl", "Listing P&L update"],
              ].map(([k, label]) => (
                <label key={k} className="flex items-center gap-2 text-muted-foreground">
                  <input
                    type="checkbox"
                    checked={Boolean(prefs[k])}
                    onChange={(e) => setPrefs((p) => ({ ...p, [k]: e.target.checked }))}
                  />
                  {label}
                </label>
              ))}
            </div>
          </div>

          <Button onClick={saveProfile}>Save Preferences</Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Change Password</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {pwMsg && <p className="rounded-lg bg-muted p-2.5 text-xs">{pwMsg}</p>}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <Label>Current Password</Label>
              <Input type="password" value={pwForm.current} onChange={(e) => setPwForm((p) => ({ ...p, current: e.target.value }))} />
            </div>
            <div className="space-y-1.5">
              <Label>New Password (min 8 chars)</Label>
              <Input type="password" value={pwForm.next} onChange={(e) => setPwForm((p) => ({ ...p, next: e.target.value }))} />
            </div>
          </div>
          <Button variant="outline" onClick={handlePasswordChange}>Update Password</Button>
        </CardContent>
      </Card>
    </div>
  );
};
