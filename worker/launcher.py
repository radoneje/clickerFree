import sys

from clickerfree_worker.__main__ import main

if __name__ == "__main__":
    if sys.stdout is not None:
        sys.stdout.reconfigure(line_buffering=True)
    raise SystemExit(main())
