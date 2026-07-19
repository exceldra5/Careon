#!/usr/bin/env python3
"""Register a source document as review-only CareON evidence candidates."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from careon.evidence.workbench import EvidenceRegistration, EvidenceWorkbench, StoragePermission


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", required=True, type=Path)
    parser.add_argument("--document-id", required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--publisher", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--published-at", required=True, type=date.fromisoformat)
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--registered-by", required=True)
    parser.add_argument(
        "--storage-permission",
        choices=[item.value for item in StoragePermission],
        default=StoragePermission.METADATA_ONLY.value,
    )
    parser.add_argument("--data-root", type=Path, default=Path("data"))
    arguments = parser.parse_args()

    registration = EvidenceRegistration(
        document_id=arguments.document_id,
        title=arguments.title,
        publisher=arguments.publisher,
        version=arguments.version,
        published_at=arguments.published_at,
        source_url=arguments.source_url,
        storage_permission=StoragePermission(arguments.storage_permission),
        registered_by=arguments.registered_by,
    )
    result = EvidenceWorkbench(arguments.data_root).register(arguments.file, registration)
    print(f"manifest: {result.manifest_path}")
    print(f"review: {result.review_path}")
    print(f"extraction: {result.extraction_status.value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
