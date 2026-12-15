# GenAI Lab — Shenanigans

Final video project. Option B: 10 visual concepts for an advertising campaign for the **Shenanigans** oat cereal brand.

- Brand brief: [`shenanigans-brand-brief.md`](shenanigans-brand-brief.md)
- Brand data for the script: [`shenanigans-brand.json`](shenanigans-brand.json)

## Models

| | Model | OpenRouter ID |
|---|---|---|
| Model 1 | OpenAI GPT Image 2.6 Sunburst | `openai/gpt-image-2.6-sunburst` |
| Model 2 | Google Nano Banana 3 | `google/gemini-nano-banana-3` |

- **Access:** both models via OpenRouter — the chat UI for experiments, the API for automation.
- **Run date:** December 2026.
- **Why these models:** the latest image generation models from two market leaders; both are available through a single API, so the comparison conditions are identical.

## Comparison conditions

1. **Same prompt.** Both models receive exactly the same text, word for word.
2. **Same format.** A 4:5 aspect ratio for all generations.
3. **Two generations per prompt.** Both are scored, and the average goes into the table. The better image is not cherry-picked.
4. **Clean context.** Each experiment runs in a new chat so that earlier images don't affect the result.
5. **No manual edits.** Images are not edited after generation; in the automated run, nothing is changed between requests.
6. **Rubric before experiments.** The criteria are fixed in advance: [`rubric.md`](rubric.md).
