"""Train + evaluate CyberQalqan's own models (SMS text + URL), export to JSON."""
import csv, json, random, re, math
import numpy as np
from scipy.sparse import csr_matrix
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
from cq_features import text_feats, url_feats, vec, D_TEXT, D_URL, url_parts
import gen_sms

R = random.Random(7)

def mat(rows, featf, D):
    ind, ptr, val = [], [0], []
    for r in rows:
        idx, v = vec(featf(r), D)
        ind += idx; val += [v] * len(idx); ptr.append(len(ind))
    return csr_matrix((np.array(val, dtype=np.float32), np.array(ind), np.array(ptr)), shape=(len(rows), D))

def metrics(y, p, thr=0.5):
    yhat = (p >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, yhat, labels=[0, 1]).ravel()
    return {"n": int(len(y)), "accuracy": round(accuracy_score(y, yhat), 4), "precision": round(precision_score(y, yhat, zero_division=0), 4),
            "recall": round(recall_score(y, yhat, zero_division=0), 4), "f1": round(f1_score(y, yhat, zero_division=0), 4),
            "roc_auc": round(roc_auc_score(y, p), 4) if len(set(y)) > 1 else None, "confusion": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)}}

def fit(X, y, C):
    m = LogisticRegression(C=C, solver="liblinear", class_weight="balanced", max_iter=2000)
    m.fit(X, y); return m

def export(m, D, path, thr=0.1):
    w = m.coef_[0]; nz = np.where(np.abs(w) > thr)[0]
    q = 1000.0
    data = {"v": 1, "D": D, "bias": round(float(m.intercept_[0]), 4), "scale": q,
            "idx": nz.tolist(), "w": [int(round(float(w[i]) * q)) for i in nz]}
    json.dump(data, open(path, "w"), separators=(",", ":"))
    return len(nz)

def quant_predict(path, rows, featf):
    d = json.load(open(path)); W = dict(zip(d["idx"], d["w"]))
    out = []
    for r in rows:
        idx, v = vec(featf(r), d["D"])
        z = d["bias"] + sum(W.get(i, 0) for i in idx) / d["scale"] * v
        out.append(1 / (1 + math.exp(-z)))
    return np.array(out)

REPORT = {}
# ================= SMS =================
uci = [(r[1], 1 if r[0] == "spam" else 0) for r in csv.reader(open("data/sms.tsv", encoding="utf-8"), delimiter="\t")]
R.shuffle(uci); cut = int(len(uci) * .8)
uci_tr, uci_te = uci[:cut], uci[cut:]
syn = list(csv.DictReader(open("data/sms_kkru_synth.csv", encoding="utf-8")))
def scheme(t): return t[0] + str(int(t[1:]) % 12)
groups = sorted({scheme(r["template"]) for r in syn})
fr = [g for g in groups if g[0] == "F"]; lg = [g for g in groups if g[0] == "L"]
R.shuffle(fr); R.shuffle(lg)
test_groups = set(fr[:3] + lg[:3])          # 3 fraud schemes + 3 legit schemes never seen in training
syn_tr = [(r["text"], int(r["label"])) for r in syn if scheme(r["template"]) not in test_groups]
syn_te = [(r["text"], int(r["label"])) for r in syn if scheme(r["template"]) in test_groups]
tr = uci_tr + syn_tr
Xtr = mat([t for t, _ in tr], text_feats, D_TEXT); ytr = np.array([l for _, l in tr])
best = None
for C in (1, 3, 10, 30):
    # small validation: hold out 15% of train
    n = len(tr); idv = np.arange(n); np.random.RandomState(C).shuffle(idv); v = idv[: n // 7]; t = idv[n // 7:]
    m = fit(Xtr[t], ytr[t], C); f = f1_score(ytr[v], (m.predict_proba(Xtr[v])[:, 1] >= .5).astype(int))
    if not best or f > best[0]: best = (f, C)
Cs = best[1]; ms = fit(Xtr, ytr, Cs)
nz = export(ms, D_TEXT, "out/sms_model.json")
for name, rows in (("sms_en_uci_test", uci_te), ("sms_kkru_heldout_schemes", syn_te)):
    p = quant_predict("out/sms_model.json", [t for t, _ in rows], text_feats)
    REPORT[name] = metrics(np.array([l for _, l in rows]), p)
REPORT["sms_model"] = {"C": Cs, "train_rows": len(tr), "nonzero_weights": nz, "held_out_schemes": sorted(test_groups)}

# ================= URL =================
def regdom(h):
    p = h.split("."); return ".".join(p[-2:]) if len(p) >= 2 else h
phish = [r["url"] for r in csv.DictReader(open("data/2.online-valid.csv", encoding="utf-8", errors="ignore"))]
ben_raw = [l.strip() for l in open("data/1.Benign_list_big_final.csv", encoding="utf-8", errors="ignore") if l.strip()]
top = [l.strip() for l in open("data/top_domains.txt") if l.strip()]
def cap(urls, k):
    c, out = {}, []
    for u in urls:
        d = regdom(url_parts(u)[0]); c[d] = c.get(d, 0) + 1
        if c[d] <= k: out.append(u)
    return out
phish = cap(phish, 5)
ben = cap(ben_raw, 5)
R.shuffle(top)
paths = ["", "/", "/about", "/login", "/news", "/products", "/help", "/contact", "/en/", "/search?q=test", "/account", "/blog/2024/01/post"]
ben += [R.choice(["http://", "https://", "https://www."]) + d + R.choice(paths) for d in top[:16000]]
kz_ok = ["kaspi.kz", "halykbank.kz", "bcc.kz", "egov.kz", "jusan.kz", "kazpost.kz", "olx.kz", "krisha.kz", "kolesa.kz", "gov.kz", "freedombank.kz", "forte.kz", "homecredit.kz", "berekebank.kz", "nur.kz", "tengrinews.kz", "beeline.kz", "kcell.kz", "tele2.kz", "wildberries.kz"]
ben += ["https://" + R.choice(["", "www.", "m."]) + d + R.choice(paths + ["/shop/c/", "/services/", "/ru/", "/kk/"]) for d in kz_ok for _ in range(25)]

# Legit platforms that phishers ALSO abuse: give the model their normal URL shapes
def rid(k=8): return "".join(R.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(k))
def rname(): return R.choice(["alex","aidana","ermek","shop","team","school","lyceum","project","astana","almaty","taraz","dev","study","club"])+R.choice(["","-kz","2024","-app","-site","lab",""])
plat = []
for _ in range(220):
    plat += ["https://docs.google.com/"+R.choice(["document","spreadsheets","presentation"])+"/d/"+rid(30)+R.choice(["/edit","/view",""]),
             "https://drive.google.com/file/d/"+rid(28)+"/view",
             "https://github.com/"+rname()+"/"+rname()+R.choice(["","/blob/main/README.md","/issues"]),
             "https://"+rname()+".github.io/"+R.choice(["","blog/","docs/"]),
             "https://"+rname()+R.choice(["",rid(3)])+".vercel.app"+R.choice(["","/","/about"]),
             "https://www.youtube.com/watch?v="+rid(11),
             "https://www.instagram.com/"+rname()+"/",
             "https://t.me/"+rname(),
             "https://"+rname()+".netlify.app/",
             "https://"+R.choice(["mail.ru","yandex.kz","vk.com","ok.ru","2gis.kz","hh.kz"])+R.choice(paths)]
syn_ph = [gen_sms.bad_url() for _ in range(1500)]
syn_ph = [u for u in syn_ph if not u.startswith("http://bit.ly") and "bit.ly" not in u]
rows = [(u, 1) for u in phish + syn_ph] + [(u, 0) for u in ben]
dom = {}
for u, _ in rows: dom.setdefault(regdom(url_parts(u)[0]), 0)
doms = sorted(dom); R.shuffle(doms); test_dom = set(doms[: len(doms) // 5])   # 20% of domains never seen
utr = [(u, l) for u, l in rows if regdom(url_parts(u)[0]) not in test_dom] + [(u, 0) for u in plat]  # curated platform URLs: train only
ute = [(u, l) for u, l in rows if regdom(url_parts(u)[0]) in test_dom]
Xu = mat([u for u, _ in utr], url_feats, D_URL); yu = np.array([l for _, l in utr])
best = None
for C in (1, 3, 10):
    n = len(utr); idv = np.arange(n); np.random.RandomState(C).shuffle(idv); v = idv[: n // 7]; t = idv[n // 7:]
    m = fit(Xu[t], yu[t], C); f = f1_score(yu[v], (m.predict_proba(Xu[v])[:, 1] >= .5).astype(int))
    if not best or f > best[0]: best = (f, C)
Cu = best[1]; mu = fit(Xu, yu, Cu)
nzu = export(mu, D_URL, "out/url_model.json")
p = quant_predict("out/url_model.json", [u for u, _ in ute], url_feats)
REPORT["url_heldout_domains"] = metrics(np.array([l for _, l in ute]), p)
kz_te = [(u, l) for u, l in ute if ".kz" in url_parts(u)[0] or any(b in u for b in ("kaspi", "halyk", "egov", "kazpost", "olx", "bcc", "jusan"))]
if kz_te:
    pk = quant_predict("out/url_model.json", [u for u, _ in kz_te], url_feats)
    REPORT["url_heldout_kz_related"] = metrics(np.array([l for _, l in kz_te]), pk)
REPORT["url_model"] = {"C": Cu, "train_rows": len(utr), "test_rows": len(ute), "nonzero_weights": nzu,
                       "sources": {"phishtank_2020_capped": len(phish), "synthetic_kz_phish": len(syn_ph), "benign_iscx_capped": len(cap(ben_raw, 5)), "top_domains": 16000, "kz_official": len(kz_ok) * 25, "legit_platform_urls": len(plat)}}
json.dump(REPORT, open("out/report.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(REPORT, ensure_ascii=False, indent=1))
