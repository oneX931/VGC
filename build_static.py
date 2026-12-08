import shutil
import sys
from pathlib import Path

import app

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs"
PAGES = {
    "/": "index.html",
    "/request": "request.html",
    "/services": "services.html",
    "/faq": "faq.html",
    "/reviews": "reviews.html",
    "/404": "404.html",
}
base = sys.argv[sys.argv.index("--base") + 1] if "--base" in sys.argv else ""

shutil.rmtree(OUT, ignore_errors=True)
shutil.copytree(ROOT / "static", OUT / "static")
(OUT / ".nojekyll").touch()

app.app.config["DEMO"] = True
client = app.app.test_client()

for route, filename in PAGES.items():
    html = client.get(route).get_data(as_text=True)
    for link, target in PAGES.items():
        html = html.replace(f'href="{link}"', f'href="{target}"')
    html = html.replace("/static/", "static/")
    if filename == "404.html" and base:
        html = html.replace("<head>", f'<head>\n<base href="{base}">', 1)
    (OUT / filename).write_text(html, encoding="utf-8")

print(f"Демо-версия собрана в папке {OUT}")
