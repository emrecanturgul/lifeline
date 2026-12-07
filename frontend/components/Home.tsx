"use client";

import { useEffect, useState } from "react";
import { PatternMap } from "@/components/PatternMap";
import { api, type Chapter, type Mastery, type Profile, type Recommended, type Scene } from "@/lib/api";

export function Home({
  profile,
  onPlay,
  onReset,
}: {
  profile: Profile;
  onPlay: (scene: Scene) => void;
  onReset: () => void;
}) {
  const [chapters, setChapters] = useState<Chapter[]>([]);
  const [mastery, setMastery] = useState<Mastery[]>([]);
  const [finished, setFinished] = useState<number[]>([]);
  const [activeScene, setActiveScene] = useState<string | null>(null);
  const [recommended, setRecommended] = useState<Recommended | null>(null);
  const [loaded, setLoaded] = useState(false);
  const [starting, setStarting] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.chapters(), api.mastery(profile.id), api.progress(profile.id)])
      .then(([c, m, p]) => {
        setChapters(c);
        setMastery(m);
        setFinished(p.finished_chapter_ids);
        setActiveScene(p.active_scene_id);
        setRecommended(p.recommended);
        setLoaded(true);
      })
      .catch((e: Error) => setError(`hikâye yüklenemedi: ${e.message}. sunucu çalışıyor mu?`));
  }, [profile.id]);

  // the backend picks the next chapter from the learner's weak patterns (hidden curriculum)
  const next = chapters.find((c) => c.id === recommended?.chapter_id);

  async function resume(sceneId: string) {
    setError(null);
    try {
      onPlay(await api.getScene(sceneId));
    } catch (e) {
      setError(e instanceof Error ? `sahne açılamadı: ${e.message}` : "sahne açılamadı");
    }
  }

  async function start(chapter: Chapter) {
    setStarting(chapter.id);
    setError(null);
    try {
      onPlay(await api.startScene(profile.id, chapter.id));
    } catch (e) {
      setError(e instanceof Error ? `bölüm başlatılamadı: ${e.message}` : "bölüm başlatılamadı");
      setStarting(null);
    }
  }

  return (
    <main className="mx-auto grid max-w-5xl gap-12 px-6 py-12 md:grid-cols-[1.4fr_1fr]">
      <div>
        <h1 className="text-5xl font-extrabold">senin hikâyen</h1>
        <p className="mt-3 text-ink-soft">
          {profile.display_name}, {profile.city}. {profile.occupation}.
        </p>
        {error && <p role="alert" className="mt-6 text-plum">{error}</p>}
        {activeScene && (
          <button
            onClick={() => resume(activeScene)}
            className="mt-6 rounded-md bg-lamp px-5 py-3 font-semibold text-ink"
          >
            yarım kalan sahneye dön
          </button>
        )}

        {!loaded && !error && (
          <p className="mt-10 text-ink-soft" role="status">hikâyen yükleniyor…</p>
        )}
        <ol className="mt-10 space-y-1 border-l-2 border-line pl-6" hidden={!loaded}>
          {chapters.map((c) => {
            const done = finished.includes(c.id);
            const isNext = next?.id === c.id;
            return (
              <li key={c.id} className="relative py-4">
                <span
                  aria-hidden
                  className={`absolute -left-[33px] top-6 h-4 w-4 rounded-full border-2 ${
                    done ? "border-ink bg-ink" : isNext ? "border-ink bg-lamp" : "border-line bg-paper"
                  }`}
                />
                <h2 lang="en" className={`text-2xl font-bold ${!done && !isNext ? "text-ink-soft" : ""}`}>
                  {c.title}
                </h2>
                <p className="mt-1 max-w-prose text-ink-soft">{c.teaser || c.situation}</p>
                {isNext && recommended && recommended.weak_patterns.length > 0 && (
                  <p className="mt-2 max-w-prose text-sm">
                    {recommended.replay ? "tekrar için önerilen. " : "sıradaki bölüm olarak seçildi. "}
                    zorlandığın yapıyı çalıştırır: <span lang="en" className="font-semibold">{recommended.weak_patterns[0].title}</span>
                  </p>
                )}
                {(isNext || done) && (
                  <button
                    onClick={() => start(c)}
                    disabled={starting !== null}
                    className={`mt-3 rounded-md px-5 py-2 font-semibold disabled:opacity-60 ${
                      isNext ? "bg-ink text-paper" : "border border-ink"
                    }`}
                  >
                    {starting === c.id ? "sahne hazırlanıyor…" : isNext ? "bölümü oyna" : "tekrar oyna"}
                  </button>
                )}
              </li>
            );
          })}
        </ol>
      </div>

      <aside className="md:pt-24">
        {loaded && <PatternMap mastery={mastery} />}
        <button onClick={onReset} className="mt-10 text-sm text-ink-soft underline underline-offset-4">
          yeni bir hayat kur
        </button>
      </aside>
    </main>
  );
}
