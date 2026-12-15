# Scoring Rubric

Fixed **before the experiments began**. Each image is scored on 5 criteria using a 1–5 scale.
The final score for a prompt version = the average across all its generations (max. 25 points per image).

| # | Criterion | 1 — poor | 3 — acceptable | 5 — excellent |
|---|---|---|---|---|
| 1 | **Brief compliance** | Wrong colors, off-brand mood, prohibited elements present | Partly on brand: 1–2 palette colors, mood is close | Palette and playful tone are spot on, no prohibited elements |
| 2 | **Parameter control** | Everything changed; impossible to tell what was being varied | The target parameter changed, but others drifted too (background, camera angle) | Only the target parameter changed; everything else is stable |
| 3 | **Advertising suitability** | Product gets lost, no room for text | Product is visible, but the composition is cluttered or lacks a clear space for a headline | Product is the clear focal point, with clean space for a headline; layout-ready |
| 4 | **Technical quality** | Major artifacts: distortions, extra limbs, illegible lettering | Minor artifacts; 1–2 letters wrong in the SHENANIGANS lettering | Clean: correct proportions, lettering without errors |
| 5 | **Target audience appeal** | Boring, stock-like, won't engage either kids or adults | Pleasant, but no "wow" | Bright and lively — a kid will want the box, an adult will remember their childhood |

> For **experiments 1–3 and the baseline prompt**, criterion 2 ("Parameter control") is scored as *prompt instruction adherence*: whether the model did what it was explicitly asked to do.
