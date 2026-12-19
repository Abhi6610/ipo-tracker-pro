export type IPOCategory = "MAINBOARD" | "SME";
export type IPOStatus = "UPCOMING" | "ONGOING" | "CLOSED" | "LISTED";

export interface User {
  id: string;
  email: string;
  full_name: string;
  phone?: string | null;
  is_active: boolean;
  is_verified: boolean;
  is_admin: boolean;
  admin_role?: string | null;
  auth_provider: string;
  timezone: string;
  notification_preferences: Record<string, boolean>;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface MarketStatus {
  exchange: string;
  status: "OPEN" | "PRE-OPEN" | "CLOSED";
  timezone: string;
  timestamp_ist: string;
}

export interface IPOFinancial {
  id: string;
  fiscal_year: string;
  revenue_cr: number;
  ebitda_cr: number;
  pat_cr: number;
  eps?: number | null;
  net_worth_cr?: number | null;
  total_assets_cr?: number | null;
  debt_cr?: number | null;
  roe_pct?: number | null;
  roce_pct?: number | null;
  pe_ratio?: number | null;
}

export interface GMPHistoryPoint {
  id: string;
  gmp_value: number;
  kostak_rate?: number | null;
  subject_to_sauda?: number | null;
  source: string;
  notes?: string | null;
  recorded_at: string;
}

export interface SubscriptionHistoryPoint {
  id: string;
  day_label: string;
  rii?: number | null;
  nii?: number | null;
  qib?: number | null;
  employee?: number | null;
  shareholder?: number | null;
  total?: number | null;
  source: string;
  recorded_at: string;
}

export interface IPODocument {
  id: string;
  doc_type: string;
  title: string;
  url: string;
  published_date?: string | null;
}

export interface IPOSummary {
  id: string;
  slug: string;
  company_name: string;
  ipo_name: string;
  logo_initials: string;
  logo_color: string;
  logo_url?: string | null;
  category: IPOCategory;
  status: IPOStatus;
  industry: string;
  fresh_issue_cr?: number | null;
  ofs_cr?: number | null;
  total_issue_size_cr?: number | null;
  price_band_min?: number | null;
  price_band_max?: number | null;
  lot_size?: number | null;
  min_investment?: number | null;
  issue_price?: number | null;
  listing_price?: number | null;
  current_market_price?: number | null;
  price_is_delayed?: boolean;
  price_updated_at?: string | null;
  has_employee_category: boolean;
  has_shareholder_category: boolean;
  employee_discount?: number | null;
  open_date?: string | null;
  close_date?: string | null;
  allotment_date?: string | null;
  refund_date?: string | null;
  listing_date?: string | null;
  current_gmp?: number | null;
  previous_gmp?: number | null;
  gmp_change?: number | null;
  gmp_percent?: number | null;
  estimated_listing_price?: number | null;
  estimated_lot_profit?: number | null;
  gmp_source?: string | null;
  gmp_updated_at?: string | null;
  total_subscription?: number | null;
  rii_subscription?: number | null;
  nii_subscription?: number | null;
  qib_subscription?: number | null;
  employee_subscription?: number | null;
  shareholder_subscription?: number | null;
  shares_offered?: number | null;
  shares_bid?: number | null;
  subscription_source?: string | null;
  subscription_updated_at?: string | null;
  listing_gain_pct?: number | null;
  registrar_name?: string | null;
  registrar_url?: string | null;
  nse_info_url?: string | null;
  bse_info_url?: string | null;
  prospectus_url?: string | null;
  exchanges: string[];
  data_source: string;
  is_demo_data: boolean;
  is_verified: boolean;
  is_delayed_data: boolean;
  source_updated_at?: string | null;
  last_synced_at?: string | null;
  is_watchlisted: boolean;
  gmp_history?: GMPHistoryPoint[];
  subscription_history?: SubscriptionHistoryPoint[];
}

export interface IPODetail extends IPOSummary {
  description: string;
  business_model?: string | null;
  website?: string | null;
  promoters: string[];
  lead_managers: string[];
  symbol_nse?: string | null;
  symbol_bse?: string | null;
  issue_type: string;
  face_value: number;
  demat_credit_date?: string | null;
  last_synced_at?: string | null;
  financials: IPOFinancial[];
  gmp_history: GMPHistoryPoint[];
  subscription_history: SubscriptionHistoryPoint[];
  documents: IPODocument[];
}

export interface Broker {
  id: string;
  name: string;
  code: string;
  default_depository: "CDSL" | "NSDL";
  website?: string | null;
  supports_asba: boolean;
  supports_upi: boolean;
}

export interface DematAccount {
  id: string;
  applicant_profile_id: string;
  broker_id?: string | null;
  broker_name: string;
  depository_type: "CDSL" | "NSDL";
  dp_id?: string | null;
  demat_masked: string;
  upi_id_masked?: string | null;
  is_primary: boolean;
  is_active: boolean;
  created_at: string;
}

export interface ApplicantProfile {
  id: string;
  full_name: string;
  relationship_label: string;
  pan_masked: string;
  notes?: string | null;
  is_active: boolean;
  demat_accounts: DematAccount[];
  application_count: number;
  created_at: string;
}

export interface IPOApplication {
  id: string;
  ipo_id: string;
  ipo_name: string;
  ipo_slug: string;
  ipo_status: IPOStatus;
  ipo_category: IPOCategory;
  lot_size: number;
  listing_date?: string | null;
  applicant_profile_id: string;
  applicant_name: string;
  relationship_label: string;
  pan_masked: string;
  demat_account_id: string;
  broker_name: string;
  demat_masked: string;
  application_date: string;
  investor_category: string;
  lots: number;
  shares_applied: number;
  bid_price: number;
  application_amount: number;
  upi_mandate_status: string;
  application_status: string;
  exchange_ref_number?: string | null;
  notes?: string | null;
  allotment_status?: string | null;
  shares_allotted?: number | null;
  created_at: string;
  updated_at: string;
}

export interface AllotmentRecord {
  id: string;
  application_id: string;
  ipo_id: string;
  ipo_name: string;
  ipo_slug: string;
  registrar_name?: string | null;
  registrar_url?: string | null;
  applicant_name: string;
  pan_masked: string;
  demat_masked: string;
  broker_name: string;
  investor_category: string;
  application_amount: number;
  allotment_status: string;
  allotment_date?: string | null;
  shares_applied: number;
  shares_allotted: number;
  amount_utilized: number;
  amount_refunded: number;
  registrar_ref?: string | null;
  source: string;
  notes?: string | null;
  updated_at: string;
}

export interface PortfolioTransaction {
  id: string;
  ipo_id: string;
  ipo_name: string;
  ipo_slug: string;
  ipo_category: IPOCategory;
  applicant_profile_id?: string | null;
  applicant_name?: string | null;
  allotted_shares: number;
  sold_shares: number;
  remaining_shares: number;
  issue_price: number;
  listing_price?: number | null;
  current_market_price?: number | null;
  selling_price?: number | null;
  purchase_date: string;
  selling_date?: string | null;
  brokerage: number;
  taxes_and_charges: number;
  gross_investment: number;
  cost_of_sold: number;
  gross_sale_value: number;
  gross_pnl: number;
  net_realized_pnl: number;
  unrealized_pnl: number;
  total_pnl: number;
  return_pct: number;
  listing_gain_pct?: number | null;
  notes?: string | null;
  created_at: string;
}

export interface NotificationItem {
  id: string;
  ipo_id?: string | null;
  notification_type: string;
  title: string;
  message: string;
  severity: "info" | "success" | "warning" | "danger";
  is_read: boolean;
  created_at: string;
}

export interface UserAlert {
  id: string;
  ipo_id: string;
  ipo_name: string;
  ipo_slug: string;
  alert_type: string;
  threshold_value: number;
  is_active: boolean;
  is_triggered: boolean;
  triggered_at?: string | null;
  notes?: string | null;
  created_at: string;
}

export interface CalendarEvent {
  id: string;
  ipo_id: string;
  ipo_slug: string;
  ipo_name: string;
  category: IPOCategory;
  status: IPOStatus;
  event_type: "OPEN" | "CLOSE" | "ALLOTMENT" | "REFUND" | "LISTING";
  label: string;
  date: string;
  price_band: string;
  is_demo_data: boolean;
}

export interface DataStatus {
  mode: string;
  has_full_ipo_api_key: boolean;
  is_preview_feed: boolean;
  gmp_feed_configured: boolean;
  listing_price_api_configured: boolean;
  financials_api_configured: boolean;
  total_ipos: number;
  demo_ipos_remaining: number;
  last_success_at?: string | null;
  last_error?: string | null;
  sync_interval_minutes: number;
  notice: string;
}

export interface DashboardSummary {
  demo_mode: boolean;
  data_status: DataStatus;
  market_status: MarketStatus;
  cards: {
    upcoming_ipos: number;
    currently_open_ipos: number;
    total_applications: number;
    total_amount_blocked: number;
    total_allotments: number;
    successful_applications: number;
    total_listing_pnl: number;
    avg_listing_gain_pct: number | null;
  };
  market_overview: {
    upcoming: number;
    ongoing: number;
    closed: number;
    listed: number;
  };
  upcoming_ipos: IPOSummary[];
  gmp_tracker: IPOSummary[];
  subscription_tracker: IPOSummary[];
  recent_applications: IPOApplication[];
}

export interface AnalyticsData {
  by_category: Record<string, number>;
  by_status: Record<string, number>;
  applicant_stats: Array<{
    applicant_id: string;
    applicant_name: string;
    relationship: string;
    total_applications: number;
    decided_applications: number;
    allotted_count: number;
    hit_rate_pct: number;
    total_applied_amount: number;
  }>;
  listed_performance: Array<{
    ipo_name: string;
    category: string;
    issue_price: number;
    listing_price: number;
    current_market_price?: number | null;
    listing_gain_pct: number;
    total_subscription: number;
  }>;
  pnl_by_ipo: Array<{
    ipo_name: string;
    investment: number;
    realized_pnl: number;
    unrealized_pnl: number;
    total_pnl: number;
  }>;
}
