package main

// Núcleo do instalador: lê o patch embutido (ADR-006) e aplica sobre os arquivos do jogo
// do próprio usuário, com backup .original, verificação por SHA-256 e restauração.

import (
	"bufio"
	"bytes"
	"compress/bzip2"
	"compress/flate"
	"crypto/sha256"
	_ "embed"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"sort"
	"time"
)

//go:embed patch.bin.bz2
var patchBz2 []byte

const (
	VersaoTexto   = "BETA 1.0"
	ManifestoNome = "ptbr_manifesto.json"
	sufBackup     = ".original"
	sufTemp       = ".ptbr_novo"
)

type EntPatch struct {
	Nome    string `json:"nome"`
	NovoSha string `json:"novo_sha"`
	Ds      int    `json:"ds"`
	Ops     int    `json:"ops"`
}

type ArqPatch struct {
	Nome     string     `json:"nome"`
	Tipo     string     `json:"tipo"`
	OrigSha  string     `json:"orig_sha"`
	NovoSha  string     `json:"novo_sha"`
	NovoTam  int64      `json:"novo_tam"`
	Ops      int        `json:"ops"`
	Entradas []EntPatch `json:"entradas"`
}

type Patch struct {
	Versao   string     `json:"versao"`
	Arquivos []ArqPatch `json:"arquivos"`
	ops      []byte
}

// Progresso recebe fração 0..1 e uma mensagem em português.
type Progresso func(f float64, msg string)

func carregaPatch() (*Patch, error) {
	raw, err := io.ReadAll(bzip2.NewReader(bytes.NewReader(patchBz2)))
	if err != nil {
		return nil, fmt.Errorf("patch embutido corrompido: %w", err)
	}
	if len(raw) < 12 || string(raw[:8]) != "WOS3PTBR" {
		return nil, errors.New("patch embutido inválido")
	}
	n := int(binary.LittleEndian.Uint32(raw[8:12]))
	if 12+n > len(raw) {
		return nil, errors.New("patch embutido truncado")
	}
	var p Patch
	if err := json.Unmarshal(raw[12:12+n], &p); err != nil {
		return nil, err
	}
	p.ops = raw[12+n:]
	return &p, nil
}

// aplicaOps reconstrói os dados a partir da fonte e do fluxo de ops a partir de pos.
func aplicaOps(src, stream []byte, pos int) ([]byte, error) {
	var out bytes.Buffer
	for {
		if pos >= len(stream) {
			return nil, errors.New("fluxo de ops truncado")
		}
		op := stream[pos]
		pos++
		switch op {
		case 0:
			if pos+8 > len(stream) {
				return nil, errors.New("op de cópia truncada")
			}
			off := int(binary.LittleEndian.Uint32(stream[pos:]))
			ln := int(binary.LittleEndian.Uint32(stream[pos+4:]))
			pos += 8
			if off < 0 || off+ln > len(src) {
				return nil, errors.New("cópia fora da fonte (arquivo diferente do esperado)")
			}
			out.Write(src[off : off+ln])
		case 1:
			if pos+4 > len(stream) {
				return nil, errors.New("op de inserção truncada")
			}
			ln := int(binary.LittleEndian.Uint32(stream[pos:]))
			pos += 4
			if pos+ln > len(stream) {
				return nil, errors.New("inserção truncada")
			}
			out.Write(stream[pos : pos+ln])
			pos += ln
		case 0xff:
			return out.Bytes(), nil
		default:
			return nil, fmt.Errorf("op desconhecida %d", op)
		}
	}
}

func shaBytes(b []byte) string {
	h := sha256.Sum256(b)
	return hex.EncodeToString(h[:])
}

func shaArquivo(path string) (string, error) {
	f, err := os.Open(path)
	if err != nil {
		return "", err
	}
	defer f.Close()
	h := sha256.New()
	if _, err := io.Copy(h, bufio.NewReaderSize(f, 1<<20)); err != nil {
		return "", err
	}
	return hex.EncodeToString(h.Sum(nil)), nil
}

func existe(p string) bool { _, err := os.Stat(p); return err == nil }

func copiaArquivo(src, dst string) error {
	in, err := os.Open(src)
	if err != nil {
		return err
	}
	defer in.Close()
	tmp := dst + sufTemp
	out, err := os.Create(tmp)
	if err != nil {
		return err
	}
	if _, err := io.Copy(out, bufio.NewReaderSize(in, 1<<20)); err != nil {
		out.Close()
		os.Remove(tmp)
		return err
	}
	if err := out.Close(); err != nil {
		os.Remove(tmp)
		return err
	}
	return os.Rename(tmp, dst)
}

// ---- estado -------------------------------------------------------------------------------

type EstadoArq struct {
	Nome    string `json:"nome"`
	Estado  string `json:"estado"` // original | traduzido | desconhecido | ausente
	Backup  bool   `json:"backup"`
	Detalhe string `json:"detalhe,omitempty"`
}

type Manifesto struct {
	Versao    string            `json:"versao"`
	Data      string            `json:"data"`
	Arquivos  map[string]string `json:"arquivos"` // nome -> sha256 do arquivo instalado
	Originais map[string]string `json:"originais"`
}

func lerManifesto(dir string) *Manifesto {
	b, err := os.ReadFile(filepath.Join(dir, ManifestoNome))
	if err != nil {
		return nil
	}
	var m Manifesto
	if json.Unmarshal(b, &m) != nil {
		return nil
	}
	return &m
}

// PastaValida confere se a pasta tem os arquivos do jogo.
func PastaValida(dir string) error {
	for _, n := range []string{"WayOfTheSamurai3.exe", "US.bra", "GL.bra"} {
		if !existe(filepath.Join(dir, n)) {
			return fmt.Errorf("não encontrei %s nesta pasta; ela não parece ser a pasta do Way of the Samurai 3", n)
		}
	}
	return nil
}

func Estado(dir string, p *Patch) ([]EstadoArq, error) {
	if err := PastaValida(dir); err != nil {
		return nil, err
	}
	man := lerManifesto(dir)
	var res []EstadoArq
	for _, a := range p.Arquivos {
		cur := filepath.Join(dir, a.Nome)
		e := EstadoArq{Nome: a.Nome, Backup: existe(cur + sufBackup)}
		sh, err := shaArquivo(cur)
		switch {
		case err != nil:
			e.Estado = "ausente"
		case sh == a.OrigSha:
			e.Estado = "original"
		case a.NovoSha != "" && sh == a.NovoSha:
			e.Estado = "traduzido"
		case man != nil && man.Arquivos[a.Nome] == sh:
			e.Estado = "traduzido"
		default:
			e.Estado = "desconhecido"
			if e.Backup {
				if bs, err := shaArquivo(cur + sufBackup); err == nil && bs == a.OrigSha {
					e.Detalhe = "há backup válido; dá para reinstalar"
				}
			}
		}
		res = append(res, e)
	}
	return res, nil
}

// fonteOriginal devolve o caminho do arquivo original (atual ou backup) para usar como fonte.
func fonteOriginal(dir string, a ArqPatch) (src string, precisaBackup bool, err error) {
	cur := filepath.Join(dir, a.Nome)
	sh, e := shaArquivo(cur)
	if e == nil && sh == a.OrigSha {
		bk := cur + sufBackup
		if existe(bk) {
			if bs, e2 := shaArquivo(bk); e2 == nil && bs == a.OrigSha {
				return cur, false, nil
			}
		}
		return cur, true, nil
	}
	bk := cur + sufBackup
	if existe(bk) {
		if bs, e2 := shaArquivo(bk); e2 == nil && bs == a.OrigSha {
			return bk, false, nil
		}
	}
	return "", false, fmt.Errorf("%s não é a versão Steam esperada do jogo (e não há backup original válido). Nada foi alterado", a.Nome)
}

// ---- .bra ---------------------------------------------------------------------------------

type entBra struct {
	nome                    []byte
	a, b                    uint32
	cs, ds                  uint32
	fl                      uint16
	off                     uint32
	novoCs, novoDs, novoOff uint32
}

func leTOC(f *os.File, size int64) (head []byte, endOff uint32, ents []*entBra, err error) {
	head = make([]byte, 16)
	if _, err = f.ReadAt(head, 0); err != nil {
		return
	}
	if string(head[:4]) != "PDA\x00" {
		err = errors.New("não é um arquivo .bra")
		return
	}
	endOff = binary.LittleEndian.Uint32(head[8:12])
	if int64(endOff) > size {
		err = errors.New(".bra inválido")
		return
	}
	toc := make([]byte, size-int64(endOff))
	if _, err = f.ReadAt(toc, int64(endOff)); err != nil {
		return
	}
	pos := 0
	for pos+24 <= len(toc) {
		e := &entBra{}
		e.a = binary.LittleEndian.Uint32(toc[pos:])
		e.b = binary.LittleEndian.Uint32(toc[pos+4:])
		e.cs = binary.LittleEndian.Uint32(toc[pos+8:])
		e.ds = binary.LittleEndian.Uint32(toc[pos+12:])
		nl := int(binary.LittleEndian.Uint16(toc[pos+16:]))
		e.fl = binary.LittleEndian.Uint16(toc[pos+18:])
		e.off = binary.LittleEndian.Uint32(toc[pos+20:])
		if pos+24+nl > len(toc) {
			break
		}
		e.nome = append([]byte(nil), toc[pos+24:pos+24+nl]...)
		ents = append(ents, e)
		pos += 24 + nl
	}
	return
}

func leBloco(f *os.File, e *entBra) ([]byte, error) {
	buf := make([]byte, 16+int(e.cs))
	if _, err := f.ReadAt(buf, int64(e.off)); err != nil {
		return nil, err
	}
	ds := binary.LittleEndian.Uint32(buf[0:])
	cs := binary.LittleEndian.Uint32(buf[4:])
	if ds != e.ds || cs != e.cs || binary.LittleEndian.Uint32(buf[12:]) != 6 {
		return nil, fmt.Errorf("cabeçalho de bloco não confere: %s", e.nome)
	}
	data, err := io.ReadAll(flate.NewReader(bytes.NewReader(buf[16:])))
	if err != nil {
		return nil, err
	}
	if uint32(len(data)) != ds {
		return nil, fmt.Errorf("tamanho descomprimido diferente: %s", e.nome)
	}
	return data, nil
}

func constroiBra(src, dst string, a ArqPatch, ops []byte, prog func(float64)) error {
	f, err := os.Open(src)
	if err != nil {
		return err
	}
	defer f.Close()
	st, _ := f.Stat()
	head, _, ents, err := leTOC(f, st.Size())
	if err != nil {
		return err
	}
	ordem := make([]*entBra, len(ents))
	copy(ordem, ents)
	sort.Slice(ordem, func(i, j int) bool { return ordem[i].off < ordem[j].off })
	pos := uint32(0x10)
	var total int64
	for _, e := range ordem {
		if e.off != pos {
			return fmt.Errorf("blocos não contíguos perto de %s", e.nome)
		}
		pos += 16 + e.cs
		total += int64(16 + e.cs)
	}
	alt := map[string]EntPatch{}
	for _, e := range a.Entradas {
		alt[e.Nome] = e
	}
	g, err := os.Create(dst)
	if err != nil {
		return err
	}
	w := bufio.NewWriterSize(g, 1<<20)
	w.Write(head)
	pos = 0x10
	var feito int64
	usados := 0
	for _, e := range ordem {
		if ep, ok := alt[string(e.nome)]; ok {
			orig, err := leBloco(f, e)
			if err != nil {
				g.Close()
				return err
			}
			novo, err := aplicaOps(orig, ops, ep.Ops)
			if err != nil {
				g.Close()
				return fmt.Errorf("%s: %w", e.nome, err)
			}
			if len(novo) != ep.Ds || shaBytes(novo) != ep.NovoSha {
				g.Close()
				return fmt.Errorf("conteúdo de %s não bate com o esperado (jogo diferente da versão Steam suportada?)", e.nome)
			}
			var cb bytes.Buffer
			fw, _ := flate.NewWriter(&cb, flate.BestCompression)
			fw.Write(novo)
			fw.Close()
			var h [16]byte
			binary.LittleEndian.PutUint32(h[0:], uint32(len(novo)))
			binary.LittleEndian.PutUint32(h[4:], uint32(cb.Len()))
			binary.LittleEndian.PutUint32(h[12:], 6)
			w.Write(h[:])
			w.Write(cb.Bytes())
			e.novoCs, e.novoDs, e.novoOff = uint32(cb.Len()), uint32(len(novo)), pos
			pos += 16 + uint32(cb.Len())
			usados++
		} else {
			sr := io.NewSectionReader(f, int64(e.off), int64(16+e.cs))
			if _, err := io.Copy(w, sr); err != nil {
				g.Close()
				return err
			}
			e.novoCs, e.novoDs, e.novoOff = e.cs, e.ds, pos
			pos += 16 + e.cs
		}
		feito += int64(16 + e.cs)
		if prog != nil {
			prog(float64(feito) / float64(total))
		}
	}
	if usados != len(alt) {
		g.Close()
		return fmt.Errorf("faltam entradas do patch no arquivo (%d de %d)", usados, len(alt))
	}
	newEnd := pos
	for _, e := range ents {
		var h [24]byte
		binary.LittleEndian.PutUint32(h[0:], e.a)
		binary.LittleEndian.PutUint32(h[4:], e.b)
		binary.LittleEndian.PutUint32(h[8:], e.novoCs)
		binary.LittleEndian.PutUint32(h[12:], e.novoDs)
		binary.LittleEndian.PutUint16(h[16:], uint16(len(e.nome)))
		binary.LittleEndian.PutUint16(h[18:], e.fl)
		binary.LittleEndian.PutUint32(h[20:], e.novoOff)
		w.Write(h[:])
		w.Write(e.nome)
	}
	if err := w.Flush(); err != nil {
		g.Close()
		return err
	}
	var le [4]byte
	binary.LittleEndian.PutUint32(le[:], newEnd)
	if _, err := g.WriteAt(le[:], 8); err != nil {
		g.Close()
		return err
	}
	return g.Close()
}

// verificaBra reabre o arquivo gerado e confere o SHA-256 de cada entrada alterada.
func verificaBra(dst string, a ArqPatch, totalEntradas int) error {
	f, err := os.Open(dst)
	if err != nil {
		return err
	}
	defer f.Close()
	st, _ := f.Stat()
	_, endOff, ents, err := leTOC(f, st.Size())
	if err != nil {
		return err
	}
	if len(ents) != totalEntradas {
		return errors.New("número de entradas mudou")
	}
	ordem := make([]*entBra, len(ents))
	copy(ordem, ents)
	sort.Slice(ordem, func(i, j int) bool { return ordem[i].off < ordem[j].off })
	pos := uint32(0x10)
	for _, e := range ordem {
		if e.off != pos {
			return errors.New("estrutura do arquivo gerado inválida")
		}
		pos += 16 + e.cs
	}
	if pos != endOff {
		return errors.New("tabela de arquivos fora do lugar")
	}
	alt := map[string]EntPatch{}
	for _, e := range a.Entradas {
		alt[e.Nome] = e
	}
	n := 0
	for _, e := range ents {
		if ep, ok := alt[string(e.nome)]; ok {
			d, err := leBloco(f, e)
			if err != nil {
				return err
			}
			if shaBytes(d) != ep.NovoSha {
				return fmt.Errorf("verificação falhou em %s", e.nome)
			}
			n++
		}
	}
	if n != len(alt) {
		return errors.New("entradas ausentes na verificação")
	}
	return nil
}

func contaEntradas(path string) (int, error) {
	f, err := os.Open(path)
	if err != nil {
		return 0, err
	}
	defer f.Close()
	st, _ := f.Stat()
	_, _, ents, err := leTOC(f, st.Size())
	return len(ents), err
}

// ---- instalar / restaurar -----------------------------------------------------------------

func Instalar(dir string, p *Patch, prog Progresso) error {
	if err := PastaValida(dir); err != nil {
		return err
	}
	// o exe fica travado enquanto o jogo roda
	if f, err := os.OpenFile(filepath.Join(dir, "WayOfTheSamurai3.exe"), os.O_RDWR, 0); err != nil {
		return errors.New("não consegui abrir o WayOfTheSamurai3.exe para escrita. Feche o jogo (e a Steam, se estiver iniciando) e tente de novo")
	} else {
		f.Close()
	}
	n := len(p.Arquivos)
	type plano struct {
		a      ArqPatch
		src    string
		backup bool
		tmp    string
	}
	var planos []plano
	prog(0.01, "Conferindo os arquivos do jogo...")
	for _, a := range p.Arquivos {
		src, bk, err := fonteOriginal(dir, a)
		if err != nil {
			return err
		}
		planos = append(planos, plano{a: a, src: src, backup: bk, tmp: filepath.Join(dir, a.Nome+sufTemp)})
	}
	limpa := func() {
		for _, pl := range planos {
			os.Remove(pl.tmp)
		}
	}
	// 1) backups
	prog(0.08, "Fazendo backup dos originais...")
	for _, pl := range planos {
		if pl.backup {
			if err := copiaArquivo(filepath.Join(dir, pl.a.Nome), filepath.Join(dir, pl.a.Nome)+sufBackup); err != nil {
				limpa()
				return fmt.Errorf("falha ao criar backup de %s: %w", pl.a.Nome, err)
			}
		}
	}
	// 2) construir e verificar (nada é trocado ainda)
	pesos := map[string]float64{"WayOfTheSamurai3.exe": 0.04, "GL.bra": 0.06, "US.bra": 0.60}
	base := 0.12
	for _, pl := range planos {
		a, w := pl.a, pesos[pl.a.Nome]
		prog(base, "Aplicando tradução em "+a.Nome+"...")
		if a.Tipo == "raw" {
			src, err := os.ReadFile(pl.src)
			if err != nil {
				limpa()
				return err
			}
			out, err := aplicaOps(src, p.ops, a.Ops)
			if err != nil {
				limpa()
				return fmt.Errorf("%s: %w", a.Nome, err)
			}
			if shaBytes(out) != a.NovoSha {
				limpa()
				return fmt.Errorf("resultado de %s não bate com o esperado", a.Nome)
			}
			if err := os.WriteFile(pl.tmp, out, 0o644); err != nil {
				limpa()
				return err
			}
		} else {
			b0 := base
			err := constroiBra(pl.src, pl.tmp, a, p.ops, func(f float64) { prog(b0+w*0.8*f, "Aplicando tradução em "+a.Nome+"...") })
			if err != nil {
				limpa()
				return err
			}
			tot, _ := contaEntradas(pl.src)
			prog(b0+w*0.8, "Verificando "+a.Nome+"...")
			if err := verificaBra(pl.tmp, a, tot); err != nil {
				limpa()
				return fmt.Errorf("verificação de %s: %w", a.Nome, err)
			}
		}
		base += w
	}
	// 3) trocar (com retorno em caso de falha)
	prog(0.90, "Instalando os arquivos...")
	var feitos []plano
	for _, pl := range planos {
		alvo := filepath.Join(dir, pl.a.Nome)
		if err := os.Rename(pl.tmp, alvo); err != nil {
			for _, d := range feitos { // desfaz
				copiaArquivo(filepath.Join(dir, d.a.Nome)+sufBackup, filepath.Join(dir, d.a.Nome))
			}
			limpa()
			return fmt.Errorf("não consegui substituir %s: %w (os arquivos originais foram mantidos)", pl.a.Nome, err)
		}
		feitos = append(feitos, pl)
	}
	// 4) manifesto
	prog(0.96, "Registrando a instalação...")
	man := Manifesto{Versao: p.Versao, Data: time.Now().Format(time.RFC3339), Arquivos: map[string]string{}, Originais: map[string]string{}}
	for _, a := range p.Arquivos {
		sh, _ := shaArquivo(filepath.Join(dir, a.Nome))
		man.Arquivos[a.Nome] = sh
		man.Originais[a.Nome] = a.OrigSha
	}
	mb, _ := json.MarshalIndent(man, "", "  ")
	os.WriteFile(filepath.Join(dir, ManifestoNome), mb, 0o644)
	_ = n
	prog(1, "Instalação concluída.")
	return nil
}

func Restaurar(dir string, p *Patch, prog Progresso) error {
	if err := PastaValida(dir); err != nil {
		return err
	}
	if f, err := os.OpenFile(filepath.Join(dir, "WayOfTheSamurai3.exe"), os.O_RDWR, 0); err != nil {
		return errors.New("não consegui abrir o WayOfTheSamurai3.exe para escrita. Feche o jogo e tente de novo")
	} else {
		f.Close()
	}
	for i, a := range p.Arquivos {
		cur := filepath.Join(dir, a.Nome)
		prog(float64(i)/float64(len(p.Arquivos)), "Restaurando "+a.Nome+"...")
		sh, _ := shaArquivo(cur)
		if sh == a.OrigSha {
			continue // já é o original
		}
		bk := cur + sufBackup
		if !existe(bk) {
			return fmt.Errorf("não há backup de %s (%s). Use \"Verificar arquivos\" da Steam para recuperar o original", a.Nome, filepath.Base(bk))
		}
		if bs, err := shaArquivo(bk); err != nil || bs != a.OrigSha {
			return fmt.Errorf("o backup de %s não é o original esperado; use \"Verificar arquivos\" da Steam", a.Nome)
		}
		if err := copiaArquivo(bk, cur); err != nil {
			return fmt.Errorf("falha ao restaurar %s: %w", a.Nome, err)
		}
	}
	os.Remove(filepath.Join(dir, ManifestoNome))
	prog(1, "Arquivos originais restaurados.")
	return nil
}
