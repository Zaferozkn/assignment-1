# AI usage disclosure

The assignment was developed with AI assistance. This disclosure describes the tools and how they were used.

- **ChatGPT (OpenAI / GPT-6):** Interpreted the assignment, drafted and reviewed Python changes for the shared ReAct loop, coding agent, context compaction, and chess tool interfaces; helped debug CLI and integration failures; drafted automated GitHub Actions experiments and the analysis/packaging scripts; inspected actual GitHub test logs, model trajectories, and evidence. Code was committed to the assignment branch with this assistance. The student remains responsible for reviewing, understanding, and submitting it.
- **DeepSeek V4 Flash 0731 through OpenRouter (`deepseek/deepseek-v4-flash-0731`):** Operated the actual coding agent to produce `artifacts/fix.patch`, ran the Django SWE-bench coding task with and without compaction, and was used for real chess experiments. Its API responses, tool calls, and context compactions are retained in the corresponding trajectory files.
- **GPT-OSS 120B through OpenRouter (`openai/gpt-oss-120b`):** Used as the second model for the chess observation A/B experiment. Its actual decisions and outcomes are recorded in the per-model trajectories and game state files.
- **Modal/SWE-ReX:** Provided isolated environments for model-generated terminal commands, patch evaluation, and the live chess server. It is a compute/execution service, not the author of model responses.
- **GitHub Actions:** Reproduced tests and launched explicitly bounded, budget-checked agent experiments, preserving actual files and execution logs as evidence; it did not synthesize the model trajectories.

All experimental files labeled as trajectories or results must be derived from actual executions; missing/failed experiments are not to be replaced with fabricated evidence. Passing tests or producing a patch is reported only after successful evaluation.

No API keys, tokens, or other credentials are committed to this repository or included in the submission archive. Secrets are configured in GitHub Actions.

## Basic chess evidence provenance

The basic-game trajectory (`artifacts/part3-trajectory.json`) and result (`artifacts/game-result.json`) are byte-for-byte copies of the actual terminal GPT-OSS legal-moves observation A/B run. This is one real game reused as evidence for both requirements; it is not an additional independent completed trial. Independent DeepSeek basic-run attempts did not reach game_over, so their unfinished records were not misrepresented as completed games.
