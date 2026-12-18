"""Fetch portraits (Wikidata P18) and birthplaces (P19 -> place label, P17 country) for people in data.json.
Writes img.json {QID: Commons filename} and birth.json {QID: [place ru, country QID, country ru]}.
Run from build/raw: python3 ../fetch_img.py ../../data.json"""
import json,sys,time,urllib.request
UA={'User-Agent':'minsk-streets-map/1.0 (educational project)'}
def ents(ids,props):
    R={}
    for i in range(0,len(ids),50):
        url='https://www.wikidata.org/w/api.php?action=wbgetentities&format=json&languages=ru|be&props='+props+'&ids='+'|'.join(ids[i:i+50])
        for t in range(4):
            try: R.update(json.load(urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=60))['entities']);break
            except Exception as e: print('retry',e); time.sleep(3)
        time.sleep(.3)
    return R
def val(e,p):
    c=sorted(e.get('claims',{}).get(p,[]),key=lambda x:x.get('rank')!='preferred')
    for x in c:
        v=x['mainsnak'].get('datavalue',{}).get('value')
        if v: return v['id'] if isinstance(v,dict) else v
def lab(e): return (e.get('labels',{}).get('ru') or e.get('labels',{}).get('be') or {}).get('value')
P=json.load(open(sys.argv[1]))['people']
qs=sorted(q for q in P if q.startswith('Q'))
E=ents(qs,'claims')
img={q:val(e,'P18') for q,e in E.items() if val(e,'P18')}
bp={q:val(e,'P19') for q,e in E.items() if val(e,'P19')}
PL=ents(sorted(set(bp.values())),'labels|claims')
cs=sorted(set(c for c in (val(e,'P17') for e in PL.values()) if c))
C=ents(cs,'labels')
birth={q:[lab(PL[p]),val(PL[p],'P17'),lab(C.get(val(PL[p],'P17')) or {})] for q,p in bp.items() if p in PL}
json.dump(img,open('img.json','w'),ensure_ascii=False,indent=0,sort_keys=True)
json.dump(birth,open('birth.json','w'),ensure_ascii=False,indent=0,sort_keys=True)
print(len(img),'portraits,',len(birth),'birthplaces of',len(qs))
