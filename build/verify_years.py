import json,re,urllib.request,urllib.parse,time
D=json.load(open('/Users/pulwar/Movies/Проекты/Улицы Минска/minsk-streets/data.json'))
Q=[q for q in D['people'] if q.startswith('Q')]
def get(u):
    for i in range(6):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'street-names-edu/0.1 (educational)'}),timeout=90))
        except Exception: time.sleep(6*(i+1))
    raise SystemExit('fail')
W={}
for i in range(0,len(Q),50):
    r=get('https://www.wikidata.org/w/api.php?'+urllib.parse.urlencode({'action':'wbgetentities','ids':'|'.join(Q[i:i+50]),'props':'claims|sitelinks','sitefilter':'ruwiki','format':'json'}))
    for k,e in r['entities'].items():
        d={'b':[],'x':[],'ru':e.get('sitelinks',{}).get('ruwiki',{}).get('title')}
        for pr,key in [('P569','b'),('P570','x')]:
            for c in e.get('claims',{}).get(pr,[]):
                if c['rank']=='deprecated': continue
                v=c['mainsnak'].get('datavalue',{}).get('value')
                if v: d[key].append((int(re.match(r'[+-]?(\d+)',v['time']).group(1))*(-1 if v['time'][0]=='-' else 1),c['rank'],v['precision']))
        W[k]=d
    time.sleep(1)
intro={}
tl=[(p,d['ru']) for p,d in W.items() if d['ru']]
for i in range(0,len(tl),20):
    ch=tl[i:i+20]
    r=get('https://ru.wikipedia.org/w/api.php?'+urllib.parse.urlencode({'action':'query','prop':'extracts','exintro':1,'explaintext':1,'exlimit':20,'exchars':700,'titles':'|'.join(t for _,t in ch),'redirects':1,'format':'json','formatversion':2}))
    nor={x['from']:x['to'] for x in r['query'].get('normalized',[])};red={x['from']:x['to'] for x in r['query'].get('redirects',[])}
    pg={p['title']:p.get('extract','') for p in r['query']['pages']}
    for p,t in ch: n=nor.get(t,t); intro[p]=pg.get(red.get(n,n),'')
    time.sleep(1)
json.dump({'W':W,'intro':intro},open('verify_years.json','w'),ensure_ascii=False)
print(len(W),len(intro),sum(1 for v in intro.values() if v))
