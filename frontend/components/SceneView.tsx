"use client";

import { useEffect, useRef, useState } from "react";
import { api, type Message, type Scene } from "@/lib/api";

/** beats are a real sequence, so a path of steps is honest structure here */
function BeatPath({ scene }: { scene: Scene }) {
  return (
    <ol className="flex items-center gap-2" aria-label={`bölüm ilerlemesi: ${scene.beat_index + 1}/${scene.total_beats}`}>
      {Array.from({ length: scene.total_beats }, (_, i) => {
        const done = i < scene.beat_index || scene.status === "finished";
        const now = i === scene.beat_index && scene.status !== "finished";
        return (
          <li
            key={i}
            className={`h-2 flex-1 rounded-full ${done ? "bg-ink" : now ? "bg-lamp" : "bg-line"}`}
          />
        );
      })}
    </ol>
  );
}

function Line({ m, speaker }: { m: Message; speaker: string }) {
  if (m.role === "narrator") {
    return <p className="mx-auto max-w-md text-center text-sm italic text-ink-soft">{m.content}</p>;
  }
  const mine = m.role === "learner";
  return (
    <div className={`flex ${mine ? "justify-end" : "justify-start"}`}>
      <div className={`max-w-[80%] ${mine ? "text-right" : ""}`}>
        <span className="block text-xs font-semibold text-ink-soft">{mine ? "sen" : speaker}</span>
        <p
          lang="en"
          className={`mt-1 inline-block rounded-2xl px-4 py-2 text-left ${
            mine ? "rounded-br-sm bg-ink text-paper" : "rounded-bl-sm bg-sheet"
          }`}
        >
          {m.content}
        </p>
      </div>
    </div>
  );
}

export function SceneView({
  initial,
  onExit,
}: {
  initial: Scene;
  onExit: (scene: Scene) => void;
}) {
  const [scene, setScene] = useState(initial);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement>(null);
  const speaker = scene.characters[0]?.name ?? "karakter";

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [scene.messages.length, scene.choice, scene.feedback]);

  async function run(action: () => Promise<Scene>) {
    setBusy(true);
    setError(null);
    try {
      setScene(await action());
    } catch (e) {
      setError(e instanceof Error ? e.message : "bir şey ters gitti, tekrar dene");
    } finally {
      setBusy(false);
    }
  }

  function send(e: React.FormEvent) {
    e.preventDefault();
    const text = draft.trim();
    if (!text) return;
    setDraft("");
    void run(() => api.say(scene.id, text));
  }

  const finished = scene.status === "finished";

  return (
    <main className="mx-auto flex min-h-screen max-w-2xl flex-col px-5 py-6">
      <header className="space-y-3">
        <div className="flex items-center justify-between gap-4">
          <button onClick={() => onExit(scene)} className="text-sm font-semibold underline underline-offset-4">
            hikâyeme dön
          </button>
          <span className="text-xs text-ink-soft">bu sahnenin maliyeti ${Number(scene.total_cost_usd).toFixed(4)}</span>
        </div>
        <h1 className="text-3xl font-extrabold">{scene.chapter.title}</h1>
        <BeatPath scene={scene} />
      </header>

      <section aria-live="polite" className="mt-8 flex-1 space-y-5">
        {scene.messages.map((m) => (
          <Line key={m.id} m={m} speaker={speaker} />
        ))}
        {busy && <p className="text-sm text-ink-soft">{speaker} yazıyor…</p>}
        <div ref={endRef} />
      </section>

      {error && <p role="alert" className="mt-4 text-plum">{error}</p>}

      {scene.choice && !finished && (
        <section
          aria-labelledby="decision"
          className="decision-rise mt-6 rounded-2xl bg-lamp p-5 text-ink"
        >
          <h2 id="decision" className="text-xl font-bold">
            <span lang="en">{scene.choice.prompt}</span>
          </h2>
          <p className="mt-1 text-sm text-lamp-deep">hikâye buradan ikiye ayrılıyor. ne yaparsın?</p>
          <div className="mt-4 grid gap-2 sm:grid-cols-2">
            {scene.choice.options.map((o) => (
              <button
                key={o.intent}
                disabled={busy}
                onClick={() => run(() => api.choose(scene.id, o.intent))}
                className="rounded-xl bg-sheet px-4 py-3 text-left font-semibold hover:bg-paper disabled:opacity-60"
              >
                <span lang="en">{o.label}</span>
              </button>
            ))}
          </div>
        </section>
      )}

      {finished && scene.feedback && (
        <section aria-labelledby="fb" className="mt-8 rounded-2xl bg-sheet p-6">
          <h2 id="fb" className="text-2xl font-bold">sahne bitti</h2>
          <p className="mt-3">{scene.feedback.summary}</p>
          {scene.feedback.went_well.length > 0 && (
            <>
              <h3 className="mt-5 font-bold">iyi giden</h3>
              <ul className="mt-2 list-disc space-y-1 pl-5">
                {scene.feedback.went_well.map((w) => <li key={w}>{w}</li>)}
              </ul>
            </>
          )}
          {scene.feedback.practice.length > 0 && (
            <>
              <h3 className="mt-5 font-bold">sıradaki adım</h3>
              <ul className="mt-2 space-y-3">
                {scene.feedback.practice.map((p) => (
                  <li key={p.pattern_code}>
                    {p.tip}
                    <span lang="en" className="mt-1 block italic text-ink-soft">“{p.example}”</span>
                  </li>
                ))}
              </ul>
            </>
          )}
          <button onClick={() => onExit(scene)} className="mt-6 rounded-md bg-ink px-5 py-3 font-semibold text-paper">
            hikâyeme dön
          </button>
        </section>
      )}

      {!finished && !scene.choice && (
        <form onSubmit={send} className="sticky bottom-0 mt-6 flex gap-2 bg-paper py-3">
          <label htmlFor="say" className="sr-only">ingilizce cevabın</label>
          <input
            id="say"
            lang="en"
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            maxLength={600}
            autoComplete="off"
            placeholder={`${speaker} ile ingilizce konuş…`}
            className="flex-1 rounded-full border border-line bg-sheet px-5 py-3"
          />
          <button
            type="submit"
            disabled={busy || !draft.trim()}
            className="rounded-full bg-ink px-6 font-semibold text-paper disabled:opacity-50"
          >
            gönder
          </button>
        </form>
      )}
    </main>
  );
}
