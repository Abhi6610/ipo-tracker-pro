import React, { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Search, SlidersHorizontal } from "lucide-react";
import { endpoints } from "@/services/endpoints";
import { IpoCard } from "@/components/ipo/IpoCard";
import { Input, Select } from "@/components/ui/input";
import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/common/EmptyState";
import { LiveSyncBanner } from "@/components/common/LiveSyncBanner";
import { Button } from "@/components/ui/button";

interface IpoListPageProps {
  defaultStatus?: "UPCOMING" | "ONGOING" | "CLOSED" | "LISTED";
  title: string;
  description: string;
}

export const IpoListPage: React.FC<IpoListPageProps> = ({ defaultStatus, title, description }) => {
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>(defaultStatus || "");
  const [minGmp, setMinGmp] = useState("");
  const [minSub, setMinSub] = useState("");

  const params = useMemo(
    () => ({
      q: search || undefined,
      category: category || undefined,
      status: statusFilter || defaultStatus || undefined,
      min_gmp: minGmp ? Number(minGmp) : undefined,
      min_sub: minSub ? Number(minSub) : undefined,
    }),
    [search, category, statusFilter, defaultStatus, minGmp, minSub]
  );

  const { data: ipos = [], isLoading } = useQuery({
    queryKey: ["ipos", params],
    queryFn: () => endpoints.listIpos(params),
    refetchInterval: 60_000,
  });

  const { data: dataStatus } = useQuery({
    queryKey: ["data-status"],
    queryFn: endpoints.dataStatus,
    refetchInterval: 60_000,
  });

  const watchlistMut = useMutation({
    mutationFn: (id: string) => endpoints.toggleWatchlist(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["ipos"] }),
  });

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-bold tracking-tight text-foreground sm:text-2xl">{title}</h1>
        <p className="text-xs text-muted-foreground mt-0.5">{description}</p>
      </div>

      <LiveSyncBanner dataStatus={dataStatus} compact />

      {/* Filters */}
      <Card className="p-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3 items-center">
          <div className="relative lg:col-span-2">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search company, sector..."
              className="pl-9"
            />
          </div>
          <Select value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="">All Categories</option>
            <option value="MAINBOARD">Mainboard</option>
            <option value="SME">SME</option>
          </Select>
          <Select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">All Statuses</option>
            <option value="UPCOMING">Upcoming</option>
            <option value="ONGOING">Ongoing</option>
            <option value="CLOSED">Closed</option>
            <option value="LISTED">Listed</option>
          </Select>
          <Input
            type="number"
            value={minGmp}
            onChange={(e) => setMinGmp(e.target.value)}
            placeholder="Min GMP (₹)"
          />
          <div className="flex gap-2">
            <Input
              type="number"
              value={minSub}
              onChange={(e) => setMinSub(e.target.value)}
              placeholder="Min Sub (x)"
            />
            <Button
              variant="outline"
              size="icon"
              title="Reset filters"
              onClick={() => {
                setSearch("");
                setCategory("");
                setStatusFilter(defaultStatus || "");
                setMinGmp("");
                setMinSub("");
              }}
            >
              <SlidersHorizontal className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </Card>

      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="h-56 rounded-xl bg-muted animate-pulse" />
          ))}
        </div>
      ) : ipos.length === 0 ? (
        <EmptyState title="No IPOs match your filters" description="Try clearing the search query or relaxing GMP/subscription filters." />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {ipos.map((ipo) => (
            <IpoCard key={ipo.id} ipo={ipo} onToggleWatchlist={(id) => watchlistMut.mutate(id)} />
          ))}
        </div>
      )}
    </div>
  );
};
