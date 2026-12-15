# Experiment Log

Scores follow [`rubric.md`](rubric.md), a 1–5 scale per criterion, maximum 25.
The "Instructions" column = criterion 2 in "prompt instruction following" mode (for the baseline and experiments 1–3).

> **Score status:** preliminary reference scores, prepared together with Claude. The author sets the final scores; the automatic judge scores are in [`scores.csv`](scores.csv).

---

## Base — no techniques

- **Prompt:** [`prompts/baseline.md`](prompts/baseline.md)
- **Images:** [`outputs/baseline/`](outputs/baseline/)

**Observations**
- Both models produced a generic cereal ad: kitchen, morning, window, box, bowl, spoon, milk splash.
- They interpreted "advertising image" as a finished poster: they invented slogans, "NEW!" badges and text on the box themselves. There is no space left for a headline.
- Invented mascots (a squirrel, an oat flake, a grain in glasses); no rabbit.
- Health claims: "Good Source of Fiber", "100% Whole Grain", "No Artificial Flavors".
- The palette is random: orange with turquoise for Nano Banana, purple for GPT.
- Nano Banana: small text is garbled ("100% WHIET GRAN OATS", an illegible nutrition table). GPT Image: the text is flawless.

| Image | Brief | Instructions | Ad suitability | Tech quality | Audience | Total |
|---|---|---|---|---|---|---|
| nano_1 | 2 | 5 | 3 | 3 | 4 | 17 |
| nano_2 | 2 | 5 | 3 | 2 | 3 | 15 |
| gpt_1 | 1 | 5 | 3 | 5 | 4 | 18 |
| gpt_2 | 2 | 5 | 3 | 5 | 3 | 18 |

---

## Experiment 1 — detailed instructions and constraints

- **Prompt:** [`prompts/exp1.md`](prompts/exp1.md)
- **Images:** [`outputs/exp1/`](outputs/exp1/)
- **What changed:** scene, rabbit (without details), composition with an empty top third, studio background, lighting, style, a ban on any text except the name, a ban on people and extra objects.

**Observations**
- In both: the kitchen and extra objects are gone, the only text is the name (no errors), the top third is empty, and a white rabbit appeared.
- Nano Banana: followed the instructions literally but became washed out: a pastel beige background, and the box looks like a mockup (on one it is kraft cardboard). The camera is not from below.
- GPT Image: a big leap, with a saturated yellow background, a glossy 3D rabbit and a low camera angle. But the boxes are red and blue (outside the palette), and the overall style leans toward the look of big well-known cereal brands.

| Image | Brief | Instructions | Ad suitability | Tech quality | Audience | Total |
|---|---|---|---|---|---|---|
| nano_1 | 2 | 4 | 4 | 4 | 3 | 17 |
| nano_2 | 2 | 4 | 4 | 4 | 2 | 16 |
| gpt_1 | 2 | 5 | 5 | 5 | 5 | 22 |
| gpt_2 | 2 | 5 | 5 | 5 | 5 | 22 |

**Conclusion:** one technique affects the models differently. GPT Image turns instructions into quality, while Nano Banana follows them literally and loses energy, because the prompt says nothing about mood.

---

## Experiment 2 — external context (condensed brief)

- **Prompt:** [`prompts/exp2.md`](prompts/exp2.md)
- **Images:** [`outputs/exp2/`](outputs/exp2/)
- **What changed:** the experiment 1 prompt unchanged, plus a condensed brief on top (section 10 of the brief): brand, mood, audience, HEX palette, a rabbit with a scarf and sneakers, prohibitions.

**Observations**
- In both: the brand palette (yellow background; pink, turquoise, lime and cream on the box), a rabbit with a pink scarf and turquoise sneakers in all four images, and a playful mood. The resemblance to well-known brands is gone.
- Nano Banana gained the most: from a pastel mockup to a bright, kid-friendly box. The camera is still not from below; on nano_2 there is a bandana instead of a scarf.
- GPT Image is consistently strong; the rabbit is large and expressive.
- A new minor problem: "SHENANiGANS" with a lowercase "i" in 3 of 4.

| Image | Brief | Instructions | Ad suitability | Tech quality | Audience | Total |
|---|---|---|---|---|---|---|
| nano_1 | 5 | 4 | 4 | 4 | 4 | 21 |
| nano_2 | 4 | 4 | 4 | 5 | 4 | 21 |
| gpt_1 | 5 | 5 | 5 | 4 | 5 | 24 |
| gpt_2 | 5 | 5 | 5 | 4 | 5 | 24 |

**Conclusion:** external context gave the biggest gain, especially for Nano Banana (+4.5), which lacked precisely the brand and the mood. The "Brief" criterion rose from 2 to 4–5.

---

## Experiment 3 — structured template (JSON)

- **Prompt:** [`prompts/exp3.md`](prompts/exp3.md)
- **Images:** [`outputs/exp3/`](outputs/exp3/)
- **What changed:** the same content, laid out in JSON fields, without repetition. One targeted clarification: the name is "all uppercase letters"; the background is explicitly "from the palette".

**Observations**
- Uppercase name: GPT Image 2 of 2; Nano Banana 1 of 2 (on nano_1 "SHENANiGANS" again; on nano_2 it is correct, but the logo is flatter).
- Background from the palette: all 4.
- gpt_1: a tiny ® mark next to the name (formally extra text).
- Nano Banana ignores "camera slightly below eye level" for the third experiment in a row.

| Image | Brief | Instructions | Ad suitability | Tech quality | Audience | Total |
|---|---|---|---|---|---|---|
| nano_1 | 5 | 3 | 4 | 4 | 4 | 20 |
| nano_2 | 5 | 4 | 4 | 5 | 3 | 21 |
| gpt_1 | 5 | 4 | 5 | 5 | 5 | 24 |
| gpt_2 | 5 | 5 | 5 | 5 | 5 | 25 |

**Conclusion:** structure barely changed the scores. Its value is controllability: each parameter is a separate field that an automation script fills in. A targeted requirement in a separate field worked fully for GPT and half the time for Nano Banana.

---

## Dynamics (average total per model)

| | Base | Exp. 1 | Exp. 2 | Exp. 3 |
|---|---|---|---|---|
| Nano Banana 3 | 16 | 16.5 | 21 | 20.5 |
| GPT Image 2.6 | 18 | 22 | 24 | 24.5 |

> **Limitation:** 2 images per model per step is a small sample. Differences within ~0.5 points are noise, not a trend.

---

## Failed attempt: role instead of instructions ✅ (counts as a fail)

- **Prompt:** [`prompts/fail_role.md`](prompts/fail_role.md) — the baseline prompt plus the role "world-class art director… campaigns that kids love", with no new information
- **Images:** [`outputs/fail_role/`](outputs/fail_role/)
- **Hypothesis:** a role gives the model no facts about the brand, so the result will be no better than the baseline.

**Result: the hypothesis was confirmed — the role did not help, and in some ways it hurt.**
- Everything from the baseline came back: the kitchen, invented slogans ("Start some Shenanigans!", "Fuel your Shenanigans!"), invented mascots (a fox, an aviator fox, a raccoon in glasses, a purple monster), health claims ("100% Whole Grain Oats", "Made with whole grain oats").
- The palette is random again: orange for Nano Banana, purple for GPT.
- **A new and the worst effect:** all 4 images show realistic close-up faces of children. The phrase "campaigns that kids love" was read literally. The brief explicitly forbids this, and for advertising sweets with children it is also an ethical risk.
- The images are "more dramatic" than the baseline, with more motion and emotion, but overloaded and with no space for a headline.

| Image | Brief | Instructions | Ad suitability | Tech quality | Audience | Total |
|---|---|---|---|---|---|---|
| nano_1 | 1 | 5 | 3 | 3 | 4 | 16 |
| nano_2 | 1 | 5 | 2 | 3 | 4 | 15 |
| gpt_1 | 1 | 5 | 3 | 5 | 4 | 18 |
| gpt_2 | 1 | 5 | 2 | 4 | 4 | 16 |

Averages: Nano Banana 15.5 (baseline 16), GPT Image 17 (baseline 18) — **below the baseline**.

**Why it did not work:** a role changes *tone*, not *knowledge*. A text model given an "expert" role pulls in the style and structure of an answer, but an image model has nothing to "recall" about a fictional brand — it needs concrete visual facts. Moreover, the model turns every word of the role into something visible: "kids love" → children in the frame.

---

## Dynamics including the failed attempt (average total)

| | Base | Role (fail) | Exp. 1 | Exp. 2 | Exp. 3 | Master |
|---|---|---|---|---|---|---|
| Nano Banana 3 | 16 | 15.5 | 16.5 | 21 | 20.5 | 21 |
| GPT Image 2.6 | 18 | 17 | 22 | 24 | 24.5 | 25 |

---

## Master prompt

- **Prompt:** [`prompts/master.md`](prompts/master.md) — exp. 3 plus one fix: the angle is described through the camera position, because Nano Banana ignored "camera slightly below eye level" in every run.
- **Images:** [`outputs/master/`](outputs/master/)

### Annotations: the role of each field

| Field | What it sets | Where it came from |
|---|---|---|
| `task` | The type of output — an advertising image | Base |
| `brand.name`, `brand.product` | What the product is | Brief (exp. 2) |
| `brand.mood` | Mood — without it Nano Banana turns washed out | Brief (exp. 2) — the biggest gain |
| `brand.audience` | Who it is for — makes the image "kid-friendly" | Brief (exp. 2) |
| `brand.palette` | Brand colors with HEX — removed the random red/purple boxes | Brief (exp. 2) |
| `mascot` | The signature rabbit with a scarf and sneakers — removed invented mascots and the resemblance to well-known brands | Instructions (exp. 1) + brief (exp. 2) |
| `scene` | Box + bowl — instead of a kitchen and families | Instructions (exp. 1) |
| `composition` | Low angle and an empty top third for the headline | Instructions (exp. 1), angle refined in the master prompt |
| `background` | A solid studio color from the palette | Instructions (exp. 1) + exp. 3 |
| `lighting` | Bright soft studio light | Instructions (exp. 1) |
| `style` | Photorealistic product shot | Instructions (exp. 1) |
| `text` | Only the name, in uppercase; a ban on slogans and health claims | Instructions (exp. 1), uppercase — exp. 3 |
| `avoid` | Negative constraints, including realistic faces of children | Instructions (exp. 1) + brief; confirmed by the failed attempt with a role |

**For automation**, the `style`, `lighting` and `composition` fields become template variables — the script fills them in for 10 concepts.

### Master prompt result

- **GPT Image:** the low angle is now explicit — the box is seen from below. Uppercase name, palette (turquoise and yellow background, lime bowl), a rabbit with a scarf and sneakers, an empty top third. The best result of the project.
- **Nano Banana:** uppercase name on both, palette and rabbit in place, but **the angle was ignored again** — the camera is at the level of the box or above. nano_1 is a washed-out cream box.
- The angle fix worked for GPT and did not work for Nano Banana — the sixth run in a row in which this model ignores the camera-position requirement. A persistent model limitation.

| Image | Brief | Instructions | Ad suitability | Tech quality | Audience | Total |
|---|---|---|---|---|---|---|
| nano_1 | 4 | 4 | 4 | 5 | 3 | 20 |
| nano_2 | 5 | 4 | 4 | 5 | 4 | 22 |
| gpt_1 | 5 | 5 | 5 | 5 | 5 | 25 |
| gpt_2 | 5 | 5 | 5 | 5 | 5 | 25 |

**Summary "baseline → master prompt":** Nano Banana 16 → 21 (+5), GPT Image 18 → 25 (+7).

---

## Final product — the best creatives from the automated run

Selected by the author from 28 images generated by `generate.py` (concepts c01–c10).

| # | Image | Concept | Changed parameter | Model |
|---|---|---|---|---|
| 1 | [`outputs/c04_retro_90s/gpt_1.png`](outputs/c04_retro_90s/gpt_1.png) | c04 | style → retro 90s print ad | GPT Image 2.6 |
| 2 | [`outputs/c06_golden_hour/gpt_1.png`](outputs/c06_golden_hour/gpt_1.png) | c06 | lighting → golden-hour morning sun | GPT Image 2.6 |
| 3 | [`outputs/c03_3d_render/nano_2.jpg`](outputs/c03_3d_render/nano_2.jpg) | c03 | style → glossy 3D render | Nano Banana 3 |
| 4 | [`outputs/c07_pastel_high_key/gpt_1.png`](outputs/c07_pastel_high_key/gpt_1.png) | c07 | lighting → soft pastel high-key | GPT Image 2.6 |
| 5 | [`outputs/c10_flat_lay/gpt_1.png`](outputs/c10_flat_lay/gpt_1.png) | c10 | composition → top-down flat lay | GPT Image 2.6 |

*Judge scores and technical quality — after `run_judge.sh` finishes.*
