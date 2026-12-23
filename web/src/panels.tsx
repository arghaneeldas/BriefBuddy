import { useState } from "react";
import {
  Check,
  ChevronRight,
  FileText,
  MessagesSquare,
  Search,
  ArrowRight,
  FolderOpen,
  GitBranch,
  ClipboardList,
  CircleCheck,
  Clock3,
  ShoppingBag,
  CalendarDays,
  Smartphone,
  Building2,
  Box,
  Monitor,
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
const domains: Record<string, typeof Box> = {
  Booking: CalendarDays,
  "E-commerce": ShoppingBag,
  "Mobile application": Smartphone,
  Enterprise: Building2,
  SaaS: Box,
  Portfolio: Monitor,
};
export function ProjectList({
  items,
  onOpen,
}: {
  items: Row[];
  onOpen: (x: Row) => void;
}) {
  const [q, search] = useState(""),
    [filter, setFilter] = useState("All stages");
  const list = items.filter(
    (x) =>
      [x.name, x.domain]
        .join(" ")
        .toLowerCase()
        .includes(q.trim().toLowerCase()) &&
      (filter === "All stages" || filter === x.stage),
  );
  return (
    <>
      {items.length > 0 && (
        <div className="filters">
          <label>
            <Search size={17} />
            <input
              aria-label="Search projects"
              value={q}
              onChange={(e) => search(e.target.value)}
              placeholder="Search by project or domain"
            />
          </label>
          <select
            aria-label="Project stage"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
          >
            {["All stages", "Discovery", "Draft", "Approved"].map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        </div>
      )}
      <div className="projectgrid">
        {list.map((x) => {
          const Icon = domains[x.domain] || FolderOpen;
          return (
            <button
              key={x._id}
              className="projectTile"
              onClick={() => onOpen(x)}
            >
              <span className="tileTop">
                <i>
                  <Icon size={21} />
                </i>
                <span className="pill" data-status={x.stage}>
                  {x.stage}
                </span>
              </span>
              <strong>{x.name}</strong>
              <span>
                {x.domain} · v{x.version}
              </span>
              <span className="tileFoot">
                <span>
                  {x.confirmed ?? 0} of {x.total ?? 0} confirmed
                </span>
                <ArrowRight size={17} />
              </span>
            </button>
          );
        })}
      </div>
      {!list.length && (
        <section className="blank">
          <ClipboardList size={28} />
          <h3>
            {items.length
              ? "No matching projects"
              : "Your first project starts here"}
          </h3>
          <p>
            {items.length
              ? "Try another search or stage."
              : "Create a project, then paste your notes or try a sample conversation."}
          </p>
        </section>
      )}
    </>
  );
}
export function Portfolio({ items }: { items: Row[] }) {
  const stats = [
    ["Projects", items.length, FolderOpen],
    [
      "In discovery",
      items.filter((x) => x.stage === "Discovery").length,
      GitBranch,
    ],
    ["Draft briefs", items.filter((x) => x.stage === "Draft").length, FileText],
    [
      "Approved",
      items.filter((x) => x.stage === "Approved").length,
      CircleCheck,
    ],
  ] as const;
  return (
    <div className="overview">
      {stats.map(([label, count, Icon]) => (
        <div key={label}>
          <Icon size={19} />
          <span>{label}</span>
          <strong>{count}</strong>
        </div>
      ))}
    </div>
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
