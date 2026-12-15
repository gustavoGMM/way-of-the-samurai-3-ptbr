import sys, hashlib, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src', 'wos3_adotado'))
import wos3_bra as B, wos3_sx as S
SRC=os.environ.get('WOS3_US_BRA', 'US.bra')
import os
size=os.path.getsize(SRC)
with open(SRC,'rb') as f:
    head,end,ents=B.read_toc(f,size)
    print('arquivos no .bra:',len(ents))
    ext=collections.Counter(os.path.splitext(e.name)[1].lower() for e in ents)
    print('extensoes:',ext.most_common(15))
    # ida-e-volta .bra: reempacotar sem trocar nada e comparar conteudo descomprimido
    sx=[e for e in ents if e.name.lower().endswith('.sx')]
    print('scripts .sx:',len(sx))
    ok=bad=err=0; badnames=[]
    for e in sx:
        b=B.read_file(f,e)
        try:
            toks=S.parse(b)
            out=S.build(b,toks,toks)
            if out==b: ok+=1
            else: bad+=1; badnames.append(e.name)
        except Exception as ex:
            err+=1; badnames.append(e.name+' ERR '+str(ex)[:60])
    print('sx ida-e-volta identica:',ok,'| diferente:',bad,'| erro:',err)
    print(badnames[:10])
