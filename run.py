"""Entry point สำหรับรัน/►build เป็น .exe — import แบบ package ให้ relative import ทำงาน.

รันจากซอร์ส:  py run.py        (เทียบเท่า py -m poe_price.app)
build .exe:    ใช้ build.bat
"""

import sys
from pathlib import Path


def main() -> int:
    # Keep the portable path free of Win32 imports, even when frozen.
    if (sys.platform != "win32" or "--market" in sys.argv
            or Path(sys.executable).stem.lower().startswith("market - ")):
        from poe_price.market import main as launch
    else:
        from poe_price.app import main as launch
    return launch()

if __name__ == "__main__":
    raise SystemExit(main())
