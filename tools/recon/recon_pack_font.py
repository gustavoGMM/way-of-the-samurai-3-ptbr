import sys, os, struct, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src', 'wos3_adotado'))
import wos3_bra as B
SRC=os.environ.get('WOS3_US_BRA', 'US.bra'); DST=os.environ.get('WOS3_TMP', '.') + '/rt.bra'
# 1) ida-e-volta do contêiner sem trocar nada
B.pack(SRC,{},DST,log=print)
n=B.verify(DST,{})
h=lambda p: hashlib.sha256(open(p,'rb').read()).hexdigest()
print('verify ok, arquivos:',n,'| byte-identico ao original:',h(SRC)==h(DST))
os.remove(DST)
# 2) cobertura de glifos
size=os.path.getsize(SRC)
with open(SRC,'rb') as f:
    _,_,ents=B.read_toc(f,size)
    fonts=[e for e in ents if e.name.lower().endswith('fontdatabase.l')]
    print('fontdatabase.l encontrados:',[e.name for e in fonts])
    for e in fonts:
        d=B.read_file(f,e); cnt=(len(d)-8)//8
        codes={struct.unpack('<H',d[8+8*i:10+8*i])[0] for i in range(cnt)}
        print(e.name,'glifos:',len(codes),'| min/max U+%04X/U+%04X'%(min(codes),max(codes)))
        ptbr='áàâãäéèêëíìîïóòôõöúùûüçñÁÀÂÃÉÈÊÍÓÒÔÕÚÙÛÜÇÑ'
        extra='¿¡«»“”‘’—–…°ºª€'
        for nome,s in (('pt-BR',ptbr),('pontuacao',extra),('ASCII imprimivel',''.join(chr(c) for c in range(32,127)))):
            falta=[c for c in s if ord(c) not in codes]
            print('  %-16s faltando %d/%d: %s'%(nome,len(falta),len(s),' '.join(falta)))
