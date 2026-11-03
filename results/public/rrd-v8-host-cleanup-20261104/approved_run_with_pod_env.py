"""Pass only the three previously authorized Pod variables to a child process."""
import os
from pathlib import Path
import sys

allowed = {b'HF_TOKEN', b'MODEL_API_KEY', b'HF_HOME'}
environment = os.environ.copy()
for item in Path('/proc/1/environ').read_bytes().split(b'\0'):
    key, separator, value = item.partition(b'=')
    if separator and key in allowed:
        environment[key.decode()] = value.decode()
# Apply only after explicit approval: keep the secret content, remove outer copy/paste whitespace.
environment['MODEL_API_KEY'] = environment.get('MODEL_API_KEY', '').strip()
for key in ('HF_TOKEN', 'MODEL_API_KEY', 'HF_HOME'):
    if not environment.get(key) or environment[key].startswith('{{'):
        raise SystemExit(f'Required Pod variable is unavailable: {key}')
os.execvpe(sys.argv[1], sys.argv[1:], environment)
