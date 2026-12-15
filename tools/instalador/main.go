package main

import (
	"crypto/rand"
	_ "embed"
	"encoding/hex"
	"encoding/json"
	"flag"
	"fmt"
	"net"
	"net/http"
	"os"
	"os/exec"
	"runtime"
	"strings"
	"sync"
	"time"
)

//go:embed ui.html
var uiHTML string

type estadoUI struct {
	mu      sync.Mutex
	pct     float64
	msg     string
	ocupado bool
	fim     bool
	erro    string
	ultimo  time.Time
	visto   bool
}

func (s *estadoUI) set(f float64, m string) {
	s.mu.Lock()
	s.pct, s.msg = f, m
	s.mu.Unlock()
}

func main() {
	pasta := flag.String("pasta", "", "pasta do jogo (opcional)")
	acao := flag.String("acao", "", "instalar | restaurar | estado (modo texto, sem janela)")
	semNav := flag.Bool("sem-navegador", false, "não abrir o navegador")
	flag.Parse()

	p, err := carregaPatch()
	if err != nil {
		fatal(err.Error())
	}
	if *acao != "" {
		modoTexto(*acao, *pasta, p)
		return
	}
	servidor(*pasta, p, *semNav)
}

func fatal(m string) {
	fmt.Fprintln(os.Stderr, "ERRO:", m)
	os.Exit(1)
}

func modoTexto(acao, pasta string, p *Patch) {
	if pasta == "" {
		c := AcharJogo()
		if len(c) == 0 {
			fatal("jogo não encontrado; use --pasta")
		}
		pasta = c[0]
	}
	prog := func(f float64, m string) { fmt.Printf("[%3.0f%%] %s\n", f*100, m) }
	var err error
	switch acao {
	case "instalar":
		err = Instalar(pasta, p, prog)
	case "restaurar":
		err = Restaurar(pasta, p, prog)
	case "estado":
		var es []EstadoArq
		es, err = Estado(pasta, p)
		for _, e := range es {
			fmt.Printf("%-24s %-12s backup=%v %s\n", e.Nome, e.Estado, e.Backup, e.Detalhe)
		}
	default:
		fatal("ação desconhecida")
	}
	if err != nil {
		fatal(err.Error())
	}
}

func abreNavegador(url string) {
	switch runtime.GOOS {
	case "windows":
		exec.Command("rundll32", "url.dll,FileProtocolHandler", url).Start()
	case "darwin":
		exec.Command("open", url).Start()
	default:
		exec.Command("xdg-open", url).Start()
	}
}

func servidor(pastaArg string, p *Patch, semNav bool) {
	tb := make([]byte, 12)
	rand.Read(tb)
	token := hex.EncodeToString(tb)
	ln, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		fatal(err.Error())
	}
	st := &estadoUI{ultimo: time.Now()}
	mux := http.NewServeMux()
	base := "/" + token

	resp := func(w http.ResponseWriter, v any) {
		w.Header().Set("Content-Type", "application/json; charset=utf-8")
		w.Header().Set("Cache-Control", "no-store")
		json.NewEncoder(w).Encode(v)
	}
	mux.HandleFunc(base+"/", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		w.Header().Set("Cache-Control", "no-store")
		fmt.Fprint(w, strings.ReplaceAll(strings.ReplaceAll(uiHTML, "__BASE__", base), "__VERSAO__", VersaoTexto))
	})
	mux.HandleFunc(base+"/api/estado", func(w http.ResponseWriter, r *http.Request) {
		pasta := r.URL.Query().Get("pasta")
		out := map[string]any{"versao": VersaoTexto}
		cand := []string{}
		if pasta == "" {
			pasta = pastaArg
		}
		if pasta == "" {
			cand = AcharJogo()
			if len(cand) > 0 {
				pasta = cand[0]
			}
		}
		out["candidatos"] = cand
		out["pasta"] = pasta
		if pasta != "" {
			es, err := Estado(pasta, p)
			if err != nil {
				out["aviso"] = err.Error()
			} else {
				out["arquivos"] = es
			}
		}
		resp(w, out)
	})
	acaoH := func(f func(string, *Patch, Progresso) error) http.HandlerFunc {
		return func(w http.ResponseWriter, r *http.Request) {
			var body struct {
				Pasta string `json:"pasta"`
			}
			json.NewDecoder(r.Body).Decode(&body)
			st.mu.Lock()
			if st.ocupado {
				st.mu.Unlock()
				resp(w, map[string]any{"ok": false, "erro": "já há uma operação em andamento"})
				return
			}
			st.ocupado, st.fim, st.erro, st.pct, st.msg = true, false, "", 0, "Começando..."
			st.mu.Unlock()
			go func() {
				err := f(body.Pasta, p, st.set)
				st.mu.Lock()
				st.ocupado, st.fim = false, true
				if err != nil {
					st.erro = err.Error()
				}
				st.mu.Unlock()
			}()
			resp(w, map[string]any{"ok": true})
		}
	}
	mux.HandleFunc(base+"/api/instalar", acaoH(Instalar))
	mux.HandleFunc(base+"/api/restaurar", acaoH(Restaurar))
	mux.HandleFunc(base+"/api/progresso", func(w http.ResponseWriter, r *http.Request) {
		st.mu.Lock()
		st.ultimo, st.visto = time.Now(), true
		v := map[string]any{"pct": st.pct, "msg": st.msg, "ocupado": st.ocupado, "fim": st.fim, "erro": st.erro}
		st.mu.Unlock()
		resp(w, v)
	})
	mux.HandleFunc(base+"/api/sair", func(w http.ResponseWriter, r *http.Request) {
		resp(w, map[string]any{"ok": true})
		go func() { time.Sleep(200 * time.Millisecond); os.Exit(0) }()
	})

	url := fmt.Sprintf("http://%s%s/", ln.Addr().String(), base)
	fmt.Println("Abra no navegador:", url)
	if !semNav {
		abreNavegador(url)
	}
	// encerra sozinho se a página for fechada (sem sinal por 30 s e sem operação em curso)
	go func() {
		for {
			time.Sleep(3 * time.Second)
			st.mu.Lock()
			sai := st.visto && !st.ocupado && time.Since(st.ultimo) > 30*time.Second
			st.mu.Unlock()
			if sai {
				os.Exit(0)
			}
		}
	}()
	http.Serve(ln, mux)
}
