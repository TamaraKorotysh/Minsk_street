import json,re
D=json.load(open('/Users/pulwar/Movies/Проекты/Улицы Минска/minsk-streets/data.json'));P=D['people']
Y=json.load(open('verify_years.json'));W,I=Y['W'],Y['intro']
def best(lst):
    pr=[x for x in lst if x[1]=='preferred'] or lst
    return sorted(set(x[0] for x in pr)), sorted(set(x[0] for x in lst))
def wiki_years(t):
    m=re.search(r'\(([^()]*(?:\([^()]*\)[^()]*)*)\)',t[:600])
    if not m: return None,None
    s=m.group(1)
    if not re.search(r'\d{3,4}',s): return None,None
    parts=re.split(r'\s[—–-]\s',s,maxsplit=1)
    f=lambda x:[int(y) for y in re.findall(r'(?<!\d)(\d{3,4})(?!\d)',re.sub(r'\[[^\]]*\]','',x))]
    b=f(parts[0]); x=f(parts[1]) if len(parts)>1 else []
    return (b[0] if b else None),(x[0] if x else None)
rep={}
for q,p in P.items():
    if not q.startswith('Q'): continue
    w=W.get(q,{}); bb,ba=best(w.get('b',[])); xb,xa=best(w.get('x',[]))
    rb,rx=wiki_years(I.get(q,''))
    issues=[]
    if len(bb)>1: issues.append(f'WD рождение: {bb}')
    if len(xb)>1: issues.append(f'WD смерть: {xb}')
    if rb and p['b'] and rb!=p['b']: issues.append(f'рождение у нас {p["b"]}, ruwiki {rb}')
    if rx and p['x'] and rx!=p['x']: issues.append(f'смерть у нас {p["x"]}, ruwiki {rx}')
    if p['x'] is None and rx: issues.append(f'нет года смерти, ruwiki {rx}')
    status='ok2' if (rb and rb==p['b']) else ('ok1' if p['b'] else 'none')
    rep[q]={'issues':issues,'rb':rb,'rx':rx,'st':status,'wdb':bb,'wdx':xb}
json.dump(rep,open('years_report.json','w'),ensure_ascii=False)
import collections
print(collections.Counter(r['st'] for r in rep.values()), sum(1 for r in rep.values() if r['issues']))
for q,r in rep.items():
    if r['issues']: print(P[q]['ru'],'|',P[q]['b'],P[q]['x'],'|',r['issues'])
