import sys, os, re, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src', 'wos3_adotado'))
import wos3_bra as B
SRC=os.environ.get('WOS3_US_BRA', 'US.bra'); size=os.path.getsize(SRC)
with open(SRC,'rb') as f:
    _,_,ents=B.read_toc(f,size)
    e=[x for x in ents if x.name.lower().endswith('fonttexture.nif')][0]
    d=B.read_file(f,e)
open(os.environ.get('WOS3_TMP', '.') + '/FontTexture.nif','wb').write(d)
print('tamanho',len(d)); print('cabecalho:',d[:60])
txt=re.findall(rb'[\x20-\x7e]{5,}',d[:4000]); print('strings no inicio:',[t.decode() for t in txt[:12]])
for sig,nome in ((b'DDS ','DDS'),(b'\x89PNG','PNG'),(b'BM','BMP?'),(b'TGA','TGA?')):
    i=d.find(sig); print(nome,'em',i)
i=d.find(b'DDS ')
if i>=0:
    h=d[i:i+128]; hh,wh=struct.unpack('<II',h[12:20]); fourcc=h[84:88]
    print('DDS altura x largura:',hh,'x',wh,'| fourcc:',fourcc,'| bits RGB:',struct.unpack('<I',h[88:92])[0])
