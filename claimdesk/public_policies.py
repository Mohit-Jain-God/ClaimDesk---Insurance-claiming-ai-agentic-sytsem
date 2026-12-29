"""Explicit download of reviewed public editions. Never called during startup."""

import hashlib

import httpx
import pymupdf

from .policy import ROOT, Metadata, ingest
from .records import records_directory

EDITIONS = [
    [
        "ICICI Lombard",
        "Complete Health Insurance",
        "ICIHLIP25035V082425",
        "https://www.idfcfirst.bank.in/content/dam/idfcfirstbank/pdf/insurance/complete-health-insurance-ICIHLIP25035V082425.pdf",
        "cb6f88b4444805b6093fc2e5c33dd83c28aef865731c48d009dcfdda8939ad90",
    ],
    [
        "Prudential Health India",
        "PRUHealth Group",
        "PRUHLGP27037V012627",
        "https://prudentialhealth.in/api/media/pruinhlth-prod-prd-yoh0kt-asia-south1-bkt-pinnacle-corp-p2/pinnacle/PRU_Health_Group_Tn_C_f446d5e94d/PRU_Health_Group_Tn_C_f446d5e94d.pdf",
        "75c667a6e9efae76e4163a22c80ecc8795de5050ffee982a75e5317f89b500a6",
    ],
    [
        "HDFC ERGO",
        "my: Optima Secure",
        "HDFHLIP25041V062425",
        "https://customer-portal-assets.hdfcergo.com/assets/v2/docs/default-source/downloads/policy-wordings/health/optima-secure-revision/optima-secure-revision-pw-647504209314.pdf",
        "79662228bf4a304621c15fd76425f1fd8ac4ff915b688c9033f2ff3c210216e5",
    ],
]


def verify(raw, product, version, digest):
    if not raw.startswith(b"%PDF-") or hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(
            "Source changed. Check the new PDF and product ID before importing."
        )
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        first = " ".join(doc[0].get_text().casefold().split())
        if product.casefold() not in first or version.casefold() not in first:
            raise ValueError("Product or version missing on the first page.")


def install(entry):
    insurer, product, version, url, digest = entry
    cache = ROOT / "local-output" / "issuer-downloads" / url.split("/")[-1]
    if not cache.is_file() and cache.parent.exists():
        # A new official URL can serve the same verified bytes.
        cache = next(
            (
                p
                for p in cache.parent.glob("*.pdf")
                if p.stat().st_size <= 10 * 1024**2
                and hashlib.sha256(p.read_bytes()).hexdigest() == digest
            ),
            cache,
        )
    if cache.exists():
        raw = cache.read_bytes()
    else:
        with httpx.stream("GET", url, timeout=30) as r:
            r.raise_for_status()
            buf = bytearray()
            for part in r.iter_bytes():
                buf.extend(part)
                if len(buf) > 10 * 1024**2:
                    raise ValueError("Policy exceeds 10 MiB")
            raw = bytes(buf)
    verify(raw, product, version, digest)
    if not cache.exists():
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(raw)
    db = records_directory() / "policies.sqlite"
    if db.exists():
        from . import policy

        for old in policy.catalog(db):
            if (
                old["version"] == version
                and old["profile"] == "verified_public"
                and policy.original(old["id"], db) == raw
            ):
                return old["id"]
    return ingest(
        raw,
        Metadata(
            insurer=insurer,
            product=product,
            version=version,
            title=product + " policy wording",
            profile="verified_public",
            source_url=url,
        ),
        records_directory() / "policies.sqlite",
    )


if __name__ == "__main__":
    failed = False
    for entry in EDITIONS:
        try:
            print(entry[0], entry[2], install(entry), flush=True)
        except (ValueError, httpx.HTTPError) as exc:
            print(
                entry[0],
                entry[2],
                str(exc),
                "Retry or place the unchanged official PDF in local-output/issuer-downloads and rerun. Other editions remain available.",
                flush=True,
            )
            failed = True
    raise SystemExit(int(failed))
