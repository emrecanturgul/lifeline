import type { Mastery } from "@/lib/api";

// score is laplace-smoothed; 0.6 is the same "needs work" line the backend uses
const WEAK = 0.6;

export function PatternMap({ mastery }: { mastery: Mastery[] }) {
  const tried = mastery
    .filter((m) => m.attempts > 0)
    .sort((a, b) => a.score - b.score || b.attempts - a.attempts);
  const untried = mastery.filter((m) => m.attempts === 0);

  return (
    <section aria-labelledby="map-title">
      <h2 id="map-title" className="text-2xl font-bold">kalıp haritan</h2>

      {tried.length === 0 ? (
        <p className="mt-2 max-w-prose text-ink-soft">
          ilk bölümü oynadığında burası dolmaya başlar. hangi yapıları rahat kullandığını ve
          hangilerinde zorlandığını burada görürsün.
        </p>
      ) : (
        <ul className="mt-5 space-y-4">
          {tried.map((m) => {
            const weak = m.score < WEAK;
            return (
              <li key={m.code}>
                <div className="flex items-baseline justify-between gap-3">
                  <span lang="en" className="font-semibold">{m.title}</span>
                  <span className={`shrink-0 text-sm ${weak ? "text-plum" : "text-moss"}`}>
                    {weak ? "çalışılmalı" : "iyi gidiyor"}
                  </span>
                </div>
                <div className="mt-1.5 h-2.5 rounded-full bg-sheet" aria-hidden>
                  <div
                    className={`h-2.5 rounded-full ${weak ? "bg-plum" : "bg-moss"}`}
                    style={{ width: `${Math.round(m.score * 100)}%` }}
                  />
                </div>
                <span className="mt-1 block text-xs text-ink-soft">
                  {m.attempts} denemede {m.correct} doğru
                </span>
              </li>
            );
          })}
        </ul>
      )}

      {untried.length > 0 && (
        <details className="mt-6 text-sm">
          <summary className="cursor-pointer text-ink-soft">
            henüz karşılaşmadığın {untried.length} yapı
          </summary>
          <ul className="mt-3 flex flex-wrap gap-2">
            {untried.map((m) => (
              <li key={m.code} lang="en" className="rounded-full border border-line px-3 py-1">
                {m.title}
              </li>
            ))}
          </ul>
        </details>
      )}
    </section>
  );
}
