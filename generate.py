# /// script
# requires-python = ">=3.10"
# dependencies = ["requests"]
# ///
"""Generate the 10 concepts from the master prompt on both image models through OpenRouter.

    uv run --env-file .env generate.py                  # all concepts, both models
    uv run --env-file .env generate.py --only c05_neon  # one concept
    uv run generate.py --dry-run                        # write prompts only, no API calls

The master prompt (prompts/master.md) is the template. Each concept in concepts.json changes exactly
one field of it (style, lighting or composition); c01_base leaves it as is. For every concept the script
writes the exact prompt to prompts/automation/<id>.md and the images to outputs/<id>/gpt_1.png, nano_1.jpg, ...
so judge.py can score them:

    uv run --env-file .env judge.py outputs/c05_neon --prompt prompts/automation/c05_neon.md \\
        --baseline outputs/c01_base --target lighting
"""

import argparse
import base64
import copy
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent
API_URL = "https://openrouter.ai/api/v1/images"
PROMPTS_DIR = "prompts/automation"
IMAGES_PER_PROMPT = 2
ATTEMPTS = 3
HEADLINE_SPACE = "top third completely empty for a headline added later"

# Fixed for the whole project: the same settings as in the README and the chat UI.
MODELS = {
    "gpt": {
        "model": "openai/gpt-image-2.6-sunburst",
        "aspect_ratio": "4:5",
        "quality": "high",
        "output_format": "png",  # lossless; output_compression is only allowed for jpeg/webp
        "background": "auto",
    },
    "nano": {
        "model": "google/gemini-nano-banana-3",
        "aspect_ratio": "4:5",
        "resolution": "1K",
        "background": "auto",
    },
}
EXTENSIONS = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp"}


class GenerationError(Exception):
    """This image could not be generated; the others still can."""


def load_concepts(path):
    concepts = json.loads(path.read_text(encoding="utf-8"))
    ids = [c["id"] for c in concepts]
    if len(ids) != len(set(ids)):
        sys.exit(f"{path}: concept ids must be unique")
    for concept in concepts:
        if concept["target"] not in (None, "style", "lighting", "composition"):
            sys.exit(f"{path}: {concept['id']} has an unknown target {concept['target']!r}")
    return concepts


def build_prompt(master, concept):
    """The master prompt with exactly one field replaced. Returns the JSON text sent to the model."""
    prompt = copy.deepcopy(master)
    target, value = concept["target"], concept["value"]
    if target == "composition":
        value = f"{value}; {HEADLINE_SPACE}"  # the headline space is a brand requirement, not a variable
    if target:
        prompt[target] = value
    return json.dumps(prompt, ensure_ascii=False, indent=2) + "\n"


def extension(item):
    if item.get("media_type") in EXTENSIONS:
        return EXTENSIONS[item["media_type"]]
    data = base64.b64decode(item["b64_json"][:32])
    if data.startswith(b"\x89PNG"):
        return ".png"
    if data.startswith(b"\xff\xd8"):
        return ".jpg"
    return ".png"


def existing_image(folder, stem):
    return next((p for p in folder.glob(f"{stem}.*") if p.suffix in EXTENSIONS.values()), None)


def request_image(session, api_key, settings, prompt):
    """One image. Returns (bytes, extension, cost in USD or None)."""
    body = {**settings, "prompt": prompt, "n": 1}
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    problem = ""
    for attempt in range(ATTEMPTS):
        try:
            response = session.post(API_URL, headers=headers, json=body, timeout=300)
        except requests.RequestException as error:
            problem = f"no connection to the API: {error}"
        else:
            if response.status_code in (401, 402, 403):  # key, credits or access: no image would pass
                sys.exit(f"OpenRouter refused the request ({response.status_code}): {response.text[:300]}")
            if response.status_code == 200:
                result = response.json()
                if not result.get("data"):
                    raise GenerationError(f"no image in the response: {json.dumps(result)[:300]}")
                item = result["data"][0]
                cost = (result.get("usage") or {}).get("cost")
                return base64.b64decode(item["b64_json"]), extension(item), cost
            problem = f"HTTP {response.status_code}: {response.text[:300]}"
            if response.status_code not in (408, 429) and response.status_code < 500:
                raise GenerationError(problem)  # a bad request will not pass on retry
        time.sleep(2 ** attempt * 5)
    raise GenerationError(f"no image after {ATTEMPTS} attempts; last problem: {problem}")


def parse_args(argv):
    parser = argparse.ArgumentParser(description="Generate the concepts from the master prompt.")
    parser.add_argument("--only", nargs="+", metavar="ID", help="concept ids to generate (default: all)")
    parser.add_argument("--models", nargs="+", choices=list(MODELS), default=list(MODELS))
    parser.add_argument("--force", action="store_true", help="generate again images that already exist")
    parser.add_argument("--dry-run", action="store_true", help="write the prompts and stop, no API calls")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    master_path = ROOT / "prompts" / "master.md"
    master_text = master_path.read_text(encoding="utf-8")
    master = json.loads(master_text)
    concepts = load_concepts(ROOT / "concepts.json")
    if args.only:
        unknown = set(args.only) - {c["id"] for c in concepts}
        if unknown:
            sys.exit(f"Unknown concept ids: {', '.join(sorted(unknown))}")
        concepts = [c for c in concepts if c["id"] in args.only]

    prompts = {}
    prompts_dir = ROOT / PROMPTS_DIR
    prompts_dir.mkdir(parents=True, exist_ok=True)
    for concept in concepts:
        prompt = build_prompt(master, concept)
        (prompts_dir / f"{concept['id']}.md").write_text(prompt, encoding="utf-8")
        prompts[concept["id"]] = prompt
    print(f"wrote {len(prompts)} prompts to {PROMPTS_DIR}/", file=sys.stderr)
    if args.dry_run:
        return 0

    api_key = os.environ.get("OPENROUTER_API_KEY") or sys.exit("Set the OPENROUTER_API_KEY environment variable.")
    session = requests.Session()
    log_path = ROOT / "generate_log.jsonl"
    failed, total_cost = 0, 0.0
    for concept in concepts:
        folder = ROOT / "outputs" / concept["id"]
        folder.mkdir(parents=True, exist_ok=True)
        prompt = prompts[concept["id"]]
        for name in args.models:
            for number in range(1, IMAGES_PER_PROMPT + 1):
                stem = f"{name}_{number}"
                old = existing_image(folder, stem)
                if old and not args.force:
                    print(f"skip {old.relative_to(ROOT)}: already exists", file=sys.stderr)
                    continue
                started = time.monotonic()
                try:
                    data, ext, cost = request_image(session, api_key, MODELS[name], prompt)
                except GenerationError as error:
                    print(f"FAILED {concept['id']}/{stem}: {error}", file=sys.stderr)
                    failed += 1
                    continue
                if old:
                    old.unlink()  # --force: the new image may come in another format
                path = folder / f"{stem}{ext}"
                path.write_bytes(data)
                total_cost = None if None in (total_cost, cost) else total_cost + cost
                entry = {
                    "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "concept": concept["id"],
                    "target": concept["target"],
                    "value": concept["value"],
                    "file": path.relative_to(ROOT).as_posix(),
                    "settings": MODELS[name],
                    "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
                    "master_sha256": hashlib.sha256(master_text.encode()).hexdigest(),
                    "seconds": round(time.monotonic() - started, 1),
                    "cost_usd": cost,
                }
                with open(log_path, "a", encoding="utf-8") as file:
                    file.write(json.dumps(entry, ensure_ascii=False) + "\n")
                print(f"saved {entry['file']} ({entry['seconds']} s)", flush=True)

    total = "unknown (not reported for every image)" if total_cost is None else f"${total_cost:.4f}"
    print(f"cost: {total}; failed: {failed}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
