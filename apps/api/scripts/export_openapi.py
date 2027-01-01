"""Write the API's OpenAPI document to a file (default: stdout).

Used by `make gen` and the CI contract check. No database or Redis needed:
the app is built with placeholder settings and never started.
"""

import json
import sys
from pathlib import Path

from prefs.core.config import Settings
from prefs.main import create_app


def main() -> None:
    app = create_app(
        Settings(
            database_url="postgresql://unused",
            redis_url="redis://unused",
            supabase_url="http://unused",
        )
    )
    document = json.dumps(app.openapi(), indent=2, sort_keys=True) + "\n"
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(document)
    else:
        sys.stdout.write(document)


if __name__ == "__main__":
    main()
