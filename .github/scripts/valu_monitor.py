import datetime, json, math, os, pathlib, urllib.request

def get_json(url):
    req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 ETF-Notifier'})
    with urllib.request.urlopen(req,timeout=30) as r: return json.loads(r.read().decode())

now=datetime.datetime.now(datetime.timezone.utc)
p1=int((now-datetime.timedelta(days=14)).timestamp()); p2=int(now.timestamp())
url='https://query1.finance.yahoo.com/v8/finance/chart/VALU.L?period1='+str(p1)+'&period2='+str(p2)+'&interval=1d'
chart=get_json(url)['chart']['result'][0]
history=[]
for ts,close in zip(chart.get('timestamp') or [],chart['indicators']['quote'][0].get('close') or []):
    if close is not None:
        d=datetime.datetime.fromtimestamp(ts,datetime.timezone.utc).date()
        if d >= now.date()-datetime.timedelta(days=7): history.append({'date':d.isoformat(),'priceUSD':float(close)})
if not history: raise RuntimeError('No valid VALU.L daily closes in the seven-day window.')
fxj=get_json('https://api.frankfurter.app/latest?from=USD&to=TWD'); fx=float(fxj['rates']['TWD'])
budget=1000000.0; usd=budget/fx
for x in history: x['shares']=math.floor(usd/x['priceUSD'])
latest=history[-1]; previous=history[:-1]
is_best=bool(previous) and latest['shares']>max(x['shares'] for x in previous)
path=pathlib.Path('valu/data.json'); old=json.loads(path.read_text()) if path.exists() else {}
last=old.get('lastNotifiedDate'); notify=is_best and latest['date']!=last
price=latest['priceUSD']; shares=latest['shares']; remaining=usd-shares*price
data={'symbol':'VALU.L','displaySymbol':'VALU','currency':'USD','budgetTWD':int(budget),'updatedAt':now.isoformat(),'priceDate':latest['date'],'price':price,'fx':fx,'fxDate':fxj.get('date'),'usdBudget':usd,'shares':shares,'spentUSD':shares*price,'remainingUSD':remaining,'remainingTWD':remaining*fx,'isSevenDayBest':is_best,'history':history,'lastNotifiedDate':latest['date'] if notify else last,'note':'Yahoo Finance VALU.L daily close may be delayed; Frankfurter reference FX; excludes broker fees and FX spread.'}
path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'date':latest['date'],'price':price,'fx':fx,'shares':shares,'best':is_best,'notify':notify}))
if notify:
    app=os.environ.get('ONESIGNAL_APP_ID',''); key=os.environ.get('ONESIGNAL_REST_API_KEY','')
    if app and key:
        msg='NT$1,000,000 可買 '+format(shares,',')+' 股；VALU US$'+format(price,'.4f')+'；USD/TWD '+format(fx,'.4f')
        payload={'app_id':app,'included_segments':['Subscribed Users'],'headings':{'en':'ETF Notifier | VALU seven-day best','zh-Hant':'ETF Notifier｜VALU 七日新高'},'contents':{'en':msg,'zh-Hant':msg},'url':'https://fashan00.github.io/valu/'}
        req=urllib.request.Request('https://api.onesignal.com/notifications',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json','Authorization':'Key '+key},method='POST')
        with urllib.request.urlopen(req,timeout=30) as r: print('Push:',r.read().decode())
    else: print('Seven-day best, but OneSignal secrets are not configured; no push sent.')