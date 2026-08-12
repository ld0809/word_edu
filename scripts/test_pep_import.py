#!/usr/bin/env python3
"""Focused regression tests for the manifest and output safety gates."""

from __future__ import annotations

import tempfile
import unittest
import json
from pathlib import Path

from scripts.import_pep_vocabulary import (
    DEFAULT_INPUT,
    DEFAULT_MANIFEST,
    ROOT,
    SOURCE_ID,
    SOURCE_URL,
    build_database,
    validate_manifest,
)


class PepImportSafetyTests(unittest.TestCase):
    def test_manifest_rejects_tampered_input(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            tampered = Path(directory) / "tampered.json"
            tampered.write_text("[]\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                validate_manifest(tampered, DEFAULT_MANIFEST, allow_unverified_input=False)

    def test_manifest_rejects_hash_mismatch(self) -> None:
        raw_directory = ROOT / "data/raw"
        with tempfile.NamedTemporaryFile(dir=raw_directory, prefix=".tampered-", suffix=".json", mode="w", encoding="utf-8", delete=False) as input_file:
            input_file.write("[]\n")
            input_path = Path(input_file.name)
        with tempfile.NamedTemporaryFile(dir=raw_directory, prefix=".manifest-", suffix=".json", mode="w", encoding="utf-8", delete=False) as manifest_file:
            manifest_path = Path(manifest_file.name)
            manifest_file.write(
                json.dumps(
                    {
                        "scope": "PEP 2019 ordinary senior high school English, compulsory book 1",
                        "sources": [
                            {
                                "id": SOURCE_ID,
                                "source_file": str(input_path.relative_to(ROOT)),
                                "sha256": "0" * 64,
                                "url": SOURCE_URL,
                            }
                        ],
                    }
                )
            )
        try:
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                validate_manifest(input_path, manifest_path, allow_unverified_input=False)
        finally:
            input_path.unlink(missing_ok=True)
            manifest_path.unlink(missing_ok=True)

    def test_import_rejects_input_output_alias(self) -> None:
        with self.assertRaises(ValueError):
            build_database(DEFAULT_INPUT, DEFAULT_INPUT, Path("/tmp/pep-import-test-report.json"))

    def test_explicit_unverified_external_input_has_safe_report_path(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            directory_path = Path(directory)
            input_path = directory_path / "experimental.json"
            db_path = directory_path / "experimental.sqlite"
            report_path = directory_path / "experimental-report.json"
            input_path.write_text("[]\n", encoding="utf-8")
            report = build_database(
                input_path,
                db_path,
                report_path,
                allow_unverified_input=True,
            )
            self.assertFalse(report["source"]["manifest_validation"]["verified"])
            self.assertEqual(report["source"]["source_file"], "<outside-root>/experimental.json")
            self.assertTrue(db_path.exists())
            self.assertTrue(report_path.exists())


if __name__ == "__main__":
    unittest.main()
