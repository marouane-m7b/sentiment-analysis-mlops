"""Run DVC with Backblaze credentials from the repository's local .env."""

import os
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY")


def load_credentials(path: Path) -> dict[str, str]:
    """Read the two required KEY=value entries, without shell evaluation."""
    credentials: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        key, separator, value = line.partition("=")
        key = key.strip()
        if not separator or key not in REQUIRED:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] in "\"'" and value[-1] == value[0]:
            value = value[1:-1]
        if key in credentials or not value or any(char.isspace() for char in value):
            raise ValueError("Duplicate or invalid credential entry")
        credentials[key] = value

    if set(credentials) != set(REQUIRED):
        raise ValueError("Required credential entries are missing")
    return credentials


def main(args: Sequence[str]) -> int:
    if not args:
        print("Usage: python scripts/dvc_with_env.py <dvc arguments>", file=sys.stderr)
        return 2
    try:
        credentials = load_credentials(ROOT / ".env")
    except (OSError, ValueError):
        print(f"Set {', '.join(REQUIRED)} locally in the repository .env.", file=sys.stderr)
        return 2

    env = os.environ.copy()
    for variable in ("AWS_SESSION_TOKEN", "AWS_SECURITY_TOKEN"):
        env.pop(variable, None)
    env.update(credentials)
    try:
        result = subprocess.run(
            [sys.executable, "-m", "dvc", *args],
            cwd=ROOT,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
            check=False,
        )
    except OSError:
        print("Could not start DVC.", file=sys.stderr)
        return 1
    output = result.stdout
    for secret in sorted(credentials.values(), key=len, reverse=True):
        output = output.replace(secret, "[redacted]")
    print(output, end="")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
