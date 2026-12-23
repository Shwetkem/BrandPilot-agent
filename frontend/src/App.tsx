import { useRef, useState } from "react";
import AgentTrace from "./components/AgentTrace";
import BrochureStudio from "./components/BrochureStudio";
import CommandBar from "./components/CommandBar";
import Showcase from "./components/Showcase";
import type { AgentEvent, Goal } from "./types/agent";

export default function App() {
  const [events, setEvents] = useState<AgentEvent[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const source = useRef<EventSource | null>(null);

  function run(url: string, goal: Goal) {
    source.current?.close();
    setEvents([]);
    setError("");
    setBusy(true);
    const es = new EventSource(`/api/generate?${new URLSearchParams({ url, goal })}`);
    source.current = es;
    // always close: EventSource would otherwise reconnect and start a new paid run
    const stop = (message = "") => { es.close(); setBusy(false); setError(message); };
    es.onmessage = (msg) => {
      const event: AgentEvent = JSON.parse(msg.data);
      setEvents((all) => [...all, event]);
      if (event.step === 6) stop();
    };
    es.addEventListener("failed", (msg) => stop(`Run failed: ${JSON.parse((msg as MessageEvent).data).error}`));
    es.onerror = () => stop("Could not run. Check the URL and that the backend is running.");
  }

  const result = events.find((e) => e.step === 6)?.data;
  const claims = result?.fact_check?.unsupported_claims ?? [];

  const colors = events.find((e) => e.step === 2)?.data?.colors ?? [];
  // only colourful brand colours light the background; greys and near-blacks would look dull
  const vivid = colors.filter((c) => {
    const rgb = [1, 3, 5].map((n) => parseInt(c.slice(n, n + 2), 16));
    return Math.max(...rgb) - Math.min(...rgb) > 60;
  });
  const aura = Object.fromEntries(vivid.slice(0, 3).map((c, n) => [["--a", "--b", "--c"][n], c]));
  const idle = !busy && !result?.run_id;

  return (
    <>
      <div className="aura" style={aura} />
      <div className="grid-bg" />
      <main className="mx-auto max-w-6xl px-5 pb-20">
        <header className="flex items-center justify-between border-b border-white/10 py-5">
          <span className="flex items-center gap-2.5 text-lg font-semibold tracking-tight"><span className="h-6 w-6 rounded-md bg-gradient-to-br from-indigo-400 to-violet-600" />BrandPilot</span>
          {!idle && !busy && <button className="btn border border-white/15" onClick={() => setEvents([])}>New brochure</button>}
        </header>
        <div className={`text-center ${idle ? "pt-10 sm:pt-16" : "pt-2"}`}>
          {idle && (
            <>
              <h1 className="display shine mx-auto max-w-4xl pb-2 text-5xl font-semibold leading-[1.02] sm:text-7xl">Turn any website into a brochure that looks on-brand</h1>
              <p className="mx-auto mb-10 mt-6 max-w-xl text-lg text-white/65">BrandPilot reads a company's site, picks up its colours and logo, writes the copy and checks it against the source.</p>
            </>
          )}
          <CommandBar busy={busy} onRun={run} />
          {error && <p role="alert" className="mt-4 text-rose-300">{error}</p>}
          {claims.length > 0 && <p className="mx-auto mt-4 max-w-2xl text-sm text-amber-200">Check these before sending: {claims.join(" | ")}</p>}
        </div>
        {busy && <AgentTrace events={events} />}
        {result?.run_id && <BrochureStudio key={result.run_id} runId={result.run_id} />}
        {idle && <Showcase />}
      </main>
    </>
  );
}
