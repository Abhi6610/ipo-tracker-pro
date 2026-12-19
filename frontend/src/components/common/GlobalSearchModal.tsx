import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Search, ArrowRight } from "lucide-react";
import { Modal } from "@/components/ui/modal";
import { Input } from "@/components/ui/input";
import { StatusBadge } from "@/components/common/StatusBadge";
import { endpoints } from "@/services/endpoints";
import type { IPOSummary } from "@/types";
import { formatINR } from "@/utils/format";

export const GlobalSearchModal: React.FC<{ open: boolean; onClose: () => void }> = ({ open, onClose }) => {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<IPOSummary[]>([]);
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    if (!open) return;
    let active = true;
    const timer = window.setTimeout(async () => {
      setLoading(true);
      try {
        const data = query.trim()
          ? await endpoints.searchIpos(query.trim())
          : await endpoints.listIpos({ limit: 8 });
        if (active) setResults(data);
      } catch {
        if (active) setResults([]);
      } finally {
        if (active) setLoading(false);
      }
    }, 180);
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [query, open]);

  return (
    <Modal open={open} onClose={onClose} title="Search IPOs" description="Search by company, IPO name, sector, Mainboard/SME, or status" size="lg">
      <div className="relative">
        <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
        <Input
          autoFocus
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="e.g. SuryaVolt, Cloud, SME, Ongoing..."
          className="pl-9"
        />
      </div>
      <div className="mt-4 space-y-1.5 max-h-[340px] overflow-y-auto">
        {loading && <p className="py-6 text-center text-xs text-muted-foreground">Searching...</p>}
        {!loading && results.length === 0 && (
          <p className="py-6 text-center text-xs text-muted-foreground">No matching IPOs found.</p>
        )}
        {!loading &&
          results.map((ipo) => (
            <button
              key={ipo.id}
              onClick={() => {
                onClose();
                navigate(`/ipos/${ipo.slug}`);
              }}
              className="flex w-full items-center justify-between gap-3 rounded-lg border border-transparent px-3 py-2.5 text-left transition-colors hover:border-border hover:bg-muted/70"
            >
              <div className="flex items-center gap-3 min-w-0">
                <div
                  className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-xs font-bold text-white"
                  style={{ backgroundColor: ipo.logo_color }}
                >
                  {ipo.logo_initials}
                </div>
                <div className="min-w-0">
                  <p className="text-sm font-medium text-foreground truncate">{ipo.ipo_name}</p>
                  <p className="text-[11px] text-muted-foreground truncate">
                    {ipo.industry} ·{" "}
                    {ipo.price_band_min != null && ipo.price_band_max != null
                      ? `${formatINR(ipo.price_band_min)}–${formatINR(ipo.price_band_max)}`
                      : "Price band TBA"}
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                <StatusBadge status={ipo.category} />
                <StatusBadge status={ipo.status} />
                <ArrowRight className="h-3.5 w-3.5 text-muted-foreground" />
              </div>
            </button>
          ))}
      </div>
    </Modal>
  );
};
