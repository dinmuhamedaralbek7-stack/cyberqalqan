import json,math,sys
from cq_features import text_feats,url_feats,vec
def load(p):
    d=json.load(open(p)); return d,dict(zip(d['idx'],d['w']))
def score(model,feats):
    d,W=model; idx,v=vec(feats,d['D']); z=d['bias']+sum(W.get(i,0) for i in idx)/d['scale']*v
    return 1/(1+math.exp(-z))
S=load('out/sms_model.json'); U=load('out/url_model.json')
sms=["Kaspi: Сізге 50 000 ₸ бонус! Алыңыз: kaspi-bonus.xyz","Halyk: Покупка 3 500 ₸, Magnum. Доступно: 120 000 ₸","Мама, это мой новый номер, скинь 20000 на карту","Ертең сабақ 9-да басталады, кешікпе","Kaspi.kz: Код 4821. Никому не сообщайте","Сіз 1 000 000 ₸ ұтып алдыңыз! Сілтемеге өтіңіз","Hi, are we still meeting for lunch today?","URGENT! You have won a £1000 prize. Call now"]
for s in sms: print(f"{score(S,text_feats(s)):.2f}  {s}")
urls=["https://kaspi.kz/shop/","kaspi-bonus.xyz/login","https://egov.kz/cms/ru","egov-kz.online/ecp","https://halykbank.kz","halyk-secure.top/verify","https://1fit.kz","https://github.com/dinmuhamedaralbek7-stack/cyberqalqan","https://cyberqalqanv27.vercel.app","http://192.168.4.1/login","https://www.olx.kz/d/obyavlenie/","olx-kz-pay.site/card","https://docs.google.com/document/d/123","https://mail.ru","bcc-bonus.click"]
for u in urls: print(f"{score(U,url_feats(u)):.2f}  {u}")
