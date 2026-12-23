import { useRef, useState } from "react";
import AgentTrace from "./components/AgentTrace";
import BrochureStudio from "./components/BrochureStudio";
import CommandBar from "./components/CommandBar";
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
      <main className="mx-auto max-w-6xl px-5 pb-20">
        <header className="display py-6 text-xl font-extrabold">BrandPilot</header>
        <div className={`text-center ${idle ? "pt-10 sm:pt-16" : "pt-2"}`}>
          {idle && (
            <>
              <h1 className="display mx-auto max-w-4xl text-5xl font-extrabold leading-[0.98] sm:text-7xl">Their website in. A brochure worth sending out.</h1>
              <p className="mx-auto mb-10 mt-6 max-w-xl text-lg text-white/65">BrandPilot reads a company's site, picks up its colours and logo, writes the copy and checks it against the source.</p>
            </>
          )}
          <CommandBar busy={busy} onRun={run} />
          {error && <p role="alert" className="mt-4 text-rose-300">{error}</p>}
          {claims.length > 0 && <p className="mx-auto mt-4 max-w-2xl text-sm text-amber-200">Check these before sending: {claims.join(" | ")}</p>}
        </div>
        {busy && <AgentTrace events={events} />}
        {result?.run_id && <BrochureStudio key={result.run_id} runId={result.run_id} />}
        {idle && (
          <div className="fan relative mx-auto mt-16 flex h-72 justify-center" aria-hidden="true">
            {[["l", "#19c8d9"], ["r", "#a24bff"], ["", "#4f6bff"]].map(([side, color]) => (
              <div key={color} className={`sheet ${side}`}><b style={{ background: color }} /><i style={{ width: "85%" }} /><i /><i style={{ width: "70%" }} /><i /><i style={{ width: "45%" }} /></div>
            ))}
          </div>
        )}
      </main>
    </>
  );
}
