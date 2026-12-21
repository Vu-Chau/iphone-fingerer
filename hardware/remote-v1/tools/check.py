import json,sys
sys.path.insert(0,'.')
from sexp import parse,find,uq
spec=json.load(open(sys.argv[1]))
t=parse(open('net.net',encoding='utf-8').read())
nets=find(t,'nets')[0]
got={}
for n in find(nets,'net'):
    name=uq(find(n,'name')[0][1]).lstrip('/')
    got[name]={uq(find(nd,'ref')[0][1])+'.'+uq(find(nd,'pin')[0][1]) for nd in find(n,'node')}
bad=0
for n,ps in spec['nets'].items():
    g=got.get(n,set()); miss=set(ps)-g; extra=g-set(ps)
    if miss or (extra and n!='GND'): bad+=1; print('NET',n,'missing',sorted(miss),'extra',sorted(extra))
pinmap={p:n for n,ps in got.items() for p in ps}
print('nets bad',bad,'of',len(spec['nets']))
e=json.load(open('erc.json'))
vs=[v for sh in e['sheets'] for v in sh['violations']]
from collections import Counter
print(Counter((v['severity'],v['type']) for v in vs))
for v in vs:
    if v['type'] in ('power_pin_not_driven','pin_not_driven','multiple_net_names'): print(v['type'],[i['description'] for i in v['items']])
nc=[i['description'] for v in vs if v['type']=='pin_not_connected' for i in v['items']]
print('unconnected sample',nc[:8])
