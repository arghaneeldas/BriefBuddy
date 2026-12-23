import { useState, useRef, useEffect } from "react";
import {
  Check,
  Box,
  Folder,
  Star,
  CalendarDays,
  ShoppingBag,
  Smartphone,
  Monitor,
  Building2,
  ArrowUpRight,
  ChevronRight,
  FileText,
  MessagesSquare,
  Search,
  ArrowRight,
  CircleCheck,
  Clock3,
} from "lucide-react";
type Row = Record<string, any>;
export function Contours() {
  return (
    <svg
      aria-hidden="true"
      className="contours"
      viewBox="0 0 720 560"
      preserveAspectRatio="none"
      fill="none"
    >
      {Array.from({ length: 51 }, (_, i) => (
        <path
          key={i}
          d={`M-80 ${320 + i * 6} C190 ${20 + i * 6} 363 ${730 - i * 8} 810 ${14 + i * 6}`}
          stroke="currentColor"
          strokeWidth="1.2"
        />
      ))}
    </svg>
  );
}
export function Illustration() {
  return (
    <div
      className="illustration"
      aria-label="Example of a requirement linked to its source"
    >
      <div className="sheet shadowpage" />
      <div className="sheet paper">
        <div className="paperhead">
          <span>
            <FileText size={19} />
          </span>
          Project brief <small>Draft</small>
        </div>
        <div className="paperline" />
        <div className="paperline short" />
        <div className="checkline">
          <CircleCheck size={17} /> Booking confirmation
        </div>
        <div className="checkline">
          <CircleCheck size={17} /> Calendar sync
        </div>
        <div className="checkline">
          <Clock3 size={17} /> Cancellation window
        </div>
      </div>
      <div className="bubble">
        <MessagesSquare size={18} />
        “Can we sync calendars?”
      </div>
      <div className="stamp">
        <Check size={16} />
        Source linked
      </div>
    </div>
  );
}
const domainIcons: Record<string, typeof Box> = {
  Booking: CalendarDays,
  "E-commerce": ShoppingBag,
  "Mobile application": Smartphone,
  Portfolio: Monitor,
  Enterprise: Building2,
  SaaS: Box,
};
export function DomainIcon({ domain }: { domain: string }) {
  const Icon = domainIcons[domain] || Folder;
  return (
    <i className="domain" data-domain={domain}>
      <Icon size={17} strokeWidth={1.8} />
    </i>
  );
}
export function Landscape() {
  return (
    <div className="vista" aria-hidden="true">
      <svg viewBox="0 0 1200 210" preserveAspectRatio="xMidYMid slice">
        <defs>
          <linearGradient id="sky" x2="0" y2="1">
            <stop stopColor="#9daee4" />
            <stop offset=".54" stopColor="#e1d8f6" />
            <stop offset="1" stopColor="#ffd8c4" />
          </linearGradient>
          <radialGradient id="light">
            <stop stopColor="#fff3d3" />
            <stop offset="1" stopColor="#ffccbf" stopOpacity="0" />
          </radialGradient>
          <linearGradient id="near" x2=".9" y2=".3">
            <stop stopColor="#353b76" />
            <stop offset="1" stopColor="#6868a6" />
          </linearGradient>
          <filter id="grain">
            <feTurbulence
              type="fractalNoise"
              baseFrequency=".7"
              numOctaves="3"
              stitchTiles="stitch"
            />
          </filter>
        </defs>
        <path fill="url(#sky)" d="M0 0H1200V210H0Z" />
        <ellipse cx="765" cy="120" rx="447" ry="185" fill="url(#light)" />
        <circle className="sunrise" cx="765" cy="107" r="37" fill="#fff8df" />
        <path
          fill="#b5acdb"
          d="M0 100Q145 20 300 89T560 122L622 97L689 115Q754 144 794 122L918 64L990 90L1200 42V210H0Z"
        />
        <path
          fill="#918dc7"
          d="M0 35C183 27 254 185 431 120S617 129 760 154Q938 132 1020 82T1200 62V210H0Z"
        />
        <path
          fill="#777cba"
          d="M0 71Q124 49 309 146T717 145Q821 165 881 135T1102 86L1200 32V210H0Z"
        />
        <path
          fill="#6069a9"
          d="M0 120 Q132 82 293 127T572 169Q667 151 794 169T1052 130L1200 93V210H0Z"
        />
        <path
          fill="url(#near)"
          d="M0 93C210 109 250 182 412 164S548 208 717 179S974 196 1200 104V210H0Z"
        />
        <path
          fill="#2e356d"
          d="M0 159Q174 116 351 186T788 202C970 193 1096 136 1200 155V210H0Z"
        />
        <path filter="url(#grain)" opacity=".14" d="M0 0H1200V210H0Z" />
      </svg>
    </div>
  );
}
export function Jump({
  items,
  nav,
  current,
  onPage,
  onProject,
  close,
}: {
  items: Row[];
  nav: string[];
  current: boolean;
  onPage: (n: number) => void;
  onProject: (p: Row) => void;
  close: () => void;
}) {
  const [q, setQ] = useState("");
  const [index, choose] = useState(0);
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const d = ref.current!;
    d.showModal();
    return () => d.close();
  }, []);
  const options = [
    ...nav.slice(0, current ? nav.length : 2).map((n, i) => ({
      name: i === 0 ? "Projects" : i === 1 ? "New project" : n,
      type: "Page",
      run: () => onPage(i),
    })),
    ...items.map((p) => ({
      name: p.name,
      type: p.domain,
      run: () => onProject(p),
    })),
  ].filter((x) =>
    (x.name + " " + x.type).toLowerCase().includes(q.toLowerCase()),
  );
  useEffect(() => {
    ref.current
      ?.querySelector("[aria-selected=true]")
      ?.scrollIntoView({ block: "nearest" });
  }, [index, q]);
  function run(i: number) {
    if (options[i]) {
      close();
      options[i].run();
    }
  }
  return (
    <dialog
      className="jump"
      ref={ref}
      aria-label="Jump to page or project"
      onCancel={close}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
    >
      <div>
        <label>
          <Search size={19} />
          <input
            autoFocus
            aria-label="Find a page or project"
            placeholder="Find a page or project…"
            value={q}
            onChange={(e) => {
              setQ(e.target.value);
              choose(0);
            }}
            onKeyDown={(e) => {
              if (e.key === "Enter") {
                e.preventDefault();
                run(index);
              } else if (e.key === "ArrowDown" || e.key === "ArrowUp") {
                e.preventDefault();
                choose(
                  (index + options.length + (e.key === "ArrowDown" ? 1 : -1)) %
                    (options.length || 1),
                );
              }
            }}
          />
          <button onClick={close}>Esc</button>
        </label>
        <div role="listbox" aria-label="Results">
          {options.map((x, i) => (
            <button
              role="option"
              key={i}
              aria-selected={i === index}
              onClick={() => run(i)}
            >
              <span>{x.name}</span>
              <small>{x.type}</small>
            </button>
          ))}
          {!options.length && <p>No matching pages or projects.</p>}
        </div>
      </div>
    </dialog>
  );
}
export function ProjectList({
  items,
  onOpen,
  pins,
  pin,
}: {
  items: Row[];
  onOpen: (x: Row) => void;
  pins: string[];
  pin: (id: string) => void;
}) {
  const [q, search] = useState(""),
    [filter, setFilter] = useState("All");
  const list = items.filter(
    (x) =>
      [x.name, x.domain]
        .join(" ")
        .toLowerCase()
        .includes(q.trim().toLowerCase()) &&
      (filter === "All" || filter === x.stage),
  );
  if (!items.length)
    return (
      <div className="first">
        <h2>Start with one conversation.</h2>
        <p>
          Create a project and paste your notes. Try a sample if you’re
          exploring.
        </p>
        <a href="/pitch.html" target="_blank" rel="noreferrer">
          View walkthrough <ArrowUpRight size={17} />
        </a>
      </div>
    );
  return (
    <>
      <div className="catalogTools">
        <div className="stageTabs" aria-label="Filter by stage">
          {["All", "Discovery", "Draft", "Approved"].map((t) => (
            <button
              key={t}
              aria-pressed={filter === t}
              onClick={() => setFilter(t)}
            >
              {t}
              <sup>
                {items.filter((p) => t === "All" || p.stage === t).length}
              </sup>
            </button>
          ))}
        </div>
        <label>
          <Search size={17} />
          <input
            aria-label="Search projects"
            value={q}
            onChange={(e) => search(e.target.value)}
            placeholder="Search projects"
          />
        </label>
      </div>
      <div className="registerList" key={filter}>
        <div className="registerHead">
          <span />
          <span>Project</span>
          <span>Stage</span>
          <span>Confirmed</span>
          <span />
        </div>
        {list.map((x, i) => (
          <div className="rowWrap" key={x._id}>
            <button
              className="pin"
              aria-label={(pins.includes(x._id) ? "Unpin " : "Pin ") + x.name}
              aria-pressed={pins.includes(x._id)}
              onClick={() => pin(x._id)}
            >
              <Star
                size={15}
                fill={pins.includes(x._id) ? "currentColor" : "none"}
              />
            </button>
            <button
              className="entry"
              onClick={() => onOpen(x)}
              style={{ animationDelay: Math.min(10, i) * 40 + "ms" }}
            >
              <DomainIcon domain={x.domain} />
              <span className="entryTitle">
                <strong>{x.name}</strong>
                <span>
                  {x.domain} &nbsp; / &nbsp; v{x.version}
                </span>
              </span>
              <span className="stage" data-stage={x.stage}>
                {x.stage}
              </span>
              <span className="ratio">
                <progress
                  aria-label={x.name + " confirmed requirements"}
                  value={x.confirmed || 0}
                  max={x.total || 1}
                />
                {x.confirmed || 0} / {x.total || 0}
              </span>
              <span className="visit">
                <ChevronRight size={16} />
              </span>
            </button>
          </div>
        ))}
        {!list.length && (
          <div className="first">
            <h3>No matching projects</h3>
            <button
              onClick={() => {
                setFilter("All");
                search("");
              }}
            >
              Clear filters
            </button>
          </div>
        )}
      </div>
    </>
  );
}
export function Relations({
  rows,
  selected,
  choose,
}: {
  rows: Row[];
  selected: string;
  choose: (id: string) => void;
}) {
  const focus = rows.find((r) => r.id === selected) || rows[0];
  if (!focus) return null;
  const parents = rows.filter((r) => focus.depends.includes(r.id));
  const children = rows.filter((r) => r.depends.includes(focus.id));
  const seen = new Set([focus.id, ...children.map((r) => r.id)]);
  for (let n = 0; n < rows.length; n++) {
    const start = seen.size;
    for (const r of rows)
      if (r.depends.some((id: string) => seen.has(id))) seen.add(r.id);
    if (start === seen.size) break;
  }
  const column = (title: string, items: Row[]) => (
    <div>
      <small>{title}</small>
      {items.length ? (
        items.map((r) => (
          <button key={r.id} type="button" onClick={() => choose(r.id)}>
            <b>{r.id}</b>
            {r.text.slice(0, 80)}
            {r.text.length > 80 ? "…" : ""}
          </button>
        ))
      ) : (
        <p>None</p>
      )}
    </div>
  );
  return (
    <section>
      <h2>Dependency map</h2>
      <p>
        Select a connected requirement to inspect it. Changing {focus.id} could
        affect {seen.size - 1} other items.
      </p>
      <div className="relations">
        {column("Requires", parents)}
        <ChevronRight />
        {column("Selected", [focus])}
        <ChevronRight />
        {column("Direct dependants", children)}
      </div>
      {seen.size > 1 + children.length &&
        column(
          "Indirect dependants",
          rows.filter(
            (r) => seen.has(r.id) && r !== focus && !children.includes(r),
          ),
        )}
    </section>
  );
}
export function NextStep({
  p,
  page,
  navigate,
}: {
  p: Row;
  page: number;
  navigate: (n: number) => void;
}) {
  const total = p.requirements.length,
    undecided = p.requirements.filter(
      (r: Row) => !["Confirmed", "Rejected", "Deferred"].includes(r.status),
    ).length;
  const untested = p.quality.filter((q: Row) => !q.reviewed).length;
  const questions = Object.keys(p.questions).length;
  const checks: [boolean, number, string][] = [
    [total > 0, 2, "Add conversation notes"],
    [
      questions === 0,
      4,
      `Resolve ${questions} open question${questions === 1 ? "" : "s"}`,
    ],
    [
      !undecided && p.requirements.some((r: Row) => r.status === "Confirmed"),
      3,
      undecided
        ? `Decide on ${undecided} requirement${undecided === 1 ? "" : "s"}`
        : "Confirm at least one requirement",
    ],
    [untested === 0, 8, `Review ${untested} acceptance criteria`],
    [!!Object.keys(p.draft).length, 5, "Generate the proposal"],
    [
      !!p.boards.length &&
        !!p.draft["Virtual Boardroom results"]?.includes(p.boards.at(-1)?.id),
      6,
      "Review the latest proposal",
    ],
    [!!p.approval, 9, "Record human approval"],
  ];
  const next = checks.find(([ok]) => !ok);
  const target = next?.[1] ?? 10;
  if (target === page) return null;
  const requiresOwner = [2, 5, 6, 8].includes(target);
  const blocked =
    !p.approval &&
    (p.role === "Viewer" || (requiresOwner && p.role !== "Owner"));
  return (
    <div className="nextstep">
      <span>
        <b>
          {p.approval
            ? "Approved"
            : blocked
              ? "Awaiting reviewer"
              : "Next step"}
        </b>
        {next?.[2] ?? "Your specification is ready to download."}
      </span>
      <button onClick={() => navigate(target)}>
        {blocked ? "View" : "Continue"}
        <ArrowRight size={15} />
      </button>
    </div>
  );
}
