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
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler
from urllib.parse import urlsplit


class NoRedirect(HTTPRedirectHandler):
    """Keep the local bearer token from following an unrelated endpoint redirect."""

    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        """Refuse redirects; the normal HTTP-error path reports the failure."""
        return None


def model_ids(body: bytes) -> list[str]:
    """Parse a bounded model list without disclosing a malformed response body.

    Args: body is the endpoint response. Returns nonempty model IDs.
    Raises ValueError for HTML, oversized/invalid JSON or an invalid model-list schema.
    """
    try:
        value = json.loads(body) if len(body) <= 1024 * 1024 else None
    except (ValueError, UnicodeError):
        value = None
    if (not isinstance(value, dict) or not isinstance(value.get('data'), list)
            or not value['data'] or any(not isinstance(item, dict)
                or not isinstance(item.get('id'), str) or not item['id'] for item in value['data'])):
        raise ValueError('wrong serving endpoint: expected a JSON model list; check port ownership')
    return [item['id'] for item in value['data']]


def main() -> int:
    """Poll ``<base-url>/models`` until ``--model`` appears."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--pid", type=int, required=True)
    parser.add_argument("--timeout", type=float, default=1800)
    parser.add_argument("--api-key-env", default="MODEL_API_KEY")
    args = parser.parse_args()
    url = urlsplit(args.base_url)
    if (url.scheme != 'http' or url.hostname not in {'127.0.0.1', 'localhost', '::1'}
            or url.username or url.password or url.query or url.fragment):
        parser.error('readiness probe requires an HTTP loopback URL without credentials or query parameters')
    opener = build_opener(ProxyHandler({}), NoRedirect())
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
            with opener.open(Request(args.base_url.rstrip("/") + "/models", headers=headers), timeout=10) as response:
                ids = model_ids(response.read(1024 * 1024 + 1))
            if args.model in ids:
                print(f"ready: {args.model}")
                return 0
            print('server lists a different model; check the configured endpoint and process')
            return 1
        except ValueError:
            # HTTP header validation may include the bearer value in its exception.
            print('wrong serving endpoint or invalid request: expected a JSON model list; check port ownership and credential formatting')
            return 1
        except HTTPError as error:
            if 300 <= error.code < 400:
                print('serving endpoint redirected; refusing to forward the local bearer token')
                return 1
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
