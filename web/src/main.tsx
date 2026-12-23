import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  Layers,
  LayoutGrid,
  FolderOpen,
  MessagesSquare,
  ListChecks,
  Compass,
  FileText,
  Users,
  GitBranch,
  ShieldCheck,
  History,
  Download,
  Settings,
  ArrowRight,
  Plus,
  ChevronRight,
  CheckCircle2,
  LogOut,
  Menu,
  X,
  RefreshCw,
} from "lucide-react";
import "./style.css";

type Row = Record<string, any>;
type Project = Row & {
  sources: Row[];
  answers: Row[];
  requirements: Row[];
  quality: Row[];
  boards: Row[];
  ledger: Row[];
  versions: Row[];
  changes: Row[];
  questions: Record<string, string>;
  draft: Record<string, string>;
};
const nav = [
  "Dashboard",
  "Projects",
  "Conversations",
  "Requirements",
  "Discovery",
  "Proposal",
  "Virtual Boardroom",
  "Change intelligence",
  "Quality",
  "Decision ledger",
  "Reports",
  "Settings",
];
const icons = [
  LayoutGrid,
  FolderOpen,
  MessagesSquare,
  ListChecks,
  Compass,
  FileText,
  Users,
  GitBranch,
  ShieldCheck,
  History,
  Download,
  Settings,
];
const sample =
  "Customers must be able to reserve a one-hour appointment. Staff can cancel a reservation. The booking page should be fast.";
async function request(path: string, data?: Row) {
  const res = await fetch(
    "/api/" + path,
    data
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        }
      : {},
  );
  const value = await res
    .json()
    .catch(() => ({ detail: "Server unavailable. Check the connection." }));
  if (!res.ok) throw new Error(value.detail || "Request failed");
  return value;
}
function Brand() {
  return (
    <div className="brand">
      <Layers size={31} />
      BriefBuddy
    </div>
  );
}
function Empty({ children }: { children: React.ReactNode }) {
  return <section className="empty">{children}</section>;
}
function App() {
  const [account, setAccount] = useState<Row | null>(),
    [p, set] = useState<Project>(),
    [page, go] = useState(0),
    [error, err] = useState(""),
    [busy, wait] = useState(false),
    [register, reg] = useState(true),
    [menu, toggle] = useState(false);
  const [progress, progressText] = useState("");
  const [filename, fileName] = useState("");
  const [text, write] = useState(""),
    [rid, pick] = useState(""),
    [result, show] = useState<Row>(),
    [invite, share] = useState(""),
    [stale, alert] = useState(false);
  async function task(fn: () => Promise<void>) {
    if (busy) return;
    wait(true);
    err("");
    try {
      await fn();
    } catch (e) {
      err((e as Error).message);
    } finally {
      wait(false);
    }
  }
  async function refresh() {
    setAccount(await request("projects"));
  }
  useEffect(() => {
    refresh().catch((e) => {
      setAccount(null);
      if (e.message !== "Sign in to continue") err(e.message);
    });
  }, []);
  useEffect(() => {
    if (!p) return;
    alert(false);
    let stopped = false,
      timer: number | undefined,
      socket: WebSocket;
    const connect = () => {
      socket = new WebSocket(
        (location.protocol === "https:" ? "wss://" : "ws://") +
          location.host +
          "/api/projects/" +
          p._id +
          "/events",
      );
      socket.onmessage = (e) => {
        if (JSON.parse(e.data).version > p.version) alert(true);
      };
      socket.onclose = (e) => {
        if (!stopped && e.code !== 1008)
          timer = window.setTimeout(connect, 4000);
      };
    };
    connect();
    return () => {
      stopped = true;
      clearTimeout(timer);
      socket.close();
    };
  }, [p?._id, p?.version]);
  function navigate(n: number) {
    go(n);
    toggle(false);
    err("");
    show(undefined);
    share("");
  }
  function open(v: Project, n = 2) {
    fileName("");
    set(v);
    pick("");
    write("");
    navigate(n);
  }
  const url = "projects/" + p?._id;
  function act(
    action: string,
    fields: Row = {},
    next?: number,
    done?: () => void,
  ) {
    return task(async () => {
      const payload = {
        action,
        version: p?.version,
        key: crypto.randomUUID(),
        ...fields,
      };
      let v: Project;
      if (account?.queue && ["board", "analyse"].includes(action)) {
        const { job } = await request(url + "/jobs", payload);
        try {
          let complete = false;
          for (let i = 0; i < 340; i++) {
            const info = await request(url + "/jobs/" + job);
            progressText(
              info.state + " · " + (info.events.at(-1)?.stage || action),
            );
            if (info.state === "complete") {
              complete = true;
              break;
            }
            if (info.state === "failed")
              throw new Error(
                "Processing failed. Check the project and retry.",
              );
            await new Promise((resolve) => setTimeout(resolve, 1000));
          }
          if (!complete)
            throw new Error(
              "Job still pending. Refresh later to check the project.",
            );
          v = await request(url);
        } finally {
          progressText("");
        }
      } else v = await request(url, payload);
      if (action === "simulate") {
        show(v);
        return;
      }
      set(v);
      show(undefined);
      if (next !== undefined) navigate(next);
      done?.();
    });
  }
  const message = (
    <>
      {busy && <div role="status">{progress || "Saving or loading…"}</div>}
      {error && <div role="alert">{error}</div>}
    </>
  );
  if (account === undefined) return <main>Opening BriefBuddy…</main>;
  if (!account)
    return (
      <div className="auth">
        <div className="intro">
          <Brand />
          <div>
            <small>PROJECT DISCOVERY</small>
            <h1>
              From a conversation
              <br />
              to a clear brief.
            </h1>
            <p>
              Find missing details, review trade-offs and trace every decision
              back to its source.
            </p>
          </div>
          <div className="flow">
            {[
              "Client conversation",
              "Evidence & clarification",
              "Stakeholder review",
              "Human approval",
            ].map((s, i) => (
              <div key={s}>
                <span>0{i + 1}</span>
                {s}
              </div>
            ))}
          </div>
        </div>
        <main>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const f = Object.fromEntries(new FormData(e.currentTarget));
              task(async () => {
                await request("auth/" + (register ? "register" : "login"), f);
                await refresh();
              });
            }}
          >
            <h2>{register ? "Create your workspace" : "Welcome back"}</h2>
            <p>Use synthetic project data for this build.</p>
            {message}
            <label>
              Email
              <input name="email" type="email" required autoComplete="email" />
            </label>
            <label>
              Password
              <input
                type="password"
                name="password"
                minLength={10}
                required
                placeholder="At least 10 characters"
                autoComplete={register ? "new-password" : "current-password"}
              />
            </label>
            <button disabled={busy}>
              {register ? "Create account" : "Sign in"} <ArrowRight size={16} />
            </button>
            <button
              type="button"
              className="soft"
              onClick={() => {
                reg(!register);
                err("");
              }}
            >
              {register ? "Already registered? Sign in" : "Create an account"}
            </button>
          </form>
        </main>
      </div>
    );
  const owner = p?.role === "Owner",
    can = owner || p?.role === "Client",
    questions = Object.entries(p?.questions || {}),
    rows = p?.requirements || [],
    confirmed = rows.filter((x) => x.status === "Confirmed"),
    current = rows.find((x) => x.id === rid) || rows[0],
    draft = Object.entries(p?.draft || {}),
    board = p?.boards.at(-1);
  const select = (
    <label>
      Requirement
      <select
        value={current?.id || ""}
        onChange={(e) => {
          pick(e.target.value);
          show(undefined);
        }}
      >
        {rows.map((r) => (
          <option key={r.id} value={r.id}>
            {r.id} · {r.text.slice(0, 80)}
          </option>
        ))}
      </select>
    </label>
  );
  const projects = (
    <>
      <div className="line">
        <h2>Your projects</h2>
        <button onClick={() => navigate(1)}>
          <Plus size={16} /> New project
        </button>
      </div>
      {account.projects.length ? (
        account.projects.map((x: Row) => (
          <button
            className="project"
            key={x._id}
            onClick={() =>
              task(async () => open(await request("projects/" + x._id)))
            }
          >
            <FolderOpen />
            <div>
              {x.name}
              <p>
                {x.domain} · v{x.version}
              </p>
            </div>
            <ChevronRight />
          </button>
        ))
      ) : (
        <Empty>
          Create a project to turn your first conversation into a brief.
        </Empty>
      )}
    </>
  );
  return (
    <div className="shell">
      <aside className={menu ? "visible" : ""}>
        <Brand />
        <button className="mobile" onClick={() => toggle(false)}>
          <X /> Close
        </button>
        {nav.map((n, i) => {
          const Icon = icons[i];
          return (
            <React.Fragment key={n}>
              {i === 2 && <small>{p?.name || "Open a project"}</small>}
              <button
                disabled={i > 1 && !p}
                className={page === i ? "active" : ""}
                onClick={() => {
                  navigate(i);
                  if (i < 2) task(refresh);
                }}
              >
                <Icon size={17} />
                {n}
              </button>
            </React.Fragment>
          );
        })}
        <button
          className="logout"
          onClick={() =>
            task(async () => {
              await request("logout", {});
              fileName("");
              set(undefined);
              setAccount(null);
              reg(false);
              navigate(0);
              write("");
            })
          }
        >
          <LogOut size={17} /> Sign out
        </button>
      </aside>
      <main>
        <header>
          <button className="mobile" onClick={() => toggle(true)}>
            <Menu /> Menu
          </button>
          <span>{page > 1 ? p?.name : "Workspace"}</span>
          <span>
            {page > 1 ? p?.role + " · v" + p?.version : "Synthetic data only"}
          </span>
        </header>
        <div className="wrap">
          <div className="line">
            <h1>{nav[page]}</h1>
            {p && page > 1 && (
              <button
                className="soft"
                onClick={() =>
                  task(async () => {
                    set(await request(url));
                    alert(false);
                  })
                }
              >
                <RefreshCw size={15} /> Refresh
              </button>
            )}
          </div>
          {message}
          {stale && (
            <div role="alert">
              A newer version is available. Copy any unsaved edits before
              refreshing.
            </div>
          )}
          <fieldset disabled={busy || (stale && page > 1)}>
            {page === 0 && (
              <>
                <section className="hero">
                  <small>DISCOVERY WORKSPACE</small>
                  <h2>
                    Every requirement explained.
                    <br />
                    Every decision accountable.
                  </h2>
                  <p>
                    Start with a client conversation. Keep the original words
                    alongside each decision.
                  </p>
                  <a
                    className="soft"
                    href="/pitch.html"
                    target="_blank"
                    rel="noreferrer"
                  >
                    View the demo presentation
                  </a>
                </section>
                {projects}
              </>
            )}
            {page === 1 && (
              <>
                <section>
                  <h2>Start a project</h2>
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      const f = Object.fromEntries(
                        new FormData(e.currentTarget),
                      );
                      task(async () => {
                        open(await request("projects", f));
                        await refresh();
                      });
                    }}
                  >
                    <label>
                      Project name
                      <input
                        name="name"
                        required
                        minLength={2}
                        maxLength={100}
                        placeholder="Studio bookings"
                      />
                    </label>
                    <div className="grid2">
                      <label>
                        Domain
                        <select name="domain">
                          {account.domains.map((d: string) => (
                            <option key={d}>{d}</option>
                          ))}
                        </select>
                      </label>
                      <label>
                        Question style
                        <select name="level">
                          <option>Plain</option>
                          <option>Technical</option>
                        </select>
                      </label>
                    </div>
                    <button>
                      Create project <ArrowRight size={16} />
                    </button>
                  </form>
                </section>
                <section>
                  <h2>Join by invitation</h2>
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      const [project, token] = String(
                        new FormData(e.currentTarget).get("invite"),
                      )
                        .trim()
                        .split(".");
                      task(async () => {
                        open(await request("join", { project, token }));
                        await refresh();
                      });
                    }}
                  >
                    <input
                      name="invite"
                      aria-label="Invitation code"
                      required
                      placeholder="Paste invitation code"
                    />
                    <button>Join project</button>
                  </form>
                </section>
                {projects}
              </>
            )}
            {p && page > 1 && (
              <>
                <div className="stats">
                  {[
                    ["Requirements", rows.length, 3],
                    ["Confirmed", confirmed.length, 3],
                    ["Open questions", questions.length, 4],
                    [
                      "Specification",
                      p.approval
                        ? "Approved"
                        : draft.length
                          ? "Draft"
                          : "Not started",
                      5,
                    ],
                  ].map(([s, v, i]) => (
                    <button key={s} onClick={() => navigate(Number(i))}>
                      <small>{s}</small>
                      <strong>{v}</strong>
                    </button>
                  ))}
                </div>
                {page === 2 && (
                  <>
                    {owner && (
                      <section>
                        <div className="line">
                          <h2>Capture a conversation</h2>
                          <button
                            className="soft"
                            onClick={() =>
                              write(text ? text + "\n" + sample : sample)
                            }
                          >
                            Add sample
                          </button>
                        </div>
                        <p>
                          Use synthetic data only. Each sentence becomes an
                          evidence-linked candidate for review.
                        </p>
                        <label>
                          Import supporting notes (.txt or .md)
                          <input
                            type="file"
                            accept=".txt,.md"
                            onChange={async (e) => {
                              const f = e.target.files?.[0];
                              if (!f) return;
                              if (
                                f.size > 10000 ||
                                !/[.](txt|md)$/i.test(f.name)
                              )
                                return err(
                                  "Choose a text or Markdown file under 10 KB.",
                                );
                              if (
                                text &&
                                !confirm(
                                  "Replace unsaved input with the document?",
                                )
                              )
                                return;
                              try {
                                write(
                                  new TextDecoder("utf-8", {
                                    fatal: true,
                                  }).decode(await f.arrayBuffer()),
                                );
                                fileName(f.name);
                                err("");
                              } catch {
                                err("Choose a UTF-8 text file.");
                              }
                            }}
                          />
                        </label>
                        <textarea
                          aria-label="Conversation"
                          rows={6}
                          value={text}
                          onChange={(e) => write(e.target.value)}
                          placeholder="Paste the brief or interview notes…"
                        />
                        <button
                          disabled={!text.trim()}
                          onClick={() =>
                            act("ingest", { text, filename }, 3, () => {
                              write("");
                              fileName("");
                            })
                          }
                        >
                          Extract requirements <ArrowRight size={16} />
                        </button>
                        {account.ai && p.sources.length > 0 && (
                          <button
                            className="soft"
                            onClick={() =>
                              confirm(
                                "Confirm every source is synthetic and may be sent to Gemini.",
                              ) && act("analyse", { status: "synthetic" }, 3)
                            }
                          >
                            Analyse with Gemini
                          </button>
                        )}
                      </section>
                    )}
                    {p.sources.map((s) => (
                      <section key={s.id}>
                        <small>
                          {s.id} · {s.filename || "Conversation"} · {s.at}
                        </small>
                        <p>{s.text}</p>
                      </section>
                    ))}
                  </>
                )}
                {page === 3 && (
                  <>
                    {!rows.length && (
                      <Empty>Add a conversation to begin.</Empty>
                    )}
                    {rows.map((r) => (
                      <section key={r.id}>
                        <small>
                          {r.id} · {r.status}{" "}
                          {r.conflict && " · Check against " + r.conflict}
                        </small>
                        <h3>{r.text}</h3>
                        <blockquote>
                          {r.source} · “{r.quote}”
                        </blockquote>
                        {can && (
                          <div className="actions">
                            {["Confirmed", "Deferred", "Rejected"].map(
                              (s, i) => (
                                <button
                                  key={s}
                                  className={i ? "soft" : ""}
                                  disabled={s === r.status}
                                  onClick={() =>
                                    act("decision", { target: r.id, status: s })
                                  }
                                >
                                  {["Confirm", "Defer", "Reject"][i]}
                                </button>
                              ),
                            )}
                            {owner && (
                              <button
                                className="soft"
                                onClick={() => {
                                  pick(r.id);
                                  navigate(7);
                                }}
                              >
                                Modify
                              </button>
                            )}
                          </div>
                        )}
                        {r.history.length > 0 && (
                          <details>
                            <summary>Previous versions</summary>
                            {r.history.map((v: Row, i: number) => (
                              <p key={i}>
                                {v.status} · {v.text}
                              </p>
                            ))}
                          </details>
                        )}
                      </section>
                    ))}
                    <button onClick={() => navigate(4)}>
                      Continue to discovery <ArrowRight size={16} />
                    </button>
                  </>
                )}
                {page === 4 && (
                  <>
                    {questions.length ? (
                      <section>
                        <small>Next question · {questions[0][0]}</small>
                        <h2>{questions[0][1]}</h2>
                        {can && (
                          <form
                            key={questions[0][0]}
                            onSubmit={(e) => {
                              e.preventDefault();
                              act("answer", {
                                target: questions[0][0],
                                text: new FormData(e.currentTarget).get(
                                  "reply",
                                ),
                              });
                            }}
                          >
                            <textarea
                              name="reply"
                              required
                              aria-label="Your answer"
                              placeholder="Give an exact example or constraint"
                            />
                            <button>Save answer</button>
                          </form>
                        )}
                        <details>
                          <summary>Remaining questions</summary>
                          {questions.slice(1).map(([k, q]) => (
                            <p key={k}>{q}</p>
                          ))}
                        </details>
                      </section>
                    ) : (
                      <Empty>
                        Discovery questions resolved. Review suggested
                        requirements before sign-off.
                      </Empty>
                    )}
                    {p.answers.map((a) => (
                      <section key={a.id}>
                        <small>
                          {a.id} · {a.at}
                        </small>
                        <h3>{a.question}</h3>
                        <p>{a.text}</p>
                      </section>
                    ))}
                  </>
                )}
                {page === 5 && (
                  <>
                    {owner && (
                      <button
                        onClick={() => act("generate")}
                        disabled={!!draft.length}
                      >
                        Generate proposal
                      </button>
                    )}
                    {!draft.length && (
                      <Empty>
                        Generate a proposal after adding a conversation. Changes
                        to evidence, decisions or criteria archive the current
                        draft.
                      </Empty>
                    )}
                    {draft.map(([k, v], i) => (
                      <section key={k + v}>
                        <small>{String(i + 1).padStart(2, "0")}</small>
                        <h3>{k}</h3>
                        <p>{v}</p>
                        {owner && i < 22 && (
                          <details>
                            <summary>Edit section</summary>
                            <form
                              onSubmit={(e) => {
                                e.preventDefault();
                                act("edit", {
                                  target: k,
                                  text: new FormData(e.currentTarget).get(
                                    "body",
                                  ),
                                });
                              }}
                            >
                              <textarea
                                name="body"
                                aria-label={k}
                                defaultValue={v}
                              />
                              <button>Save and reset review</button>
                            </form>
                          </details>
                        )}
                      </section>
                    ))}
                    {p.versions.map((v) => (
                      <details key={v.version}>
                        <summary>Archived v{v.version}</summary>
                        {Object.entries(v.sections).map(([k, t]) => (
                          <p key={k}>
                            {k} · {String(t)}
                          </p>
                        ))}
                      </details>
                    ))}
                  </>
                )}
                {page === 6 && (
                  <>
                    <section>
                      <h2>Seven stakeholder perspectives</h2>
                      <p>
                        Advisory rules check evidence and gaps. These findings
                        do not authorise delivery.
                      </p>
                      {owner && (
                        <button
                          disabled={!draft.length || !!p.approval}
                          onClick={() => act("board")}
                        >
                          <Users size={17} /> Run review
                        </button>
                      )}
                      {owner && account.queue && account.ai && (
                        <button
                          className="soft"
                          disabled={!draft.length || !!p.approval}
                          onClick={() =>
                            confirm(
                              "Send this synthetic proposal and source text to Gemini for 14 advisory requests, with one possible retry per request?",
                            ) && act("board", { status: "synthetic" })
                          }
                        >
                          Review with Gemini
                        </button>
                      )}
                      {!draft.length && <p>Generate a proposal first.</p>}
                    </section>
                    {board && (
                      <>
                        <h2>
                          Review of v{board.version} · {board.verdict}
                        </h2>
                        <details>
                          <summary>Meeting timeline</summary>
                          {board.events.map((e: Row, i: number) => (
                            <p key={i}>
                              {i + 1}. {e.role} · {e.stage} ·{" "}
                              {typeof e.data === "string"
                                ? e.data
                                : e.data.initial}
                            </p>
                          ))}
                        </details>
                        {board.reviews.map((x: Row) => (
                          <section key={x.role}>
                            <small>{x.assessment}</small>
                            <h3>{x.role}</h3>
                            {x.advice && (
                              <>
                                <small>
                                  Gemini recommendation ·{" "}
                                  {x.reply.recommendation}
                                </small>
                                <p>{x.advice.observation}</p>
                                <blockquote>
                                  {x.advice.source} · {x.advice.quote}
                                </blockquote>
                                <p>
                                  Challenge to next reviewer ·{" "}
                                  {x.advice.challenge}
                                </p>
                                <p>
                                  Response to previous reviewer ·{" "}
                                  {x.reply.answer}
                                </p>
                                <blockquote>
                                  {x.reply.source} · {x.reply.quote}
                                </blockquote>
                              </>
                            )}
                            {x.issues.map((i: string) => (
                              <p key={i}>{i}</p>
                            ))}
                            <blockquote>{x.challenge}</blockquote>
                            <p>{x.response}</p>
                          </section>
                        ))}
                      </>
                    )}
                  </>
                )}
                {page === 7 && (
                  <>
                    {current ? (
                      <section>
                        <h2>Simulate a scope change</h2>
                        {select}
                        <form
                          key={current.id + p.version}
                          onChange={() => show(undefined)}
                          onSubmit={(e) => {
                            e.preventDefault();
                            const f = new FormData(e.currentTarget);
                            act(result ? "change" : "simulate", {
                              target: current.id,
                              text: f.get("change"),
                              depends: f.getAll("deps"),
                            });
                          }}
                        >
                          <textarea
                            aria-label="Proposed requirement"
                            name="change"
                            defaultValue={current.text}
                            required
                          />
                          <label>Depends on</label>
                          {rows
                            .filter((r) => r.id !== current.id)
                            .map((r) => (
                              <label key={r.id} className="dep">
                                <input
                                  type="checkbox"
                                  name="deps"
                                  value={r.id}
                                  defaultChecked={current.depends.includes(
                                    r.id,
                                  )}
                                />
                                {r.id} · {r.text}
                              </label>
                            ))}
                          {result && (
                            <blockquote>
                              {result.before} → {result.after}
                              <p>
                                Added dependencies ·{" "}
                                {result.added.join(", ") || "None"} / Removed ·{" "}
                                {result.removed.join(", ") || "None"}
                              </p>
                              {result.risk} · {result.affected.join(", ")}
                              <p>{result.timeline}</p>
                              {result.reviewers.join(" / ")}
                            </blockquote>
                          )}
                          {owner && (
                            <button>
                              {result
                                ? "Apply and request review"
                                : "Preview impact"}
                            </button>
                          )}
                        </form>
                      </section>
                    ) : (
                      <Empty>Add requirements first.</Empty>
                    )}
                    <section>
                      <h2>Dependency map</h2>
                      {rows.map((r) => (
                        <p key={r.id}>
                          {r.id} → {r.depends.join(", ") || "Independent"}
                        </p>
                      ))}
                    </section>
                    {p.changes.map((x) => (
                      <section key={x.at}>
                        <small>
                          {x.at} · {x.id}
                        </small>
                        <p>
                          {x.before} → {x.after}
                        </p>
                      </section>
                    ))}
                  </>
                )}
                {page === 8 && (
                  <>
                    <h2>
                      {p.quality.filter((x) => x.reviewed).length} of{" "}
                      {p.quality.length} criteria reviewed
                    </h2>
                    <p>
                      These are test plans. Execution results are not implied.
                    </p>
                    {p.quality.map((x) => (
                      <section key={x.id + x.criterion}>
                        <small>
                          {x.id} · {x.reviewed ? "Reviewed" : "Draft"}
                        </small>
                        <h3>{rows.find((r) => r.id === x.id)?.text}</h3>
                        {owner ? (
                          <form
                            onSubmit={(e) => {
                              e.preventDefault();
                              act("criterion", {
                                target: x.id,
                                text: new FormData(e.currentTarget).get(
                                  "criterion",
                                ),
                              });
                            }}
                          >
                            <textarea
                              name="criterion"
                              aria-label="Acceptance criterion"
                              defaultValue={x.criterion}
                            />
                            <button>Save reviewed criterion</button>
                          </form>
                        ) : (
                          <p>{x.criterion}</p>
                        )}
                        {x.tests.map((t: string) => (
                          <p key={t}>{t}</p>
                        ))}
                      </section>
                    ))}
                  </>
                )}
                {page === 9 && (
                  <>
                    <section>
                      <h2>
                        {p.verified
                          ? "Ledger verified"
                          : "Integrity check failed"}
                      </h2>
                      {p.approval ? (
                        <p>
                          Approved · {p.approval.actor} · {p.approval.note}
                        </p>
                      ) : (
                        can && (
                          <form
                            onSubmit={(e) => {
                              e.preventDefault();
                              if (
                                confirm(
                                  "Approve this specification and record your identity?",
                                )
                              )
                                act("approve", {
                                  text: new FormData(e.currentTarget).get(
                                    "note",
                                  ),
                                });
                            }}
                          >
                            <p>
                              Resolve questions, decide requirements, review
                              criteria and run the board before signing.
                            </p>
                            <input
                              required
                              name="note"
                              aria-label="Decision rationale"
                              placeholder="Reason for approval"
                            />
                            <button>
                              <CheckCircle2 size={16} /> Approve specification
                            </button>
                          </form>
                        )
                      )}
                    </section>
                    {[...p.ledger].reverse().map((e) => (
                      <section key={e.hash}>
                        <small>
                          v{e.version} · {e.at}
                        </small>
                        <h3>
                          {e.action} {e.details.target} {e.details.status}
                        </h3>
                        <p>{e.details.text}</p>
                        <details>
                          <summary>Actor and hashes</summary>
                          <p>{e.actor}</p>
                          <code>
                            {e.previous} → {e.hash}
                          </code>
                        </details>
                      </section>
                    ))}
                  </>
                )}
                {page === 10 && (
                  <section>
                    <h2>Project specification</h2>
                    <p>
                      Includes the proposal, sources, decisions, tests and
                      advisory findings.
                    </p>
                    {draft.length && p.verified ? (
                      <a href={"/api/" + url + "/pdf"} download>
                        <Download size={17} /> Download{" "}
                        {p.approval ? "approved" : "draft"} PDF
                      </a>
                    ) : (
                      <p>A valid proposal is required.</p>
                    )}
                    {draft.length > 0 && board && p.verified && (
                      <a
                        className="soft"
                        href={"/api/" + url + "/pdf?board=true"}
                        download
                      >
                        Download Boardroom PDF
                      </a>
                    )}
                  </section>
                )}
                {page === 11 && (
                  <section>
                    <h2>{p.name}</h2>
                    <p>
                      {p.domain} · {p.level} language · {p.role}
                    </p>
                    <p>Your reviewer ID · {account.user}</p>
                    {owner && (
                      <>
                        <h3>Invite a collaborator</h3>
                        <p>
                          Clients can answer, decide and approve. Viewers can
                          read and download. Share codes privately.
                        </p>
                        {["Viewer", "Client"].map((status) => (
                          <button
                            key={status}
                            className="soft"
                            onClick={() => {
                              const token = crypto.randomUUID();
                              act(
                                "invite",
                                { text: token, status },
                                undefined,
                                () => share(p._id + "." + token),
                              );
                            }}
                          >
                            Create {status} code
                          </button>
                        ))}
                        {invite && (
                          <blockquote>Single use · {invite}</blockquote>
                        )}
                      </>
                    )}
                  </section>
                )}
              </>
            )}
          </fieldset>
        </div>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
