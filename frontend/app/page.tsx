"use client";

import { useEffect, useState } from "react";
import { Home } from "@/components/Home";
import { Onboarding } from "@/components/Onboarding";
import { SceneView } from "@/components/SceneView";
import { api, type Profile, type Scene } from "@/lib/api";

const PROFILE_KEY = "lifeline.profile";

type View = { name: "loading" } | { name: "onboarding" } | { name: "home" } | { name: "scene"; scene: Scene };

export default function Page() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [view, setView] = useState<View>({ name: "loading" });

  useEffect(() => {
    let cancelled = false;
    async function boot() {
      const id = localStorage.getItem(PROFILE_KEY);
      const p = id ? await api.getProfile(id).catch(() => null) : null;
      if (cancelled) return;
      setProfile(p);
      setView(p ? { name: "home" } : { name: "onboarding" });
    }
    void boot();
    return () => {
      cancelled = true;
    };
  }, []);

  function leaveScene() {
    setView({ name: "home" });
  }

  if (view.name === "loading") return null;

  if (view.name === "onboarding" || !profile) {
    return (
      <Onboarding
        onDone={(p) => {
          localStorage.setItem(PROFILE_KEY, p.id);
          setProfile(p);
          setView({ name: "home" });
        }}
      />
    );
  }

  if (view.name === "scene") {
    return <SceneView key={view.scene.id} initial={view.scene} onExit={leaveScene} />;
  }

  return (
    <Home
      profile={profile}
      onPlay={(scene) => setView({ name: "scene", scene })}
      onReset={() => {
        localStorage.removeItem(PROFILE_KEY);
        setProfile(null);
        setView({ name: "onboarding" });
      }}
    />
  );
}
