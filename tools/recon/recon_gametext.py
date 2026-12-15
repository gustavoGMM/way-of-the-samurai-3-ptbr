import sys, os, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src', 'wos3_adotado'))
import wos3_bra as B
SRC=os.environ.get('WOS3_US_BRA', 'US.bra'); size=os.path.getsize(SRC)
alvo=('us\\gametext','us\\npcname','us\\item','us\\skill','us\\weapon','us\\accessory','us\\ui')
with open(SRC,'rb') as f:
    _,_,ents=B.read_toc(f,size)
    for e in ents:
        n=e.name.lower()
        if n.startswith(alvo):
            d=B.read_file(f,e)
            # procura por trechos UTF-16LE legiveis (>=4 letras ASCII seguidas)
            runs=re.findall(rb'(?:[\x20-\x7e]\x00){6,}',d)
            amostra=[r.decode('utf-16le')[:32] for r in runs[:3]]
            print('%-34s %9d bytes | %4d trechos UTF-16 | %s'%(e.name,len(d),len(runs),amostra))
