import { FileText, Palette, ShieldCheck } from "lucide-react";

const FEATURES = [
  { icon: Palette, title: "Picks up the brand", text: "Logo, colours and fonts are read from the live website, including pages built with JavaScript." },
  { icon: ShieldCheck, title: "Checks its own copy", text: "Claims are compared with the pages they came from, and doubtful ones are flagged for you." },
  { icon: FileText, title: "Ready to send", text: "Preview on desktop or mobile, switch the theme, then download HTML or PDF." },
];

export default function Showcase() {
  return (
    <>
      <div className="mock glass mt-20 overflow-hidden rounded-2xl" aria-hidden="true">
        <div className="flex gap-2 border-b border-white/10 px-4 py-3">{[0, 1, 2].map((i) => <span key={i} className="h-2.5 w-2.5 rounded-full bg-white/20" />)}</div>
        <div className="grid gap-8 p-8 sm:grid-cols-[180px_1fr] sm:p-12">
          <div className="hidden space-y-4 border-r border-white/10 pr-6 sm:block">
            {["#6366f1", "#8b5cf6", "#22d3ee", "#e5e7eb"].map((c) => (
              <div key={c} className="flex items-center gap-3"><span className="h-8 w-8 rounded-lg" style={{ background: c }} /><span className="line flex-1" /></div>
            ))}
          </div>
          <div>
            <span className="block h-9 w-4/5 rounded-lg bg-white/80" />
            <span className="mt-3 block h-9 w-1/2 rounded-lg bg-white/80" />
            <span className="line mt-7 w-2/3" />
            <div className="mt-10 grid grid-cols-3 gap-4">
              {[0, 1, 2].map((i) => (
                <div key={i} className="space-y-3 border-t-2 border-indigo-400 pt-4"><span className="line w-3/4" /><span className="line" /><span className="line" /><span className="line w-1/2" /></div>
              ))}
            </div>
          </div>
        </div>
      </div>
      <div className="mt-24 grid gap-px overflow-hidden rounded-2xl border border-white/10 bg-white/10 md:grid-cols-3">
        {FEATURES.map(({ icon: Icon, title, text }) => (
          <div key={title} className="bg-[#08080c] p-8">
            <Icon size={22} className="text-indigo-300" />
            <h3 className="mt-5 font-semibold">{title}</h3>
            <p className="mt-2 text-sm leading-6 text-white/55">{text}</p>
          </div>
        ))}
      </div>
    </>
  );
}
