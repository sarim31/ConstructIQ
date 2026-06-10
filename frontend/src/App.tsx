import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import type { AskResponse, Drawing, Project, SearchHit, Sheet } from "./types";

function disciplineClass(d: string | null): string {
  if (d === "Architectural") return "badge arch";
  if (d === "Structural") return "badge struct";
  if (d === "Mechanical") return "badge mech";
  return "badge";
}

export default function App() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [projectId, setProjectId] = useState<number | null>(null);
  const [newName, setNewName] = useState("");
  const [drawings, setDrawings] = useState<Drawing[]>([]);
  const [sheets, setSheets] = useState<Sheet[]>([]);
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<SearchHit[] | null>(null);
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<AskResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const refreshDrawings = useCallback(async (pid: number) => {
    const ds = await api.listDrawings(pid);
    setDrawings(ds);
    const allSheets = await Promise.all(ds.map((d) => api.listSheets(d.id)));
    setSheets(allSheets.flat());
  }, []);

  useEffect(() => {
    api.listProjects().then(setProjects).catch((e) => setError(String(e)));
  }, []);

  useEffect(() => {
    if (projectId != null) {
      setHits(null);
      setAnswer(null);
      refreshDrawings(projectId).catch((e) => setError(String(e)));
    }
  }, [projectId, refreshDrawings]);

  const run = async (fn: () => Promise<void>) => {
    setBusy(true);
    setError("");
    try {
      await fn();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="app">
      <header className="app-header">
        <h1>🏗️ ConstructIQ</h1>
        <span className="tag">Drawing Intelligence — Phase 1</span>
      </header>

      <section className="panel">
        <h2>Project</h2>
        <div className="row">
          <select
            value={projectId ?? ""}
            onChange={(e) => setProjectId(e.target.value ? Number(e.target.value) : null)}
          >
            <option value="">— select project —</option>
            {projects.map((p) => (
              <option key={p.id} value={p.id}>{p.name}</option>
            ))}
          </select>
          <input
            type="text"
            placeholder="New project name"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
          />
          <button
            disabled={busy || !newName.trim()}
            onClick={() =>
              run(async () => {
                const p = await api.createProject(newName.trim());
                setProjects((prev) => [p, ...prev]);
                setProjectId(p.id);
                setNewName("");
              })
            }
          >
            Create
          </button>
        </div>
      </section>

      {projectId != null && (
        <>
          <section className="panel">
            <h2>Drawing Sets</h2>
            <div className="row">
              <input
                type="file"
                accept="application/pdf"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file)
                    run(async () => {
                      await api.uploadDrawing(projectId, file);
                      await refreshDrawings(projectId);
                    });
                  e.target.value = "";
                }}
              />
              {busy && <span className="muted">Ingesting…</span>}
            </div>
            <p className="muted">
              {drawings.length} drawing set(s), {sheets.length} sheet(s) indexed
            </p>
            {sheets.length > 0 && (
              <table>
                <thead>
                  <tr>
                    <th>Sheet</th><th>Title</th><th>Discipline</th><th>Rev</th><th>Page</th>
                  </tr>
                </thead>
                <tbody>
                  {sheets.map((s) => (
                    <tr key={s.id}>
                      <td><strong>{s.sheet_number ?? "—"}</strong></td>
                      <td>{s.title ?? "—"}</td>
                      <td>
                        {s.discipline ? (
                          <span className={disciplineClass(s.discipline)}>{s.discipline}</span>
                        ) : "—"}
                      </td>
                      <td>{s.revision ?? "—"}</td>
                      <td>{s.page_number}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>

          <section className="panel">
            <h2>Search Sheets</h2>
            <div className="row">
              <input
                type="text"
                placeholder='e.g. "door schedule" or "footing"'
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && query.trim())
                    run(async () => setHits(await api.search(query.trim(), projectId)));
                }}
              />
              <button
                disabled={busy || query.trim().length < 2}
                onClick={() => run(async () => setHits(await api.search(query.trim(), projectId)))}
              >
                Search
              </button>
            </div>
            {hits != null && (
              hits.length === 0 ? (
                <p className="muted">No matches.</p>
              ) : (
                <table>
                  <thead>
                    <tr><th>Sheet</th><th>Match</th></tr>
                  </thead>
                  <tbody>
                    {hits.map((h, i) => (
                      <tr key={i}>
                        <td>
                          <strong>{h.sheet.sheet_number ?? `p.${h.sheet.page_number}`}</strong>
                          <div className="muted">{h.sheet.title}</div>
                        </td>
                        <td
                          className="snippet"
                          dangerouslySetInnerHTML={{ __html: h.snippet }}
                        />
                      </tr>
                    ))}
                  </tbody>
                </table>
              )
            )}
          </section>

          <section className="panel">
            <h2>Ask the Drawings</h2>
            <div className="row">
              <input
                type="text"
                style={{ flex: 1 }}
                placeholder='e.g. "What is the fire rating of door 101A?"'
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && question.trim().length >= 3)
                    run(async () => setAnswer(await api.ask(projectId, question.trim())));
                }}
              />
              <button
                disabled={busy || question.trim().length < 3}
                onClick={() => run(async () => setAnswer(await api.ask(projectId, question.trim())))}
              >
                Ask
              </button>
            </div>
            {answer && (
              <>
                <div className="answer">{answer.answer}</div>
                <p className="muted">
                  Provider: {answer.provider} · Sources:{" "}
                  {answer.sources.map((s) => s.sheet_number ?? `p.${s.page_number}`).join(", ") || "none"}
                </p>
              </>
            )}
          </section>
        </>
      )}

      {error && <p className="error">{error}</p>}
    </div>
  );
}
