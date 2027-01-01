"""Wait until local Supabase Auth has loaded our custom email templates.

At startup Auth fetches supabase/templates/*.html through Supabase's internal
gateway. If the gateway is not up yet, Auth falls back to its default
templates (wrong subject, and links that skip /auth/confirm) and retries about
every 10 seconds. Emails sent in that window break the sign-up flow, so
`make services` waits here until the last load of each template succeeded.

Reads the Auth container's JSON logs; stdlib only.
"""

import json
import subprocess
import sys
import time

CONTAINER = "supabase_auth_prefs"
TEMPLATES = ("confirmation", "recovery", "email_change")
TIMEOUT_SECONDS = 60


def template_ready(lines: list[str], template: str) -> bool:
    """True if the newest load of `template` happened after its newest error."""
    last_error = last_load = ""
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("mail_type") != template:
            continue
        stamp = event.get("time", "")
        if event.get("event") == "templatemailer_template_body_http_error":
            last_error = max(last_error, stamp)
        elif event.get("event") == "templatemailer_reloader_template_update":
            last_load = max(last_load, stamp)
    return bool(last_load) and last_load > last_error


def main() -> int:
    deadline = time.monotonic() + TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        logs = subprocess.run(
            ["docker", "logs", CONTAINER], capture_output=True, text=True, check=False
        )
        lines = (logs.stdout + logs.stderr).splitlines()
        waiting = [t for t in TEMPLATES if not template_ready(lines, t)]
        if not waiting:
            print("Supabase Auth: custom email templates loaded.")
            return 0
        time.sleep(1)
    print(f"Supabase Auth did not load templates {waiting} within {TIMEOUT_SECONDS}s.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
