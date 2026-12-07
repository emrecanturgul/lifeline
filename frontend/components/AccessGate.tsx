"use client";

import { useState } from "react";
import { ACCESS_KEY, ApiError, api } from "@/lib/api";

export function AccessGate({ onOpen }: { onOpen: () => void }) {
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(form: FormData) {
    setBusy(true);
    setError(null);
    localStorage.setItem(ACCESS_KEY, String(form.get("code") ?? "").trim());
    try {
      await api.chapters();
      onOpen();
    } catch (e) {
      localStorage.removeItem(ACCESS_KEY);
      setError(e instanceof ApiError && e.status === 401 ? "kod yanlış, tekrar dene." : "sunucuya ulaşılamadı.");
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto flex min-h-screen max-w-md flex-col justify-center px-6">
      <h1 className="text-5xl font-extrabold">lifeline</h1>
      <p className="mt-4 text-ink-soft">
        kendi hayatında geçen bir hikâyeyle ingilizce konuş. bu bir demo; devam etmek için erişim kodunu gir.
      </p>
      <form action={submit} className="mt-8 flex gap-2">
        <label htmlFor="code" className="sr-only">erişim kodu</label>
        <input
          id="code"
          name="code"
          type="password"
          required
          autoComplete="off"
          placeholder="erişim kodu"
          className="flex-1 rounded-md border border-line bg-sheet px-4 py-3"
        />
        <button type="submit" disabled={busy} className="rounded-md bg-ink px-5 font-semibold text-paper disabled:opacity-60">
          {busy ? "…" : "gir"}
        </button>
      </form>
      {error && <p role="alert" className="mt-3 text-plum">{error}</p>}
    </main>
  );
}
