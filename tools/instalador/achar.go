package main

// Detecção do jogo na Steam: bibliotecas do libraryfolders.vdf, appmanifest e varredura dos discos.

import (
	"bufio"
	"os"
	"path/filepath"
	"regexp"
	"strings"
)

const nomePasta = "Way of the Samurai 3"
const appID = "427510"

var reCaminho = regexp.MustCompile(`"path"\s+"([^"]+)"`)
var reInstalDir = regexp.MustCompile(`"installdir"\s+"([^"]+)"`)

func raizesSteam() []string {
	var r []string
	for _, v := range []string{"ProgramFiles(x86)", "ProgramFiles", "ProgramW6432", "SystemDrive"} {
		if b := os.Getenv(v); b != "" {
			if v == "SystemDrive" {
				r = append(r, filepath.Join(b+string(filepath.Separator), "Steam"))
			} else {
				r = append(r, filepath.Join(b, "Steam"))
			}
		}
	}
	for c := 'C'; c <= 'Z'; c++ {
		d := string(c) + `:\`
		r = append(r, d+"Steam", d+`Program Files (x86)\Steam`, d+`Program Files\Steam`, d+"SteamLibrary", d+`Games\Steam`, d+`Games\SteamLibrary`)
	}
	return r
}

func bibliotecasDe(raiz string) []string {
	var libs []string
	f, err := os.Open(filepath.Join(raiz, "steamapps", "libraryfolders.vdf"))
	if err != nil {
		return nil
	}
	defer f.Close()
	sc := bufio.NewScanner(f)
	for sc.Scan() {
		if m := reCaminho.FindStringSubmatch(sc.Text()); m != nil {
			libs = append(libs, strings.ReplaceAll(m[1], `\\`, `\`))
		}
	}
	return libs
}

func pastaDoJogoEm(lib string) string {
	apps := filepath.Join(lib, "steamapps")
	nome := nomePasta
	if b, err := os.ReadFile(filepath.Join(apps, "appmanifest_"+appID+".acf")); err == nil {
		if m := reInstalDir.FindSubmatch(b); m != nil {
			nome = string(m[1])
		}
	}
	return filepath.Join(apps, "common", nome)
}

// AcharJogo devolve as pastas candidatas (sem repetição) que realmente contêm o jogo.
func AcharJogo() []string {
	vistos := map[string]bool{}
	var res []string
	tenta := func(lib string) {
		p := pastaDoJogoEm(lib)
		k := strings.ToLower(filepath.Clean(p))
		if vistos[k] {
			return
		}
		vistos[k] = true
		if PastaValida(p) == nil {
			res = append(res, p)
		}
	}
	for _, r := range raizesSteam() {
		if !existe(r) {
			continue
		}
		tenta(r)
		for _, l := range bibliotecasDe(r) {
			tenta(l)
		}
	}
	return res
}
