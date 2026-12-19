import React, { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Calendar as CalendarIcon, Download, List } from "lucide-react";
import { endpoints } from "@/services/endpoints";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/input";
import { StatusBadge } from "@/components/common/StatusBadge";
import { buildIcsDownload, formatDateIST } from "@/utils/format";

const EVENT_COLORS: Record<string, string> = {
  OPEN: "bg-emerald-100 text-emerald-800 dark:bg-emerald-950/70 dark:text-emerald-300",
  CLOSE: "bg-amber-100 text-amber-800 dark:bg-amber-950/70 dark:text-amber-300",
  ALLOTMENT: "bg-sky-100 text-sky-800 dark:bg-sky-950/70 dark:text-sky-300",
  REFUND: "bg-slate-200 text-slate-800 dark:bg-slate-800 dark:text-slate-300",
  LISTING: "bg-violet-100 text-violet-800 dark:bg-violet-950/70 dark:text-violet-300",
};

export const CalendarPage: React.FC = () => {
  const [view, setView] = useState<"list" | "calendar">("list");
  const [category, setCategory] = useState("");
  const [eventFilter, setEventFilter] = useState("");

  const { data, isLoading } = useQuery({
    queryKey: ["calendar", category],
    queryFn: () => endpoints.getCalendar(category || undefined),
  });

  const events = useMemo(() => {
    const all = data?.events || [];
    return eventFilter ? all.filter((e) => e.event_type === eventFilter) : all;
  }, [data, eventFilter]);

  const groupedByDate = useMemo(() => {
    const map: Record<string, typeof events> = {};
    events.forEach((ev) => {
      map[ev.date] = map[ev.date] || [];
      map[ev.date].push(ev);
    });
    return Object.entries(map).sort(([a], [b]) => a.localeCompare(b));
  }, [events]);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight sm:text-2xl">IPO Calendar</h1>
          <p className="text-xs text-muted-foreground mt-0.5">
            Track IPO openings, closings, allotments, refunds, and listing dates (IST). Export any event to your personal calendar.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Select value={category} onChange={(e) => setCategory(e.target.value)} className="w-36">
            <option value="">All Categories</option>
            <option value="MAINBOARD">Mainboard</option>
            <option value="SME">SME</option>
          </Select>
          <Select value={eventFilter} onChange={(e) => setEventFilter(e.target.value)} className="w-36">
            <option value="">All Events</option>
            <option value="OPEN">Opens</option>
            <option value="CLOSE">Closes</option>
            <option value="ALLOTMENT">Allotment</option>
            <option value="REFUND">Refund</option>
            <option value="LISTING">Listing</option>
          </Select>
          <div className="flex rounded-lg border border-border bg-card p-0.5">
            <button
              onClick={() => setView("list")}
              className={`rounded-md p-1.5 ${view === "list" ? "bg-primary text-primary-foreground" : "text-muted-foreground"}`}
              aria-label="List view"
            >
              <List className="h-4 w-4" />
            </button>
            <button
              onClick={() => setView("calendar")}
              className={`rounded-md p-1.5 ${view === "calendar" ? "bg-primary text-primary-foreground" : "text-muted-foreground"}`}
              aria-label="Calendar grid view"
            >
              <CalendarIcon className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>

      {/* Color Legend */}
      <div className="flex flex-wrap gap-2 text-[11px]">
        {Object.entries(EVENT_COLORS).map(([k, cls]) => (
          <span key={k} className={`rounded-full px-2.5 py-0.5 font-medium ${cls}`}>
            {k}
          </span>
        ))}
      </div>

      {isLoading ? (
        <div className="h-64 rounded-xl bg-muted animate-pulse" />
      ) : view === "list" ? (
        <Card>
          <CardContent className="p-0">
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b border-border text-left text-muted-foreground bg-muted/40">
                    <th className="py-3 px-4 font-medium">Date</th>
                    <th className="py-3 px-3 font-medium">Event</th>
                    <th className="py-3 px-3 font-medium">IPO</th>
                    <th className="py-3 px-3 font-medium">Category</th>
                    <th className="py-3 px-3 font-medium">Price Band</th>
                    <th className="py-3 px-4 text-right font-medium">Export</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {events.map((ev) => (
                    <tr key={ev.id} className="hover:bg-muted/40">
                      <td className="py-3 px-4 font-semibold whitespace-nowrap">{formatDateIST(ev.date)}</td>
                      <td className="py-3 px-3">
                        <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium ${EVENT_COLORS[ev.event_type]}`}>
                          {ev.label}
                        </span>
                      </td>
                      <td className="py-3 px-3">
                        <Link to={`/ipos/${ev.ipo_slug}`} className="font-medium hover:text-primary">{ev.ipo_name}</Link>
                      </td>
                      <td className="py-3 px-3"><StatusBadge status={ev.category} /></td>
                      <td className="py-3 px-3 tabular-nums">{ev.price_band}</td>
                      <td className="py-3 px-4 text-right">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => buildIcsDownload(`${ev.ipo_name} - ${ev.label}`, ev.date, `${ev.label} for ${ev.ipo_name} (${ev.price_band})`)}
                        >
                          <Download className="h-3.5 w-3.5" /> .ics
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {groupedByDate.map(([dateStr, items]) => (
            <Card key={dateStr}>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">{formatDateIST(dateStr)}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2">
                {items.map((ev) => (
                  <div key={ev.id} className="rounded-lg border border-border p-2.5 text-xs space-y-1">
                    <div className="flex items-center justify-between gap-2">
                      <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${EVENT_COLORS[ev.event_type]}`}>
                        {ev.label}
                      </span>
                      <button
                        onClick={() => buildIcsDownload(`${ev.ipo_name} - ${ev.label}`, ev.date, `${ev.label} (${ev.price_band})`)}
                        className="text-muted-foreground hover:text-primary"
                        title="Add to personal calendar (.ics)"
                      >
                        <Download className="h-3.5 w-3.5" />
                      </button>
                    </div>
                    <Link to={`/ipos/${ev.ipo_slug}`} className="font-semibold text-foreground hover:text-primary block">
                      {ev.ipo_name}
                    </Link>
                    <p className="text-[11px] text-muted-foreground">{ev.category} · {ev.price_band}</p>
                  </div>
                ))}
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
};
