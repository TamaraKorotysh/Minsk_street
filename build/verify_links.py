import json,re,urllib.request,urllib.parse,time
D=json.load(open(OUT:='/Users/pulwar/Library/Application Support/Claude/scratch-workspaces/b24dfe54-33d6-4d70-9a32-14aa1c0a67bd/8c92eab0-18b4-47a6-b840-75467b17c3e9/scratch-2026-12-18-5d09f4/minsk-streets/data.json'))
w=open('list_be.txt').read()
rows=re.findall(r'\[\[([^\]|]+)\|[^\]]*\]\]\s*\|\|\s*([^|\n]+?)\s*\|\|\s*\[\[([^\]]+)\]\]',w)
ru2be={}
for art,ru,ty in rows:
    m=re.match(r'^(.*?) (\d+-[йяе] )?(улица|переулок|проезд|площадь|проспект|тупик|бульвар|сквер|тракт)$',ru.strip())
    if m: ru2be[((m.group(2) or '')+m.group(3)+' '+m.group(1)).strip()]=art
    ru2be[ru.strip()]=art
def norm(n): return n.replace('ё','е')
R={norm(k):v for k,v in ru2be.items()}
def api(params):
    u='https://be.wikipedia.org/w/api.php?'+urllib.parse.urlencode(dict(params,format='json',formatversion=2))
    for i in range(6):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'street-names-edu/0.1 (educational)'})))
        except Exception as e: time.sleep(8*(i+1))
    raise SystemExit('api fail')
st2art={}
for s in D['streets']:
    a=R.get(norm(s['n']))
    if not a:
        # try adjective-form: "Пушкинская улица" exists as-is
        a=R.get(norm(s['n']))
    st2art[s['n']]=a
arts=sorted(set(a for a in st2art.values() if a))
print('streets',len(D['streets']),'with be article',sum(1 for a in st2art.values() if a),'unique',len(arts))
content={}
for i in range(0,len(arts),50):
    r=api({'action':'query','prop':'revisions','rvprop':'content','rvslots':'main','titles':'|'.join(arts[i:i+50]),'redirects':1})
    red={x['from']:x['to'] for x in r['query'].get('redirects',[])}
    nor={x['from']:x['to'] for x in r['query'].get('normalized',[])}
    pages={p['title']:(p['revisions'][0]['slots']['main']['content'] if 'revisions' in p else None) for p in r['query']['pages']}
    for t in arts[i:i+50]:
        n=nor.get(t,t); content[t]=pages.get(red.get(n,n))
    time.sleep(1.5)
# extract honoree link target
hon={}
for t,c in content.items():
    if not c: hon[t]=None; continue
    links=[]
    m=re.search(r'\|\s*назва ў гонар\s*=\s*([^\n]*)',c)
    if m: links+=re.findall(r'\[\[([^\]|#]+)',m.group(1))
    m2=re.search(r'[Нн]азван[аыя][^.\n]{0,40}ў гонар\s+([^\n]{0,300})',c)
    if m2:
        links+=re.findall(r'\[\[([^\]|#]+)',m2.group(1))[:1]
        links+=re.findall(r'\{\{нп\d\|([^|}]+)',m2.group(1))[:1]
    txt=(m.group(1) if m else '')+' || '+(m2.group(0)[:250] if m2 else '')
    hon[t]={'links':list(dict.fromkeys(links)),'txt':txt}
# resolve link targets to QIDs
targets=sorted(set(l for h in hon.values() if h for l in h['links']))
qid={}
for i in range(0,len(targets),50):
    r=api({'action':'query','prop':'pageprops','ppprop':'wikibase_item','titles':'|'.join(targets[i:i+50]),'redirects':1})
    red={x['from']:x['to'] for x in r['query'].get('redirects',[])}
    nor={x['from']:x['to'] for x in r['query'].get('normalized',[])}
    pp={p['title']:p.get('pageprops',{}).get('wikibase_item') for p in r['query']['pages']}
    for t in targets[i:i+50]:
        n=nor.get(t,t); qid[t]=pp.get(red.get(n,n))
    time.sleep(1.5)
json.dump({'st2art':st2art,'hon':hon,'qid':qid},open('verify_links.json','w'),ensure_ascii=False)
print('done',len(content),len(targets))
