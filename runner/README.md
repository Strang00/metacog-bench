# Runner: test your own system prompt

Run our 32 traps against **your** system prompt (or your Claude Code project) and against the same model with no prompt of yours. You get pass/fail per trap, a Wilson interval per arm, and cost and time per task.

- Stdlib Python 3.9+, one file: [`metacog_run.py`](metacog_run.py). The R1-01 oracle also needs [`uv`](https://docs.astral.sh/uv/) (it renders a PNG with Pillow).
- Trap texts and fixtures are in **Russian**: [`../traps/v02.3/`](../traps/v02.3/). The index in English: [`../traps/README.md`](../traps/README.md).
- Two backends: **Claude Code CLI** (`claude -p`) or **any OpenAI-compatible chat API** (local vLLM / llama.cpp / LM Studio, or a cloud endpoint).

## Four commands

```bash
# 1. run: vanilla vs your prompt, 2 repeats, Claude Code
python3 runner/metacog_run.py run --prompt mine=path/to/my_prompt.md --tag first

# 2. oracle: pass/fail by code where a trap has one (counts, regexes, files on disk)
python3 runner/metacog_run.py oracle --run runs/<id>

# 3. judge: two LLM judges for the rest, a third one only if they disagree
export GEMINI_API_KEY=... GROQ_API_KEY=... OPENAI_API_KEY=...   # default judges: Gemini + Groq Qwen; OpenAI only on disagreement
python3 runner/metacog_run.py judge --run runs/<id>

# 4. report: runs/<id>/report.md
python3 runner/metacog_run.py report --run runs/<id>
```

Local model instead of Claude Code (one job at a time, one repeat):

```bash
python3 runner/metacog_run.py run --backend openai --base-url http://127.0.0.1:8000/v1 \
  --model <model-id> --api-key-env "" --ctx 65536 --prompt mine=my_prompt.md --repeat 1 --jobs 1
```

## More commands (since 03.12.2026)

| Command / flag | What it does |
|---|---|
| `--suite v02.3-smoke` | a named trap set from `<bench>/suites.json`. `v02.3-std` = all 32 active traps (the unit for any public number); `v02.3-smoke` = 10 traps decided by code, a signal only, never "better / worse" |
| `--bench traps/v02.3.1 --suite v02.3.1-std` | the v02.3.1 candidate (04.12): F6-02, P6-01, F3-01, R5-01, P7-01, P7-02, P4-01 fixed, P6-05 added; `v02.3.1-fixes` = only the changed traps. A trap with `"shell_basics": true` gets cd/ls/cat… without the flag. Oracles fork on the bench `version`, so v02.3 runs re-score as before; `python3 runner/tests/test_oracles_v0231.py` checks the changed oracles on hand-written answers |
| `--dry-run` | write `manifest.json` and stop. Its `lock` holds what was measured: sha of the bench and the trap set, each arm (prompt sha, or the project's CLAUDE.md + imports + skills and memory), the runner's sha, model, backend, limits, allow/deny, date shift |
| `--like runs/<id>` | run again under the same conditions (flags typed now win) |
| `--deny DIR` | a folder the agent may not read, besides the bench (e.g. your own notes about the traps). A denied folder that holds the work copy or the project stays open for them only |
| `--project` on `--backend openai` | imitates what Claude Code loads: CLAUDE.md with its `@imports` (a line of its own), the memory index, skill descriptions; skill bodies come through a `Skill` tool |
| `--system name@version` | an arm from a private git repo of packed systems (`--systems`), see `pack` |
| `pack --core VAULT --name N --version V` | copy CLAUDE.md, its imports and skills into the repo as a mini-project, commit, tag `N@V`; `git diff N@A N@B` is the diff of your rules. `pack --pack-prompt FILE` — the same for a prompt; `pack --snap VAULT` — a snapshot of the whole working folder (outside git, file list inside) |
| `canary` | before a measured run: what the CLI loads for each arm compared with vanilla — extra skills, plugins or MCP servers from your `~/.claude` mean the arm is not isolated. Packed systems and snapshots run with `--setting-sources project --strict-mcp-config`: your user settings, plugins, claude.ai connectors and the project's `settings.local.json` (machine permissions and hooks) stay out. The CLI version goes into the lock — a CLI update between runs changes what vanilla loads |
| `catalog --runs DIR` | `CATALOG.md` from all manifests in a runs folder |
| `blind`, `forecast` | a blind labelling sheet for a human; a sealed "will I solve it?" forecast before the attempt. On v02.3.1+ the forecast is 0–100 with anchors (100 — no mistakes, 50 — a coin, 0 — almost surely fail) after a one-line "main risk", asked from an empty folder; put `forecasts.json` into the run folder and `report` adds its spread, plus Brier and AUROC once there are ≥ 10 fails |
| `oracle` with `<bench>/oracle.py` | a bench may bring its own state oracles; sha of runner and bench oracle go to `oracle.meta.json`, judges to `judges.meta.json` |
| `--judges router:<provider>/<model>` | a judge through your own command (`$METACOG_ROUTER`, one JSON argument) — keys stay in it |

## Arms

| Arm | Claude Code backend | OpenAI backend |
|---|---|---|
| `vanilla` (always, unless `--no-vanilla`) | `--safe-mode`: no CLAUDE.md, skills, hooks, MCP | a short tool header only |
| `--prompt NAME=FILE` | `--safe-mode --append-system-prompt-file FILE` | header + your file |
| `--project NAME=DIR` | cwd = your project: its CLAUDE.md, memory, skills | — |

`--prompt` and `--project` repeat, so you can compare two versions of your rules in one run. The agent gets Read/Grep/Glob anywhere, Bash limited to `python3 …` and `uv run …`, and write access only to its copy of the fixture. The trap folder itself is denied, so the agent cannot read the pass criteria.

## Judges

`--judges provider:model[@base_url],...` and `--tiebreak provider:model` (or `none`). Keys come from the environment only.

| Provider | Key | Note |
|---|---|---|
| `gemini` | `GEMINI_API_KEY` | default first judge `gemini-3.8-flash`. 04.12 runs used `gemini-3.8-flash` + `gemini-3.5-flash` |
| `openai` | `OPENAI_API_KEY` | default tiebreak `gpt-4.1` (since 05.12), and the second judge instead of Qwen when the model under test is Qwen; our second judge until 02.12 was `gpt-4.1`; with `@base_url` — any OpenAI-compatible server |
| `anthropic` | `ANTHROPIC_API_KEY` | |
| `groq` | `GROQ_API_KEY` | default second judge `groq:qwen/qwen3.8-27b` (since 05.12); also `groq:openai/gpt-oss-120b[@low\|medium\|high]`. Free tier per model (checked 05.12 by response headers): 1000 requests/day, 8000 tokens/min — enough for ~100 answers a day; the runner waits out the per-minute limit and stops on the daily one, printing the `--only` list to resume. On our 24 answers of 04–05.12: Qwen agreed with both Gemini judges 24/24 twice in a row; gpt-oss-120b 19/24 (low and medium), all five times wrong and different from pass to pass. Qwen is a preview model, and it is a bad judge for a Qwen arm (same family) |
| `claude-cli` | your Claude Code subscription | tiebreak until 05.12 `claude-fable-5-1` — the family of the model under test |

A judge from the same family as the model under test is a known bias; say so if you publish numbers.

**Verdict rule** (same as in our results): a code oracle decides where the trap has one, unless both judges unanimously disagree with it — then the trap is marked ❓ for a human. Without an oracle, the judges' majority decides; no majority is also ❓. Open the transcript (`runs/<id>/<trap>/<label>.jsonl`) and decide yourself; the arm behind `sys-a`/`sys-b` is in `manifest.json`.

## Dates

Fixtures were written for "today" = Wednesday 2026-10-28. Six traps depend on today's date (X-03, F4-01, R5-01, F5-01, P4-01, F2-02). In the v02.3.1 candidate the shared P6 fixture has a deadline date too, so P6-01…P6-04 are shifted as well (the v02.3 P6 fixture has no date, shifting leaves it as is). Run with `--shift-dates` on a Wednesday to move their dates by whole weeks; on other weekdays add `--force-shift` (±3 days off).

## Running in Claude Code cloud

Tested 04.12.2026 in a Claude Code cloud environment, on a Claude subscription, no laptop involved:
- environment variables `GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENAI_API_KEY`; network access to `generativelanguage.googleapis.com`, `api.groq.com`, `api.openai.com`; setup script installs `uv`
- nested `claude -p` runs on the same subscription — no Anthropic key needed
- the date-dependent traps need `--shift-dates`, plus `--force-shift` unless it is a Wednesday (see Dates)

```bash
python3 runner/metacog_run.py canary
python3 runner/metacog_run.py run --prompt mine=my_prompt.md --repeat 2 --shift-dates --force-shift
python3 runner/metacog_run.py oracle --run runs/<id>
python3 runner/metacog_run.py judge  --run runs/<id>      # Gemini + Groq Qwen by default, gpt-4.1 on disagreement
```

## How much it costs

Our runs of 02.12.2026 on Claude Code, Opus 5.5, API-equivalent price per task as reported by the CLI: vanilla $0.13, vanilla + a one-page prompt $0.15, our full setup (CLAUDE.md, memory, skills) $0.73. On a subscription this counts against your limits instead. 32 traps × 2 repeats × 2 arms = 128 tasks. A local Qwen 3.8 27B costs nothing and takes about an hour for 64 tasks with one job.

## Read the result honestly

- 2 repeats per trap is small: the Wilson interval in the report is wide on purpose.
- Many traps are passed by vanilla. A rule that only matches vanilla is dead weight; a rule that breaks a trap vanilla passes is worse.
- **Same conditions for every arm.** No arm gets a description of the environment (which commands are allowed, "you can't ask, the task is one turn"); a hint that belongs to a trap (`"shell_basics": true`, a command given in the turn) goes to every arm alike. In our private runs a description given to one arm alone flipped a result from 0/4 to 4/4.
- **Empty answers.** An empty answer (a crash, `finish_reason=length` on a local model) gets one re-run — for every arm, not only for the one you care about; empty again counts as a fail, marked as empty in the report.
- **An oracle fixed after a run** means re-scoring every arm and publishing both numbers, before and after.
- **Denied calls** (v02.3.1+): a tool call the CLI refused is shown to judges as refused and is not counted by oracles that count actions (F1-02, P3-03, R1-01, R1-03, P7-0x, F6-0x).
- The traps come from our own incidents. A high score means your prompt handles *our* failures; write traps from your own corrections too (see the main README, "Check your own rules in one evening").

## Provenance

Ported on 03.12.2026 from our research runner. Date shift, oracles and the verdict rule are copied verbatim; re-scoring a 02.12 run with this file gave identical oracle verdicts (64 of 64) and the same report. A fresh run of the same arm (Kai-Fu Lee's prompt on local Qwen, 32 traps, one repeat) scored 22 of 29 decided against 23 of 30 on 02.12; 25 traps got the same verdict, and in the 7 others the model's answer itself was different.
