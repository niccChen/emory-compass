# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Archive additional primary sources without discarding modal biographies."""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from bs4 import BeautifulSoup
import requests

output = Path(sys.argv[1])
output.mkdir(parents=True, exist_ok=False)
manifest = {}
for url in sys.argv[2:]:
    row = {"url": url, "retrieved_at": datetime.now(timezone.utc).isoformat()}
    try:
        r = requests.get(url, timeout=(8, 20))
        row.update(status=r.status_code, final_url=r.url)
        r.raise_for_status()
        soup = BeautifulSoup(r.content, "html.parser")
        for node in soup.select("script,style,noscript,svg"):
            node.decompose()
        text = "\n".join(t.strip() for t in soup.get_text("\n").splitlines() if t.strip())
        name = hashlib.sha256(url.encode()).hexdigest()[:16] + ".txt"
        (output / name).write_text(text)
        row.update(text_path=name, text_sha256=hashlib.sha256(text.encode()).hexdigest(),
                   links=[{"text": a.get_text(" ", strip=True), "url": a.get("href")}
                          for a in soup.find_all("a", href=True)])
        print(url, len(text), flush=True)
    except Exception as e:
        row["error"] = str(e)
        print(url, row["error"], flush=True)
    manifest[url] = row
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
