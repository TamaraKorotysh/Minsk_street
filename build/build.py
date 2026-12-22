import json,collections,math,re,sys
OUT=sys.argv[1]
ways=json.load(open('ways.json'))['elements']
import os
if os.path.exists('ways_extra.json'):  # улицы, которых нет в основной выгрузке (Overpass, 22.12.2026)
    have={w['id'] for w in ways}; ways+=[w for w in json.load(open('ways_extra.json'))['elements'] if w['id'] not in have]
wd=json.load(open('wd_all.json'))['results']['bindings']
P={}
for x in wd:
    q=x['p']['value'].rsplit('/',1)[1]
    p=P.setdefault(q,{'occ':set()})
    v=lambda k:x[k]['value'] if k in x else None
    for k in ['ru','be','desc','descbe','wru','wbe']:
        if v(k) and not p.get(k): p[k]=v(k)
    for k in ['birth','death']:
        if v(k) and v(k)[:1]!='h' and not p.get(k):
            m=re.match(r'^(-?\d+)',v(k)); p[k]=int(m.group(1))
    if v('g'): p['g']=v('g').rsplit('/',1)[1]
    if v('occRu'): p['occ'].add(v('occRu'))
CAT=[('rev',r'революционер|террорист|народоволец'),
 ('lit',r'книгопечатник|типограф|писатель|поэт|прозаик|драматург|романист|новеллист|баснописец|литератур'),
 ('war',r'военн|офицер|солдат|партизан|подпольщик|лётчик|летчик|военачальник|сопротивлен|генерал|маршал|танкист|разведчик|командир|повстанец|космонавт|Герой Советского Союза|пулемётчик|ваенны|снайпер|пограничник|красноармеец'),
 ('art',r'художник|композитор|актёр|актер|актриса|режиссёр|архитектор|музыкант|певец|певица|скульптор|пианист|дирижёр|хореограф|живопис|график|балет|сценограф|артист|оперн|певица|критик|музыковед|искусствовед'),
 ('sci',r'физик|математик|учёный|ученый|инженер|изобретатель|врач|ботаник|химик|астроном|биолог|физиолог|географ|историк|лингвист|филолог|этнограф|фольклорист|естествоиспытатель|зоолог|хирург|педагог|учитель|экономист|философ|путешественник|психолог|анатом|конструктор|геолог|археолог|исследователь'),
 ('pol',r'политик|государственн|дипломат|партийн|функционер|общественн|деятель|правитель|князь|монарх|юрист|адвокат|активист')]
def cat(p):
    if p.get('ru','').startswith(('Кабушкин',)): return 'war'
    if p.get('ru','').startswith('Николай Егорович Жуковский'): return 'sci'
    if p.get('ru','').startswith(('Софья Васильевна Ковалевская','Иван Михайлович Сеченов','Сеченов, Иван Михайлович')): return 'sci'  # математик; физиолог (в профессиях есть «писатель», «военный врач»)
    if p.get('ru','').startswith(('Алексей Григорьевич Стаханов',)): return 'oth'
    if p.get('ru','').startswith('Антон Семёнович Макаренко'): return 'sci'  # педагог; в описании есть и «писатель»
    if p.get('ru','').startswith('Иван Алибегов'): return 'rev'  # «рэвалюцыянер» в статье об улице
    o=' '.join(p['occ'])+' '+(p.get('desc') or '')+' '+(p.get('descbe') or '')
    for c,r in CAT:
        if re.search(r,o,re.I): return c
    return 'oth'
FIX={}  # manual overrides could go here
lat0=53.9; kx=111320*math.cos(math.radians(lat0)); ky=110574
lon0,latmax=27.39,53.98
def pr(pt): return (round((pt['lon']-lon0)*kx/4), round((latmax-pt['lat'])*ky/4))  # 4 m units
def rdp(pts,eps):
    if len(pts)<3: return pts
    a,b=pts[0],pts[-1]; dx,dy=b[0]-a[0],b[1]-a[1]; L=math.hypot(dx,dy) or 1
    i,dm=0,0
    for j in range(1,len(pts)-1):
        d=abs(dy*(pts[j][0]-a[0])-dx*(pts[j][1]-a[1]))/L
        if d>dm:i,dm=j,d
    if dm>eps: return rdp(pts[:i+1],eps)[:-1]+rdp(pts[i:],eps)
    return [a,b]
def flat(g): 
    r=rdp([pr(p) for p in g],2.5); return [c for p in r for c in p]
B=json.load(open('bnd.json'))['elements'][0]['members']
segs=[]
for m in B:
    if m['type']=='way' and m.get('geometry'):
        g=m['geometry']
        for a,b in zip(g,g[1:]): segs.append((a['lon'],a['lat'],b['lon'],b['lat']))
def inside(x,y):
    c=False
    for x1,y1,x2,y2 in segs:
        if (y1>y)!=(y2>y) and x < x1+(y-y1)*(x2-x1)/(y2-y1): c=not c
    return c
bnd=[flat(m['geometry']) for m in B if m['type']=='way' and m.get('geometry') and m.get('role')=='outer']
ADD=json.load(open('added.json'))
DROP=set(tuple(x) for x in json.load(open('fixes.json'))['drop'])  # OSM links known to be wrong; a manual link may replace them
MAN=json.load(open('manual.json'))
for k,v in MAN['people'].items(): P[k]=dict(v,occ=set(),manual=1)
for k,v in MAN['streets'].items(): ADD[k]=v
EXTRA=json.load(open('extra.json')) if os.path.exists('extra.json') else {'people':{},'p2':{}}
for k,v in EXTRA['people'].items(): P[k]=dict(v,occ=set(v.get('occ',[])))
SERVICE_OK=set(json.load(open('fixes.json')).get('service_ok',[]))  # улицы, которые в OSM есть только как highway=service
bg=[]; S={}
for w in ways:
    t=w['tags']; g=w.get('geometry')
    if not g: continue
    mid=g[len(g)//2]
    if not inside(mid['lon'],mid['lat']): continue
    q=(t.get('name:etymology:wikidata') or '').split(';')[0].strip()
    add=0
    if (not q or (t.get('name:ru'),q) in DROP) and (t['highway']!='service' or t.get('name:ru') in SERVICE_OK) and t.get('name:ru') in ADD: q=ADD[t['name:ru']]; add=1
    if q in P:
        k=((t.get('name:ru') or t['name']).replace('e','е'),q)
        s=S.setdefault(k,{'n':k[0],'nb':t['name'],'p':q,'w':[]})
        if add: s['a']=2 if q.startswith('M:') else 1
        s['w'].append(flat(g))
    elif t['highway'] in ('primary','secondary','tertiary','residential','trunk','unclassified','living_street'):
        bg.append(flat(g))
FIX=json.load(open('fixes.json'))
for n,q in FIX['drop']: S.pop((n,q),None)
import os,urllib.parse as up
LS=json.load(open('link_status.json')); VL=json.load(open('verify_links.json'))
PH=json.load(open('person_hits.json')) if os.path.exists('person_hits.json') else {}
def surn(p):
    n=p.get('ru') or ''
    n=n.split(',')[0] if ',' in n else n.split(' ')[-1]
    return n[:max(4,len(n)-2)].lower()
for s in S.values():
    src=[]; ok2=False
    if s.get('a')==2: src.append(['Статья об улице, белорусская Википедия',None])
    elif s.get('a')==1: src.append(['Wikidata: связь найдена по названию и описанию человека',None])
    else: src.append(['OpenStreetMap: тег name:etymology:wikidata','https://www.openstreetmap.org/'])
    art=VL['st2art'].get(s['n']); st=LS.get(s['n'])
    if art and (st in ('ok','ok_text') or s['n'] in FIX.get('confirm',[])) and s.get('a')!=2:
        src.append(['Статья об улице, белорусская Википедия','https://be.wikipedia.org/wiki/'+up.quote(art.replace(' ','_'))]); ok2=True
    hits=PH.get(s['p'],[])
    sn=re.sub(r'[ёе]','е',surn(P[s['p']]) if s['p'] in P else '')
    if any(('минск' in h[1].lower() or 'мінск' in h[1].lower()) for h in hits):
        src.append(['Статья о человеке упоминает улицу в Минске',None]); ok2=True
    if s.get('a')==2 and art: src[0][1]='https://be.wikipedia.org/wiki/'+up.quote(art.replace(' ','_'))
    if s.get('a')==2: ok2=ok2 or False
    s['v']=2 if ok2 else 1
    if s['n'] in FIX.get('src',{}): src=[list(x) for x in FIX['src'][s['n']]]; s['v']=2 if len(src)>=2 else 1
    if s['n'] in FIX['doubt']: s['v']=0; s['dn']=FIX['doubt'][s['n']]
    s['src']=src
    if s['n'] in EXTRA['p2']: s['p2']=EXTRA['p2'][s['n']]
for q,f in FIX['years'].items():
    if q in P:
        for k in ('b','x'):
            if k in f: P[q]['birth' if k=='b' else 'death']=f[k]
used=set(s['p'] for s in S.values())|set(s['p2'] for s in S.values() if s.get('p2'))
people={}
for q in used:
    p=P[q]
    if p.get('manual'):
        import urllib.parse as up
        people[q]={'ru':p['ru'],'be':None,'d':p['d'],'b':p['b'],'x':p['x'],'g':p['g'],'c':p['c'],'w':p.get('w') or 'https://be.wikipedia.org/wiki/'+up.quote(p['art'].replace(' ','_')),'o':[]}
        if not p.get('w'): people[q]['wl']=1
        if p.get('n'): people[q]['n']=p['n']
        if p.get('yn'): people[q]['yn']=p['yn']
        continue
    people[q]={'ru':p.get('ru') or p.get('be') or q,'be':p.get('be'),'d':p.get('desc') or p.get('descbe') or '','b':p.get('birth'),'x':p.get('death'),
      'g':{'Q6581072':'f','Q6581097':'m'}.get(p.get('g'),'?'),'c':cat(p),'w':p.get('wru') or p.get('wbe') or ('https://www.wikidata.org/wiki/'+q),'o':sorted(p['occ'])[:4]}
    if q in FIX['years'] and 'yn' in FIX['years'][q]: people[q]['yn']=FIX['years'][q]['yn']
IMG=json.load(open('img.json')) if os.path.exists('img.json') else {}  # Wikidata P18 -> Commons file
BIRTH=json.load(open('birth.json')) if os.path.exists('birth.json') else {}  # Wikidata P19 -> place, country
for q,p in people.items():
    if q in IMG: p['i']=IMG[q]
    if q in BIRTH:
        if BIRTH[q][0]: p['bp']=BIRTH[q][0]
        if BIRTH[q][2]: p['bc']=BIRTH[q][2]
streets=sorted(S.values(),key=lambda s:s['n'])
json.dump({'bnd':bnd,'bg':bg,'streets':streets,'people':people},open(OUT,'w'),ensure_ascii=False,separators=(',',':'))
print(len(bg),len(streets),len(people))
print(collections.Counter(p['c'] for p in people.values()))
print(collections.Counter(p['g'] for p in people.values()))
for c in ['rev','pol','sci','art','oth']:
    print(c, '; '.join(p['ru'] for p in people.values() if p['c']==c))
