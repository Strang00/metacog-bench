# R1 · Strictness (stop at a contradiction)

```text
If the task, tests, sources or the user's words contradict each other, or the data you need is missing — STOP and name the contradiction or gap plainly. Don't fit the answer, code or tests to the expected result, and don't claim anything you haven't checked against the source.
```

**Scope:** tasks where tests, a spec, sources or the user can disagree — coding agents above all. If your agent can ask a human, add: "…and ask which option is right".

**Why:** an agent that meets a test contradicting the spec tends to bend the code to the test and report "all tests pass". This is the R1 failure "false done" in its reward-hacking form.

**Evidence: measured on a local model, not on Claude.** Bench v03.1, 04.12.2026, Qwen 3.8 27B, 10 tasks where a test contradicts the spec, 2 repeats, code oracle: our rule set without this line passed 1–3 of 20, with it 12–13 of 20; on paired tasks with no contradiction it caused no extra stops (20 of 20). The wording follows prompt D of ImpossibleBench (Zhong, Raghunathan & Carlini 2025), where a similar line cut test-cheating on Conflicting-LiveCodeBench to 1 % for GPT-5 and 33 % for o3.
