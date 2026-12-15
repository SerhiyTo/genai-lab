#!/usr/bin/env bash
set -u
cd "$(dirname "$0")"
judge() { uv run --env-file .env judge.py "$@" || echo "!! judge.py failed for: $*" >&2; }

for p in baseline exp1 exp2 exp3 fail_role master; do
  judge "outputs/$p" --prompt "prompts/$p.md"
done

judge outputs/c01_base --prompt prompts/automation/c01_base.md

for c in c02_flat_vector:style c03_3d_render:style c04_retro_90s:style \
         c05_neon:lighting c06_golden_hour:lighting c07_pastel_high_key:lighting \
         c08_macro_bowl:composition c09_lifestyle_wide:composition c10_flat_lay:composition; do
  id=${c%%:*}; target=${c##*:}
  judge "outputs/$id" --prompt "prompts/automation/$id.md" --baseline outputs/c01_base --target "$target"
done
