// Render all screens without a browser using the actual React components and synthetic fixtures.
const fs = require("node:fs"),
  path = require("node:path"),
  assert = require("node:assert/strict");
const base = path.resolve(__dirname, "../web");
const fromWeb = require("node:module").createRequire(
  path.join(base, "package.json"),
);
const ts = fromWeb("typescript"),
  React = fromWeb("react"),
  { renderToStaticMarkup } = fromWeb("react-dom/server");
const fallbackFixture = {
  _id: "test",
  name: "Orchard market",
  domain: "E-commerce",
  role: "Owner",
  version: 4,
  requirements: [
    {
      id: "R1",
      status: "Suggested",
      text: "Sell apples",
      quote: "Sell apples",
      source: "S1",
      history: [],
      depends: [],
    },
  ],
  answers: [],
  questions: {
    checkout: "Which payment methods should checkout support?",
    privacy: "How long should we keep order records?",
  },
  draft: {},
  changes: [],
  quality: [],
  ledger: [],
  sources: [
    {
      id: "S1",
      text: "Sell apples. Offer next-day delivery. Email receipts for paid orders.",
      at: "2026-12-23",
    },
  ],
  verified: true,
  boards: [],
  versions: [],
};
const fixture = process.env.BB_RENDER_FIXTURE
  ? JSON.parse(fs.readFileSync(process.env.BB_RENDER_FIXTURE, "utf8"))
  : fallbackFixture;
const list = [
  { ...fixture, total: 1, confirmed: 0, stage: "Discovery" },
  {
    ...fixture,
    name: "Studio bookings",
    _id: "b",
    domain: "Booking",
    stage: "Draft",
    total: 2,
    confirmed: 1,
  },
];
const account = { domains: ["Booking"], projects: list };
function compile(filename, change) {
  const raw = fs.readFileSync(path.join(base, "src", filename), "utf8");
  const js = ts.transpileModule(change(raw), {
    compilerOptions: {
      esModuleInterop: true,
      module: ts.ModuleKind.CommonJS,
      target: ts.ScriptTarget.ES2022,
      jsx: ts.JsxEmit.ReactJSX,
    },
  }).outputText;
  const out = {};
  new Function("exports", "require", "testAccount", "fixture", js)(
    out,
    (id) => (id === "./panels" ? panels : fromWeb(id)),
    account,
    fixture,
  );
  return out;
}
const panels = compile("panels.tsx", (s) => s);
for (let n = -1; n < 12; n++) {
  const { App } = compile("main.tsx", (s) =>
    s
      .replace('import "./style.css";', "")
      .replace("function App()", "export function App()")
      .split("createRoot(document")[0]
      .replace(
        "useState<Row | null>()",
        n === -1 ? "useState(null)" : "useState(testAccount)",
      )
      .replace(
        "useState<Project>()",
        n < 2 ? "useState()" : "useState(fixture)",
      )
      .replace("useState(0)", "useState(" + n + ")"),
  );
  const body = renderToStaticMarkup(React.createElement(App));
  assert.match(body, /<h[12]/);
  assert(!body.includes("undefined"));
  if (n === 0) {
    assert.match(body, /class="vista"/);
    assert.match(body, /Use dark mode/);
    assert.match(body, /Pinned projects/);
    assert.equal((body.match(/class="pin"/g) || []).length, list.length);
    assert.equal((body.match(/class="entry"/g) || []).length, list.length);
    assert.match(body, /Pause motion/);
    assert.match(body, /Search projects/);
  }
  if (n > 1) assert.equal((body.match(/aria-current="page"/g) || []).length, 1);
  if (n === 4)
    assert.match(
      body,
      Object.keys(fixture.questions).length
        ? /class="interview"/
        : /Discovery questions resolved/,
    );
  if (n === 3) assert.match(body, /Search requirements/);
  if (n === -1) assert(!body.includes('class="mast"'));
  if (process.env.PREVIEW_DIR) {
    const css = fs
      .readdirSync(path.join(base, "dist/assets"))
      .find((n) => n.endsWith(".css"));
    fs.writeFileSync(
      path.join(process.env.PREVIEW_DIR, "screen" + n + ".html"),
      '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>BriefBuddy design test</title><style>' +
        fs.readFileSync(path.join(base, "dist/assets", css), "utf8") +
        "</style><div inert>" +
        body +
        "</div>",
    );
  }
}
console.log(
  "Login and all 12 workspace views rendered with synthetic fixtures.",
);
