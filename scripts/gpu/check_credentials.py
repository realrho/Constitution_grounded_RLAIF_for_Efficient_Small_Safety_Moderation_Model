"""Check injected credentials without printing their values, hashes or identities."""
from __future__ import annotations

import json
import os
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    """Keep the Hugging Face token on the intended HTTPS endpoint."""

    def redirect_request(self, *args, **kwargs):
        """Reject redirects instead of forwarding an authorization header."""
        return None


def validate_values(environment: dict) -> None:
    """Reject missing, templated, placeholder or malformed environment credentials.

    Args: environment supplies HF_TOKEN and MODEL_API_KEY in memory only.
    Returns None; raises ValueError with field names only. Syntax checks do not
    prove token validity, account identity or access to a particular model.
    """
    hf_token = environment.get('HF_TOKEN', '')
    model_key = environment.get('MODEL_API_KEY', '')
    names = {'HF_TOKEN', 'MODEL_API_KEY', 'RUNPOD_SECRET_HF_TOKEN', 'RUNPOD_SECRET_MODEL_API_KEY'}
    for name, value in [('HF_TOKEN', hf_token), ('MODEL_API_KEY', model_key)]:
        if (not value or value in names or value.startswith('{{')
                or any(character.isspace() for character in value)):
            raise ValueError(f'{name} is missing or is not a usable secret value')
    if not hf_token.startswith('hf_') or len(hf_token) < 20:
        raise ValueError('HF_TOKEN has invalid token syntax')
    if len(model_key) < 32 or model_key == hf_token:
        raise ValueError('MODEL_API_KEY must be a distinct secret of at least 32 characters')


def main() -> int:
    """Check syntax and HF authentication; print booleans/status only and exit on error."""
    try:
        validate_values(os.environ)
        request = Request('https://huggingface.co/api/whoami-v2',
                          headers={'Authorization': 'Bearer '+os.environ['HF_TOKEN']})
        with build_opener(NoRedirect()).open(request, timeout=30) as response:
            authenticated = response.status == 200
        if not authenticated:
            raise ValueError('HF authentication did not succeed')
    except HTTPError as error:
        print(json.dumps({'credentials_ready': False, 'hf_http_status': error.code}))
        return 2
    except (OSError, ValueError):
        # Exception messages from HTTP libraries may include arbitrary header bytes.
        print(json.dumps({'credentials_ready': False, 'reason': 'credential syntax or authentication check failed'}))
        return 2
    print(json.dumps({'credentials_ready': True, 'hf_authenticated': True,
                      'model_key_syntax_valid': True, 'model_access_verified': False}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
