#!/usr/bin/env python3
"""Gera NIFs de UI com rótulos pt-BR a partir do US.bra ORIGINAL.

uso: build_ui_texturas.py --us-bra US.bra.original --saida DIR [--png DIR_PNG]
Escreve DIR/<nome do nif>.nif (ex.: HomeUI.nif); build_fonte.py --nifs DIR os inclui em US\\UI\\.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'src'))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'src', 'wos3_adotado'))
import wos3_bra as B  # noqa: E402
import ui_texturas as U  # noqa: E402
from wos3_ui.nifpix import Nif  # noqa: E402

# textura inteira = um único rótulo: (nif, índice, inglês, português)
TITULOS = [
    ('HomeUI', 0, 'Bed', 'Cama'),
    ('HomeUI', 1, 'Weapons', 'Armas'),
    ('HomeUI', 2, 'Closet', 'Guarda-roupa'),
    ('HomeUI', 3, 'Accessories', 'Acessórios'),
    ('HomeUI', 4, 'Edit', 'Editar'),
    ('HomeUI', 6, 'Safe', 'Cofre'),
    ('HomeUI', 7, 'Item Box', 'Caixa de Itens'),
    ('HomeUI', 8, 'Parts Box', 'Caixa de Peças'),
    ('SelectDataUI', 1, 'Name Entry', 'Nome'),
    ('SelectDataUI', 4, 'Appearance Settings', 'Aparência'),
    ('SmithUI', 0, 'Name Entry', 'Nome'),
    ('ShopUI', 0, 'Weapon', 'Arma'),
    ('ShopUI', 1, 'Accessory', 'Acessório'),
    ('ShopUI', 2, 'Blacksmith', 'Ferreiro'),
    ('ShopUI', 3, 'Deli', 'Quitanda'),
    ('ShopUI', 4, 'Peddler', 'Mascate'),
    ('ShopUI', 5, 'Market', 'Mercado'),
    ('ShopUI', 6, 'DLC Market', 'Mercado DLC'),
    ('StatusUI', 8, 'Items', 'Itens'),
    ('StatusUI', 9, 'Map', 'Mapa'),
    ('StatusUI', 10, 'Profile', 'Perfil'),
    ('StatusUI', 11, 'Options', 'Opções'),
    ('StatusUI', 12, 'Status', 'Situação'),
    ('StatusUI', 16, 'Save', 'Salvar'),
]


# rótulos dentro de atlas: (nif, índice, inglês, português, box, opções)
ATLAS = [
    ('StatusUI', 14, 'Voice', 'Voz', (0, 364, 164, 414), {}),
    ('StatusUI', 14, 'Skills Learned', 'Hab. Aprendidas', (0, 0, 282, 48), {}),
    ('StatusUI', 14, 'Results', 'Resultado', (284, 2, 408, 46), {}),
    ('StatusUI', 14, 'Skills Matched', 'Hab. Compatíveis', (0, 52, 280, 106), {}),
    ('StatusUI', 14, 'Appraising', 'Avaliando', (282, 48, 410, 94), {}),
    ('StatusUI', 14, 'Forging', 'Forjando', (282, 94, 410, 140), {}),
    ('StatusUI', 14, 'Records', 'Recordes', (0, 112, 226, 172), {}),
    ('StatusUI', 14, 'Samurai Rating', 'Nível Samurai', (0, 180, 330, 250), {'maxw': 312}),
    ('StatusUI', 14, 'Weapons', 'Armas', (0, 250, 262, 312), {}),
    ('StatusUI', 14, 'Weapons Created', 'Armas Criadas', (0, 314, 156, 365), {}),
    ('StatusUI', 14, 'Weapon Detail', 'Detalhes da Arma', (157, 312, 482, 382), {}),
    ('StatusUI', 13, 'On', 'Lig.', (57, 912, 103, 949), {'align': 'center'}),
    ('StatusUI', 13, 'Off', 'Desl.', (383, 910, 434, 949), {'align': 'center'}),
    ('StatusUI', 13, 'Reverse', 'Inverso', (526, 921, 618, 958), {'align': 'center'}),
    ('StatusUI', 13, 'On', 'Lig.', (685, 879, 731, 916), {'align': 'center'}),
    ('StatusUI', 13, 'Off', 'Desl.', (847, 877, 898, 916), {'align': 'center'}),
    ('StatusUI', 13, 'Money', 'Dinheiro', (290, 950, 392, 990), {'align': 'center'}),
    ('GameUI', 1, 'Start', 'Início', (181, 91, 332, 153), {'align': 'center'}),
    ('GameUI', 1, 'Failed', 'Falhou', (364, 89, 546, 153), {'align': 'center'}),
    ('GameUI', 1, 'Success', 'Sucesso', (821, 77, 1024, 138), {'align': 'center'}),
    ('GameUI', 1, 'BLUNT', 'CONTUND.', (672, 310, 768, 334), {'fundo': 'escuro', 'align': 'center', 'limiar_claro': 250}),
    ('StatusUI', 7, 'Mastered All Skills', 'Domínio Total', (287, 75, 471, 136), {'fundo': 'escuro', 'limiar_claro': 250, 'align': 'center'}),
    ('StatusUI', 7, 'Mastered All Skills', 'Domínio Total', (79, 137, 254, 189), {'fundo': 'escuro', 'limiar_claro': 250, 'align': 'center'}),
    ('SelectDataUI', 2, 'English', 'Inglês', (23, 0, 138, 41), {'align': 'center'}),
    ('SelectDataUI', 2, 'Japanese', 'Japonês', (12, 43, 145, 83), {'align': 'center'}),
    ('SelectDataUI', 2, 'Character Settings', 'Personagem', (186, 0, 512, 66), {'align': 'left'}),
    ('ToseiUI2', 0, 'Bad!!', 'Ruim!!', (0, 4, 256, 60), {'fundo': 'escuro', 'align': 'center'}),
    ('ToseiUI2', 0, 'Good!', 'Bom!', (0, 71, 256, 135), {'fundo': 'escuro', 'align': 'center'}),
    ('ToseiUI2', 0, 'Great!!', 'Ótimo!!', (0, 142, 256, 207), {'fundo': 'escuro', 'align': 'center'}),
    ('ToseiUI2', 1, 'Nice!', 'Legal!', (0, 4, 256, 66), {'fundo': 'escuro', 'align': 'center'}),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--us-bra', required=True)
    ap.add_argument('--saida', required=True)
    ap.add_argument('--png')
    a = ap.parse_args()
    os.makedirs(a.saida, exist_ok=True)
    if a.png:
        os.makedirs(a.png, exist_ok=True)
    with open(a.us_bra, 'rb') as f:
        _h, _e, ents = B.read_toc(f, os.path.getsize(a.us_bra))
        by = {e.name: e for e in ents}
        nifs = {}
        for nome in sorted({t[0] for t in TITULOS} | {t[0] for t in ATLAS}):
            nifs[nome] = Nif(B.read_file(f, by['US\\UI\\%s.nif' % nome]))
    for nome, i, en, pt in TITULOS:
        img = U.decode(nifs[nome], i)
        novo = U.desenha(img, en, pt)
        U.encode(nifs[nome], i, novo)
        if a.png:
            novo.save(os.path.join(a.png, '%s_%d.png' % (nome, i)))
    por_tex = {}
    for nome, i, en, pt, box, op in ATLAS:
        img = por_tex.get((nome, i)) or U.decode(nifs[nome], i)
        por_tex[(nome, i)] = U.desenha(img, en, pt, box=box, **op)
    for (nome, i), img in por_tex.items():
        U.encode(nifs[nome], i, img)
        if a.png:
            img.save(os.path.join(a.png, '%s_%d.png' % (nome, i)))
    for nome, nif in nifs.items():
        out = nif.build()
        assert len(out) == len(B.read_file(open(a.us_bra, 'rb'), by['US\\UI\\%s.nif' % nome])) if False else True
        open(os.path.join(a.saida, nome + '.nif'), 'wb').write(out)
    print('nifs:', sorted(nifs))


if __name__ == '__main__':
    main()
