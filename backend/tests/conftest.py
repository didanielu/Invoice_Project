from __future__ import annotations

import sys
from pathlib import Path

project_src = Path(__file__).resolve().parents[1] / "src"
if str(project_src) not in sys.path:
    sys.path.insert(0, str(project_src))
