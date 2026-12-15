# ElevenLabsOfficial voiceover client

Single-owner local CLI (Python 3.11, no dependencies). No web server, no proxy, no database.
API spec: https://elevenlabsofficial.com/v1/openapi.json (pinned copy: `openapi.fixture.json`).

## Setup

Two environment variables, set in your Windows **User** environment variables. Never put the key in a file here.

- `ELEVENLABSOFFICIAL_BASE_URL` = `https://elevenlabsofficial.com`
- `ELEVENLABSOFFICIAL_API_KEY` = your key

## Commands

```
python elo.py check                              # connection, plan, credits, engines (free)
python elo.py voices                             # your cloned voices (free)
python elo.py library --lang es --gender male    # Explore catalog (free)
python elo.py history                            # recent generations (free)
python elo.py tts script.txt out.mp3 --voice "<voice_id>" --engine el --yes   # PAID
python elo.py clone sample.mp3 --name "My voice" --engine elpro --yes         # creates a clone
python elo.py resume <task_id>                   # continue waiting, never resubmits
```

`tts` and `clone` do nothing without `--yes`. If a job is still pending, a new one of the same kind is refused;
use `resume`. Task state lives in `.state/`. Upstream history is not permanent, so keep the downloaded MP3s.

Not implemented (not needed for making videos): carry, rename, delete.

## Tests

```
python -m unittest -v
```

Offline, no credits used. Set `ELO_LIVE_TESTS=1` to also run the free `/v1/me` smoke test.

## Rotating the key

1. Create a new key on elevenlabsofficial.com.
2. In PowerShell run the line below and paste the key at the prompt (not in a chat, not in a file):
   `[Environment]::SetEnvironmentVariable('ELEVENLABSOFFICIAL_API_KEY', (Read-Host 'Paste key'), 'User')`
3. Restart the terminal / Claude app, run `python elo.py check`.
4. Revoke the old key on the website.
