import React from "react";
import { TrendingUp, ShieldCheck, Users, PieChart } from "lucide-react";

export const AuthLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <div className="min-h-screen bg-background grid lg:grid-cols-2">
    <div className="hidden lg:flex flex-col justify-between bg-slate-950 p-12 text-white">
      <div className="flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600">
          <TrendingUp className="h-5 w-5 text-white" />
        </div>
        <div>
          <p className="text-lg font-bold tracking-tight">IPO Tracker Pro</p>
          <p className="text-xs text-slate-400">Indian Stock Market · NSE &amp; BSE</p>
        </div>
      </div>

      <div className="space-y-6">
        <h1 className="text-3xl font-bold leading-tight tracking-tight">
          Personal IPO Intelligence for serious retail &amp; family investors.
        </h1>
        <p className="text-sm text-slate-300 leading-relaxed max-w-md">
          Manage multiple family Demat accounts, track applications without duplicates, monitor unofficial GMP trends,
          verify allotments manually, and compute true listing-day net P&amp;L.
        </p>
        <div className="grid gap-4 pt-2">
          {[
            { icon: Users, title: "Multi-Applicant Profiles", desc: "Masked PAN & NSDL/CDSL Demat isolation across family members." },
            { icon: PieChart, title: "Net Listing P&L Engine", desc: "Tracks partial sells, brokerage, STT, taxes & unrealized gains." },
            { icon: ShieldCheck, title: "Privacy-First Security", desc: "No broker passwords, UPI PINs, or automated submission." },
          ].map((f) => (
            <div key={f.title} className="flex items-start gap-3">
              <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-slate-800 text-blue-400">
                <f.icon className="h-4 w-4" />
              </div>
              <div>
                <p className="text-sm font-semibold">{f.title}</p>
                <p className="text-xs text-slate-400">{f.desc}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      <p className="text-[11px] text-slate-500">
        Disclaimer: GMP data is unofficial &amp; speculative. Live exchange feeds may be delayed. Unavailable fields are shown honestly as &ldquo;Data unavailable&rdquo;.
      </p>
    </div>

    <div className="flex items-center justify-center p-6 sm:p-12">{children}</div>
  </div>
);
