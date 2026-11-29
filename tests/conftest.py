import hashlib
import math


def hash_embed(texts):
    """Deterministic bag-of-words embedding into 256 buckets. Good enough to
    make 'moving to Lisbon' closer to 'Which city am I moving to' than to
    'my dog is called Rex'."""
    out = []
    for t in texts:
        vec = [0.0] * 256
        for tok in t.lower().replace("?", " ").replace(".", " ").replace(",", " ").split():
            vec[int(hashlib.md5(tok.encode()).hexdigest(), 16) % 256] += 1.0
        n = math.sqrt(sum(v * v for v in vec)) or 1.0
        out.append([v / n for v in vec])
    return out
