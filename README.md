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

### Generation settings (fixed for the whole project)

| Setting | GPT Image 2.6 Sunburst | Nano Banana 3 |
|---|---|---|
| Aspect ratio | 4:5 | 4:5 |
| Resolution / quality | Quality: High | Resolution: 1K |
| Background | Auto | Auto |
| Format | png, compression 100 | — |
| Images per prompt | 2 (Images: 2) | 2 (two separate generations) |
| Provider | — | Auto |

The automation script uses the same settings.

## Automation

[`generate.py`](generate.py) turns the master prompt into 10 concepts and generates each one on both models through the OpenRouter Image API (`POST /api/v1/images`).

```bash
uv run --env-file .env generate.py                  # all 10 concepts, both models, 2 images each
uv run --env-file .env generate.py --only c05_neon  # one concept
uv run generate.py --dry-run                        # write the prompts only, no API calls
```

- **Template:** [`prompts/master.md`](prompts/master.md). Each concept in [`concepts.json`](concepts.json) replaces exactly one field — `style`, `lighting` or `composition`; `c01_base` keeps the master prompt as is. A new composition keeps the "top third empty for a headline" requirement.
- **Concepts:** 1 base + 3 styles + 3 lighting setups + 3 compositions.
- **Output:** the exact prompt goes to `prompts/automation/<id>.md`, the images to `outputs/<id>/gpt_1.png … nano_2.jpg` — the names `judge.py` expects. Existing images are skipped; `--force` makes them again.
- **Settings:** the same as in the table above, except `output_compression`: the API accepts it only for jpeg/webp, and png is lossless anyway; `n` is 1 per request, two requests per model, because Nano Banana 3 returns one image per request.
- **Log:** `generate_log.jsonl` — date, concept, file, settings, prompt hash and cost of every image.
- **Setup:** `.env` must contain `OPENROUTER_API_KEY`.

## Judge

[`judge.py`](judge.py) scores images against [`rubric.md`](rubric.md) and adds one row per image to `scores.csv`.

```bash
# Baseline prompt, experiments 1–3, base concept: "Parameter control" = prompt instruction adherence
uv run --env-file .env judge.py outputs/exp1 --prompt prompts/exp1.md

# Variation: "Parameter control" = comparison with the base concept image from the same model
uv run --env-file .env judge.py outputs/c05_neon --prompt prompts/automation/c05_neon.md \
  --baseline outputs/c01_base --target lighting
```

- **Setup:** the judge calls the Anthropic API directly, so `.env` must contain `ANTHROPIC_API_KEY`. Image names start with the model: `gpt_1.png`, `nano_2.png`.
- **Judge model:** `claude-opus-5-5` at `high` effort, chosen because it is not from the family of either image generator. It is not told which model made the image.
- **Score:** the mean of 3 independent runs, each using whole numbers from 1 to 5. `average_score` is the mean of the judge's four criteria, not the rubric's 25-point total.
- **Human part:** `tech_quality` (criterion 4) is left empty and filled in by hand, because vision models [under-penalize visual defects and unreadable text](https://arxiv.org/html/2603.27862v1). For this project the column was filled in by Claude after a visual review of every image, at the author's request, and accepted by the author.
- **Reruns:** scored images are skipped. `--force` scores them again and keeps `tech_quality`.
- **Log:** `judge_log.jsonl` keeps the evidence and scores from every run, the judge model, file hashes and cost, calculated from token usage and the prices in `judge.py`.

**Limitations.** Averaging reduces random variation, not systematic judge error. `aud_appeal` is the model's impression, not a reaction from real children or adults. Using a judge from a third family is a precaution: own-family bias was [shown for image captions](https://arxiv.org/html/2604.11589v1), not for generated images.

Tests: `uv run --with pytest --with 'anthropic>=2' --with pillow pytest`

## Results

[`compare.py`](compare.py) builds the comparison tables and charts from `scores.csv`: tables go to [`results.md`](results.md), 1920×1080 charts to [`charts/`](charts/) — base prompt vs final prompt, and model 1 vs model 2.

![Prompt versions](charts/progress.png)

```bash
uv run compare.py
```
