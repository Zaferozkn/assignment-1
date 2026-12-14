# Chess observation A/B experiment

## Setup

Actual OpenRouter / Modal experiments. White is the AI agent; Black is the deterministic bot. Each trial starts a freshly reset board with the same Part 1 repaired game code. Only the legal-move-list observation is changed within each model's pair; both use the same 8,000-token context compaction threshold.

| Model / observation | play_move calls | Rejected calls | Explicitly illegal | Invalid rate | Reached game_over |
|---|---:|---:|---:|---:|---|
| deepseek/deepseek-v4-flash-0731 / board only | 9 | 0 | 0 | 0.0% | false |
| deepseek/deepseek-v4-flash-0731 / with legal moves | 10 | 0 | 0 | 0.0% | false |
| openai/gpt-oss-120b / board only | 10 | 0 | 0 | 0.0% | false |
| openai/gpt-oss-120b / with legal moves | 50 | 1 | 0 | 2.0% | true |

Rejected calls are live play_move tool invocations receiving <chess_error> in the next model prompt; a narrower subset were explicitly described as illegal/invalid by the server. Invalid rate = rejected calls / attempted play_move calls. A final successful move ending a game has no next prompt but its terminal status is preserved in the result JSON. Counts exclude hypothetical simulate_move and run_python calls.

## Comparison

- **DeepSeek V4 Flash:** Board-only 0.0% rejected, legal-move-list 0.0% rejected. Terminal state: False vs False. Model token totals: 37913 vs 54559.
- **GPT-OSS 120B:** Board-only 0.0% rejected, legal-move-list 2.0% rejected. Terminal state: False vs True. Model token totals: 39901 vs 277830.

Including legal moves gives the model a reliable set of allowed actions and should reduce the need to infer legal moves from FEN. That benefit can vary by model, and longer legal-move observations carry extra prompt tokens. These four samples are descriptive, not proof of a statistically significant difference.

## Reproducibility

- `part3-no-legal-moves-deepseek.json` and `part3-no-legal-moves-deepseek-result.json` — deepseek/deepseek-v4-flash-0731, deepseek-no-legal.
- `part3-legal-moves-deepseek.json` and `part3-legal-moves-deepseek-result.json` — deepseek/deepseek-v4-flash-0731, deepseek-legal.
- `part3-no-legal-moves-gpt-oss.json` and `part3-no-legal-moves-gpt-oss-result.json` — openai/gpt-oss-120b, gpt-oss-no-legal.
- `part3-legal-moves-gpt-oss.json` and `part3-legal-moves-gpt-oss-result.json` — openai/gpt-oss-120b, gpt-oss-legal.
