import type { Mastery } from "@/lib/api";

// score is laplace-smoothed: 0.5 means "no data yet"
function tone(m: Mastery) {
  if (m.attempts === 0) return { bar: "bg-line", text: "henüz denemedin" };
  if (m.score >= 0.6) return { bar: "bg-moss", text: `${m.correct}/${m.attempts} doğru` };
  return { bar: "bg-plum", text: `${m.correct}/${m.attempts} doğru · çalışılmalı` };
}

export function PatternMap({ mastery }: { mastery: Mastery[] }) {
  const sorted = [...mastery].sort((a, b) => b.attempts - a.attempts || b.score - a.score);
  return (
    <section aria-labelledby="map-title">
      <h2 id="map-title" className="text-2xl font-bold">kalıp haritan</h2>
      <p className="mt-1 text-sm text-ink-soft">oynadıkça hangi yapıları rahat kullandığını gösterir.</p>
      <ul className="mt-5 space-y-3">
        {sorted.map((m) => {
          const t = tone(m);
          return (
            <li key={m.code}>
              <div className="flex items-baseline justify-between gap-3 text-sm">
                <span className="font-semibold">{m.title}</span>
                <span className="shrink-0 text-ink-soft">{t.text}</span>
              </div>
              <div className="mt-1 h-2 rounded-full bg-sheet" aria-hidden>
                <div
                  className={`h-2 rounded-full ${t.bar}`}
                  style={{ width: `${m.attempts ? Math.round(m.score * 100) : 4}%` }}
                />
              </div>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
