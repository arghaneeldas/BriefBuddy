# BriefBuddy

Every Requirement Explained. Every Decision Accountable.

A synthetic-data development build of a project discovery and review workspace. Start from a client conversation, resolve uncertainty, inspect dependencies, record a human decision and export a specification. No external account is needed for the rule-based workflow.

## Run locally

With Docker and Docker Compose v2 installed, run this from the directory containing compose.yaml.

```sh
docker compose up --build
```

Open http://localhost:8000 using that exact hostname. Create a synthetic account with a password of at least ten characters. The server validates the Origin header. MongoDB and Redis are on the private Compose network. This development configuration has no database passwords and must stay local. Stop with `docker compose down`. Named volumes preserve the data.

For a local Python installation, use Python 3.12, Node 24 and a running MongoDB instance. The archive includes the built web/dist directory. To rebuild on Linux x64 use `npm install && npm run build` in web. The lock was constructed and tested with cached Linux packages. npm ci could not resolve the missing optional binaries for other platforms offline. Regenerate the full cross-platform lock before release.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export MONGODB_URI=mongodb://127.0.0.1:27017/briefbuddy
export APP_ORIGIN=http://localhost:8000
python -m uvicorn server.main:app --host 127.0.0.1 --port 8000
```

Without REDIS_URL the server handles review in the request. For queued processing, export REDIS_URL in both processes and run `arq server.worker.WorkerSettings` separately. Use the same database URI. To run Vite separately, set APP_ORIGIN to http://localhost:5173 before starting FastAPI and run `npm run dev` in web.

## Demonstrate the workflow

1. Create a Booking project. In Conversations choose Add sample, then Extract requirements. Read the quotes and review the first two items.
2. Open Discovery. Replace “fast” with “The booking page loads within two seconds.” Specify user roles, a temporary booking hold and an expiry. Complete the remaining questions with synthetic answers.
3. Decide the suggested requirements. Open Change intelligence, select a dependent item and preview its new text and dependencies before applying the change. Confirm prerequisites first.
4. Review each active criterion under Quality. Supply an observable outcome and a threshold. Generated tests are plans, not executed checks.
5. Generate a proposal. Inspect all 24 sections. Review the Virtual Boardroom findings. If anything changes, regenerate when required and run review again. Check archived versions for prior edits.
6. In Decision ledger, record your rationale and sign off. Download the specification and Boardroom report under Reports. Settings creates one-use collaboration codes. A client may sign off. A viewer may only read and download.
7. For an e-commerce walkthrough, see test_shop in tests/test_flow.py and the two PDFs in docs/examples. Both contain synthetic test identities and decisions. Open web/public/pitch.html in a browser and use the arrow keys for the 14-slide presentation.

## Verification

Run `python -m unittest discover -s tests -v` for the isolated API suite. It uses test storage only. Run `python tests/live.py` against a running local Compose stack to test a real worker, Redis and MongoDB. For the browser check, install Playwright in the repository root with `npm install --no-save --package-lock=false playwright`, install Chromium with `npx playwright install chromium` and run `node tests/browser.mjs`. Both live tests create synthetic records. Run them only against a disposable local environment.

See docs/ENGINEERING.md for architecture, validation scope and release risks. docs/STATUS.md tracks the full requested backlog. This is a new implementation. No previous test history is assumed.

## Workspace refresh

Use the same Compose project name when upgrading a previous local installation. For the default BriefBuddy folder run `docker compose -p briefbuddy up -d --build` from the directory with compose.yaml. This reuses the named volumes. Do not use the volume removal option. A custom deployment should retain its existing project name, environment variables and storage settings.

Sign in with your existing credentials or select Create an account. New invitations expire after 24 hours. Old, unused codes stay valid until used or revoked by the owner in Settings. The dashboard counts your projects by stage, search matches names and domains, and requirement search covers IDs, text and evidence. Under Change intelligence, select a connected requirement to explore its prerequisites and dependants. Switching focus replaces unsaved preview text.

For a browser-independent rendering check run `node tests/render.cjs` after installing web dependencies. This uses synthetic fixtures and covers initial markup only. Browser layout and interaction checks require the running build.

## Signed-in workspace

Open Projects to filter by stage or search. Star a row to pin the project to the sidebar on this browser. Use Ctrl+K or Command+K to jump to a project or section. On small screens, use the panel icon to open the sidebar. The moon and sun toggle dark and light appearance. The pause button stops decorative motion. The browser remembers these choices locally and respects system reduced motion. Proposal contents jump to individual sections.

To update an already running default Compose installation run `sudo docker compose -p briefbuddy up -d --build --no-deps web` from this directory. This replaces the web container only. For a cold start, use the full stack command above. The separate BriefBuddy-Preview.html is a read-only offline design preview containing synthetic projects. It has no account connection or live integrations.
# BriefBuddy
