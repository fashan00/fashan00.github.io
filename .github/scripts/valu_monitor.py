import datetime, json, math, pathlib, urllib.request

def get_json(url):
    req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 ETF-Monitor'})
    with urllib.request.urlopen(req,timeout=30) as r:
        return json.loads(r.read().decode())

now=datetime.datetime.now(datetime.timezone.utc)
p1=int((now-datetime.timedelta(days=14)).timestamp())
p2=int(now.timestamp())
url=('https://query1.finance.yahoo.com/v8/finance/chart/VALU.L?period1='
     +str(p1)+'&period2='+str(p2)+'&interval=1d')
chart=get_json(url)['chart']['result'][0]
history=[]
for ts,close in zip(chart.get('timestamp') or [],
                    chart['indicators']['quote'][0].get('close') or []):
    if close is not None:
        d=datetime.datetime.fromtimestamp(ts,datetime.timezone.utc).date()
        if d >= now.date()-datetime.timedelta(days=7):
            history.append({'date':d.isoformat(),'priceUSD':float(close)})
if not history:
    raise RuntimeError('No valid VALU.L daily closes in the seven-day window.')

fxj=get_json('https://api.frankfurter.app/latest?from=USD&to=TWD')
fx=float(fxj['rates']['TWD'])
budget=1000000.0
usd=budget/fx
for x in history:
    x['shares']=math.floor(usd/x['priceUSD'])

latest=history[-1]
previous=history[:-1]
is_best=bool(previous) and latest['shares']>max(x['shares'] for x in previous)
price=latest['priceUSD']
shares=latest['shares']
remaining=usd-shares*price

data={
    'symbol':'VALU.L',
    'displaySymbol':'VALU',
    'currency':'USD',
    'budgetTWD':int(budget),
    'updatedAt':now.isoformat(),
    'priceDate':latest['date'],
    'price':price,
    'fx':fx,
    'fxDate':fxj.get('date'),
    'usdBudget':usd,
    'shares':shares,
    'spentUSD':shares*price,
    'remainingUSD':remaining,
    'remainingTWD':remaining*fx,
    'isSevenDayBest':is_best,
    'history':history,
    'note':'Yahoo Finance VALU.L daily close may be delayed; Frankfurter reference FX; excludes broker fees and FX spread.'
}
pathlib.Path('valu/data.json').write_text(
    json.dumps(data,ensure_ascii=False,indent=2)+'\\n'
)
print(json.dumps({
    'date':latest['date'],
    'price':price,
    'fx':fx,
    'shares':shares,
    'sevenDayBest':is_best
}))
