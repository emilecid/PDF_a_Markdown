from pathlib import Path
import sys

RAIZ_PROYECTO = Path(__file__).resolve().parents[2]
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

from src.cli import main


if __name__ == "__main__":
    raise SystemExit(main())
