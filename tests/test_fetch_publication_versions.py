#!/usr/bin/env python3
"""
Unit tests for fetch_publication_versions.py.
Uses ONLY Python standard library.
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from contact_email import ContactEmailError
from fetch_publication_versions import (
    collect_works,
    format_markdown,
    load_author_config,
    main,
    normalize_zenodo_id,
    resolve_work,
)


SAMPLE_RECORD = {
    "id": 21987487,
    "conceptrecid": "21981930",
    "doi": "10.5281/zenodo.21987487",
    "conceptdoi": "10.5281/zenodo.21981930",
    "title": "Sample Scaffolding Paper",
    "metadata": {
        "title": "Sample Scaffolding Paper",
        "doi": "10.5281/zenodo.21987487",
        "version": "v1.0.2",
        "publication_date": "2026-08-18",
    },
}

SAMPLE_VERSIONS = {
    "hits": {
        "hits": [
            {
                "id": 21987487,
                "created": "2026-08-18T01:22:40.304806+00:00",
                "metadata": {
                    "title": "Sample Scaffolding Paper",
                    "doi": "10.5281/zenodo.21987487",
                    "version": "v1.0.2",
                    "publication_date": "2026-08-18",
                    "relations": {
                        "version": [{"index": 2, "is_last": True, "parent": {"pid_value": "21981930"}}]
                    },
                },
            },
            {
                "id": 21983304,
                "created": "2026-08-17T12:00:00.000000+00:00",
                "metadata": {
                    "title": "Sample Scaffolding Paper",
                    "doi": "10.5281/zenodo.21983304",
                    "version": "v1.0.1",
                    "publication_date": "2026-08-17",
                    "relations": {
                        "version": [{"index": 1, "is_last": False, "parent": {"pid_value": "21981930"}}]
                    },
                },
            },
            {
                "id": 21982534,
                "created": "2026-08-17T10:00:00.000000+00:00",
                "metadata": {
                    "title": "Sample Scaffolding Paper",
                    "doi": "10.5281/zenodo.21982534",
                    "version": "v1.0.0",
                    "publication_date": "2026-08-17",
                    "relations": {
                        "version": [{"index": 0, "is_last": False, "parent": {"pid_value": "21981930"}}]
                    },
                },
            },
        ]
    }
}


class TestNormalizeZenodoId(unittest.TestCase):
    def test_doi_url_and_bare(self):
        self.assertEqual(normalize_zenodo_id("10.5281/zenodo.21987487"), "21987487")
        self.assertEqual(
            normalize_zenodo_id("https://doi.org/10.5281/zenodo.21987487"),
            "21987487",
        )
        self.assertEqual(
            normalize_zenodo_id("https://zenodo.org/records/21987487"),
            "21987487",
        )
        self.assertEqual(normalize_zenodo_id("21987487"), "21987487")

    def test_rejects_non_zenodo(self):
        with self.assertRaises(ValueError):
            normalize_zenodo_id("10.1234/foo.bar")


class TestResolveAndFormat(unittest.TestCase):
    @patch("fetch_publication_versions.fetch_versions")
    @patch("fetch_publication_versions.fetch_record")
    def test_resolve_work_marks_current(self, mock_record, mock_versions):
        mock_record.return_value = SAMPLE_RECORD
        mock_versions.return_value = SAMPLE_VERSIONS["hits"]["hits"]
        work = resolve_work(
            "10.5281/zenodo.21983304",
            headers={},
            label="2026a",
            note="test",
        )
        self.assertEqual(work["concept_id"], "21981930")
        self.assertEqual(work["concept_doi"], "10.5281/zenodo.21981930")
        self.assertEqual(work["current"]["doi"], "10.5281/zenodo.21987487")
        self.assertEqual(work["current"]["version"], "v1.0.2")
        self.assertEqual(len(work["versions"]), 3)

    @patch("fetch_publication_versions.resolve_work")
    def test_collect_works_dedupes_by_concept(self, mock_resolve):
        mock_resolve.side_effect = [
            {
                "label": "2026a",
                "note": "first",
                "concept_id": "21981930",
                "concept_doi": "10.5281/zenodo.21981930",
                "title": "T",
                "versions": [],
                "current": {"doi": "10.5281/zenodo.21987487", "version": "v1.0.2", "id": "21987487"},
            },
            {
                "label": "dup",
                "note": "second",
                "concept_id": "21981930",
                "concept_doi": "10.5281/zenodo.21981930",
                "title": "T",
                "versions": [],
                "current": {"doi": "10.5281/zenodo.21987487", "version": "v1.0.2", "id": "21987487"},
            },
        ]
        works = collect_works(
            [{"label": "2026a", "zenodo": "10.5281/zenodo.21987487"}],
            ["10.5281/zenodo.21983304"],
            headers={},
            sleep_s=0,
        )
        self.assertEqual(len(works), 1)
        self.assertEqual(works[0]["label"], "2026a")

    def test_format_markdown_includes_cite_targets(self):
        works = [
            {
                "label": "2026a",
                "note": "n",
                "concept_id": "21981930",
                "concept_doi": "10.5281/zenodo.21981930",
                "title": "Sample Scaffolding Paper",
                "versions": [
                    {
                        "id": "21987487",
                        "version": "v1.0.2",
                        "doi": "10.5281/zenodo.21987487",
                        "publication_date": "2026-08-18",
                        "is_last": True,
                    },
                    {
                        "id": "21983304",
                        "version": "v1.0.1",
                        "doi": "10.5281/zenodo.21983304",
                        "publication_date": "2026-08-17",
                        "is_last": False,
                    },
                ],
                "current": {
                    "id": "21987487",
                    "version": "v1.0.2",
                    "doi": "10.5281/zenodo.21987487",
                },
            }
        ]
        md = format_markdown(works, "2026-08-29")
        self.assertIn("# Author Publication Versions", md)
        self.assertIn("## Cite targets (copy)", md)
        self.assertIn("`10.5281/zenodo.21987487`", md)
        self.assertIn("v1.0.1", md)
        self.assertIn("Current?", md)


class TestMain(unittest.TestCase):
    def test_main_stops_without_email(self):
        env = {k: v for k, v in os.environ.items() if k != "SCHOLARLY_CONTACT_EMAIL"}
        with patch.dict(os.environ, env, clear=True):
            with tempfile.NamedTemporaryFile("w+", suffix=".json", encoding="utf-8", delete=False) as tmp:
                json.dump({"works": [{"zenodo": "10.5281/zenodo.21987487"}]}, tmp)
                cfg = Path(tmp.name)
            try:
                code = main(["--config", str(cfg), "--dry-run"])
            finally:
                cfg.unlink(missing_ok=True)
        self.assertEqual(code, 1)

    @patch("fetch_publication_versions.collect_works")
    def test_main_writes_output(self, mock_collect):
        mock_collect.return_value = [
            {
                "label": "2026a",
                "note": "",
                "concept_id": "21981930",
                "concept_doi": "10.5281/zenodo.21981930",
                "title": "T",
                "versions": [],
                "current": {"doi": "10.5281/zenodo.21987487", "version": "v1.0.2", "id": "21987487"},
            }
        ]
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "docs" / "literature" / "author-publication-versions.md"
            cfg = Path(td) / "author_publications.json"
            cfg.write_text(
                json.dumps({"works": [{"label": "2026a", "zenodo": "10.5281/zenodo.21987487"}]}),
                encoding="utf-8",
            )
            with patch.dict(os.environ, {"SCHOLARLY_CONTACT_EMAIL": "author@university.ac.jp"}):
                code = main(["--config", str(cfg), "--output", str(out)])
            self.assertEqual(code, 0)
            self.assertTrue(out.exists())
            body = out.read_text(encoding="utf-8")
            self.assertIn("10.5281/zenodo.21987487", body)

    def test_load_author_config_missing(self):
        cfg = load_author_config(Path("/nonexistent/author_publications.json"))
        self.assertEqual(cfg["works"], [])


if __name__ == "__main__":
    unittest.main()
