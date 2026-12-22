"""Sanity checks for data.json and the walks in index.html.
Run from the project folder: python3 build/check.py   (exit code 1 if anything is wrong)"""
import json,os,re,sys
D=json.load(open('data.json'));P=D['people'];S=D['streets'];bad=[]
def err(m): bad.append(m)
names=[s['n'] for s in S]
if len(set(names))!=len(names): err('повторяются названия улиц')
for s in S:
    if s['p'] not in P: err(f"{s['n']}: нет человека {s['p']}")
    if s.get('p2') and s['p2'] not in P: err(f"{s['n']}: нет второго человека {s['p2']}")
    if not s['w'] or any(len(w)<4 or len(w)%2 for w in s['w']): err(f"{s['n']}: пустая или битая геометрия")
    if s.get('v') not in (0,1,2): err(f"{s['n']}: статус проверки {s.get('v')}")
    if not s.get('src'): err(f"{s['n']}: нет источников")
used={s['p'] for s in S}|{s['p2'] for s in S if s.get('p2')}
for k in set(P)-used: err(f'{k}: человек без улицы')
for k,p in P.items():
    b,x=p.get('b'),p.get('x')
    if b is not None and not -1000<b<=2026: err(f"{p['ru']}: год рождения {b}")
    if x is not None and not -1000<x<=2026: err(f"{p['ru']}: год смерти {x}")
    if b is not None and x is not None and not 0<=x-b<=110: err(f"{p['ru']}: прожил {x-b} лет")
    if p.get('c') not in ('lit','war','rev','sci','art','pol','oth'): err(f"{p['ru']}: категория {p.get('c')}")
    if p.get('g') not in ('m','f','?'): err(f"{p['ru']}: пол {p.get('g')}")
    if p.get('im') and not os.path.exists(f'img/{k}.jpg'): err(f"{p['ru']}: нет файла img/{k}.jpg")
    if p.get('ll') and not (-90<=p['ll'][0]<=90 and -180<=p['ll'][1]<=180): err(f"{p['ru']}: координаты {p['ll']}")
for o in D.get('other',[]):
    if not o['w']: err(f"{o['n']}: пустая геометрия")
# прогулки: все люди из WALKS должны быть в данных, иначе прогулка тихо станет короче
html=open('index.html').read()
for t,ks in re.findall(r"\{t:'([^']+)',i:'[^']*',k:\[([^\]]*)\]\}",html):
    for k in re.findall(r"'([^']+)'",ks):
        if k not in P: err(f'прогулка «{t}»: нет человека {k}')
if not re.search(r"\{t:'",html): err('в index.html не найден список прогулок WALKS')
print('\n'.join(bad) if bad else f'OK: {len(S)} улиц, {len(P)} записей о людях, {len(D.get("other",[]))} других улиц')
sys.exit(1 if bad else 0)
