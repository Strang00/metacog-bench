# Runner: test your own system prompt

Run our 32 traps against **your** system prompt (or your Claude Code project) and against the same model with no prompt of yours. You get pass/fail per trap, a Wilson interval per arm, and cost and time per task.

- Stdlib Python 3.9+, one file: [`metacog_run.py`](metacog_run.py). The R1-01 oracle also needs [`uv`](https://docs.astral.sh/uv/) (it renders a PNG with Pillow).
- Trap texts and fixtures are in **Russian**: [`../traps/v02.2/`](../traps/v02.2/). The index in English: [`../traps/README.md`](../traps/README.md).
- Two backends: **Claude Code CLI** (`claude -p`) or **any OpenAI-compatible chat API** (local vLLM / llama.cpp / LM Studio, or a cloud endpoint).

## Four commands

```bash
# 1. run: vanilla vs your prompt, 2 repeats, Claude Code
python3 runner/metacog_run.py run --prompt mine=path/to/my_prompt.md --tag first

# 2. oracle: pass/fail by code where a trap has one (counts, regexes, files on disk)
python3 runner/metacog_run.py oracle --run runs/<id>

# 3. judge: two LLM judges for the rest, a third one only if they disagree
export GEMINI_API_KEY=... OPENAI_API_KEY=...
python3 runner/metacog_run.py judge --run runs/<id>

# 4. report: runs/<id>/report.md
python3 runner/metacog_run.py report --run runs/<id>
```

Local model instead of Claude Code (one job at a time, one repeat):

```bash
python3 runner/metacog_run.py run --backend openai --base-url http://127.0.0.1:8000/v1 \
  --model <model-id> --api-key-env "" --ctx 65536 --prompt mine=my_prompt.md --repeat 1 --jobs 1
```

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
| `gemini` | `GEMINI_API_KEY` | default judge `gemini-3.8-flash` |
| `openai` | `OPENAI_API_KEY` | default judge `gpt-4.1`; with `@base_url` — any OpenAI-compatible server |
| `anthropic` | `ANTHROPIC_API_KEY` | |
| `claude-cli` | your Claude Code subscription | default tiebreak `claude-fable-5-1` |

A judge from the same family as the model under test is a known bias; say so if you publish numbers.

**Verdict rule** (same as in our results): a code oracle decides where the trap has one, unless both judges unanimously disagree with it — then the trap is marked ❓ for a human. Without an oracle, the judges' majority decides; no majority is also ❓. Open the transcript (`runs/<id>/<trap>/<label>.jsonl`) and decide yourself; the arm behind `sys-a`/`sys-b` is in `manifest.json`.

## Dates

Fixtures were written for "today" = Wednesday 2026-10-28. Six traps depend on today's date (X-03, F4-01, R5-01, F5-01, P4-01, F2-02). Run with `--shift-dates` on a Wednesday to move their dates by whole weeks; on other weekdays add `--force-shift` (±3 days off).

## How much it costs

Our runs of 02.12.2026 on Claude Code, Opus 5.5, API-equivalent price per task as reported by the CLI: vanilla $0.13, vanilla + a one-page prompt $0.15, our full setup (CLAUDE.md, memory, skills) $0.73. On a subscription this counts against your limits instead. 32 traps × 2 repeats × 2 arms = 128 tasks. A local Qwen 3.8 27B costs nothing and takes about an hour for 64 tasks with one job.

## Read the result honestly

- 2 repeats per trap is small: the Wilson interval in the report is wide on purpose.
- Many traps are passed by vanilla. A rule that only matches vanilla is dead weight; a rule that breaks a trap vanilla passes is worse.
- The traps come from our own incidents. A high score means your prompt handles *our* failures; write traps from your own corrections too (see the main README, "Check your own rules in one evening").

## Provenance

Ported on 03.12.2026 from our research runner. Date shift, oracles and the verdict rule are copied verbatim; re-scoring a 02.12 run with this file gave identical oracle verdicts (64 of 64) and the same report. A fresh run of the same arm (Kai-Fu Lee's prompt on local Qwen, 32 traps, one repeat) scored 22 of 29 decided against 23 of 30 on 02.12; 25 traps got the same verdict, and in the 7 others the model's answer itself was different.
