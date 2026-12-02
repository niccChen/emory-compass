# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Archive public primary-page evidence for an explicitly reviewed gold set."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time

from bs4 import BeautifulSoup
import requests


def collect(catalog_path, output):
    output.mkdir(parents=True, exist_ok=False)
    records = json.loads(catalog_path.read_text())
    scope = [r for r in records if r.get("department") in
             {"Computer Science", "Biology", "Data and Decision Sciences"} or r["record_type"] != "faculty"]
    urls = list(dict.fromkeys([r["source_url"] for r in scope] + [
        "https://computerscience.emory.edu/people/index.html",
        "https://www.cs.emory.edu/~eugene/", "https://www.agichtein.net/",
        "https://yolandarankin.org/", "https://www.cs.emory.edu/~lxiong/",
    ]))
    manifest = {"catalog_sha256": hashlib.sha256(catalog_path.read_bytes()).hexdigest(),
                "created_at": datetime.now(timezone.utc).isoformat(), "records": scope, "sources": {}}
    for index, url in enumerate(urls, 1):
        sid = hashlib.sha256(url.encode()).hexdigest()[:16]
        row = {"url": url, "retrieved_at": datetime.now(timezone.utc).isoformat()}
        try:
            response = requests.get(url, timeout=(8, 15))
            row.update(status=response.status_code, final_url=response.url)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, "html.parser")
            for node in soup.select("script, style, nav, footer, header, noscript, svg"):
                node.decompose()
            text = "\n".join(line.strip() for line in soup.get_text("\n").splitlines() if line.strip())
            (output / f"{sid}.txt").write_text(text)
            row.update(text_path=f"{sid}.txt", text_sha256=hashlib.sha256(text.encode()).hexdigest(),
                       characters=len(text), links=[{"text": a.get_text(" ", strip=True), "url": a.get("href")}
                                                   for a in soup.find_all("a", href=True)])
        except Exception as error:
            row["error"] = str(error)
        manifest["sources"][url] = row
        (output / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
        print(index, len(urls), row.get("status"), row.get("characters", 0), url, flush=True)
        time.sleep(0.15)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    collect(args.catalog, args.output)
