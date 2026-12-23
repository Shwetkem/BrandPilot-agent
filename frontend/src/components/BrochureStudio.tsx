import { Download, ExternalLink, FileText, Monitor, RefreshCw, Smartphone } from "lucide-react";
import { useState } from "react";

export default function BrochureStudio({ runId }: { runId: number }) {
  const [mobile, setMobile] = useState(false);
  const [version, setVersion] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const site = `/api/runs/${runId}/site`;

  async function regenerate() {
    setLoading(true);
    setError("");
    try {
      const res = await fetch(`/api/runs/${runId}/theme`, { method: "POST" });
      if (!res.ok) throw new Error();
      setVersion((v) => v + 1);
    } catch {
      setError("The theme did not change. Check the backend terminal, then try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="mt-12">
      <div className="glass mx-auto mb-5 flex w-fit max-w-full flex-wrap justify-center gap-1 rounded-3xl p-1.5">
        <button className={`btn ${mobile ? "" : "bg-white/15"}`} onClick={() => setMobile(false)} aria-pressed={!mobile}><Monitor size={16} /> Desktop</button>
        <button className={`btn ${mobile ? "bg-white/15" : ""}`} onClick={() => setMobile(true)} aria-pressed={mobile}><Smartphone size={16} /> Mobile</button>
        <button className="btn" onClick={regenerate} disabled={loading}><RefreshCw size={16} className={loading ? "animate-spin" : ""} /> New theme</button>
        <a className="btn" href={site} target="_blank" rel="noreferrer"><ExternalLink size={16} /> Full screen</a>
        <a className="btn" href={`${site}?download=true`}><Download size={16} /> Download HTML</a>
        <a className="btn bg-white text-slate-950 hover:!bg-indigo-100" href={`/api/runs/${runId}/pdf`}><FileText size={16} /> Download PDF</a>
      </div>
      {error && <p role="alert" className="mb-3 text-center text-rose-300">{error}</p>}
      <div className="glass mx-auto overflow-hidden rounded-3xl shadow-2xl transition-all duration-500" style={{ maxWidth: mobile ? 392 : "100%" }}>
        <div className="flex gap-2 px-5 py-3">{[0, 1, 2].map((i) => <span key={i} className="h-3 w-3 rounded-full bg-white/25" />)}</div>
        <iframe key={version} title="Brochure preview" src={site} sandbox="allow-popups allow-popups-to-escape-sandbox" className="block h-[80vh] w-full bg-white" />
      </div>
    </section>
  );
}
