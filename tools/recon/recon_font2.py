import sys, os, struct, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src', 'wos3_adotado'))
import wos3_bra as B
SRC=os.environ.get('WOS3_US_BRA', 'US.bra'); size=os.path.getsize(SRC)
with open(SRC,'rb') as f:
    _,_,ents=B.read_toc(f,size)
    fe=[e for e in ents if '\\font\\' in e.name.lower() or 'font' in os.path.basename(e.name).lower()]
    print('entradas relacionadas a fonte:'); 
    for e in fe: print('  %-50s descomp=%d'%(e.name,e.ds))
    db=[e for e in ents if e.name.lower().endswith('fontdatabase.l')][0]
    d=B.read_file(f,db)
    print('\nheader (8 bytes):',d[:8].hex(' '))
    for ch in 'AaéçãÃ':
        for i in range((len(d)-8)//8):
            r=d[8+8*i:16+8*i]
            if struct.unpack('<H',r[:2])[0]==ord(ch):
                print('glifo %r U+%04X -> registro %s | u16s=%s'%(ch,ord(ch),r.hex(' '),struct.unpack('<4H',r))); break
        else: print('glifo %r ausente'%ch)
    # quantos glifos nao-latinos (CJK/kana) existem => candidatos a "slots" reaproveitaveis
    codes=[struct.unpack('<H',d[8+8*i:10+8*i])[0] for i in range((len(d)-8)//8)]
    cjk=sum(1 for c in codes if c>=0x3000); lat=sum(1 for c in codes if c<0x0250)
    print('\nglifos latinos (<U+0250):',lat,'| >=U+3000 (kana/kanji/etc):',cjk)
    # arquivos '.l' do dir de fonte e ocorrencias de outras extensoes dentro de Font
    print('\nextensoes de tudo que fica sob US\\Font:',collections.Counter(os.path.splitext(e.name)[1] for e in ents if e.name.lower().startswith('us\\font')))
    # top-level dirs do US.bra
    print('diretorios (2 niveis):',collections.Counter('\\'.join(e.name.split('\\')[:2]) for e in ents).most_common(12))
