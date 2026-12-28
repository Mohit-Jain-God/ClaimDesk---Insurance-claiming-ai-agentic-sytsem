"""Index an operator-verified and permitted local edition. Never fetch a URL."""

import argparse
import hashlib
from pathlib import Path

from claimdesk.policy import Metadata, ingest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    for field in ("insurer", "product", "version", "source", "sha256"):
        parser.add_argument("--" + field, required=True)
    args = parser.parse_args()
    if args.pdf.stat().st_size > 10 * 1024**2:
        parser.error("10 MiB limit")
    raw = args.pdf.read_bytes()
    if hashlib.sha256(raw).hexdigest() != args.sha256:
        parser.error("Edition hash mismatch")
    if not args.source.startswith("https://"):
        parser.error("Supply the verified issuer URL")
    print(
        ingest(
            raw,
            Metadata(
                insurer=args.insurer,
                product=args.product,
                version=args.version,
                title=args.pdf.name,
                source_url=args.source,
                profile="verified_public",
            ),
        )
    )


if __name__ == "__main__":
    main()
