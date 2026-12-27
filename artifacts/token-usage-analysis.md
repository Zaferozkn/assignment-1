# Django SWE-bench: measured context compaction analysis

Model: `deepseek/deepseek-v4-flash-0731`. Instance: `django__django-15368`.
Both agent runs were executed in real Modal SWE-bench testbeds, used the same submit-task skill, and their patches passed the published Django tests.
The 6,000-token threshold is enabled only for the compacted condition; the baseline ran with no compaction.

| Measured metric | 6,000-token compaction | No compaction |
|---|---:|---:|
| ReAct action model calls | 24 | 37 |
| Action prompt tokens | 98636 | 366787 |
| Action completion tokens | 4579 | 5022 |
| Action total tokens | 103215 | 371809 |
| Context compaction calls | 6 | 0 |
| Extra summary prompt tokens | 32102 | 0 |
| Extra summary completion tokens | 5180 | 0 |
| **All-in recorded model tokens** | **140497** | **371809** |

All-in compacted minus baseline usage: **-231312 tokens**.

## Compaction audit

- Summary 1: active prompt estimate 8530 → 4760 tokens.
- Summary 2: active prompt estimate 9393 → 5864 tokens.
- Summary 3: active prompt estimate 6352 → 1935 tokens.
- Summary 4: active prompt estimate 6028 → 2002 tokens.
- Summary 5: active prompt estimate 6167 → 2163 tokens.
- Summary 6: active prompt estimate 5470 → 2288 tokens.

## Explanation and tradeoffs

Compaction replaces older actions/observations with model-generated working memory, while preserving original instructions and the newest complete tool exchange. It reduces the repeated input history on later calls and can extend the agent’s usable context window.
The extra summarization model calls are not free: their prompt and completion tokens are included above. Summaries can lose useful specifics, and a poorly chosen summary can harm action quality. In shorter tasks, the summary cost may exceed its savings.
The observed run-to-run total also reflects stochastic differences in agent actions and number of steps: the compacted run used fewer action requests here. It is not a controlled identical-action cost comparison and should not be interpreted as proof of a general percentage saving.

## Evidence

- `artifacts/django__django-15368-trajectory.json` — compacted prompt/response/compaction audit.
- `artifacts/django__django-15368-baseline-trajectory.json` — full-context baseline transcript.
- Both matching patches passed the fresh published-image SWE-bench evaluation in GitHub Actions.
