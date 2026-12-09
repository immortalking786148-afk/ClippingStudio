"""Check the actual inline Studio UI script with Node."""
from pathlib import Path
import re
import subprocess
import tempfile


def main():
    html = (Path(__file__).resolve().parent.parent / "web" / "index.html").read_text(encoding="utf-8")
    scripts = re.findall(r"<script\s*>(.*?)</script>", html, re.S)
    if not scripts:
        raise RuntimeError("No inline scripts found")
    with tempfile.TemporaryDirectory() as tmp:
        for i, script in enumerate(scripts):
            path = Path(tmp) / f"script-{i}.js"
            path.write_text(script, encoding="utf-8")
            subprocess.run(["node","--check",str(path)], check=True)
    print("PASS JavaScript syntax")


if __name__ == "__main__":
    main()
