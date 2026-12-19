import React from "react";
import { Link } from "react-router-dom";
import { Bookmark, Calendar, ArrowUpRight } from "lucide-react";
import { Card } from "@/components/ui/card";
import { StatusBadge, GmpValueChip } from "@/components/common/StatusBadge";
import type { IPOSummary } from "@/types";
import { formatDateIST, formatINR, formatPct } from "@/utils/format";

interface IpoCardProps {
  ipo: IPOSummary;
  onToggleWatchlist?: (ipoId: string) => void;
}

export const IpoCard: React.FC<IpoCardProps> = ({ ipo, onToggleWatchlist }) => {
  return (
    <Card className="p-4 flex flex-col justify-between gap-3 hover:border-primary/40 hover:shadow-card transition-all">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          <div
            className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg text-xs font-bold text-white shadow-sm"
            style={{ backgroundColor: ipo.logo_color }}
          >
            {ipo.logo_initials}
          </div>
          <div className="min-w-0">
            <Link
              to={`/ipos/${ipo.slug}`}
              className="text-sm font-semibold text-foreground hover:text-primary truncate block"
            >
              {ipo.company_name}
            </Link>
            <p className="text-[11px] text-muted-foreground truncate">{ipo.industry}</p>
          </div>
        </div>

        {onToggleWatchlist && (
          <button
            onClick={() => onToggleWatchlist(ipo.id)}
            className={`rounded-md p-1.5 transition-colors ${
              ipo.is_watchlisted
                ? "text-primary bg-primary/10"
                : "text-muted-foreground hover:bg-muted hover:text-foreground"
            }`}
            title={ipo.is_watchlisted ? "Remove from watchlist" : "Add to watchlist"}
          >
            <Bookmark className="h-3.5 w-3.5" fill={ipo.is_watchlisted ? "currentColor" : "none"} />
          </button>
        )}
      </div>

      <div className="flex flex-wrap items-center gap-1.5">
        <StatusBadge status={ipo.category} />
        <StatusBadge status={ipo.status} />
        {ipo.is_delayed_data && (
          <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300">
            Delayed
          </span>
        )}
        <span className="rounded-full bg-sky-50 px-2 py-0.5 text-[10px] font-medium text-sky-700 dark:bg-sky-950/60 dark:text-sky-400">
          {ipo.data_source}
        </span>
      </div>

      <div className="grid grid-cols-2 gap-x-4 gap-y-2 rounded-lg bg-muted/50 p-3 text-xs">
        <div>
          <p className="text-[10px] uppercase tracking-wider text-muted-foreground">Price Band</p>
          <p className="font-semibold tabular-nums">
            {ipo.price_band_min != null && ipo.price_band_max != null
              ? `${formatINR(ipo.price_band_min)}–${formatINR(ipo.price_band_max)}`
              : "TBA"}
          </p>
        </div>
        <div>
          <p className="text-[10px] uppercase tracking-wider text-muted-foreground">Lot Size / Min</p>
          <p className="font-semibold tabular-nums">
            {ipo.lot_size != null ? `${ipo.lot_size} · ${formatINR(ipo.min_investment)}` : "Data unavailable"}
          </p>
        </div>
        <div>
          <p className="text-[10px] uppercase tracking-wider text-muted-foreground">Open → Close</p>
          <p className="font-medium flex items-center gap-1 text-[11px]">
            <Calendar className="h-3 w-3 text-muted-foreground" />
            {formatDateIST(ipo.open_date).slice(0, 6)} – {formatDateIST(ipo.close_date).slice(0, 6)}
          </p>
        </div>
        <div>
          <p className="text-[10px] uppercase tracking-wider text-muted-foreground">Listing Date</p>
          <p className="font-medium text-[11px]">{formatDateIST(ipo.listing_date)}</p>
        </div>
      </div>

      <div className="flex items-center justify-between pt-1 border-t border-border text-xs">
        <div className="flex items-center gap-1.5 min-w-0">
          <span className="text-muted-foreground">GMP:</span>
          <GmpValueChip gmp={ipo.current_gmp} change={ipo.gmp_change} />
          {ipo.gmp_percent != null && (
            <span
              className={`text-[11px] font-medium tabular-nums ${
                ipo.gmp_percent >= 0 ? "text-emerald-600 dark:text-emerald-400" : "text-red-600 dark:text-red-400"
              }`}
            >
              ({formatPct(ipo.gmp_percent)})
            </span>
          )}
        </div>
        <Link
          to={`/ipos/${ipo.slug}`}
          className="inline-flex items-center gap-0.5 text-xs font-medium text-primary hover:underline"
        >
          Details <ArrowUpRight className="h-3 w-3" />
        </Link>
      </div>
    </Card>
  );
};
