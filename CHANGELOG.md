# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).  
The version in `pyproject.toml` is the source of truth for the package.

## [Unreleased]

- **Game kit: a new web game starts from a game that runs** — a new static game project gets `game-shell.js` (canvas with high-DPI and letterbox, one fixed-step loop, keyboard + mouse + touch with on-screen buttons on phones, title / pause / game over / win screens, score and best score, pause on focus loss, shake / flash / hit-stop / particles / pop-ups) and `sfx.js`, plus the starter closest to the request: an arcade dodger, a platformer (coyote time, jump buffer, variable jump, checkpoints) or a space shooter (telegraphed waves). A named classic (snake, tetris, pong …) or an unknown genre gets the shell and a blank `game.js`. The writer changes the starter into the requested game instead of writing a loop, input and screens from an empty page (`daedalus/game_kit.py`, `daedalus/kits/`). Nothing overwrites a game's own code; 3D requests are not put on the 2D kit.
- **Playtest with real keys** — the old keyboard check counted keydown events with a listener of its own, so it passed for a game that ignored every key. Gameplay verify now plays the game (`daedalus/game_playtest.py`): a game on the kit exposes `window.__daedalus` (`getState`, `sendAction`, `runSelfTests`), and the playtest checks that Enter starts it, the loop ticks, held arrows / WASD / Space move the hero, P pauses and resumes, the game's own self-tests pass, a loss shows game over and Enter restarts with the score reset, and on a 390×844 phone the page does not scroll sideways and a tap starts it. A game without the hook is judged by its pixels (still while idle and still after Enter, Space, a click and the arrows fails). A failed playtest hands the writer a numbered list of what to change, not just "FAILED".
- **Bulgarian and short game requests build** — "направи тетрис", "Създай космически шутър" and "Направи ми платформър с лисица…" were treated as small talk or as no game at all: the small-talk test matched words inside other words and the game test knew few Bulgarian forms. Game words are now stems in Bulgarian and whole words in English, a request to make or change a game is never a chat-only turn (unless the owner chose talk mode), and the shared game test that turns on the handbook, tests and the lead's review knows genre and title words in both languages.
- **Smaller build prompt for a small game** — the 2D arcade plan no longer loads the release-QA and capability documents (they were loaded twice and are about shipping); a game on the kit gets a short kit brief and a short handbook Core that lists only what the shell does not already do (about 6 k characters instead of 11 k for "make a snake game").
- **Studio** — the header switches say what they are (Effort, Scaffold, Budget); the Settings shortcut in the header is an icon next to the Settings tab; on a wide screen World opens in the side rail instead of a second World tab that showed the chat; the composer's autopilot button is called **Autopilot** (Flight is its log); the mentor model box says "No models" instead of staying empty; the guest-computer (SmolVM) note follows the chosen language.

- **Mentor as lead programmer** — the Mentor (the stronger, owner-chosen model) now leads the build and never writes code; the Daedalus model builds and calls the tools. At the start of a build turn the Mentor turns the owner's words into a plan for the writer: a brief, a checklist of everything the owner asked for, the look, and steps (`daedalus/mentor_lead.py`). When the kernel's checks say "complete", the Mentor looks at the newest frames and the main source, checks them against the checklist, and either accepts or sends the turn back with concrete fixes (at most 2 extra rounds, 3 reviews). When it cannot run (Mentor off, Rules only, no key, day cap, budget, error), the kernel verdict stands and the reason is recorded; no review is claimed. Plan and reviews are Run events (`mentor_plan`, `mentor_review`). The director digest now names the project, says it exists, and carries the request and checklist; it can no longer advise `playground_new` on an existing project.
- **Project chat answers questions** — a project-chat message that asks for no change is answered from the project's files without the build loop; every playground write and every non-read tool is refused for that turn (`daedalus/project_chat_intent.py`, job field `mode: ask|build`). A change request builds as before.
- **Project chat sees the request** — the owner's words go first into the writer's prompt and drive routing; before, they came after up to 28 files and were cut off at 8000 characters on any real project, and keywords in the code chose the playbook.
- **Cut tool calls** — a tool call cut off by the output limit is refused with the fix (split into smaller files) instead of failing without a reason. A failed `read_file`/`list_dir` no longer blocks a finished build. Proof frames are no longer hidden from the Mentor by the kernel's own README/screenshot updates.
- **OmniRoute sidecar** — optional OpenAI-compat brain on `http://127.0.0.1:20128/v1`. Provider `omniroute`, default model `auto`. Studio preset **omniroute** pins master/`balanced` to `auto`, `fast` to `auto/fast`, `deep`/`coder` to `auto/coding`. Dummy key on loopback; gateway is not vendored. Mesh router does not intercept. Spend envelope does not block this sidecar.
- **Mentor helm (toggle)** — kernel `daedalus/mentor.py` steers PLAN PROGRESS NEXT from disk inspect + RAG. It does not write game files. Default **on**; Studio **Mentor ON|OFF**, `GET/POST /api/v1/daedalus/mentor`, KV `adn:daedalus_mentor`, env `DAEDALUS_MENTOR=0` wins for tests/CI. When off, the old BuildLoop NEXT remains (with a same-tool retry cap). Always-on correctness: Phaser/`ticker` counts as a loop; playbook `playground.vite`; BuildLoop kind sync from `playground_new`; kernel visual proof on round-budget exhaust; chat DoD gets `browser_ok`; Navigator game asks no longer attach `NEED_PROPOSE`.
- **Mentor director (LLM)** — owner picks the helm model. Recommended: Claude Fable 5.1, GPT-6 Astra, GPT-5.6 Sol/Terra, Claude Opus 4.8, GPT-5.5, Kimi K3, GLM 5.3, Grok 4.6. Auto prefers a mid-cost director (Grok 4.6 on OpenRouter). Custom ⋯ dialog accepts any OpenRouter / AllToken / Novita id; Brain preset list is in the datalist. Token control: skip when the Vite `#app` scaffold is unambiguous; max ~320 out / ~1.8k in; 40k tokens/day; ≤2 LLM calls per native turn; 10s timeout (`DAEDALUS_MENTOR_TIMEOUT` 3–60s, GLM 5.3 hidden reasoning needs the extra); JSON only. `DAEDALUS_MENTOR_LLM=0` or **Rules only** spends nothing. Failed visual proof / missing `node_modules` / Phaser parent vs HTML mount → **RETURN TO WRITER** (`write_file` / `npm install`), never another `browser`. Mentor still does not write game files. The director inspect digest now carries a compact **tool graph** (tools, NEXT edges, standards, recovery). After a failed check the kernel queues a pending **correction** in Studio Lessons (`origin=mentor_correction`) with the writer NEXT — Approve, never a silent harness edit. Canvas proof success says the HUD is in the screenshot, not “0 DOM characters”. `run_command` peels `|` / `&&` / `2>&1` off `npm`/`pnpm`/`npx` so a piped install still runs. Vite visual proof runs `npm install` + `vite build` before Chromium, then copies `assets/*` into `dist/assets/` so Phaser `load.image` does not 404. A failed compile gate is a failed proof, not a stub-canvas skip. Cheap writers without vision (DeepSeek / MiniMax) retry the persona turn without the proof PNG instead of 404. Headless Chromium uses Swiftshader (not `--disable-gpu`) so Phaser WebGL is not a black frame; a tiny/solid PNG is a failed blank check. Proof-fail lets the director LLM (Fable) consult instead of skipping.
- **Live Vite/HTML eval runner** — `scripts/live_eval_agent_chat.py` drives `Daedalus.chat` (RAG, Navigator, workers, review-gate), not only the kernel BuildLoop. `--mentor-choice` pins the director (`or-glm-53`, `or-astra`, …). `--preset glass` is a long Vite+Phaser GDD (Glass Orchard). 2026-09-08 Lumen Bloom: Claude Sonnet 4.6 created a Vite+Phaser tree but shipped a blank screen (`main.js` still scaffold). `generate_image` now decodes OpenRouter `data:` URLs instead of `httpx.get` (`URL too long`). JS lint no longer treats sibling `for (let i` loops as a SyntaxError.
- **Platform Acceptance QA** — builtin skill `platform-acceptance-qa` plus `daedalus/platform_acceptance.py`. Every build is a versioned candidate (`project_id + target + revision + artifact_hash`). Web proves Chromium gameplay, Godot proves a live scene + input, mobile proves emulator/device smoke. `skipped` / `blocked` / `fail` are not success. `production({action: qa})` returns the machine verdict; `production({action: pipeline})` still collects evidence. Fifteen acceptance assertions and example prompts live in the skill.
- **Capability registry** — `daedalus/capability_registry.py` is the sole source of truth for platforms (`web`, `godot`, `expo`, `capacitor`) and capabilities (`create` … `device_smoke` … `rollback`). Unknown platforms fail closed. `release_decision` allows a ship only when required evidence is `pass` for the same project, revision, and artifact hash; skipped/blocked/fail never count; a missing hash or mutable artifact cannot publish. Wired into the kernel, builder, autopilot, publish, and engine runners.
- **Capability-first pipeline** — one kernel (`daedalus/capability.py`) walks Intent → Plan → Context → Build → Verify → Polish → Export → Publish. Adapters swap the checks: WebAdapter (`web_first.py`, Chromium / Vite / Phaser), EngineAdapter (`godot_first.py`, Godot 4.3), MobileAdapter (`mobile_first.py`, Expo or Capacitor). Missing runner is FAIL, not skip. Godot never becomes HTML; Expo web is not a device pass. `production({action: pipeline})` is the cross-platform entry; `engine({action: pipeline})` stays Godot. Publish needs green runtime, gameplay, visual, and export. No parallel writers on the same file.
- **Godot-first pipeline** — `daedalus/godot_first.py` walks preflight → contract → context → slice → runtime → visual → review → export → publish. `kind=godot` never falls to Vite/HTML. Missing Godot 4.3 or export templates is FAIL, not skip. Preview HTML is not Play. Native `edit_file` patches `.gd`/`.tscn`. `engine({action: pipeline})` runs the order; Stage 8 publishes only the Stage 7 artifact and keeps the previous release for rollback. Playground tool results (`read_file`, `list_dir`, `math3d`, `spatial`, `game_lint`, `engine`, visual proof) name `playground/projects/{slug}/` and a NEXT call so the model stops hunting `/workspace`. `write_file` runs a syntax/arcade gate (`daedalus/write_gate.py`): duplicate `let`/`const`, unbalanced JS, missing canvas/loop. Bytes stay on disk; the result is FAILED until a clean write. `DAEDALUS_WRITE_GATE=0` opts out. `game_lint` now parses JS/HTML. `math3d` mismatch is FAILED.
- **OpenRouter tool rounds** — native tool calls live in `daedalus.llm_client.call_with_tools` (no Chroma). They send `provider.require_parameters` and the Daedalus Referer/Title headers so MiniMax/DeepSeek are not routed to a host that ignores `tools`. `scripts/live_eval_build.py` probes MiniMax M2.7 then DeepSeek V3.2 (`--better` tries Claude / GLM / Kimi for a 3D slice).
- **Router** — a Playground game ask that says «не чети daedalus/agent.py» no longer merges `harness.fix` into the plan. Native `browser` on a Playground slug/path opens the running game (`visual_proof`) instead of inventing `file://` URLs.
- **Visual proof (S2)** — after the last Playground write on a visual kind, the kernel opens the running game (`daedalus/visual_proof.py`): Chromium for web, Godot headless when `GODOT_BIN` is set. Frames go to `studio/proof/` and into the persona turn as vision. Missing Chromium or Godot is an honest gap, not a skip-pass. `DAEDALUS_VISUAL_PROOF=0` restores plan-score-only. Playground `README.md` now carries Status (built / left / proof) and an Assets size table. `write_file` / `playground_new` / failed `run_command` name the slug path so the model stops hunting `/workspace`. Godot skill documents silent pack/save traps (owner chain, GLB inline, trimesh FPS). Progress: `docs/BUILD_LOOP_PROGRESS.md`.
- **Build loop (S1)** — the plan drives the model. `daedalus/build_loop.py` observes every native tool result during a Playground/build turn, marks plan steps ✓/✗/☐, and when the model goes quiet scores the Definition of Done *inside* the native round loop. Incomplete → the kernel injects PLAN PROGRESS (failed calls, missing required steps, NEXT tool with slug/args) and grants bounded fix rounds (`DAEDALUS_BUILD_FIX_ROUNDS`, default 3). The turn ends complete or with an honest BUILD LOOP summary. `job_contract.evaluate(strict=True)` scores the plan without a "готово" claim; a failed call repaired by a later successful call of the same tool is no longer a blocker. Progress: `docs/BUILD_LOOP_PROGRESS.md`.
- **Tool catalog + router** — one catalog of every native tool, NEED_* leftover, skill, and knowledge file (`daedalus/tool_catalog.py`). Task playbooks are graphs (`daedalus/task_playbooks.py`): arcade, 3D math/SLERP, crowd/spatial, Godot, Unity, epic world, harness patch. The kernel matches the ask before the LLM talks, injects a TASK PLAN with docs, auto-runs consult tools (`spatial` advise, `game_canon` study, skill load), and exposes only that subset so cheap models stop hunting `daedalus/agent.py`. `job_contract` scores required steps. Inspect: `GET /api/v1/daedalus/tools` and `/api/v1/daedalus/tools/route?q=…`.
- **Play Lab computers** — local HTTP still always serves the specimen. Optional **SmolVM** guest Chromium (`pip install smolvm`, not vendored) adds a live viewer + CDP so the owner can watch. `DAEDALUS_LAB_BACKEND=auto|local|smolvm|docker`. Explicit `smolvm` without the package fails closed; `auto` falls back to local. Windows guests are not started. Studio World → Watch build.
- **Connectors** — Studio / Command Center one screen for the brain (Ollama or cloud), GitHub/GitLab, Netlify, MCP servers, mesh, Play Lab, 3D keys. Values go to `$DAEDALUS_DATA/secrets.env` (masked in the UI, never git). Recommendations say which key to set first (OpenRouter/AllToken vs GitLab vs GitHub PAT).
- **One brain** — activating Ollama (wardrobe, Connectors **Brain**, or `DAEDALUS_PROVIDER=ollama`) routes Studio chat, Command Center, workers, autopilot, and CLI. Workers inherit the local model instead of staying on OpenRouter/NVIDIA defaults. A leftover cloud `DAEDALUS_MODEL` is not sent to Ollama. Studio **Brain** is a compact switcher; keys live on Connectors.
- **Git forges** — clone GitHub **or** GitLab; playground push honours `provider`; GitHub Pull Request and GitLab Merge Request (`create-upstream-pr`, native tool `git_forge`). Playground menu 🔀 PR / MR.
- **Skill memory** — catalog (name + description) plus at most one SKILL.md body per turn. `draft_from_failure` / `draft_from_success` write pending JSON; they stay out of the next prompt until owner Approve in Studio **Уроци**. Native `skill` is catalog/load/pending only — the agent cannot approve itself.
- **Hard-job slices** — playground work that is already multi-file keeps a job ledger (`original ask`, acceptance, named artifacts) under `$DAEDALUS_DATA/jobs/`. `spawn_subagent` takes `role=explorer|coder|verify` (explorer/verify cannot write), injects only the asked artifacts, and refuses `TASK_COMPLETE` that contradicts a failure. Definition of Done blocks "готово" while slices remain or the reply admits it did not finish. Whisper chat and greenfield playable slices are unchanged.
- **Studio chat jobs** — Studio starts `POST /api/v1/daedalus/chat/jobs` and listens on SSE (`…/stream`) with live tool labels and **Спри**. The blocking `POST /api/v1/daedalus/chat` stays for API/mesh clients.

### Security

- Peer HTTP ask/chat refuses an empty mesh key (fail closed). Ping on loopback still works without one. Compose no longer ships a default peer secret.
- Sandbox child processes use the same secret-stripped env as the Studio shell.
- Unpublished `/apps/{slug}/db/{key}` writes return 404. Clearing the whole KV store needs the owner token. Published games keep anonymous single-key writes.

### Studio

- Canonical chat/build UI: Godot / Unity / node / auto in the kind dropdown; Command Center is proposals, GDD, playground. Fetch calls check `res.ok`, show errors, and disable buttons while in flight.
- Command Center list pages escape `innerHTML`. Markdown links in the old chat only allow `http(s):`.
- Owner-facing copy no longer points at Replit Secrets or a foreign product name in titles.
- Command Center CSS is local (`/admin/static/admin.css`) — no Tailwind CDN, no Google Fonts.
- One top nav (Studio / Playground / Game Studio / Proposals / Setup). Desktop sidebar is gone; mobile uses the same five items. Command Center uses Studio gold instead of cyan.
- UI language is English by default. Bulgarian is an explicit EN|BG choice (`localStorage dx.lang`) and does not mix with English on the same screen.

### Delivery

- Docker image health in CI sets `DAEDALUS_TOKEN` so a public bind is allowed. Ruff F401 on `chat_jobs` and the new hardening tests.

### Games

- **Capacitor ship** — wrap an existing vite/static/vite-react Playground game as iOS + Android without rewriting to Expo. Capacitor + official plugins; Ionic UI is optional for app chrome only. Cloud writes `studio/capacitor/` and a local sync script; it does not run Xcode or Android Studio. A config file is not store-ready. Expo / Godot / Unity keep their own native paths. PakePlus-iOS stays an iOS-only fallback.
- **Senior game-engineer kit** — native `math3d` (stdlib SLERP / Möller–Trumbore / look-at / projection; optional numpy cross-check; `claimed` verifies a formula before C++). `spatial` picks grid/quadtree/octree/BVH and scans nested collision loops. `game_lint` runs ruff, clang-tidy/format when installed, C#/Unity heuristics, Godot-3 API smells; format does not write. `profiler` parses NUnit/Unity Test XML, Chrome traces, Tracy CSV (`kind=tracy`), FPS logs; `unity_tests` needs `UNITY_PATH` and is not Play. `game_canon` studies DOOM 3 BFG, Mindustry, Game Programming Patterns, tinyrenderer, stb, GLM, DirectXMath, and Tracy (clone under `$DAEDALUS_DATA/canon/`, allowlisted files) — steal structure, never copy. RenderDoc is owner-side frame capture. Skills + `daedalus/knowledge/` (including `game_dev_agent_knowledge_base.md`) cover DOD, transform math, netcode, spatial/SIMD. The kit is wired into chat (`GAME ENGINEER CONTRACT`), Playground/Studio planner addenda, full autopilot, `eng-check` (warn, not block before files), and the job contract (heavy 3D/physics claims of "готово" require at least one eng tool; Snake/Tetris do not).
- **Game canon roadmaps** — `game_canon` also covers Milo Yip's study path (`milo-path`: readme + isbn.csv, not PDFs), CIS 2024 roadmap, `awesome-game-engine-dev`, Azurelol C++ architecture samples (`chunk` by class/struct with a Context comment), and Unity Chop Chop **wiki** pages (`wiki/…` fetches the GitHub wiki). `kurong00/GameProgramBooks` is listed only to **refuse** clone/open (copyrighted ebook dump). Compact RAG notes in `daedalus/knowledge/game_roadmaps.md`. Still never copy assets, books, or Chop Chop into a Playground game.
- **Honesty suite** — `python -m daedalus.game_agent_bench` (and `GET /api/v1/daedalus/bench`) runs in-process checks against this harness: skip is not a playtest, a racer “ship” is not a store claim, empty world/systems JSON fail closed, Unity without an Editor is an honest refuse, explorer cannot write. Results may land under `$DAEDALUS_DATA/bench/`. This is not a vendor bake-off.
- **Unity MCP or honest refuse** — `engine` on a Unity project talks to `DAEDALUS_UNITY_MCP` (owner-installed local Editor plugin) or `UNITY_PATH` batchmode (import is not Play). Without either it returns an honest non-promise. We do not vendor Unity. Gate `unity-check` does not block guided racing.
- **Production layer** — M0–M3 stays a labelled prototype. `design/systems.json` plus persist and pause/settings is the production layer. Native `production`. Gate `production-check` does not block guided racing before files exist. Empty systems JSON is not a production layer. Store-ready / готово за стора on a prototype fails (a racer “ship” mesh does not).
- **World kit runtime** — epic projects ship a playable campaign slice: save `{version, region, act, flags, inventory, quests}`, `world/quests.json`, `characters/*.dialogue.json`, gated `levels/graph.json`, and `src/world/runtime.js`. `world({action: prove})` walks talk → flag → quest → travel. Hollow map/graph JSON fails. Gate `world-check` does not block guided builds that have no files yet.
- **Asset pipeline v2** — `assets({action: atlas|tileset|sfx|font})` packs a 2D kit (PNG atlas + tileset, procedural WAV, 5×7 font) with no paid APIs. `assets({action: mesh})` submits Tripo/Meshy/fal only when `FAL_KEY` / `TRIPO_API_KEY` / `MESHY_API_KEY` exist; otherwise `{need_key: true}` and no fake hero GLB. Greybox is a labelled cube. Suno is a file drop. Gate `asset-check` does not block guided racing before files exist.
- **Gameplay bot** — visual web kinds run `playtest/scenario.json` (hold keys → canvas pixel-diff, required win/lose). `requestAnimationFrame` FPS and `performance.memory` are gates when the sample is real; a thin headless sample warns. `playtest/balance.json` is a 1000-round economy/combat sim: a resource that only grows, or a fight that never/always wins, fails. Click-Start is not a playtest. Godot/Unity stay on the engine runner.

### LLM

- **OpenRouter Free** preset (`or_free`) — all slots on `$0` OpenRouter ids (`poolside/laguna-s-2.1:free` + `openrouter/free`). Applying any preset now also pins planner/coder/reviewer/analysis/claude to that preset’s core models, so an eco/free mix cannot silently call paid Claude defaults.
- Autopilot coder/reviewer no longer stall on ungated `deep_worker` permission: they fall back to `coder` / `reviewer`. Static HTML scaffolds escape the project description so a brief that mentions `<canvas>` cannot fake a game element. Coder output in ```html fences is ingested (weaker `:free` models rarely emit `===FILE===` blocks).

## [0.3.8] — 2026-08-29

### Games

- **Dissection** — a specimen pipeline for “make it like this game”. Give Daedalus a name, a URL, a git repo, or files in a Play Lab. It fingerprints the stack, optionally probes with Chromium, and writes `assets/_dissection.json` + `design/dissection.md` onto the project being built. GDD, planner, guided build, and autopilot read that specimen. Inspiration only — not a clone of code or assets.
- **Play Lab** — Daedalus’s virtual computer for those specimens. Always a jailed tree under `$DAEDALUS_DATA/labs/{id}/` plus local HTTP on 127.0.0.1. Optional Docker HTTP VM if the image is already local (`DAEDALUS_LAB_PULL=1` to pull). Native `.exe`/`.msi`/`.dmg` installers are refused.
- Native tools: `dissect_game`, `play_lab`. Studio **Свят**, Game Studio, and Playground expose the same flow.

## [0.3.7] — 2026-08-29

### Autopilot

- One builder pipeline on standalone: Studio, API, and `mode=light` all run `run_full_autopilot`. The host admin adapter stays when Daedalus is embedded in a host app.
- Visual critic is **on by default** (`DAEDALUS_QUALITY=0` to opt out). `playground_quality.evaluate` is actually called; an unparsed critic is not a pass.
- Playwright gameplay (click / canvas / keyboard) is required for visual web kinds. A screenshot or persona playtest is not a substitute. Skipped Chromium fails closed.
- Godot kinds must pass a headless probe (`GODOT_BIN`). Unity kinds must run Editor `-batchmode` (`UNITY_PATH`). Missing binaries fail; scaffold is not a playtest.
- Studio verify and playground revive treat skipped runtime smoke as a fail, not a pass. Missing engine binaries are not LLM-repaired.

### Delivery

- GitLab CI: mypy on the new kernel modules; pytest prints coverage (no percentage gate).
- `uv.lock` is committed; CI runs `uv lock --check`.

## [0.3.6] — 2026-08-29

### Agent

- One typed tool protocol (`daedalus.tool_protocol`). Native names are canonical; NEED_* markers are a text encoding of the same calls. No new marker names.
- The agent loop scans markers via `daedalus.need_scan` instead of a 230-line inline parse. Native discovery runs up to 8 rounds; NEED_BATCH planning is skipped when native tools are on.
- Effort overlay is atomic: provider + model + base URL + credentials move together. A wardrobe/Ollama tag is not sent to the owner's cloud provider.

### Autopilot

- Durable run log under `$DAEDALUS_DATA/runs/` (JSONL events + checkpoint). Orphan recovery keeps the log and tells you to resume, not start over. `resume=true` on `/api/v1/playground/projects/{slug}/autopilot` skips completed stages.
- Skip is not success. A skipped browser check does not flip `ok` and is not ship evidence. `DAEDALUS_QUALITY=1` turns the optional critic on; it stays off by default.

### Playground

- Studio `POST /api/v1/playground/projects/{slug}/assets/generate`. The scaffold `scripts/generate-asset.js` calls that URL (admin-compat path is a 404 fallback).

### Delivery

- GitLab CI `ruff check` on the new modules plus syntax/undefined-name rules for the tree. Do not treat this as a format of `agent.py`.

## [0.3.5] — 2026-08-29

### Security

- Studio and Command Center mutations require an owner token (`DAEDALUS_TOKEN` or `$DAEDALUS_DATA/owner.token`). Loopback Studio bootstraps it; a public bind without a token refuses to start.
- `daedalus serve` defaults to `127.0.0.1`. Docker/VPS still bind `0.0.0.0` and must set the token.
- Shell is argv-first (`shell=False`). Metacharacters (`|;&$()`) are refused unless `DAEDALUS_SHELL_LEGACY=1`. A public bind disables the runner unless `DAEDALUS_SHELL_ISOLATION=1`. The cwd jail is not a container.

## [0.3.4] — 2026-08-24

Current product state in this GitLab repository.

### Agent

- FastAPI Studio at `/` and Command Center at `/admin/daedalus/*`.
- Native tools (files, shell, search, browser, MCP, sub-agents, playtest).
- SQLite + Chroma memory; preferences and learned skills.
- Autopilot with Definition of Done; proposals with an Approve gate.
- Optional evolution (idle gardener) and offline kit.

### Games

- Playground kinds: static, vite, vite-react, fastapi, streamlit, node, expo, unity, godot.
- Arcade craft: Vite + Three.js WebGPU racers (`src/racer/`).
- Godot 4: 2D scaffold and 3D greybox room (plate → door), headless probe if a Godot binary exists.
- Blender jobs: emit-only (no `bpy` in the Daedalus process).
- Capsules and Live (Netlify / GitLab Pages / 1h preview).

### Delivery

- CLI: `daedalus serve | ping | models | desktop`.
- Docker Compose + GitLab CI image.
- Windows: `install.ps1` / `Daedalus-Setup.exe` with private CPython; Start Menu uses `Daedalus.vbs` (optional unsigned `Daedalus.exe` still built when compile succeeds).
- LLM: AllToken, OpenRouter, Novita, NVIDIA, Ollama and other local backends.

### Documentation and brand

- Public GitLab docs are English and describe only Daedalus.
- [docs/INSTALL.md](docs/INSTALL.md) — ZIP/git, venv, Docker, Windows `Daedalus.vbs` Start Menu option.
- Mark: labyrinth + compass-bird — [assets/logo](assets/logo/README.md).
