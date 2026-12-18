import json,urllib.request,urllib.parse,time,re
D=json.load(open('/Users/pulwar/Library/Application Support/Claude/scratch-workspaces/b24dfe54-33d6-4d70-9a32-14aa1c0a67bd/8c92eab0-18b4-47a6-b840-75467b17c3e9/scratch-2026-12-18-5d09f4/minsk-streets/data.json'))
P=D['people'];L=json.load(open('link_status.json'))
qs=sorted({s['p'] for s in D['streets'] if L[s['n']] in('no_info','no_article')})
def get(u):
    for i in range(6):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'street-names-edu/0.1 (educational)'}),timeout=60))
        except Exception: time.sleep(6*(i+1))
    return None
# need both ru and be sitelinks: get from wikidata
ids='|'.join(q for q in qs if q.startswith('Q'))
SL={}
qq=[q for q in qs if q.startswith('Q')]
for i in range(0,len(qq),50):
    r=get('https://www.wikidata.org/w/api.php?'+urllib.parse.urlencode({'action':'wbgetentities','ids':'|'.join(qq[i:i+50]),'props':'sitelinks','sitefilter':'ruwiki|bewiki|be_x_oldwiki','format':'json'}))
    for k,e in r['entities'].items(): SL[k]={s:v['title'] for s,v in e.get('sitelinks',{}).items()}
    time.sleep(1)
out={}
for q in qq:
    hits=[]
    for site,lang in [('ruwiki','ru'),('bewiki','be'),('be_x_oldwiki','be-tarask')]:
        t=SL.get(q,{}).get(site)
        if not t: continue
        r=get(f'https://{lang}.wikipedia.org/w/api.php?'+urllib.parse.urlencode({'action':'query','prop':'extracts','explaintext':1,'titles':t,'format':'json','formatversion':2,'redirects':1}))
        tx=(r or {}).get('query',{}).get('pages',[{}])[0].get('extract','') or ''
        for m in re.finditer(r'[^.\n]*(Минск|Мінск|Менск)[^.\n]*',tx):
            if re.search(r'улиц|вуліц|переул|завул|праспект|проспект|праезд|проезд',m.group(0),re.I): hits.append((lang,m.group(0).strip()[:220]))
        time.sleep(1)
    out[q]=hits
    print(q,len(hits),flush=True)
json.dump(out,open('person_hits.json','w'),ensure_ascii=False)
