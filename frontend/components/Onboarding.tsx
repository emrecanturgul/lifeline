"use client";

import { useState } from "react";
import { api, type Profile } from "@/lib/api";

const FIELDS = [
  { name: "display_name", label: "adın", placeholder: "Ayşe" },
  { name: "city", label: "hangi şehirde yaşıyorsun?", placeholder: "İzmir" },
  { name: "occupation", label: "ne iş yapıyorsun?", placeholder: "hemşire" },
  { name: "living_situation", label: "kiminle / nerede yaşıyorsun?", placeholder: "bir ev arkadaşıyla, küçük bir dairede" },
  { name: "interests", label: "ilgi alanların (virgülle ayır)", placeholder: "koşu, yemek, dizi" },
  { name: "goal", label: "ingilizceyi ne için istiyorsun?", placeholder: "yabancı hastalarla rahat konuşmak" },
] as const;

export function Onboarding({ onDone }: { onDone: (p: Profile) => void }) {
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(form: FormData) {
    setBusy(true);
    setError(null);
    const value = (k: string) => String(form.get(k) ?? "").trim();
    try {
      const profile = await api.createProfile({
        display_name: value("display_name"),
        city: value("city"),
        occupation: value("occupation"),
        living_situation: value("living_situation"),
        interests: value("interests").split(",").map((s) => s.trim()).filter(Boolean).slice(0, 8),
        goal: value("goal"),
      });
      onDone(profile);
    } catch (e) {
      setError(e instanceof Error ? `profil kaydedilemedi: ${e.message}` : "profil kaydedilemedi");
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto max-w-xl px-6 py-16">
      <h1 className="text-5xl font-extrabold">hayatını kur</h1>
      <p className="mt-4 max-w-prose text-ink-soft">
        hikâyen senin şehrinde, senin işinde ve senin evinde geçecek. karakterler seni tanıyacak.
      </p>
      <form action={submit} className="mt-10 space-y-6">
        {FIELDS.map((f) => (
          <label key={f.name} className="block">
            <span className="block font-semibold">{f.label}</span>
            <input
              name={f.name}
              required={f.name !== "interests"}
              placeholder={f.placeholder}
              className="mt-2 w-full rounded-md border border-line bg-sheet px-4 py-3 placeholder:text-ink-soft/50"
            />
          </label>
        ))}
        {error && <p role="alert" className="text-plum">{error}</p>}
        <button
          type="submit"
          disabled={busy}
          className="rounded-md bg-ink px-6 py-3 font-semibold text-paper disabled:opacity-60"
        >
          {busy ? "kaydediliyor…" : "hikâyeme başla"}
        </button>
      </form>
    </main>
  );
}
