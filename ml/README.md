# CyberQalqan ML model

Our own phishing classifier. It runs **on the device, offline** — in the browser and in the Android app — so SMS text never leaves the phone.

- **Features:** from the SMS text — character n-grams (3–5), words and word bigrams; from the URL — host, TLD and path n-grams plus structural flags (IP host, `@`, deep subdomains, punycode…). All are hashed with FNV-1a into 2^15 dimensions.
- **Model:** logistic regression (scikit-learn, liblinear, balanced classes). Weights are pruned and quantized into a sparse JSON file (`web/model/*.json`, ~385 KB, ~160 KB gzipped).
- **One algorithm, three implementations:** Python (`cq_features.py`), JavaScript (`cqml.js`, inlined into `web/index.html`) and Kotlin (`CqModel.kt`). A test on 412 samples showed they agree to 1e-15.
- **Explainability:** the app shows which words or URL parts pushed the decision (positive feature contributions).

## Data
| Set | Source |
|---|---|
| English SMS | UCI SMS Spam Collection |
| Kazakh/Russian SMS | synthetic generator `gen_sms.py` (24 fraud + 26 legit templates modelled on real KZ schemes) |
| Phishing URLs | PhishTank snapshot + synthetic KZ brand look-alikes |
| Legit URLs | ISCX-URL-2016 benign, top-1M domains, KZ official domains |

## Honest evaluation (`out/report.json`)
- Kazakh/Russian SMS is tested on **held-out fraud schemes** — templates the model never saw.
- URLs are tested on **held-out registered domains**.

| Test | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---|---|---|---|---|
| English SMS (UCI) | 0.990 | 0.993 | 0.938 | 0.965 | 0.998 |
| KZ SMS, unseen schemes | 0.942 | 0.997 | 0.925 | 0.960 | 0.981 |
| URLs, unseen domains | 0.958 | 0.938 | 0.957 | 0.947 | 0.992 |

**Limitations:**
- The Kazakh/Russian SMS data is synthetic.
- The URL datasets are from 2016–2020.
- Free hosting platforms (e.g. `*.vercel.app`) remain ambiguous.

The final verdict combines the model with heuristics, the domain-trust API and the community threat database.

To retrain:
1. Put the datasets in `ml/data/`.
2. Run `python train.py`.
