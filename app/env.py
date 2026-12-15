"""Load .env, without a dependency.

The README tells people to start uvicorn directly, and uvicorn does not read
.env. Without this the optional AI feature silently does nothing on a machine
where the key is sitting right there in the file - which is a confusing way to
lose ten minutes.

Existing environment variables always win, so exporting a key in the shell
still overrides the file.
"""

from __future__ import annotations

import os
from pathlib import Path

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"


def load(path: Path | None = None) -> None:
    # The test suite sets this. Without it, importing the app would inject a
    # real key into every test and the suite would start making live calls -
    # slow, billable, and dependent on whose laptop it runs on.
    if os.environ.get("APP_SKIP_DOTENV"):
        return
    path = path or ENV_PATH
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        # The shell wins: never clobber something already set.
        if key and key not in os.environ:
            os.environ[key] = value
