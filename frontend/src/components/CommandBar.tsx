import { ArrowRight, Globe, Loader2 } from "lucide-react";
import { useState } from "react";
import type { Goal } from "../types/agent";

const GOALS: Goal[] = ["Sales", "Investor", "Recruiting", "Ad Campaign"];

export default function CommandBar({ busy, onRun }: { busy: boolean; onRun: (url: string, goal: Goal) => void }) {
  const [url, setUrl] = useState("");
  const [goal, setGoal] = useState<Goal>("Sales");
  const submit = () => { if (url.trim() && !busy) onRun(url.trim(), goal); };

  return (
    <div className="mx-auto max-w-3xl">
      <div className="glass flex items-center gap-3 rounded-full p-2 pl-6 shadow-2xl focus-within:border-white/50">
        <Globe size={20} className="shrink-0 text-white/50" />
        <input aria-label="Company website" className="min-w-0 flex-1 bg-transparent py-3 text-lg outline-none placeholder:text-white/35"
          placeholder="company.com" value={url} onChange={(e) => setUrl(e.target.value)} onKeyDown={(e) => e.key === "Enter" && submit()} />
        <button onClick={submit} disabled={busy} className="flex items-center gap-2 rounded-full bg-white px-6 py-3 font-bold text-slate-950 hover:bg-indigo-100 disabled:opacity-60">
          {busy ? <Loader2 size={18} className="animate-spin" /> : <ArrowRight size={18} />}
          <span className="hidden sm:inline">{busy ? "Building" : "Build brochure"}</span>
        </button>
      </div>
      <div className="mt-4 flex flex-wrap justify-center gap-2" role="group" aria-label="Brochure goal">
        {GOALS.map((g) => (
          <button key={g} onClick={() => setGoal(g)} aria-pressed={goal === g}
            className={`rounded-full border px-4 py-1.5 text-sm font-semibold ${goal === g ? "border-white bg-white/15" : "border-white/15 text-white/60 hover:text-white"}`}>{g}</button>
        ))}
      </div>
    </div>
  );
}
