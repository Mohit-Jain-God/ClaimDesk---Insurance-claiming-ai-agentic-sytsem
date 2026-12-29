"""Versioned, local clause store. Each search has one immutable document scope."""

import hashlib
import math
import re
import sqlite3
from collections import Counter, OrderedDict
from contextlib import closing
from functools import lru_cache
from pathlib import Path
from threading import Lock
from time import monotonic
from typing import Literal

import numpy as np
from pydantic import Field

from .documents import Document
from .intake import read_pages
from .provider import Strict

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "local-output/models"
DB = ROOT / "local-output/policy.sqlite"
PROFILE = Literal["synthetic", "uploaded", "verified_public"]


class Metadata(Strict):
    insurer: str = Field(min_length=1, max_length=120)
    product: str = Field(min_length=1, max_length=120)
    version: str = Field(min_length=1, max_length=64)
    profile: PROFILE
    title: str = Field(min_length=1, max_length=180)
    source_url: str | None = None


@lru_cache(maxsize=1)
def encoder():
    from fastembed import TextEmbedding

    try:
        return TextEmbedding(
            MODEL, threads=2, cache_dir=str(CACHE), local_files_only=True
        )
    except (OSError, ValueError, RuntimeError) as exc:
        raise ValueError(
            "Install the local policy embedding model using the setup command."
        ) from exc


def embed(texts):
    return [np.asarray(v, dtype="<f4") for v in encoder().embed(texts)]


_queries = OrderedDict()
_lock = Lock()


def query_vector(key, question):
    """Bounded in-memory vectors only. Always reread sources and verify citations."""
    cache_key = (MODEL, key, hashlib.sha256(question.encode()).digest())
    with _lock:
        if cache_key in _queries:
            _queries.move_to_end(cache_key)
            return _queries[cache_key]
    vector = embed([question])[0]
    with _lock:
        _queries[cache_key] = vector
        if len(_queries) > 32:
            _queries.popitem(last=False)
    return vector


def database(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=5)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript("""
    CREATE TABLE IF NOT EXISTS policies(id TEXT PRIMARY KEY, meta TEXT NOT NULL, sha TEXT NOT NULL, model TEXT NOT NULL, source BLOB NOT NULL);
    CREATE TABLE IF NOT EXISTS clauses(policy TEXT REFERENCES policies(id), ord INTEGER, page INTEGER, label TEXT, body TEXT, vector BLOB, PRIMARY KEY(policy,ord));
    """)
    return db


def chunks(text):
    sections = re.split(
        r"(?m)(?=^(?:Clause\s+)?\d+(?:\.\d+)*(?:[.)]|\s+[-–])?\s+[A-Za-z])",
        text.strip(),
    )
    for section in sections:
        section = section.strip()
        if not section:
            continue
        prefix = re.match(r"(?:Clause\s+)?(\d+(?:\.\d+)*)\b", section)
        label = prefix[1] if prefix else None
        # Long pages in issuer PDFs can lack numbered clause boundaries.
        # Keep exact contiguous page excerpts and do not invent section IDs.
        while len(section) > 3000:
            cut = section.rfind("\n", 800, 1800)
            if cut < 0:
                cut = section.rfind(" ", 800, 1800)
            if cut < 0:
                raise ValueError("Policy contains an unreadable long token.")
            yield label, section[:cut]
            section = section[cut:].strip()
        if section:
            yield label, section


def ingest(raw: bytes, meta: Metadata, path=None):
    sha = hashlib.sha256(raw).hexdigest()
    key = hashlib.sha256((meta.model_dump_json() + sha + MODEL).encode()).hexdigest()
    with closing(database(path or DB)) as db:
        if db.execute("SELECT 1 FROM policies WHERE id=?", (key,)).fetchone():
            return key
        if len(raw) > 10 * 1024**2:
            raise ValueError("Policy PDF exceeds 10 MiB")
        pages = read_pages(
            Document("application/pdf", raw), 100, monotonic() + 60, retry=False
        )
        rows = []
        for i, (_, text, _) in enumerate(pages, 1):
            if not text.strip():
                raise ValueError(f"Policy page {i} unreadable")
            rows.extend((i, label, body) for label, body in chunks(text))
        if not rows or len(rows) > 2500:
            raise ValueError("Invalid clause count")
        vectors = embed([r[2] for r in rows])
        with db:
            cursor = db.execute(
                "INSERT OR IGNORE INTO policies VALUES(?,?,?,?,?)",
                (key, meta.model_dump_json(), sha, MODEL, raw),
            )
            if cursor.rowcount:
                db.executemany(
                    "INSERT INTO clauses VALUES(?,?,?,?,?,?)",
                    [
                        (key, i, *row, vector.tobytes())
                        for i, (row, vector) in enumerate(
                            zip(rows, vectors, strict=True)
                        )
                    ],
                )
    return key


def catalog(path=None):
    with closing(database(path or DB)) as db:
        return [
            dict(id=r["id"], **Metadata.model_validate_json(r["meta"]).model_dump())
            for r in db.execute("SELECT id,meta FROM policies ORDER BY rowid")
        ]


def original(key, path=None):
    with closing(database(path or DB)) as db:
        row = db.execute("SELECT source FROM policies WHERE id=?", (key,)).fetchone()
        if row:
            return row[0]
    raise ValueError("Unknown policy edition")


STOP = {
    "a",
    "an",
    "is",
    "are",
    "the",
    "what",
    "how",
    "do",
    "i",
    "my",
    "can",
    "under",
    "policy",
    "for",
    "and",
    "or",
    "to",
    "of",
    "in",
    "does",
    "this",
    "which",
    "will",
    "apply",
    "required",
    "about",
    "tell",
    "me",
    "get",
    "with",
    "much",
}


def terms(text):
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]


@lru_cache(maxsize=2)
def source_clauses(raw: bytes):
    """Reconstruct the citation targets from the stored PDF, independently of the vector rows."""
    return frozenset(ordered_source_clauses(raw))


@lru_cache(maxsize=2)
def ordered_source_clauses(raw: bytes):
    """Keep PDF reading order for following a list back to its heading."""
    pages = read_pages(
        Document("application/pdf", raw), 100, monotonic() + 60, retry=False
    )
    return tuple(
        (i, label, body)
        for i, (_, text, _) in enumerate(pages, 1)
        for label, body in chunks(text)
    )


JOINT_PROCEDURE = re.compile(
    r"\b(knee|hip|shoulder|ankle|elbow|joint)(?:\s+joint)?[\s-]+(?:replacements?|arthroplast(?:y|ies))\b"
    r"|\breplacement of (?:the |a )?(knee|hip|shoulder|ankle|elbow|joint)\b",
    re.IGNORECASE,
)


def procedure_sites(text):
    return {(a or b).lower() for a, b in JOINT_PROCEDURE.findall(text)}


MULTIPLE = re.compile(
    r"\b(?:(?:two|multiple|dual|more than one|both|several|other) (?:health )?(?:insurance|polic\w*|plans?|covers?|insurers?)|primary (?:insurer|payer|policy)|(?:pay|pays|claim|use|file) first|first (?:insurer|payer)|coordination of benefits|company.{0,25}personal insurance)\b",
    re.IGNORECASE,
)


def search(key, question, path=None, *, limit=3):
    with closing(database(path or DB)) as db:
        rows = db.execute(
            "SELECT * FROM clauses WHERE policy=? ORDER BY ord", (key,)
        ).fetchall()
        edition = db.execute(
            "SELECT meta, source, sha, model FROM policies WHERE id=?", (key,)
        ).fetchone()
    if not rows:
        raise ValueError("Select an indexed policy edition.")
    digest = hashlib.sha256(edition["source"]).hexdigest()
    expected = hashlib.sha256((edition["meta"] + digest + MODEL).encode()).hexdigest()
    if digest != edition["sha"] or key != expected or edition["model"] != MODEL:
        raise ValueError("Policy edition mismatch. Re-index the verified document.")
    targets = source_clauses(edition["source"])
    tokens = [Counter(terms(r["body"])) for r in rows]
    lengths = [sum(t.values()) for t in tokens]
    avg = max(1, sum(lengths) / len(rows))
    if MULTIPLE.search(question):
        question += " multiple policies indemnity chosen primary insurer"
    q = set(terms(question))
    lexical = [0.0] * len(rows)
    for word in q:
        freq = sum(word in t for t in tokens)
        idf = math.log1p((len(rows) - freq + 0.5) / (freq + 0.5))
        for i, t in enumerate(tokens):
            tf = t[word]
            lexical[i] += idf * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 * lengths[i] / avg))
    v = query_vector(key, question)
    semantic = [float(np.dot(v, np.frombuffer(r["vector"], dtype="<f4"))) for r in rows]
    scores = Counter()
    for ranking in (lexical, semantic):
        for rank, i in enumerate(
            sorted(range(len(rows)), key=ranking.__getitem__, reverse=True), 1
        ):
            if ranking[i] > 0:
                scores[i] += 1 / (60 + rank)
    # A matching body part alone can retrieve equipment rather than surgery.
    # Prefer the exact procedure, then the wider joint category, within this edition.
    sites = procedure_sites(question)
    if sites:
        matches = [procedure_sites(r["body"]) for r in rows]
        ranking = sorted(
            (i for i, names in enumerate(matches) if names & (sites | {"joint"})),
            key=lambda i: (bool(matches[i] & sites), scores[i], semantic[i]),
            reverse=True,
        )
    else:
        ranking = [i for i, _ in scores.most_common()]
    if MULTIPLE.search(question):
        anchors = [
            i
            for i, r in enumerate(rows)
            if re.search(r"\bmultiple policies\b", r["body"], re.IGNORECASE)
            and re.search(
                r"settlement|primary|indemnity|right to|choose",
                r["body"],
                re.IGNORECASE,
            )
        ]
        ranking = list(dict.fromkeys([*anchors, *ranking]))
    else:
        anchors = []
    evidence = []
    for i in ranking:
        if (
            not sites
            and i not in anchors
            and (not q.intersection(tokens[i]) or semantic[i] < 0.26)
        ):
            continue
        r = rows[i]
        if (r["page"], r["label"], r["body"]) not in targets:
            continue
        evidence.append(
            {
                "document": key,
                "page": r["page"],
                "clause": r["label"],
                "quote": r["body"],
                "citation_verified": True,
            }
        )
        if len(evidence) == limit:
            break
    return {
        "status": "REQUIRES_HUMAN_REVIEW" if evidence else "INSUFFICIENT_EVIDENCE",
        "conclusion": evidence[0]["quote"]
        if evidence
        else "No sufficiently supported clause found in this edition.",
        "required_information": [
            "Confirm the member schedule, exceptions and associated clauses before determining individual coverage."
        ]
        if evidence
        else ["Supply the relevant policy wording and edition."],
        "evidence": evidence,
        "metadata": Metadata.model_validate_json(edition["meta"]).model_dump(),
        "model": MODEL,
    }
