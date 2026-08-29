#!/usr/bin/env python3
"""
Fetch Zenodo version lineages for the author's published works and write a
cross-repository ledger (concept DOI, all version DOIs, current cite target).

Uses ONLY Python standard library.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from contact_email import ContactEmailError, require_contact_email
from search_literature import build_request_headers, load_config as load_providers_config

DEFAULT_AUTHOR_CONFIG = Path(__file__).parent.parent / "config" / "author_publications.json"
ZENODO_API = "https://zenodo.org/api/records"
ZENODO_DOI_RE = re.compile(r"10\.5281/zenodo\.(\d+)", re.IGNORECASE)
ZENODO_RECORD_URL_RE = re.compile(
    r"https?://(?:www\.)?zenodo\.org/(?:records|doi)/(\d+)",
    re.IGNORECASE,
)
RECORD_ID_RE = re.compile(r"^\d+$")


def load_author_config(path: Path) -> dict:
    if not path.exists():
        return {"default_output": "docs/literature/author-publication-versions.md", "works": []}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def normalize_zenodo_id(value: str) -> str:
    """Return Zenodo record/concept numeric id from DOI, URL, or bare id."""
    raw = (value or "").strip()
    if not raw:
        raise ValueError("empty Zenodo identifier")
    m = ZENODO_DOI_RE.search(raw)
    if m:
        return m.group(1)
    m = ZENODO_RECORD_URL_RE.search(raw)
    if m:
        return m.group(1)
    if RECORD_ID_RE.match(raw):
        return raw
    raise ValueError(f"not a Zenodo DOI/record id: {value!r}")


def fetch_json(url: str, headers: dict) -> dict:
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_record(record_id: str, headers: dict) -> dict:
    return fetch_json(f"{ZENODO_API}/{record_id}", headers)


def fetch_versions(record_id: str, headers: dict) -> List[dict]:
    """Return all versions for the concept that owns record_id (newest first)."""
    # Unauthenticated Zenodo API caps page size at 25.
    url = f"{ZENODO_API}/{record_id}/versions?size=25"
    payload = fetch_json(url, headers)
    hits = payload.get("hits", {}).get("hits") or []
    return list(hits)


def _version_meta(hit: dict) -> Dict[str, Any]:
    metadata = hit.get("metadata") or {}
    relations = (metadata.get("relations") or {}).get("version") or []
    is_last = False
    if relations:
        is_last = bool(relations[0].get("is_last"))
    doi = metadata.get("doi") or hit.get("doi") or ""
    if doi.startswith("https://doi.org/"):
        doi = doi[len("https://doi.org/") :]
    return {
        "id": str(hit.get("id") or hit.get("recid") or ""),
        "version": metadata.get("version") or "",
        "doi": doi,
        "publication_date": metadata.get("publication_date") or (hit.get("created") or "")[:10],
        "title": metadata.get("title") or hit.get("title") or "",
        "is_last": is_last,
        "created": (hit.get("created") or "")[:19],
    }


def resolve_work(
    zenodo_ref: str,
    headers: dict,
    label: str = "",
    note: str = "",
) -> Dict[str, Any]:
    record_id = normalize_zenodo_id(zenodo_ref)
    record = fetch_record(record_id, headers)
    concept_id = str(record.get("conceptrecid") or record_id)
    concept_doi = record.get("conceptdoi") or f"10.5281/zenodo.{concept_id}"
    versions_raw = fetch_versions(record_id, headers)
    versions = [_version_meta(h) for h in versions_raw]
    # Prefer explicit is_last; fall back to first hit (API returns newest first)
    current = next((v for v in versions if v.get("is_last")), versions[0] if versions else None)
    title = (record.get("metadata") or {}).get("title") or record.get("title") or ""
    return {
        "label": label or f"zenodo-{concept_id}",
        "note": note,
        "input_ref": zenodo_ref,
        "concept_id": concept_id,
        "concept_doi": concept_doi,
        "title": title,
        "versions": versions,
        "current": current,
    }


def collect_works(
    works_spec: List[dict],
    extra_dois: List[str],
    headers: dict,
    sleep_s: float = 0.3,
) -> List[Dict[str, Any]]:
    """Resolve works; dedupe by concept_id (first label/note wins)."""
    specs: List[Tuple[str, str, str]] = []
    for w in works_spec:
        ref = str(w.get("zenodo") or w.get("doi") or "").strip()
        if not ref:
            continue
        specs.append((ref, str(w.get("label") or ""), str(w.get("note") or "")))
    for doi in extra_dois:
        specs.append((doi, "", ""))

    by_concept: Dict[str, Dict[str, Any]] = {}
    order: List[str] = []
    for i, (ref, label, note) in enumerate(specs):
        if i:
            time.sleep(sleep_s)
        work = resolve_work(ref, headers, label=label, note=note)
        cid = work["concept_id"]
        if cid in by_concept:
            # Keep existing label/note if already set; merge empty label from later
            existing = by_concept[cid]
            if not existing.get("label") and work.get("label"):
                existing["label"] = work["label"]
            if not existing.get("note") and work.get("note"):
                existing["note"] = work["note"]
            continue
        by_concept[cid] = work
        order.append(cid)
    return [by_concept[cid] for cid in order]


def format_markdown(works: List[Dict[str, Any]], fetched_on: str) -> str:
    lines: List[str] = [
        "# Author Publication Versions",
        "",
        "> **区分**: literature（リポジトリ横断台帳）",
        f"> **取得日**: {fetched_on}",
        "> **運用**: 引用・関連識別子には **Current** の版 DOI を使う。旧版 DOI は版履歴の照合以外に使わない。",
        "> **スコープ (v1)**: Zenodo のみ。arXiv / ORCID 列挙は未対応。",
        "",
        "## Summary",
        "",
        "| Label | Title | Concept DOI | Current version | Current DOI | # versions |",
        "| :--- | :--- | :--- | :--- | :--- | ---: |",
    ]
    for w in works:
        cur = w.get("current") or {}
        title = (w.get("title") or "").replace("|", "\\|")
        lines.append(
            "| {label} | {title} | `{concept}` | {ver} | `{doi}` | {n} |".format(
                label=w.get("label") or "",
                title=title[:80] + ("…" if len(title) > 80 else ""),
                concept=w.get("concept_doi") or "",
                ver=cur.get("version") or "(unset)",
                doi=cur.get("doi") or "",
                n=len(w.get("versions") or []),
            )
        )

    lines.extend(["", "## Cite targets (copy)", ""])
    for w in works:
        cur = w.get("current") or {}
        lines.append(
            f"- **{w.get('label')}**: `{cur.get('doi')}`"
            f" ({cur.get('version') or 'version unset'})"
            f" — https://doi.org/{cur.get('doi')}"
        )

    for w in works:
        cur = w.get("current") or {}
        lines.extend(
            [
                "",
                f"## {w.get('label')}",
                "",
                f"- **Title**: {w.get('title') or '(unknown)'}",
                f"- **Concept DOI**: `{w.get('concept_doi')}`"
                f" (https://doi.org/{w.get('concept_doi')})",
                f"- **Current (cite this)**: `{cur.get('doi')}`"
                f" / {cur.get('version') or '(unset)'}",
            ]
        )
        if w.get("note"):
            lines.append(f"- **Note**: {w['note']}")
        lines.extend(
            [
                "",
                "| Version | Record ID | DOI | Published | Current? |",
                "| :--- | :--- | :--- | :--- | :---: |",
            ]
        )
        for v in w.get("versions") or []:
            is_cur = "yes" if v.get("is_last") or (
                cur and v.get("id") == cur.get("id")
            ) else ""
            lines.append(
                "| {ver} | {rid} | `{doi}` | {pub} | {cur} |".format(
                    ver=v.get("version") or "(unset)",
                    rid=v.get("id") or "",
                    doi=v.get("doi") or "",
                    pub=v.get("publication_date") or "",
                    cur=is_cur,
                )
            )

    lines.append("")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fetch Zenodo version lineages for author publications and write a cross-repo ledger."
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_AUTHOR_CONFIG,
        help="Path to author_publications.json",
    )
    parser.add_argument(
        "--doi",
        action="append",
        default=[],
        help="Extra Zenodo DOI / record id (repeatable). Merged with config works.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output markdown path (default: config default_output or docs/literature/...)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print markdown to stdout; do not write the file.",
    )
    args = parser.parse_args(argv)

    try:
        providers = load_providers_config()
        email = require_contact_email(providers)
    except ContactEmailError as e:
        print(str(e), file=sys.stderr)
        return 1

    headers = build_request_headers(email)
    author_cfg = load_author_config(args.config)
    works_spec = list(author_cfg.get("works") or [])
    if not works_spec and not args.doi:
        print(
            "ERROR: no works in config and no --doi given.\n"
            f"Edit {args.config} or pass --doi 10.5281/zenodo.NNNNNNNN",
            file=sys.stderr,
        )
        return 1

    try:
        works = collect_works(works_spec, args.doi, headers)
    except (ValueError, urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError) as e:
        print(f"ERROR: failed to fetch Zenodo versions: {e}", file=sys.stderr)
        return 1

    if not works:
        print("ERROR: no works resolved.", file=sys.stderr)
        return 1

    fetched_on = date.today().isoformat()
    markdown = format_markdown(works, fetched_on)

    if args.dry_run:
        print(markdown)
        return 0

    out = args.output
    if out is None:
        out = Path(author_cfg.get("default_output") or "docs/literature/author-publication-versions.md")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(markdown, encoding="utf-8")
    print(f"Wrote {out} ({len(works)} work(s), {fetched_on})", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
