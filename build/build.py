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
    if p.get('ru','').startswith(('Алексей Григорьевич Стаханов','Дмитрий Борисович Гвишиани')): return 'oth'  # курсант, погиб при тушении тепловоза
    if p.get('ru','').startswith('Антон Семёнович Макаренко'): return 'sci'  # педагог; в описании есть и «писатель»
    if p.get('ru','').startswith('Иван Алибегов'): return 'rev'  # «рэвалюцыянер» в статье об улице
    o=' '.join(p['occ'])+' '+(p.get('desc') or '')+' '+(p.get('descbe') or '')
    for c,r in CAT:
        if re.search(r,o,re.I): return c
    return 'oth'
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
bg=[]; S={}; O={}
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
        n=(t.get('name:ru') or '').replace('e','е')
        if n: o=O.setdefault(n,{'n':n,'nb':t.get('name') or n,'w':[]});o['w'].append(flat(g))
        else: bg.append(flat(g))
FIX=json.load(open('fixes.json'))
for n,q in FIX['drop']:
    x=S.pop((n,q),None)
    if x: O.setdefault(n,{'n':n,'nb':x['nb'],'w':[]})['w']+=x['w']  # ошибочная связь убрана, улица остаётся среди других
import urllib.parse as up
LS=json.load(open('link_status.json')); VL=json.load(open('verify_links.json'))
PH=json.load(open('person_hits.json')) if os.path.exists('person_hits.json') else {}
SRC2=json.load(open('src2.json')) if os.path.exists('src2.json') else {}
SL=json.load(open('sitelinks.json')) if os.path.exists('sitelinks.json') else {}
SITE={'ru':'ruwiki','be':'bewiki','be-tarask':'be_x_oldwiki'};LNAME={'ru':'русская','be':'белорусская','be-tarask':'белорусская (тарашкевица)'}
def surn(p):
    n=p.get('ru') or ''
    n=n.split(',')[0] if ',' in n else n.split(' ')[-1]
    return n[:max(4,len(n)-2)].lower()
SE=json.load(open('search.json')) if os.path.exists('search.json') else {}  # поиск в Wikidata по имени из названия улицы (search.py)
def honq(n):  # QID людей, на которых ссылается фраза «названа ў гонар» в статье об улице
    h=VL['hon'].get(VL['st2art'].get(n)) or {}
    return {VL['qid'].get(l) for l in h.get('links',[])}-{None}
TYW='улица переулок проезд площадь проспект тракт бульвар тупик'.split()
for s in S.values():
    src=[]; n=1; dup=False  # n — сколько независимых свидетельств связи
    art=VL['st2art'].get(s['n']); st=LS.get(s['n'])
    if s.get('a')==2: src.append(['Статья об улице, белорусская Википедия',None])
    elif s.get('a')==1:
        # честная подпись: откуда на самом деле взята связь улицы, добавленной вручную (added.json, manual.json)
        core=[w for w in s['n'].split() if w.lower() not in TYW and not re.match(r'^\d',w) and w not in ('Маршала','Генерала','Академика','Курсанта','Лейтенанта','Батьки','Архитектора')]
        if s['p'] in [x[0] for x in SE.get(s['n'],[])]:
            src.append(['Wikidata: человек найден поиском по '+('имени и фамилии из названия улицы' if len(core)>1 else 'слову из названия улицы'),'https://www.wikidata.org/wiki/'+s['p']])
            n=1 if len(core)>1 else 0  # имя и фамилия в официальном названии — уже свидетельство; одна фамилия — нет
        elif art and (s['p'] in honq(s['n']) or st=='ok_text'):
            src.append(['Статья об улице, белорусская Википедия','https://be.wikipedia.org/wiki/'+up.quote(art.replace(' ','_'))]); dup=True
        elif len(core)>1: src.append(['Имя и фамилия в названии улицы; человек выбран вручную',None])
        else: src.append(['Связь добавлена вручную по фамилии в названии улицы',None]); n=0
    else: src.append(['OpenStreetMap: тег name:etymology:wikidata','https://www.openstreetmap.org/'])
    if art and (st in ('ok','ok_text') or s['n'] in FIX.get('confirm',[])) and s.get('a')!=2 and not dup:
        src.append(['Статья об улице, белорусская Википедия','https://be.wikipedia.org/wiki/'+up.quote(art.replace(' ','_'))]); n+=1
    hits=PH.get(s['p'],[])
    sn=re.sub(r'[ёе]','е',surn(P[s['p']]) if s['p'] in P else '')
    mh=[h for h in hits if 'минск' in h[1].lower() or 'мінск' in h[1].lower()]
    if mh:  # ссылка на ту статью о человеке, где найдено упоминание (sitelinks.json — из Wikidata)
        lang,site=next(((h[0],SITE[h[0]]) for h in mh if SL.get(s['p'],{}).get(SITE[h[0]])),(None,None))
        if lang: src.append(['Статья о человеке, '+LNAME[lang]+' Википедия, упоминает улицу в Минске','https://'+lang+'.wikipedia.org/wiki/'+up.quote(SL[s['p']][site].replace(' ','_'))])
        else: src.append(['Статья о человеке упоминает улицу в Минске',None])
        n+=1
    if s.get('a')==2 and art: src[0][1]='https://be.wikipedia.org/wiki/'+up.quote(art.replace(' ','_'))
    for x in SRC2.get(s['n'],[]):  # второе подтверждение, найденное вручную (src2.json): цитата проверена по ссылке
        if x[1] not in [y[1] for y in src]: src.append(list(x)); n+=1
    s['v']=2 if n>=2 else 1
    if s['n'] in FIX.get('src',{}):
        src=[list(x) for x in FIX['src'][s['n']]]
        src+=[list(x) for x in SRC2.get(s['n'],[]) if x[1] not in [y[1] for y in src]]
        s['v']=2 if len(src)>=2 else 1
    if s['n'] in FIX['doubt']: s['v']=0; s['dn']=FIX['doubt'][s['n']]
    s['src']=src
    if s['n'] in EXTRA['p2']: s['p2']=EXTRA['p2'][s['n']]
for q,f in FIX.get('name',{}).items():
    if q in P: P[q]['ru']=f['ru']  # исправленное имя, причина — в fixes.json
for q,f in FIX['years'].items():
    if q in P:
        for k in ('b','x'):
            if k in f: P[q]['birth' if k=='b' else 'death']=f[k]
used=set(s['p'] for s in S.values())|set(s['p2'] for s in S.values() if s.get('p2'))
people={}
for q in used:
    p=P[q]
    if p.get('manual'):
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
# ---------- дополнительные сведения (fetch_more.py): районы, длина, прежние названия, другие улицы, места, описания ----------
def kname(n): return ' '.join(sorted(n.lower().replace('ё','е').replace('e','е').split()))
BEA=json.load(open('be_all.json')) if os.path.exists('be_all.json') else []
BE={kname(o['ru']):o for o in BEA}
RAION={'Савецкі':'Советский','Цэнтральны':'Центральный','Першамайскі':'Первомайский','Партызанскі':'Партизанский','Заводскі':'Заводской','Ленінскі':'Ленинский','Кастрычніцкі':'Октябрьский','Маскоўскі':'Московский','Фрунзенскі':'Фрунзенский'}
def raion(t):
    r=[RAION[w] for w in re.findall(r'[А-ЯЁІЎа-яёіў]+',t) if w in RAION]
    return ', '.join(dict.fromkeys(r)) or None
def km(ws):
    # длина по линиям OSM; вторая проезжая часть рядом (ближе 40 м) не считается — у широких улиц каждое направление нарисовано отдельно
    U=4.0; C=40/U; seen=set(); tot=0
    near=lambda x,y:any((int(x//C)+a,int(y//C)+b) in seen for a in(-1,0,1) for b in(-1,0,1)) and any(math.hypot(x-px,y-py)<C for a in(-1,0,1) for b in(-1,0,1) for px,py in seen_pts.get((int(x//C)+a,int(y//C)+b),()))
    seen_pts={}
    for w in sorted(ws,key=lambda w:-sum(math.hypot(w[i]-w[i-2],w[i+1]-w[i-1]) for i in range(2,len(w),2))):
        add=[]
        for i in range(2,len(w),2):
            x0,y0,x1,y1=w[i-2],w[i-1],w[i],w[i+1];L=math.hypot(x1-x0,y1-y0);n=max(1,int(L/(10/U)))
            for k in range(n):
                t=(k+.5)/n;x,y=x0+(x1-x0)*t,y0+(y1-y0)*t
                if not near(x,y): tot+=L/n
                add.append((x,y))
        for x,y in add:
            c=(int(x//C),int(y//C));seen.add(c);seen_pts.setdefault(c,[]).append((x,y))
    return round(tot*U/1000,1)
# район по карте: по границам районов Минска из OSM (raion.json, fetch_raion.py); точки через каждые ~40 м вдоль линий улицы
RB=25;DIS=[]
for e in (json.load(open('raion.json'))['elements'] if os.path.exists('raion.json') else []):
    idx=collections.defaultdict(list)
    for m in e['members']:
        if m['type']=='way' and m.get('role') in ('outer','inner') and m.get('geometry'):
            g=[((p['lon']-lon0)*kx/4,(latmax-p['lat'])*ky/4) for p in m['geometry']]
            for (x1,y1),(x2,y2) in zip(g,g[1:]):
                for b in range(int(min(y1,y2)//RB),int(max(y1,y2)//RB)+1): idx[b].append((x1,y1,x2,y2))
    DIS.append((e['tags']['name:ru'].replace(' район',''),idx))
def rwhere(x,y):
    for n,idx in DIS:
        c=False
        for x1,y1,x2,y2 in idx.get(int(y//RB),()):
            if (y1>y)!=(y2>y) and x<x1+(y-y1)*(x2-x1)/(y2-y1): c=not c
        if c: return n
def rmap(ws):
    # районы, где лежит не меньше 15% длины улицы (или 5%, но не меньше 300 м); первым — где её больше всего
    L=collections.Counter()
    for w in ws:
        for i in range(2,len(w),2):
            x0,y0,x1,y1=w[i-2],w[i-1],w[i],w[i+1];l=math.hypot(x1-x0,y1-y0);n=max(1,int(l/10))
            for k in range(n):
                t=(k+.5)/n;r=rwhere(x0+(x1-x0)*t,y0+(y1-y0)*t)
                if r: L[r]+=l/n
    tot=sum(L.values())
    if not tot:
        r=rwhere(ws[0][0],ws[0][1]);return r
    return ', '.join(k for k,v in L.most_common() if v/tot>=.15 or (v/tot>=.05 and v*4>=300)) or None
def wlen(t):
    # длина из статьи, только если там одно число: «1,25 км», «каля 650 м»
    t=(t or '').replace('\xa0',' ')
    m=re.fullmatch(r'(?:каля |больш за |звыш )?(\d[\d ]*(?:,\d+)?)\s*(км|м)\.?',t.strip())
    if not m: return None
    v=float(m.group(1).replace(' ','').replace(',','.'));return round(v if m.group(2)=='км' else v/1000,2)
def beinfo(s,o):
    if not o or 'first' not in o: return
    s['art']='https://be.wikipedia.org/wiki/'+up.quote(o['be'].replace(' ','_'))
    L=wlen(o.get('len'))
    if L: s['kw']=L
    r=raion(o.get('raion',''))
    if r: s['ra']=r
    if o.get('old') and o['old'] not in ('-','—'): s['old']=o['old'][:160]
    if o.get('years'): s['yrs']=o['years'][:4]
for s in S.values():
    s['km']=km(s['w'])
    beinfo(s,BE.get(kname(s['n'])))
    r=rmap(s['w'])
    if r: s['ra']=r  # район по карте вместо района из статьи: у всех улиц, по нынешним границам
# остальные именованные улицы: группа определяется автоматически, по названию и первой фразе статьи
G=[('unk',r'(^|\s)('+'|'.join(map(re.escape,FIX.get('unknown',[])))+r')$'),
 ('ev',r'\d|^(Победы|Свободы|Мира|Независимости|Дружбы|Освобождения|Парижской Коммуны|Объединенных наций|Газеты \w+)$|^(Октябрьск|Первомайск|Революцион|Комсомольск|Пионерск|Коммунистическ|Советск|Социалистическ|Интернациональн|Красноармейск|Гвардейск|Партизанск|Юбилейн|Краснозв|Краснодонск|Каховск|Волочаевск|Бородинск|Авроровск|Рабкоровск|Профсоюзн|Колхозн|Коллективн|Кооперативн|Народн|Передов|Прогрессивн|Новаторск|Авангардн|Товарищеск|Славн)'),
 ('ppl',r'(ов|ев|ей|цев|ников|телей|истов|ёров|еров)$|^(Героев|Воинов|Космонавтов|Декабристов|Челюскинцев|Основателей|Натуралистов)'),
 ('work',r'^(Авто|Машин|Трактор|Вело|Металл|Монтаж|Программ|Связ|Железнодорож|Путей|Путепровод|Паровоз|Фабрич|Промышлен|Индустри|Инженер|Инструмент|Геолог|Топограф|Полиграф|Мелиоратив|Теплич|Парник|Пожар|Почтов|Телеграф|Библиотеч|Школьн|Студенч|Университет|Вузов|Ученическ|Академическ|Навуков|Больнич|Амбулатор|Водопровод|Водозабор|Нефтян|Энергетич|Экскаватор|Радиатор|Подшипник|Силикат|Стекольн|Бетонн|Обойн|Кузнеч|Шорн|Слесарн|Извозн|Авиац|Аэродром|Аэрофлот|Пилот|Парашют|Планёр|Взлётн|Танков|Артиллер|Сапёр|Зенитн|Стрелков|Казармен|Войсков|Броневой|Земледель|Землемер|Огородниц|Тиражн|Магнитн|Колле[кт]тор|Канатн|Трубн|Литератур|Музыкальн|Физкультур|Спортивн|Стадион|Клубн|Торгов|Молочн|Мельнич|Станцион|Вокзальн|Привокзальн|Дачн|Усадебн|Поселков|Оранжерейн|Ботаническ|Лесопарков|Парков)'),
 ('nat',r'^(Абрикос|Вишн|Яблон|Рябин|Сирен|Липов|Ольхов|Соснов|Берёз|Каштан|Жасмин|Васильк|Вереск|Ромаш|Виноград|Вербн|Грибн|Луговая|Луговой|Полев|Озёрн|Приозёрн|Речн|Родник|Ключев|Подлесн|Садов|Солнеч|Звёздн|Весен|Летн|Осен|Зимн|Снежн|Тих|Ясн|Светл|Радужн|Янтарн|Изумрудн|Агатов|Золот|Багрян|Красив|Тенист|Привабн|Приветлив|Утульн|Соловьин|Песочн|Болотн|Горн|Нагорн|Подгорн|Высок|Широк|Прям|Крайн|Встречн|Тупиков|Дальн|Короткий|Круглый|Малая|Малый|Новая|Верхн|Наклонн|Переходн|Северн|Южн|Восточн|Западн|Центральн|Кольцев|Окружн|Тракторн|Урожайн|Каменногорск|Курганн|Запрудн|Заречн)'),
 ('place',r'.')]
def group(core):
    for g,r in G:
        if re.search(r,core): return g
TY='улица переулок проезд площадь проспект тракт бульвар тупик набережная спуск'.split()
# в OSM МКАД разбит на участки «МКАД, N-й километр» — это одна дорога, а не 56 улиц
mk=[n for n in O if re.match(r'^МКАД,',n)]
if mk:
    w=[x for n in mk for x in O.pop(n)['w']]
    O['МКАД']={'n':'МКАД','nb':'МКАД','w':O.get('МКАД',{}).get('w',[])+w}
other=[]
for n,o in sorted(O.items()):
    if any(n==s['n'] for s in S.values()): continue  # кусок именной улицы, отнесённый к другому человеку
    core=' '.join(w for w in n.split() if w.lower() not in TY and not re.match(r'^\d+-[йяе]$',w))
    o['g']=group(core) or 'place';o['km']=km(o['w'])
    beinfo(o,BE.get(kname(n)))
    r=rmap(o['w'])
    if r: o['ra']=r
    b=BE.get(kname(n))
    if b and b.get('first'): o['f']=b['first'][:300]
    other.append(o)
# люди: связь с Минском, координаты места рождения, описания из Википедии, локальные портреты
WM=json.load(open('wd_more.json')) if os.path.exists('wd_more.json') else {'rel':{},'places':{}}
PL=WM['places']
inm=lambda x:x=='Q2280' or 'Q2280' in PL.get(x,{}).get('in',[]) or bool(re.search(r'\bМинск\b',PL.get(x,{}).get('n') or ''))  # «Минский район», «Минский уезд» — не сам город
DX=json.load(open('desc_extra.json')) if os.path.exists('desc_extra.json') else {}
IMGDIR=os.path.join(os.path.dirname(os.path.abspath(OUT)),'img')
for q,p in people.items():
    r=WM['rel'].get(q,{})
    mk=[k for k,pp in (('b','P19'),('d','P20'),('r','P551'),('u','P119')) if any(inm(x) for x in r.get(pp,[]))]
    if mk: p['mk']=mk
    b=next(iter(r.get('P19',[])),None)
    if b and PL.get(b,{}).get('ll'): p['ll']=PL[b]['ll']
    if not p['d'] and q in DX:
        t=DX[q][1].split('\n')[0]
        while re.search(r'\([^()]*\)',t): t=re.sub(r'\s*\([^()]*\)','',t)  # даты и варианты имени в скобках
        m=re.search(r'\s[—–]\s(.+?)(?:\.\s+[А-ЯЁ]|\.?$)',t)
        if m and len(m.group(1))>8:
            d=m.group(1).strip();p['d']=d if len(d)<=200 else d[:200].rsplit(' ',1)[0].rstrip(',;')+'…';p['ds']=1
            if q in P and not P[q].get('manual'): p['c']=cat(dict(P[q],desc=(P[q].get('desc') or '')+' '+d))  # профессий в Wikidata нет — категория и по описанию из статьи
    if q in FIX.get('desc',{}): p['d']=FIX['desc'][q]['d']; p.pop('ds',None)  # исправленное описание, причина — в fixes.json
    if q in FIX.get('cat',{}): p['c']=FIX['cat'][q]['c']
    if q in FIX.get('place',{}):  # место рождения: P19 в Wikidata указывает на страну или учреждение
        f=FIX['place'][q]
        for k in ('bp','bc','ll'):
            if k in f:
                if f[k] is None: p.pop(k,None)
                else: p[k]=f[k]
    if q in FIX.get('noimg',{}): p.pop('i',None)  # на файле не портрет: надгробие, памятник издали, проект памятника
    if p.get('i') and os.path.exists(os.path.join(IMGDIR,q+'.jpg')): p['im']=1
# сведения для текстов страницы
meta={'osm':json.load(open('ways.json'))['osm3s']['timestamp_osm_base'][:10],
 'osm2':json.load(open('ways_extra.json'))['osm3s']['timestamp_osm_base'][:10] if os.path.exists('ways_extra.json') else None,
 'drop':[[n,FIX.get('drop_why',{}).get(n,'')] for n,q in FIX['drop']],
 'yfix':sum(1 for v in FIX['years'].values() if 'yn' not in v),'yapx':sum(1 for v in FIX['years'].values() if 'yn' in v),
 'unknown':FIX.get('unknown',[]),'district':FIX.get('minsk_district',[]),'missing':FIX.get('missing_osm',[]),'total':1336,'raion':json.load(open('raion.json'))['osm3s']['timestamp_osm_base'][:10] if os.path.exists('raion.json') else None}
streets=sorted(S.values(),key=lambda s:s['n'])
json.dump({'bnd':bnd,'bg':bg,'streets':streets,'people':people,'other':other,'meta':meta},open(OUT,'w'),ensure_ascii=False,separators=(',',':'))
print('other streets',len(other),collections.Counter(o['g'] for o in other))
print(len(bg),len(streets),len(people))
print(collections.Counter(p['c'] for p in people.values()))
print(collections.Counter(p['g'] for p in people.values()))
for c in ['rev','pol','sci','art','oth']:
    print(c, '; '.join(p['ru'] for p in people.values() if p['c']==c))
