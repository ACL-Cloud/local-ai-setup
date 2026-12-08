#!/usr/bin/env python3
"""local-ai-setup: run a local LLM that fits your PC.

    python3 local_ai_setup.py            # web interface on http://127.0.0.1:7861
    python3 local_ai_setup.py --help     # command line options
"""

import os
import sys

if sys.version_info < (3, 9):
    sys.exit("local-ai-setup needs Python 3.9 or newer (found %s)." % sys.version.split()[0])

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from local_ai_setup.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
