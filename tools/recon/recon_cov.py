import sys, os, struct, collections, hashlib, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src', 'wos3_adotado'))
import wos3_bra as B, wos3_sx as S
SRC=os.environ.get('WOS3_US_BRA', 'US.bra')
size=os.path.getsize(SRC)
hist=collections.OrderedDict(); perfile=collections.Counter()
unk=collections.Counter(); unkfiles=[]
tot_text=0
with open(SRC,'rb') as f:
    head,end,ents=B.read_toc(f,size)
    for e in ents:
        if not e.name.lower().endswith('.sx'): continue
        b=B.read_file(f,e)
        try: toks=S.parse(b)
        except ValueError as ex:
            m=re.search(r'0x([0-9a-f]{2})',str(ex)); unk[m.group(1) if m else '?']+=1; unkfiles.append(e.name); continue
        cn=S.call_names(toks)
        for i,t in enumerate(toks):
            if t.op==0x22 and t.text.strip():
                k=cn.get(i,''); h=hist.setdefault(k,[0,set(),0]); h[0]+=1; h[2]+=len(t.text)
                if len(h[1])<2: h[1].add(t.text[:45].replace('\n','~n'))
                tot_text+=1
print('strings nao vazias nos 371 scripts legiveis:',tot_text)
print('opcodes desconhecidos (1o erro por arquivo):',dict(unk))
print('dirs dos scripts com erro:',collections.Counter(n.split('\\')[2] if n.count('\\')>2 else n for n in unkfiles).most_common(8))
print('\nFUNCAO | n | chars | exemplos')
for k,(n,ex,ch) in sorted(hist.items(), key=lambda kv:-kv[1][0])[:25]:
    mark='*' if k in S.FUNCOES_TEXTO else ' '
    print('%s %-26s %6d %8d  %s'%(mark,k,n,ch,' || '.join(sorted(ex))))
cov=sum(v[0] for k,v in hist.items() if k in S.FUNCOES_TEXTO)
print('\ncobertura do extrator atual (* = FUNCOES_TEXTO): %d de %d strings (%.1f%%)'%(cov,tot_text,100*cov/max(tot_text,1)))
