import pymupdf


def pdf(*pages):
    with pymupdf.open() as doc:
        for content in pages:
            doc.new_page().insert_text((32, 42), content, fontsize=10)
        return doc.tobytes()
