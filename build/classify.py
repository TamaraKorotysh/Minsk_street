import json,collections,re
D=json.load(open('/Users/pulwar/Library/Application Support/Claude/scratch-workspaces/b24dfe54-33d6-4d70-9a32-14aa1c0a67bd/8c92eab0-18b4-47a6-b840-75467b17c3e9/scratch-2026-12-18-5d09f4/minsk-streets/data.json'))
V=json.load(open('verify_links.json'));P=D['people']
def sur(n):
    if not n: return None
    n=re.sub(r',.*','',n) if ',' in n else n.split(' ')[-1]
    return n[:max(4,len(n)-2)].lower()
st=collections.Counter();res={}
for s in D['streets']:
    a=V['st2art'].get(s['n']); p=P[s['p']]
    if not a: r='no_article'
    else:
        h=V['hon'].get(a)
        if not h or (not h['links'] and len(h['txt'].strip(' |'))<3): r='no_info'
        else:
            qs=[V['qid'].get(l) for l in h['links']]
            sb=sur(p.get('be'))
            if s['p'] in qs or s['p'].startswith('M:'): r='ok'
            elif sb and sb in h['txt'].lower(): r='ok_text'
            else: r='check'
    res[s['n']]=r; st[r]+=1
print(st)
json.dump(res,open('link_status.json','w'),ensure_ascii=False)
for s in D['streets']:
    if res[s['n']]=='check':
        a=V['st2art'][s['n']];h=V['hon'][a]
        print('*',s['n'],'| ours:',P[s['p']]['ru'],'| be:',h['links'][:2],'|',re.sub(r'<ref.*','',h['txt'])[:160].replace('\n',' '))
