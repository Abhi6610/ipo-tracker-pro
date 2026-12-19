import React, { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Activity,
  BarChart3,
  Bell,
  Briefcase,
  CalendarDays,
  CheckCircle2,
  Clock,
  FileText,
  Layers,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Search,
  Settings,
  ShieldCheck,
  Sun,
  TrendingUp,
  Users,
  X,
} from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { useAuth } from "@/context/AuthContext";
import { useTheme } from "@/context/ThemeContext";
import { endpoints } from "@/services/endpoints";
import { GlobalSearchModal } from "@/components/common/GlobalSearchModal";
import { cn } from "@/utils/cn";

const navItems = [
  { label: "Dashboard", to: "/", icon: LayoutDashboard, end: true },
  { label: "IPO Calendar", to: "/calendar", icon: CalendarDays },
  { label: "Upcoming IPOs", to: "/upcoming", icon: Clock },
  { label: "Ongoing IPOs", to: "/ongoing", icon: Activity },
  { label: "Closed IPOs", to: "/closed", icon: Layers },
  { label: "GMP Tracker", to: "/gmp", icon: TrendingUp },
  { label: "Subscription Tracker", to: "/subscriptions", icon: BarChart3 },
  { label: "Allotment Tracker", to: "/allotments", icon: CheckCircle2 },
  { label: "My Applications", to: "/applications", icon: FileText },
  { label: "Demat Accounts", to: "/demat-accounts", icon: Users },
  { label: "Portfolio", to: "/portfolio", icon: Briefcase },
  { label: "IPO Analytics", to: "/analytics", icon: BarChart3 },
  { label: "Notifications", to: "/notifications", icon: Bell },
  { label: "Settings", to: "/settings", icon: Settings },
];

export const AppLayout: React.FC = () => {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);

  const { data: market } = useQuery({
    queryKey: ["market-status"],
    queryFn: endpoints.marketStatus,
    refetchInterval: 60000,
  });

  const { data: dataStatus } = useQuery({
    queryKey: ["data-status"],
    queryFn: endpoints.dataStatus,
    refetchInterval: 120000,
  });

  const { data: notifications } = useQuery({
    queryKey: ["notifications"],
    queryFn: endpoints.listNotifications,
    enabled: !!user,
    refetchInterval: 60000,
  });

  const unreadCount = (notifications || []).filter((n) => !n.is_read).length;

  const sidebarContent = (
    <div className="flex h-full flex-col">
      <div className="flex h-16 items-center gap-2.5 border-b border-border px-5">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-sm">
          <TrendingUp className="h-5 w-5" />
        </div>
        <div>
          <p className="text-sm font-bold leading-tight tracking-tight text-foreground">IPO Tracker Pro</p>
          <p className="text-[10px] font-medium uppercase tracking-wider text-muted-foreground">NSE · BSE · INR</p>
        </div>
        <button
          onClick={() => setMobileOpen(false)}
          className="ml-auto rounded-md p-1 text-muted-foreground lg:hidden"
          aria-label="Close menu"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-3 space-y-0.5">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            onClick={() => setMobileOpen(false)}
            className={({ isActive }) =>
              cn(
                "flex items-center gap-2.5 rounded-lg px-3 py-2 text-[13px] font-medium transition-colors",
                isActive
                  ? "bg-primary/10 text-primary"
                  : "text-muted-foreground hover:bg-muted hover:text-foreground"
              )
            }
          >
            <item.icon className="h-4 w-4 shrink-0" />
            <span className="truncate">{item.label}</span>
            {item.to === "/notifications" && unreadCount > 0 && (
              <span className="ml-auto rounded-full bg-red-500 px-1.5 py-0.5 text-[10px] font-semibold text-white">
                {unreadCount}
              </span>
            )}
          </NavLink>
        ))}

        {user?.is_admin && (
          <div className="pt-3 mt-3 border-t border-border">
            <p className="px-3 mb-1 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
              Administration
            </p>
            <NavLink
              to="/admin"
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-2.5 rounded-lg px-3 py-2 text-[13px] font-medium transition-colors",
                  isActive
                    ? "bg-primary/10 text-primary"
                    : "text-muted-foreground hover:bg-muted hover:text-foreground"
                )
              }
            >
              <ShieldCheck className="h-4 w-4 shrink-0" />
              <span>Admin Dashboard</span>
            </NavLink>
          </div>
        )}
      </nav>

      <div className="border-t border-border p-3">
        <div className="rounded-lg bg-muted/70 px-3 py-2.5 text-[11px] text-muted-foreground">
          <p className="font-semibold text-foreground">Timezone: Asia/Kolkata</p>
          <p className="mt-0.5 leading-snug">GMP is unofficial &amp; speculative. Never treat it as a guaranteed listing price.</p>
        </div>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-background">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:fixed lg:inset-y-0 lg:left-0 lg:z-30 lg:flex lg:w-64 lg:flex-col border-r border-border bg-card">
        {sidebarContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div className="fixed inset-0 bg-slate-950/50" onClick={() => setMobileOpen(false)} />
          <aside className="fixed inset-y-0 left-0 w-72 border-r border-border bg-card shadow-xl">
            {sidebarContent}
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex flex-1 flex-col lg:pl-64 min-w-0">
        {/* Top Bar */}
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between gap-3 border-b border-border bg-card/90 px-4 backdrop-blur-md sm:px-6">
          <div className="flex items-center gap-3 min-w-0 flex-1">
            <button
              onClick={() => setMobileOpen(true)}
              className="rounded-lg p-2 text-muted-foreground hover:bg-muted lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>

            <button
              onClick={() => setSearchOpen(true)}
              className="flex h-9 w-full max-w-md items-center gap-2 rounded-lg border border-border bg-background px-3 text-left text-xs text-muted-foreground transition-colors hover:border-primary/40 hover:text-foreground"
            >
              <Search className="h-3.5 w-3.5 shrink-0" />
              <span className="truncate">Search IPOs by company, sector, Mainboard or SME...</span>
            </button>
          </div>

          <div className="flex items-center gap-2 sm:gap-3 shrink-0">
            <div className="hidden md:flex items-center gap-1.5 rounded-full border border-border bg-background px-2.5 py-1 text-[11px] font-medium">
              <span
                className={cn(
                  "h-2 w-2 rounded-full",
                  market?.status === "OPEN"
                    ? "bg-emerald-500 animate-pulse"
                    : market?.status === "PRE-OPEN"
                    ? "bg-amber-500"
                    : "bg-slate-400"
                )}
              />
              <span className="text-muted-foreground">NSE/BSE:</span>
              <span className="font-semibold text-foreground">{market?.status || "IST"}</span>
            </div>

            <button
              onClick={() => navigate("/notifications")}
              className="relative rounded-lg p-2 text-muted-foreground hover:bg-muted hover:text-foreground"
              aria-label="Notifications"
            >
              <Bell className="h-4 w-4" />
              {unreadCount > 0 && (
                <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-red-500" />
              )}
            </button>

            <button
              onClick={toggleTheme}
              className="rounded-lg p-2 text-muted-foreground hover:bg-muted hover:text-foreground"
              aria-label="Toggle theme"
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>

            <div className="flex items-center gap-2 border-l border-border pl-2 sm:pl-3">
              <div className="hidden sm:block text-right">
                <p className="text-xs font-semibold text-foreground leading-tight">{user?.full_name}</p>
                <p className="text-[10px] text-muted-foreground leading-tight">
                  {user?.is_admin ? "Admin" : "Investor"}
                </p>
              </div>
              <div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary/10 text-xs font-bold text-primary">
                {(user?.full_name || "U").slice(0, 1).toUpperCase()}
              </div>
              <button
                onClick={() => {
                  logout();
                  navigate("/login");
                }}
                className="rounded-lg p-1.5 text-muted-foreground hover:bg-red-50 hover:text-red-600 dark:hover:bg-red-950/40"
                title="Sign out"
                aria-label="Sign out"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          </div>
        </header>

        {/* Live Data Provenance Banner */}
        <div className="border-b border-sky-200/70 bg-sky-50/80 px-4 py-1.5 text-[11px] text-sky-900 dark:border-sky-900/50 dark:bg-sky-950/30 dark:text-sky-300 sm:px-6 flex flex-wrap items-center justify-between gap-2">
          <span>
            <strong>{dataStatus?.is_preview_feed ? "LIVE PREVIEW FEED:" : "LIVE DATA:"}</strong>{" "}
            {dataStatus?.notice || "Synced from authorized Indian IPO data providers. Delayed data may apply."}
          </span>
          <span className="font-medium">
            {dataStatus?.last_success_at ? `Last synced: ${new Date(dataStatus.last_success_at).toLocaleString("en-IN", { timeZone: "Asia/Kolkata" })} IST` : "Sync pending"}
          </span>
        </div>

        {/* Page Outlet */}
        <main className="flex-1 p-4 sm:p-6 max-w-[1440px] w-full mx-auto">
          <Outlet />
        </main>
      </div>

      <GlobalSearchModal open={searchOpen} onClose={() => setSearchOpen(false)} />
    </div>
  );
};
