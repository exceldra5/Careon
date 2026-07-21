from __future__ import annotations

import argparse
import sys

import httpx


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Warm the local Ollama model used by CareON.")
    parser.add_argument("--base-url", default="http://127.0.0.1:11434")
    parser.add_argument("--model", default="qwen3.5:4b")
    parser.add_argument("--timeout-seconds", type=float, default=90.0)
    parser.add_argument("--keep-alive", default="30m")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        response = httpx.post(
            f"{args.base_url.rstrip('/')}/api/generate",
            json={
                "model": args.model,
                "prompt": "Reply only with OK.",
                "stream": False,
                "think": False,
                "keep_alive": args.keep_alive,
                "options": {"num_predict": 4},
            },
            timeout=args.timeout_seconds,
        )
        response.raise_for_status()
    except httpx.HTTPError as error:
        print(f"Ollama warm-up failed: {error}", file=sys.stderr)
        return 1

    payload = response.json()
    if not payload.get("done"):
        print("Ollama warm-up returned an incomplete response.", file=sys.stderr)
        return 1
    print(f"Ollama model ready: {args.model}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
