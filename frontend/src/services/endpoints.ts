import { api } from "./api";
import type {
  AllotmentRecord,
  AnalyticsData,
  ApplicantProfile,
  Broker,
  CalendarEvent,
  DashboardSummary,
  DataStatus,
  DematAccount,
  IPOApplication,
  IPODetail,
  IPOSummary,
  NotificationItem,
  PortfolioTransaction,
  TokenResponse,
  User,
  UserAlert,
} from "@/types";

export const endpoints = {
  // Auth
  login: (email: string, password: string) => api.post<TokenResponse>("/auth/login", { email, password }),
  register: (payload: { email: string; full_name: string; password: string; phone?: string }) =>
    api.post<TokenResponse>("/auth/register", payload),
  me: () => api.get<User>("/auth/me"),
  updateMe: (payload: Partial<Pick<User, "full_name" | "phone" | "timezone" | "notification_preferences">>) =>
    api.put<User>("/auth/me", payload),
  changePassword: (current_password: string, new_password: string) =>
    api.post<{ message: string }>("/auth/change-password", { current_password, new_password }),

  // Dashboard
  dashboardSummary: () => api.get<DashboardSummary>("/dashboard/summary"),
  marketStatus: () => api.get<DashboardSummary["market_status"]>("/dashboard/market-status"),
  dataStatus: () => api.get<DataStatus>("/dashboard/data-status"),
  syncNow: () =>
    api.post<{
      status: string;
      provider_key: string;
      records_processed: number;
      message: string;
      completed_at: string;
      data_status: DataStatus;
    }>("/dashboard/sync"),

  // IPOs
  listIpos: (params: Record<string, string | number | undefined>) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "") qs.set(k, String(v));
    });
    const str = qs.toString();
    return api.get<IPOSummary[]>(`/ipos${str ? `?${str}` : ""}`);
  },
  searchIpos: (q: string) => api.get<IPOSummary[]>(`/ipos/search?q=${encodeURIComponent(q)}`),
  getIpoDetail: (slugOrId: string) => api.get<IPODetail>(`/ipos/${encodeURIComponent(slugOrId)}`),
  toggleWatchlist: (ipoId: string) => api.post<{ ipo_id: string; is_watchlisted: boolean }>(`/ipos/${ipoId}/watchlist`),

  // Trackers
  listGmp: (params?: { status?: string; category?: string; watchlist_only?: boolean }) => {
    const qs = new URLSearchParams();
    if (params?.status) qs.set("status", params.status);
    if (params?.category) qs.set("category", params.category);
    if (params?.watchlist_only) qs.set("watchlist_only", "true");
    const str = qs.toString();
    return api.get<{ disclaimer: string; gmp_available_count: number; unavailable_message?: string | null; data_status?: DataStatus; items: IPOSummary[] }>(`/gmp${str ? `?${str}` : ""}`);
  },
  listSubscriptions: (params?: { status?: string; category?: string }) => {
    const qs = new URLSearchParams();
    if (params?.status) qs.set("status", params.status);
    if (params?.category) qs.set("category", params.category);
    const str = qs.toString();
    return api.get<{ source_note: string; data_status?: DataStatus; items: IPOSummary[] }>(`/subscriptions${str ? `?${str}` : ""}`);
  },
  getCalendar: (category?: string) =>
    api.get<{ events: CalendarEvent[] }>(`/calendar${category ? `?category=${category}` : ""}`),

  // Brokers, Applicants & Demat Accounts
  listBrokers: () => api.get<Broker[]>("/brokers"),
  listApplicants: () => api.get<ApplicantProfile[]>("/applicants"),
  createApplicant: (payload: { full_name: string; relationship_label: string; pan: string; notes?: string }) =>
    api.post<ApplicantProfile>("/applicants", payload),
  updateApplicant: (id: string, payload: Record<string, unknown>) =>
    api.put<ApplicantProfile>(`/applicants/${id}`, payload),
  deactivateApplicant: (id: string) => api.del<{ id: string; is_active: boolean }>(`/applicants/${id}`),
  createDemat: (payload: {
    applicant_profile_id: string;
    broker_id?: string;
    broker_name: string;
    depository_type: "CDSL" | "NSDL";
    dp_id?: string;
    demat_number: string;
    upi_id?: string;
    is_primary: boolean;
  }) => api.post<DematAccount>("/applicants/demat", payload),
  updateDemat: (id: string, payload: Record<string, unknown>) => api.put<DematAccount>(`/applicants/demat/${id}`, payload),
  deactivateDemat: (id: string) => api.del<{ id: string }>(`/applicants/demat/${id}`),

  // Applications
  listApplications: (params?: Record<string, string | undefined>) => {
    const qs = new URLSearchParams();
    Object.entries(params || {}).forEach(([k, v]) => {
      if (v) qs.set(k, v);
    });
    const str = qs.toString();
    return api.get<{
      summary: { total_count: number; total_amount: number; blocked_amount: number; allotted_count: number };
      items: IPOApplication[];
    }>(`/applications${str ? `?${str}` : ""}`);
  },
  createApplication: (payload: Record<string, unknown>) => api.post<IPOApplication>("/applications", payload),
  updateApplication: (id: string, payload: Record<string, unknown>) =>
    api.put<IPOApplication>(`/applications/${id}`, payload),
  deleteApplication: (id: string) => api.del<{ id: string; deleted: boolean }>(`/applications/${id}`),

  // Allotments
  listAllotments: (params?: { ipo_id?: string; status?: string }) => {
    const qs = new URLSearchParams();
    if (params?.ipo_id) qs.set("ipo_id", params.ipo_id);
    if (params?.status) qs.set("status", params.status);
    const str = qs.toString();
    return api.get<{
      disclaimer: string;
      summary: {
        total: number;
        allotted: number;
        not_allotted: number;
        pending: number;
        total_utilized: number;
        total_refunded: number;
      };
      items: AllotmentRecord[];
    }>(`/allotments${str ? `?${str}` : ""}`);
  },
  updateAllotment: (id: string, payload: Record<string, unknown>) => api.put<AllotmentRecord>(`/allotments/${id}`, payload),

  // Portfolio
  getPortfolio: () =>
    api.get<{
      summary: {
        total_applications: number;
        total_investment: number;
        total_shares_allotted: number;
        total_shares_sold: number;
        current_holdings_shares: number;
        realized_pnl: number;
        unrealized_pnl: number;
        total_pnl: number;
        overall_return_pct: number;
      };
      items: PortfolioTransaction[];
    }>("/portfolio"),
  createTransaction: (payload: Record<string, unknown>) =>
    api.post<PortfolioTransaction>("/portfolio/transactions", payload),
  updateTransaction: (id: string, payload: Record<string, unknown>) =>
    api.put<PortfolioTransaction>(`/portfolio/transactions/${id}`, payload),
  deleteTransaction: (id: string) => api.del<{ id: string }>(`/portfolio/transactions/${id}`),

  // Notifications & Alerts
  listNotifications: () => api.get<NotificationItem[]>("/notifications"),
  markRead: (id: string) => api.post(`/notifications/${id}/read`),
  markAllRead: () => api.post("/notifications/read-all"),
  listAlerts: () => api.get<UserAlert[]>("/alerts"),
  createAlert: (payload: { ipo_id: string; alert_type: string; threshold_value: number; notes?: string }) =>
    api.post<UserAlert>("/alerts", payload),
  deleteAlert: (id: string) => api.del(`/alerts/${id}`),

  // Analytics
  getAnalytics: () => api.get<AnalyticsData>("/analytics"),

  // Admin
  adminOverview: () =>
    api.get<{
      counts: Record<string, number>;
      providers: Array<{ provider_key: string; domain: string; configured: boolean; mode: string }>;
    }>("/admin/overview"),
  adminCreateIpo: (payload: Record<string, unknown>) => api.post<IPOSummary>("/admin/ipos", payload),
  adminAddGmp: (ipoId: string, payload: Record<string, unknown>) => api.post(`/admin/ipos/${ipoId}/gmp`, payload),
  adminAddSubscription: (ipoId: string, payload: Record<string, unknown>) =>
    api.post(`/admin/ipos/${ipoId}/subscription`, payload),
  adminDataSources: () => api.get<Array<Record<string, unknown>>>("/admin/data-sources"),
  adminTriggerSync: (providerKey: string, force = true) =>
    api.post(`/admin/data-sources/${providerKey}/sync?force=${force}`),
  adminTestProvider: (providerKey: string) =>
    api.post<{
      provider_key: string;
      source: string;
      is_configured: boolean;
      is_live: boolean;
      is_preview: boolean;
      is_delayed: boolean;
      message: string;
      error?: string | null;
      fetched_at?: string | null;
    }>(`/admin/data-sources/${providerKey}/test`),
  adminSyncLogs: (statusFilter?: string) =>
    api.get<Array<Record<string, unknown>>>(`/admin/sync-logs${statusFilter ? `?status_filter=${statusFilter}` : ""}`),
  adminAuditLogs: () => api.get<Array<Record<string, unknown>>>("/admin/audit-logs"),
};
