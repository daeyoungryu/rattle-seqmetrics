"""Generate an ordinary Rust control from the worker and build it with rustc."""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# This project uses one-line annotations. Do not rewrite executable statements.
ANNOTATION = re.compile(
    r"^\s*(?:#!\[dialect\((?:Rust|Rattle)\)\]|#\[total\]|ensures \{.*\})\s*$"
)


def main():
    out = ROOT / "build" / "rust-control"
    out.mkdir(parents=True, exist_ok=True)
    for module in sorted((ROOT / "engine/src").glob("*.rt")):
        lines = module.read_text(encoding="utf-8").splitlines(keepends=True)
        source = "".join(line for line in lines if not ANNOTATION.fullmatch(line))
        (out / (module.stem + ".rs")).write_text(source, encoding="utf-8")
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-C",
            "opt-level=3",
            "-C",
            "target-feature=+avx2",
            "main.rs",
            "-o",
            "worker",
        ],
        cwd=out,
        check=True,
    )
    print(out / "worker")


if __name__ == "__main__":
    main()
