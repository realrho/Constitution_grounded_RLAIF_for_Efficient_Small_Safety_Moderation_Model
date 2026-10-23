#!/usr/bin/env python3
"""Wait until a local OpenAI-compatible server lists the expected model.

The bearer token is read from the environment variable named by ``--api-key-env``
and is never printed.  Exits 1 if the serving process dies or the deadline passes;
a listed model name proves no revision (record_teacher_server.py does that).
"""
from __future__ import annotations

import argparse
import json
import os
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def main() -> int:
    """Poll ``<base-url>/models`` until ``--model`` appears."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--pid", type=int, required=True)
    parser.add_argument("--timeout", type=float, default=1800)
    parser.add_argument("--api-key-env", default="MODEL_API_KEY")
    args = parser.parse_args()
    headers = {}
    if secret := os.environ.get(args.api_key_env):
        headers["Authorization"] = "Bearer " + secret
    deadline = time.monotonic() + args.timeout
    while time.monotonic() < deadline:
        try:
            os.kill(args.pid, 0)
        except OSError:
            print(f"serving process {args.pid} exited before becoming ready; see its log")
            return 1
        try:
            with urlopen(Request(args.base_url.rstrip("/") + "/models", headers=headers), timeout=10) as response:
                ids = [item["id"] for item in json.loads(response.read())["data"]]
            if args.model in ids:
                print(f"ready: {args.model}")
                return 0
            print(f"server lists a different model: {ids}")
            return 1
        except HTTPError as error:
            if error.code in (401, 403):
                print(f"server rejected the bearer token from ${args.api_key_env} (HTTP {error.code})")
                return 1
            time.sleep(10)
        except OSError:
            time.sleep(10)
    print(f"timed out after {args.timeout:.0f}s waiting for {args.base_url}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
