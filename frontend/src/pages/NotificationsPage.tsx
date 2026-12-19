import React from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, CheckCheck, Trash2 } from "lucide-react";
import { endpoints } from "@/services/endpoints";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { formatDateTimeIST } from "@/utils/format";

export const NotificationsPage: React.FC = () => {
  const qc = useQueryClient();
  const { data: notifications = [] } = useQuery({ queryKey: ["notifications"], queryFn: endpoints.listNotifications });
  const { data: alerts = [] } = useQuery({ queryKey: ["alerts"], queryFn: endpoints.listAlerts });

  const markReadMut = useMutation({
    mutationFn: (id: string) => endpoints.markRead(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["notifications"] }),
  });
  const markAllMut = useMutation({
    mutationFn: endpoints.markAllRead,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["notifications"] }),
  });
  const delAlertMut = useMutation({
    mutationFn: (id: string) => endpoints.deleteAlert(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["alerts"] }),
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight sm:text-2xl">Notifications &amp; Alerts</h1>
          <p className="text-xs text-muted-foreground mt-0.5">In-app updates for IPO milestones, GMP triggers, and allotment entries.</p>
        </div>
        <Button variant="outline" size="sm" onClick={() => markAllMut.mutate()}>
          <CheckCheck className="h-4 w-4" /> Mark All Read
        </Button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle className="flex items-center gap-2"><Bell className="h-4 w-4 text-primary" /> Activity Feed</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2.5">
            {notifications.length === 0 && (
              <p className="py-8 text-center text-xs text-muted-foreground">No notifications yet.</p>
            )}
            {notifications.map((n) => (
              <div
                key={n.id}
                onClick={() => !n.is_read && markReadMut.mutate(n.id)}
                className={`rounded-lg border p-3.5 text-xs transition-colors cursor-pointer ${
                  n.is_read ? "border-border bg-card opacity-75" : "border-primary/30 bg-primary/5"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <p className="font-semibold text-foreground">{n.title}</p>
                  {!n.is_read && <Badge variant="default">New</Badge>}
                </div>
                <p className="mt-1 text-muted-foreground">{n.message}</p>
                <p className="mt-1.5 text-[10px] text-muted-foreground">{formatDateTimeIST(n.created_at)}</p>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>My Active Alerts</CardTitle>
            <CardDescription>Custom GMP &amp; subscription threshold triggers</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2.5">
            {alerts.length === 0 && (
              <p className="py-6 text-center text-xs text-muted-foreground">No custom alerts configured.</p>
            )}
            {alerts.map((a) => (
              <div key={a.id} className="rounded-lg border border-border p-3 text-xs flex items-start justify-between gap-2">
                <div>
                  <p className="font-semibold">{a.ipo_name}</p>
                  <p className="text-[11px] text-muted-foreground mt-0.5">
                    {a.alert_type.replace(/_/g, " ")} {a.threshold_value}
                  </p>
                  <Badge variant={a.is_triggered ? "success" : "outline"} className="mt-1.5">
                    {a.is_triggered ? "Triggered" : "Watching"}
                  </Badge>
                </div>
                <Button variant="ghost" size="icon" className="text-red-600" onClick={() => delAlertMut.mutate(a.id)}>
                  <Trash2 className="h-3.5 w-3.5" />
                </Button>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};
