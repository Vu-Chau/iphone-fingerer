import re
TOK=re.compile(r'\s*(\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+)')
def parse(s):
    pos=0; stack=[[]]
    for m in TOK.finditer(s):
        t=m.group(1)
        if t=='(':
            stack.append([])
        elif t==')':
            x=stack.pop(); stack[-1].append(x)
        else:
            stack[-1].append(t)
    return stack[0][0]
def dump(x,ind=0):
    if not isinstance(x,list): return x
    if all(not isinstance(e,list) for e in x):
        return '('+' '.join(x)+')'
    out='('+' '.join(e for e in x if not isinstance(e,list) and x.index(e)==0) if False else '('
    head=[]; rest=[]
    for e in x:
        (rest if isinstance(e,list) or rest else head).append(e)
    s='('+' '.join(head)
    for e in rest:
        s+='\n'+'\t'*(ind+1)+(dump(e,ind+1) if isinstance(e,list) else e)
    return s+'\n'+'\t'*ind+')'
def q(s): return '"'+s.replace('\\','\\\\').replace('"','\\"')+'"'
def uq(s): return s[1:-1] if s.startswith('"') else s
def find(x,key): return [e for e in x if isinstance(e,list) and e and e[0]==key]
