"""CyberQalqan feature extraction — the SAME algorithm is implemented in
web/index.html (JS) and android/.../CqModel.kt (Kotlin). Keep them in sync.

Text (SMS) features:  "w:"word, "b:"word_bigram, "c:"char n-grams (3..5) of " word "
URL features:         "h:"host char n-grams, "hw:"host words, "t:"tld, "pw:"path words,
                      "p:"path char 3-grams (first 60 chars), "f:"flags
Each feature string -> FNV-1a 32-bit over UTF-8 -> index = hash % D.
Vector value = 1/sqrt(number_of_unique_features) (binary, L2-normalised)."""
import re

D_TEXT = 1 << 15
D_URL = 1 << 15
_NONBMP = re.compile("[\U00010000-\U0010ffff]")
_WORD = re.compile(r"[^\W]+", re.UNICODE)

def fnv1a(s: str) -> int:
    h = 0x811C9DC5
    for b in s.encode("utf-8"):
        h ^= b
        h = (h * 0x01000193) & 0xFFFFFFFF
    return h

def norm(s: str) -> str:
    s = _NONBMP.sub("", s.lower()).replace("ё", "е")
    return re.sub(r"[0-9]", "0", s)

def text_feats(s: str):
    s = norm(s)
    words = _WORD.findall(s)
    out = []
    for w in words:
        out.append("w:" + w)
        p = " " + w + " "
        for n in (3, 4, 5):
            for i in range(0, len(p) - n + 1):
                out.append("c:" + p[i:i + n])
    for a, b in zip(words, words[1:]):
        out.append("b:" + a + "_" + b)
    return out

_IP = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")
def url_parts(u: str):
    u = _NONBMP.sub("", u.strip().lower())
    u = re.sub(r"^[a-z][a-z0-9+.-]*://", "", u)
    if u.startswith("www."): u = u[4:]
    cut = len(u)
    for ch in "/?#":
        k = u.find(ch)
        if k != -1 and k < cut: cut = k
    host, path = u[:cut], u[cut:]
    if "@" in host: host = host.split("@")[-1]
    host = host.split(":")[0]
    return host, path

def url_feats(u: str):
    raw = u.strip().lower()
    host, path = url_parts(u)
    out = []
    labels = [x for x in host.split(".") if x]
    tld = labels[-1] if labels else ""
    out.append("t:" + tld)
    hp = "^" + host + "$"
    for n in (3, 4, 5):
        for i in range(0, len(hp) - n + 1):
            out.append("h:" + hp[i:i + n])
    for w in re.split(r"[.\-]", host):
        if w: out.append("hw:" + re.sub(r"[0-9]", "0", w))
    p = re.sub(r"[0-9]", "0", path[:60])
    for w in re.split(r"[^a-z0-9а-яәғқңөұүһі]+", p):
        if w: out.append("pw:" + w)
    for i in range(0, len(p) - 2):
        out.append("p:" + p[i:i + 3])
    # flags
    if _IP.match(host): out.append("f:ip")
    if "@" in raw: out.append("f:at")
    if len(labels) >= 4: out.append("f:deepsub")
    if host.count("-") >= 2: out.append("f:hyph2")
    if any(c.isdigit() for c in host): out.append("f:hostdigit")
    if len(raw) > 75: out.append("f:long")
    if len(path) <= 1: out.append("f:nopath")
    if "xn--" in host: out.append("f:puny")
    out.append("f:labels" + str(min(len(labels), 5)))
    return out

def vec(feats, D):
    idx = sorted({fnv1a(f) % D for f in feats})
    v = 1.0 / (len(idx) ** 0.5) if idx else 0.0
    return idx, v
