"""Allow `python3 -m minivm ...`."""
from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
