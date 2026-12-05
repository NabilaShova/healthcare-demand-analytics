"""Download official public open-data files with provenance logging."""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests
import yaml

from src.paths import CONFIGS_DIR, DATA_RAW_DIR, LOGS_DIR, ensure_dirs

logger = logging.getLogger(__name__)

DEFAULT_UA = "healthcare-demand-analytics/1.0 (public open-data research)"


def load_sources() -> dict[str, Any]:
    with open(CONFIGS_DIR / "sources.yaml", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def download_file(url: str, dest: Path, timeout: int = 120) -> dict[str, Any]:
    dest.parent.mkdir(parents=True, exist_ok=True)
    headers = {"User-Agent": DEFAULT_UA}
    response = requests.get(url, headers=headers, timeout=timeout)
    response.raise_for_status()
    dest.write_bytes(response.content)
    meta = {
        "url": url,
        "path": str(dest),
        "bytes": dest.stat().st_size,
        "sha256": _sha256(dest),
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "status_code": response.status_code,
        "content_type": response.headers.get("Content-Type"),
    }
    meta_path = dest.with_suffix(dest.suffix + ".meta.json")
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def ingest_all(force: bool = False) -> list[dict[str, Any]]:
    ensure_dirs()
    sources = load_sources()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    records: list[dict[str, Any]] = []

    # NTPF
    for item in sources["ntpf"]["files"]:
        url = item["url"]
        filename = Path(urlparse(url).path).name
        dest = (
            DATA_RAW_DIR
            / "ntpf"
            / stamp
            / f"{item['care_type']}_{item['grain']}_{item['year']}_{filename}"
        )
        if dest.exists() and not force:
            logger.info("Skip existing %s", dest)
            meta = json.loads(dest.with_suffix(dest.suffix + ".meta.json").read_text())
        else:
            logger.info("Downloading %s", url)
            meta = download_file(url, dest)
        meta.update(
            {
                "source": "ntpf",
                "care_type": item["care_type"],
                "grain": item["grain"],
                "year": item["year"],
                "licence": sources["ntpf"]["licence"],
                "attribution": sources["ntpf"]["attribution"],
            }
        )
        records.append(meta)

    # JQ12
    jq = sources["jq12"]
    jq_dest = DATA_RAW_DIR / "jq12" / stamp / "JQ12_Hospital_Activities.csv"
    if jq_dest.exists() and not force:
        meta = json.loads(jq_dest.with_suffix(jq_dest.suffix + ".meta.json").read_text())
    else:
        meta = download_file(jq["url"], jq_dest)
    meta.update(
        {
            "source": "jq12",
            "licence": jq["licence"],
            "attribution": jq["attribution"],
        }
    )
    records.append(meta)

    # CSO PxStat CSV tables
    base = sources["cso_pxstat"]["base"]
    for table in sources["cso_pxstat"]["tables"]:
        code = table["code"]
        url = f"{base}/{code}/CSV/1.0/en"
        dest = DATA_RAW_DIR / "cso" / stamp / f"{code}.csv"
        if dest.exists() and not force:
            meta = json.loads(dest.with_suffix(dest.suffix + ".meta.json").read_text())
        else:
            meta = download_file(url, dest)
        meta.update(
            {
                "source": "cso_pxstat",
                "table_code": code,
                "licence": sources["cso_pxstat"]["licence"],
                "attribution": table["publisher"],
                "landing_page": table["landing_page"],
            }
        )
        records.append(meta)

    manifest_path = LOGS_DIR / f"ingest_manifest_{stamp}.json"
    manifest_path.write_text(json.dumps(records, indent=2), encoding="utf-8")
    logger.info("Wrote ingest manifest %s (%d files)", manifest_path, len(records))
    return records


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    ingest_all(force=True)
