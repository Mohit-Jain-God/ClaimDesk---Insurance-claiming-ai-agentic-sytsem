"""Explicit download of public model weights. No user documents are used."""

from fastembed import TextEmbedding

from claimdesk.policy import CACHE, MODEL

if __name__ == "__main__":
    model = TextEmbedding(MODEL, threads=2, cache_dir=str(CACHE))
    print(f"{MODEL}: {len(next(model.embed(['embedding readiness'])))} dimensions")
