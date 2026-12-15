#!/usr/bin/env python3
"""Traduz in-place as strings em inglês (UTF-16LE) do WayOfTheSamurai3.exe.

Cada string nova tem de caber no espaço da original (preenche com NUL). As variantes FR/DE ficam
intactas (o jogo escolhe pelo Language do .ini; 0 = inglês). Recusa-se a rodar se o SHA-256 do
exe de entrada não for o conhecido. Não toca em nenhum outro byte.
"""
import hashlib
import sys

SHA = 'f16d96e61e53bad5df5ec38e18ae415c80a0b054a0041c8b17a8c1fdfb23b28e'
T = [
    ('Quit To Desktop', 'Sair do Jogo'),
    ('Are you sure you want to quit?', 'Deseja realmente sair?'),
    ('Select Controller', 'Escolher Controle'),
    ('Remap Controls', 'Mapear Teclas'),
    ('Reset Mapping', 'Redefinir'),
    ('Are you sure you want to reset\nall actions to default values?', 'Redefinir todas as ações\npara o padrão?'),
    ('Select Resolution', 'Resolução'),
    ('Display Mode', 'Modo de Tela'),
    ('Windowed', 'Janela'),
    ('Borderless', 'Sem Bordas'),
    ('Full Screen', 'Tela Cheia'),
    ('Are you sure you want to keep this resolution?', 'Manter esta resolução?'),
    ('Are you sure you want to keep this option?', 'Manter esta opção?'),
    ('Load Game', 'Carregar'),
    ('Save Game', 'Salvar'),
    ('No Data Present', 'Sem Dados'),
    ('Language', 'Idioma'),
    ('Confirm', 'Aceitar'),
    ('Discard unsaved data.\nExit the game?', 'Descartar dados.\nSair do jogo?'),
    ('Controller %d', 'Controle %d'),
    ('Move Up', 'Avançar'), ('Move Down', 'Recuar'), ('Move Left', 'Esquerda'), ('Move Right', 'Direita'),
    ('Camera Up', 'Câm. Cima'), ('Camera Down', 'Câm. Baixo'), ('Camera Left', 'Câm. Esq.'),
    ('Camera Right', 'Câm. Dir.'), ('Strong Attack', 'Atq. Forte'), ('Weak Attack', 'Atq. Fraco'),
    ('Jump', 'Pulo'), ('Reverse Blade', 'Virar Lâmina'), ('Draw Weapon', 'Sacar Arma'),
    ('Guard', 'Bloq.'), ('Apologize', 'Desculpar'), ('Change Target', 'Trocar Alvo'),
    ('Map Shortcut', 'Atalho Mapa'), ('Walk Toggle', 'Alt. Andar'),
    ('Press the key / button / axis\nyou wish to assign to this action\nor Right Mouse Button to cancel.',
     'Pressione tecla/botão/eixo\nque quer atribuir a esta ação\nou botão direito p/ cancelar.'),
    ('Date', 'Data'),
    ('Left', 'Esq.'), ('Right', 'Dir.'),
    ('Senior Producer', 'Produtor Sênior'), ('Lead Programmer', 'Líder de Prog.'),
    ('Development Manager', 'Gerente de Desenv.'), ('Head Of Development', 'Chefe de Desenvolv.'),
    ('Ghostlight Ltd Conversion Team', 'Equipe de Conversão Ghostlight'),
    ('Community Manager and QA', 'Comunidade e QA'),
]

# Correção de crash (não é tradução): a tela de nome valida cada letra do nome padrão contra a
# tabela de caracteres do 5º slot do teclado (VA 0x4717d7: mov ecx,[edx+0x7c]). Com o teclado
# em inglês só 2 páginas são carregadas e esse slot fica com ponteiro nulo -> violação de acesso
# ao clicar em Nome. Tratar a tabela como vazia (xor ecx,ecx) faz cada letra cair em "não achada".
CODIGO = [  # (offset no arquivo, bytes originais, bytes novos)
    (0x717d7 - 0x1000 + 0x400, bytes.fromhex('8b4a7c'), bytes.fromhex('31c990')),
    # 2) Teclado de nomes: com o teclado em inglês só 2 das 5+ páginas são carregadas e as demais
    #    ficam com lixo (alocação sem zerar) -> ao desenhar uma página não carregada lê ponteiro nulo
    #    (VA 0x470bb0), às vezes. No fim do ramo "não-3" de 0x471130 (VA 0x47119b) salta para uma
    #    caverna no fim de .text (VA 0x859490) que zera owner+0x48..0x908 e executa os pops/ret originais.
    (0x47119b - 0x401000 + 0x400, bytes.fromhex('5f5e5d5bc20400'), bytes.fromhex('e9f0823e009090')),
    (0x859490 - 0x401000 + 0x400, bytes(len(bytes.fromhex('8b4e048d794893b92e020000f3ab935f5e5d5bc20400'))), bytes.fromhex('8b4e048d794893b92e020000f3ab935f5e5d5bc20400')),
]


# strings coladas a outros dados (sem NUL duplo antes); confirmadas à mão em 2026-12-15
SEM_NUL_ANTES = {'Controller %d', 'Lead Programmer'}


def achar(d, texto):
    """Posições (alinhadas, string inteira entre NULs duplos) onde a string UTF-16 aparece exata."""
    b = texto.encode('utf-16le')
    achados, i = [], d.find(b)
    while i != -1:
        ok_ini = i % 2 == 0 and d[i - 2:i] == b'\0\0'
        ok_fim = d[i + len(b):i + len(b) + 2] == b'\0\0'
        if (ok_ini or (texto in SEM_NUL_ANTES and i % 2 == 0)) and ok_fim:
            achados.append(i)
        i = d.find(b, i + 1)
    return achados


def main(entrada, saida):
    d = bytearray(open(entrada, 'rb').read())
    if hashlib.sha256(d).hexdigest() != SHA:
        sys.exit('exe desconhecido (SHA-256 não confere)')
    feitos = 0
    for en, pt in T:
        pos = achar(bytes(d), en)
        if not pos:
            print('não achado:', repr(en))
            continue
        assert len(pt) <= len(en), (en, pt)
        for p in pos:
            novo = pt.encode('utf-16le') + b'\0\0' * 0
            d[p:p + 2 * len(en)] = novo + b'\0' * (2 * len(en) - len(novo))
            feitos += 1
    for off, velho, novo in CODIGO:
        assert bytes(d[off:off + len(velho)]) == velho, hex(off)
        d[off:off + len(novo)] = novo
    open(saida, 'wb').write(d)
    print('substituições:', feitos, '| tamanho', len(d))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
