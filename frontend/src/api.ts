import type { AskResponse, Drawing, Project, SearchHit, Sheet } from "./types";

async function json<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`${res.status}: ${body}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  listProjects: () => fetch("/api/projects").then((r) => json<Project[]>(r)),

  createProject: (name: string) =>
    fetch("/api/projects", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name }),
    }).then((r) => json<Project>(r)),

  listDrawings: (projectId: number) =>
    fetch(`/api/projects/${projectId}/drawings`).then((r) => json<Drawing[]>(r)),

  uploadDrawing: (projectId: number, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return fetch(`/api/projects/${projectId}/drawings`, {
      method: "POST",
      body: form,
    }).then((r) => json<Drawing>(r));
  },

  listSheets: (drawingId: number) =>
    fetch(`/api/drawings/${drawingId}/sheets`).then((r) => json<Sheet[]>(r)),

  search: (q: string, projectId?: number) => {
    const params = new URLSearchParams({ q });
    if (projectId != null) params.set("project_id", String(projectId));
    return fetch(`/api/search?${params}`).then((r) => json<SearchHit[]>(r));
  },

  ask: (projectId: number, question: string) =>
    fetch(`/api/projects/${projectId}/ask`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    }).then((r) => json<AskResponse>(r)),
};
