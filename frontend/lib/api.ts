// typed client for the lifeline fastapi backend (proxied under /api)

export type Profile = {
  id: string;
  display_name: string;
  city: string;
  occupation: string;
  living_situation: string;
  interests: string[];
  goal: string;
  level: string;
};

export type ProfileInput = Omit<Profile, "id" | "level">;

export type Chapter = {
  id: number;
  order_no: number;
  title: string;
  situation: string;
  teaser: string;
  target_patterns: string[];
};

export type Message = {
  id: number;
  role: "narrator" | "character" | "learner";
  content: string;
  created_at: string;
};

export type ChoiceOption = { intent: string; label: string };

export type Feedback = {
  summary: string;
  went_well: string[];
  practice: { pattern_code: string; tip: string; example: string }[];
};

export type Scene = {
  id: string;
  profile_id: string;
  chapter: Chapter;
  status: "active" | "finished";
  setting: string;
  characters: { name: string; role: string; personality: string }[];
  beat_index: number;
  total_beats: number;
  messages: Message[];
  choice: { prompt: string; options: ChoiceOption[] } | null;
  feedback: Feedback | null;
  total_cost_usd: string;
};

export type Mastery = {
  code: string;
  title: string;
  score: number;
  attempts: number;
  correct: number;
};

export type Recommended = {
  chapter_id: number;
  weak_patterns: { code: string; title: string }[];
  replay: boolean;
};

export type Progress = {
  finished_chapter_ids: number[];
  active_scene_id: string | null;
  recommended: Recommended | null;
};

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

export const ACCESS_KEY = "lifeline.access";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const code = typeof window === "undefined" ? null : localStorage.getItem(ACCESS_KEY);
  const res = await fetch(`/api${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(code ? { "x-access-code": code } : {}),
      ...init?.headers,
    },
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const detail = typeof body.detail === "string" ? body.detail : res.statusText;
    throw new ApiError(res.status, detail);
  }
  return res.json() as Promise<T>;
}

const post = <T>(path: string, body: unknown) =>
  request<T>(path, { method: "POST", body: JSON.stringify(body) });

export const api = {
  createProfile: (data: ProfileInput) => post<Profile>("/profiles", data),
  getProfile: (id: string) => request<Profile>(`/profiles/${id}`),
  chapters: () => request<Chapter[]>("/chapters"),
  progress: (profileId: string) => request<Progress>(`/profiles/${profileId}/progress`),
  mastery: (profileId: string) => request<Mastery[]>(`/profiles/${profileId}/mastery`),
  startScene: (profileId: string, chapterId: number) =>
    post<Scene>("/scenes", { profile_id: profileId, chapter_id: chapterId }),
  getScene: (id: string) => request<Scene>(`/scenes/${id}`),
  say: (sceneId: string, content: string) =>
    post<Scene>(`/scenes/${sceneId}/messages`, { content }),
  choose: (sceneId: string, intent: string) =>
    post<Scene>(`/scenes/${sceneId}/choice`, { intent }),
};
