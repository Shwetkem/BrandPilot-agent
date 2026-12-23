import type { AgentEvent } from "../types/agent";

const STEPS = ["Reading the site", "Finding the brand", "Researching", "Writing", "Fact-checking"];

export default function AgentTrace({ events }: { events: AgentEvent[] }) {
  const step = events.length ? events[events.length - 1].step : 1;
  const brand = events.find((e) => e.step === 2)?.data;
  const mark = brand?.logo || brand?.favicon;
  // steps 2 and 3 report finished work, so the next one is already running
  const active = step === 2 || step === 3 ? step : step - 1;

  return (
    <section className="mx-auto mt-12 max-w-3xl" aria-live="polite">
      <div className="grid grid-cols-5 gap-2">
        {STEPS.map((name, i) => (
          <div key={name}>
            <div className={`h-1.5 rounded-full ${i < active ? "bg-white" : i === active ? "animate-pulse bg-white/60" : "bg-white/12"}`} />
            <p className={`mt-2 text-xs font-semibold ${i > active ? "text-white/35" : ""} ${i !== active ? "hidden sm:block" : ""}`}>{name}</p>
          </div>
        ))}
      </div>
      {brand && (
        <div className="glass mt-8 rounded-3xl p-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <h2 className="display text-2xl font-extrabold">Brand found</h2>
            {mark && <img src={mark} alt="Company logo" className="h-10 max-w-48 rounded-lg bg-white p-2" />}
          </div>
          <div className="mt-5 flex h-24 overflow-hidden rounded-2xl">
            {brand.colors?.map((c) => <div key={c} style={{ background: c }} title={c} className="flex-1 transition-all hover:flex-[2]" />)}
          </div>
          <p className="mt-4 text-sm text-white/60">{brand.fonts?.join(", ")}</p>
        </div>
      )}
    </section>
  );
}
