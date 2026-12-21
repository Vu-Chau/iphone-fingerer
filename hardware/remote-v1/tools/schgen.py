import json,sys,uuid,copy,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from sexp import parse,dump,find,q,uq
LIB=os.environ['LOCALAPPDATA'].replace('\\', '/') + '/Programs/KiCad/10.0/share/kicad/symbols'
spec=json.load(open(sys.argv[1])); out=sys.argv[2]
cache={}
def libfile(lib):
    if lib not in cache:
        path=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..',lib+'.kicad_sym') if lib=='remote-v1' else f'{LIB}/{lib}.kicad_sym'
        cache[lib]=parse(open(path,encoding='utf-8').read())
    return cache[lib]
def getsym(lib,name):
    t=libfile(lib)
    for s in find(t,'symbol'):
        if uq(s[1])==name: return s
    raise KeyError(lib+':'+name)
def resolve(lib,name):
    s=copy.deepcopy(getsym(lib,name))
    ext=find(s,'extends')
    if ext:
        par=resolve(lib,uq(ext[0][1]))
        pname=uq(par[1])
        props={uq(p[1]):p for p in find(s,'property')}
        new=[q(name)]
        for e in par[1:]:
            if isinstance(e,list) and e[0]=='property' and uq(e[1]) in props:
                new.append(props.pop(uq(e[1])))
            elif isinstance(e,list) and e[0]=='symbol':
                e=copy.deepcopy(e); e[1]=q(uq(e[1]).replace(pname,name,1)); new.append(e)
            elif isinstance(e,list) or e!=par[1]:
                new.append(e)
        new=[e for e in new]
        for p in props.values(): new.insert(len([x for x in new if not isinstance(x,list) or x[0]!='symbol'])-0,p)
        s=['symbol']+new
    return s
def pins(sym):
    res=[]
    for u in find(sym,'symbol'):
        nm=uq(u[1]); unit,style=nm.rsplit('_',2)[-2:]
        if style not in ('1','0') or unit not in ('0','1'): continue
        for p in find(u,'pin'):
            at=find(p,'at')[0]; num=uq(find(p,'number')[0][1])
            res.append(dict(num=num,x=float(at[1]),y=float(at[2]),a=int(float(at[3])) if len(at)>3 else 0,
                            hide=any(e=='hide' or (isinstance(e,list) and e[0]=='hide' and e[1]=='yes') for e in p)))
    return res
def prop(sym,key):
    for p in find(sym,'property'):
        if uq(p[1])==key: return uq(p[2])
    return ''
U=lambda: str(uuid.uuid4())
root=U()
pinnet={}
for n,ps in spec['nets'].items():
    for p in ps: pinnet[p]=n
libs={}; body=[]
G=2.54
def snap(v): return round(v/1.27)*1.27
blocks=[]
for p in spec['parts']:
    if p.get('block','main') not in blocks: blocks.append(p.get('block','main'))
COLX={'usb':35,'charger':95,'power':145,'mcu':195,'mcusup':270,'ui':320,'touch':375,'flags':375}
colx={b:COLX.get(b,40+i*60) for i,b in enumerate(blocks)}; coly={b:30.0 for b in blocks}
def eff(hide=False,just=None):
    e=['effects',['font',['size','1.27','1.27']]]
    if just: e.append(['justify']+just)
    if hide: e.append(['hide','yes'])
    return e
def f(v): return ('%.2f'%v).rstrip('0').rstrip('.')
# power flags
flags=spec.get('pwrflags',[])
items=list(spec['parts'])+[dict(ref=f'#FLG0{i+1}',symbol='power:PWR_FLAG',comment='PWR_FLAG',block='flags',flagnet=n) for i,n in enumerate(flags)]
if flags and 'flags' not in blocks:
    blocks.append('flags'); colx['flags']=COLX['flags']; coly['flags']=None
for p in items:
    lib,name=p['symbol'].split(':')
    key=p['symbol']
    if key not in libs:
        s=resolve(lib,name); s=copy.deepcopy(s); s[1]=q(key); libs[key]=s
    s=libs[key]; ps=pins(s)
    if p['block']=='flags' and coly['flags'] is None: coly['flags']=coly['touch']+10
    ys=[-pp['y'] for pp in ps] or [0]; xs=[pp['x'] for pp in ps] or [0]
    h=max(ys)-min(ys); b=p['block']
    X=snap(colx[b]-0); Y=snap(coly[b]-min(ys)+5)
    coly[b]=Y+max(ys)+12.7
    fp=p.get('footprint') or prop(s,'Footprint')
    inst=['symbol',['lib_id',q(key)],['at',f(X),f(Y),'0'],['unit','1'],['exclude_from_sim','no'],['in_bom','no' if p['ref'].startswith('#') else 'yes'],['on_board','no' if p['ref'].startswith('#') else 'yes'],['dnp','no'],['uuid',q(U())],
          ['property','"Reference"',q(p['ref']),['at',f(X+3),f(Y-3),'0'],eff(hide=p['ref'].startswith('#'),just=['left'])],
          ['property','"Value"',q(p['comment']),['at',f(X+3),f(Y-0.5),'0'],eff(just=['left'])],
          ['property','"Footprint"',q(fp),['at',f(X),f(Y),'0'],eff(hide=True)],
          ['property','"Datasheet"',q(prop(s,'Datasheet')),['at',f(X),f(Y),'0'],eff(hide=True)],
          ['property','"Description"',q(prop(s,'Description')),['at',f(X),f(Y),'0'],eff(hide=True)]]
    for pp in ps: inst.append(['pin',q(pp['num']),['uuid',q(U())]])
    inst.append(['instances',['project',q(spec.get('project','remote-v1')),['path',q('/'+root),['reference',q(p['ref'])],['unit','1']]]])
    body.append(inst)
    done=set()
    for pp in ps:
        px=X+pp['x']; py=Y-pp['y']
        k=(round(px,2),round(py,2))
        net=p.get('flagnet') or pinnet.get(p['ref']+'.'+pp['num'])
        if k in done: continue
        if net is None:
            if pp['hide'] or p['ref'].startswith('#'): continue
            body.append(['no_connect',['at',f(px),f(py)],['uuid',q(U())]]); continue
        done.add(k)
        a=pp['a']; d={0:(-1,0),180:(1,0),90:(0,1),270:(0,-1)}[a]
        ex=px+d[0]*2.54; ey=py+d[1]*2.54
        body.append(['wire',['pts',['xy',f(px),f(py)],['xy',f(ex),f(ey)]],['stroke',['width','0'],['type','default']],['uuid',q(U())]])
        ang={(-1,0):'180',(1,0):'0',(0,1):'270',(0,-1):'90'}[d]
        just={'0':['left','bottom'],'180':['right','bottom'],'90':['left','bottom'],'270':['right','bottom']}[ang]
        body.append(['label',q(net),['at',f(ex),f(ey),ang],eff(just=just),['uuid',q(U())]])
doc=['kicad_sch',['version','20250114'],['generator','"claude_schgen"'],['generator_version','"10.0"'],['uuid',q(root)],['paper','"A3"'],
     ['title_block',['title',q(spec.get('title',''))],['rev',q(spec.get('revision',''))],['comment','1',q('Drawn by '+spec.get('drawnBy',''))]],
     ['lib_symbols']+list(libs.values())]+body+[['sheet_instances',['path','"/"',['page','"1"']]],['embedded_fonts','no']]
open(out,'w',encoding='utf-8',newline='\n').write(dump(doc)+'\n')
print('wrote',out,len(items),'symbols')
