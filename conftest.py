"""Root conftest — adds src/ to sys.path so tests can import apphealthiq without installing."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
