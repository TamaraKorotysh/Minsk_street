"""Additional data for the map, fetched politely (cache + pauses + backoff on 429).
Run from build/raw:  python3 ../fetch_more.py ../../data.json [step ...]
Steps (default: all):
  streets  - be.wikipedia articles of every street in «Спіс вуліц Мінска» (list_be.txt):
             district (раён), former names (ранейшыя назвы), length, the first sentence  -> be_all.json
  people   - Wikidata P19/P20/P119/P551 for every person, then labels, coordinates (P625)
             and country of those places                                                -> wd_more.json
  desc     - first sentence of the Wikipedia article for people without a description  -> desc_extra.json
  img      - 240 px thumbnails of portraits (img.json) from Wikimedia Commons            -> ../../img/<QID>.jpg
Every HTTP answer is cached in cache/ (by URL), so a rerun only asks what is missing."""
import hashlib,json,os,re,sys,time,urllib.parse as up,urllib.request
UA={'User-Agent':'minsk-streets-map/1.0 (educational project)'}
CACHE='cache';os.makedirs(CACHE,exist_ok=True)
def get(url,raw=False,pause=1.0):
    f=os.path.join(CACHE,hashlib.sha1(url.encode()).hexdigest()+('.bin' if raw else '.json'))
    if os.path.exists(f): return open(f,'rb').read() if raw else json.load(open(f))
    for t in range(6):
        try:
            b=urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=90).read();break
        except Exception as e:
            code=getattr(e,'code',None)
            if code==404: return None
            w=int(getattr(e,'headers',{}).get('Retry-After') or 0) if hasattr(e,'headers') and e.headers else 0
            print('  retry',code or e,file=sys.stderr);time.sleep(max(w,10*2**t))
    else: raise SystemExit('gave up: '+url)
    open(f,'wb').write(b);time.sleep(pause)
    return b if raw else json.loads(b)
P=json.load(open(sys.argv[1]))['people']
steps=sys.argv[2:] or ['streets','people','desc','img']

def field(w,name):
    m=re.search(r'\|\s*'+name+r'\s*=([^\n]*)',w);return m.group(1).strip() if m else ''
def plain(s):
    s=re.sub(r'\{\{[^{}]*\}\}','',s);s=re.sub(r'<ref[^>]*/>|<ref.*?</ref>','',s,flags=re.S)
    s=re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]*)\]\]',r'\1',s);s=re.sub(r"'''?|<[^>]+>",'',s);return re.sub(r'\s+',' ',s).strip()

NAMED=r'(?:названа|названы|перайменавана|перайменаваны|атрымала (?:сучасную |сваю |цяперашнюю )?назву|атрымаў (?:сучасную |сваю )?назву|прысвоена (?:сучасная )?назва|прысвоена імя)'
def years(t):
    # только год, прямо связанный со словом о названии: «у 1960 годзе названа…» или «названа ў 1960 годзе»; без скобок с годами жизни
    t=re.sub(r'\([^()]*\)','',plain(t))
    a=re.findall(r'[Уу]\s+(1[6-9]\d\d|20[0-2]\d)\s+год(?:зе|ах)?[,\s][^.]{0,50}?'+NAMED,t)
    b=re.findall(NAMED+r'[^.]{0,40}?\s[уў]\s+(1[6-9]\d\d|20[0-2]\d)\s+год',t)
    return sorted({int(y) for y in a+b})
if 'streets' in steps:
    rows=[]
    for line in open('list_be.txt').read().split('\n'):
        if '||' in line and not line.startswith('!'):
            c=[x.strip() for x in line.lstrip('|').split('||')]
            m=re.match(r'\[\[([^|\]]+)',c[0])
            if len(c)>=3 and m: rows.append((m.group(1).strip(),re.sub(r'\[\[[^|\]]*\||\[\[|\]\]','',c[1]).strip(),re.sub(r'\[\[|\]\]','',c[2]).split('|')[-1].strip()))
    titles=sorted({t for t,_,_ in rows});got={}
    for i in range(0,len(titles),50):
        r=get('https://be.wikipedia.org/w/api.php?action=query&format=json&prop=revisions&rvprop=content&rvslots=main&redirects=1&titles='+up.quote('|'.join(titles[i:i+50])))
        q=r['query'];m={t:t for t in titles[i:i+50]}
        for x in q.get('normalized',[])+q.get('redirects',[]): m={k:(x['to'] if v==x['from'] else v) for k,v in m.items()}
        pg={p['title']:p for p in q['pages'].values()}
        for t in titles[i:i+50]:
            p=pg.get(m[t])
            if p and 'revisions' in p: got[t]=p['revisions'][0]['slots']['main']['*']
        print('streets',min(i+50,len(titles)),'/',len(titles),file=sys.stderr)
    # статья могла пропасть из Википедии (удалена, переименована) — тогда оставляем то, что уже было скачано
    OLD={o['be']:o for o in json.load(open('be_all.json'))} if os.path.exists('be_all.json') else {}
    out=[];kept=0
    for t,ru,typ in rows:
        w=got.get(t)
        o={'be':t,'ru':ru,'type':typ}
        if not w and 'first' in OLD.get(t,{}):
            o={**OLD[t],'be':t,'ru':ru,'type':typ};kept+=1
        elif w:
            body=w[w.find("'''"):] if "'''" in w else w
            first=plain(re.split(r'\n\s*\n|\n==',body,1)[0])
            o.update({'raion':plain(field(w,'раён')),'old':plain(field(w,'ранейшыя назвы')),'len':plain(field(w,'працягласць')),'first':first[:600],
                      'years':years(body[:8000])})
        out.append(o)
    json.dump(out,open('be_all.json','w'),ensure_ascii=False,indent=0)
    print('be_all.json:',len(out),'rows,',sum(1 for o in out if 'first' in o),'with article')
    if kept: print('  kept from the previous be_all.json (article not found now):',kept)

def ents(ids,props,langs='ru|be'):
    R={}
    for i in range(0,len(ids),50):
        r=get('https://www.wikidata.org/w/api.php?action=wbgetentities&format=json&languages='+langs+'&props='+props+'&ids='+'|'.join(ids[i:i+50]),pause=1.5)
        R.update(r.get('entities',{}))
    return R
val=lambda e,p:[x['mainsnak']['datavalue']['value'] for x in sorted(e.get('claims',{}).get(p,[]),key=lambda x:x.get('rank')!='preferred') if 'datavalue' in x['mainsnak']]
lab=lambda e:(e.get('labels',{}).get('ru') or e.get('labels',{}).get('be') or {}).get('value')

if 'people' in steps:
    qs=sorted(q for q in P if q.startswith('Q'))
    E=ents(qs,'claims')
    rel={q:{p:[v['id'] for v in val(e,p) if isinstance(v,dict) and 'id' in v] for p in ('P19','P20','P119','P551')} for q,e in E.items() if 'missing' not in e}
    pl=sorted({x for r in rel.values() for v in r.values() for x in v})
    PL=ents(pl,'labels|claims')
    cs=sorted({c['id'] for e in PL.values() for c in val(e,'P17')[:1]})
    C=ents(cs,'labels')
    places={}
    for k,e in PL.items():
        co=next(iter(val(e,'P625')),None);c=next(iter(val(e,'P17')),None)
        places[k]={'n':lab(e),'ll':[round(co['latitude'],4),round(co['longitude'],4)] if co else None,'c':lab(C.get(c['id'],{})) if c else None,
                   'in':[v['id'] for v in val(e,'P131')][:3]}
    if os.path.exists('wd_more.json'):  # человек или место, которых сейчас не отдала Wikidata, остаются с прежними данными
        W=json.load(open('wd_more.json'))
        for q,r in W['rel'].items(): rel.setdefault(q,r)
        for k,v in W['places'].items(): places.setdefault(k,v)
    json.dump({'rel':rel,'places':places},open('wd_more.json','w'),ensure_ascii=False,indent=0)
    print('wd_more.json:',len(rel),'people,',len(places),'places')

if 'desc' in steps:
    need=[q for q,p in P.items() if not p.get('d') and q.startswith('Q')]
    E=ents(need,'sitelinks') if need else {}
    out=json.load(open('desc_extra.json')) if os.path.exists('desc_extra.json') else {}  # прежние описания не теряем
    for q in need:
        sl=E.get(q,{}).get('sitelinks',{})
        for lang in ('ru','be'):
            t=sl.get(lang+'wiki',{}).get('title')
            if not t: continue
            r=get(f'https://{lang}.wikipedia.org/w/api.php?action=query&format=json&prop=extracts&exintro=1&explaintext=1&redirects=1&titles='+up.quote(t))
            x=next(iter(r['query']['pages'].values())).get('extract','')
            if x: out[q]=[lang,x.strip(),f'https://{lang}.wikipedia.org/wiki/'+up.quote(t.replace(' ','_'))];break
    json.dump(out,open('desc_extra.json','w'),ensure_ascii=False,indent=0)
    print('desc_extra.json:',len(out),'entries; asked now for',len(need))

if 'img' in steps:
    I=json.load(open('img.json'));os.makedirs('../../img',exist_ok=True);n=0
    for q,f in sorted(I.items()):
        if q not in P: continue
        dst=f'../../img/{q}.jpg'
        if os.path.exists(dst): continue
        b=get('https://commons.wikimedia.org/wiki/Special:FilePath/'+up.quote(f.replace(' ','_'))+'?width=240',raw=True,pause=.6)
        if b and b[:3]==b'\xff\xd8\xff' or (b and b[:8]==b'\x89PNG\r\n\x1a\n'): open(dst,'wb').write(b);n+=1
        else: print('  not an image:',q,f,file=sys.stderr)
    print('img:',n,'new thumbnails')
