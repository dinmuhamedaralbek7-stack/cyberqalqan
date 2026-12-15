"""Хостингсіз ашылатын бір файлдық демо: dist/CyberQalqan_demo.html
Модельдер мен үлгі чек файлдың ішіне салынады; интернетсіз жұмыс істейді (ChatGPT талдауынан басқа)."""
import base64, json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
w = lambda *p: os.path.join(ROOT, "web", *p)
s = open(w("index.html"), encoding="utf-8").read()
s = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>\n?', "", s, count=1)   # жергілікті файлда CSP мета алынады
s = s.replace('<link rel="manifest" href="manifest.webmanifest">', "")
s = s.replace('if("serviceWorker" in navigator){ navigator.serviceWorker.register("sw.js").catch(()=>{}); }', "")
old = 'function mlLoad(){ if(ML_NATIVE) return Promise.resolve(true); return CQML.load('
assert old in s
s = s.replace(old, 'function mlLoad(){ if(ML_NATIVE) return Promise.resolve(true); if(window.__CQ_MODELS) return CQML.load(k=>Promise.resolve(window.__CQ_MODELS[k])); return CQML.load(', 1)
old = 'const DEMO=/^\\/demo\\/?$/.test(location.pathname)'
assert old in s
s = s.replace(old, 'const DEMO=!!window.__CQ_LOCAL||/^\\/demo\\/?$/.test(location.pathname)', 1)
s = s.replace('shot:"/demo/receipt.jpg"', 'shot:(window.__CQ_RECEIPT||"/demo/receipt.jpg")', 1)
models = {k: json.load(open(w("model", k + ".json"))) for k in ("sms", "url")}
rec = "data:image/jpeg;base64," + base64.b64encode(open(w("demo", "receipt.jpg"), "rb").read()).decode()
jsqr = open(w("vendor", "jsQR.js"), encoding="utf-8").read()
inject = ("<script>" + jsqr + "</script>\n<script>window.__CQ_LOCAL=true;window.__CQ_MODELS=" + json.dumps(models, separators=(",", ":"))
          + ";window.__CQ_RECEIPT=" + json.dumps(rec) + ";window.__CQ_QR=" + json.dumps("data:image/png;base64," + base64.b64encode(open(w("demo", "qr.png"), "rb").read()).decode()) + ";</script>\n")
s = s.replace("<script>\n(function(){\n", inject + "<script>\n(function(){\n", 1)
os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
out = os.path.join(ROOT, "dist", "CyberQalqan_demo.html")
open(out, "w", encoding="utf-8").write(s)
print(out, round(os.path.getsize(out) / 1024), "KB")
