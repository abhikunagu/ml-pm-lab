
#!/usr/bin/env python3
"""Render Mermaid diagrams to PNG files in docs/img/."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DEFAULT_MMDC = ROOT / "node_modules" / ".bin" / "mmdc.cmd"

CHROME = (
    r"C:\Users\saiab\.cache\puppeteer\chrome"
    r"\win64-158.0.8127.88\chrome-win64\chrome.exe"
)

NAMES = ("tech-architecture", "data-flow")

def main() -> int:
    mmdc = Path(os.environ.get("MMDC", str(DEFAULT_MMDC)))

    if not mmdc.exists():
        print(f"mmdc not found at {mmdc}.")
        print("Install Mermaid CLI or set the MMDC environment variable.")
        return 1

    architecture_file = ROOT / "docs" / "architecture.md"

    if not architecture_file.exists():
        print(f"Architecture file not found: {architecture_file}")
        return 1

    blocks = re.findall(
        r"```mermaid\n(.*?)```",
        architecture_file.read_text(encoding="utf-8"),
        flags=re.S,
    )

    if len(blocks) < 2:
        print(
            "docs/architecture.md needs two Mermaid diagrams "
            "(tech architecture and data flow)."
        )
        return 1

    output_dir = ROOT / "docs" / "img"
    output_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        temp_dir = Path(tmp)

        puppeteer_config = temp_dir / "puppeteer.json"
        mermaid_config = temp_dir / "mermaid.json"

        puppeteer_config.write_text(
            json.dumps(
                {
                    "executablePath": CHROME,
                    "args": ["--no-sandbox"],
                }
            ),
            encoding="utf-8",
        )

        mermaid_config.write_text(
            json.dumps(
                {
                    "theme": "default",
                    "themeVariables": {
                        "fontFamily": "Arial",
                        "fontSize": "15px",
                    },
                }
            ),
            encoding="utf-8",
        )

        failed = 0

        for name, source in zip(NAMES, blocks):
            diagram_file = temp_dir / f"{name}.mmd"
            output_file = output_dir / f"{name}.png"

            diagram_file.write_text(source, encoding="utf-8")

            result = subprocess.run(
                [
                    str(mmdc),
                    "-p",
                    str(puppeteer_config),
                    "-c",
                    str(mermaid_config),
                    "-i",
                    str(diagram_file),
                    "-o",
                    str(output_file),
                    "-s",
                    "2",
                    "-b",
                    "white",
                ],
                capture_output=True,
                text=True,
            )

            if result.returncode == 0:
                message = f"docs/img/{name}.png"
            else:
                error = re.findall(
                    r"Parse error.*",
                    result.stderr,
                ) or [result.stderr[-300:]]

                message = f"FAILED {error[0]}"
                failed += 1

            print(f"{name}: {message}")

    return 1 if failed else 0

if __name__ == "__main__":
    sys.exit(main())