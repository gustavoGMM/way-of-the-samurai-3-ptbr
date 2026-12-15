# Checklist de segurança e integridade

- [ ] Nenhuma escrita na pasta de instalação do jogo sem aprovação explícita registrada.
- [ ] Todo build parte de cópia ou de backup verificado; nunca do arquivo já traduzido.
- [ ] Substituição de arquivo é atômica e só ocorre após verificação do novo arquivo.
- [ ] Manifesto SHA-256 dos originais afetados gerado; restauração testada.
- [ ] Nada vindo do jogo ou baixado é executado (exe/bat/ps1/py/dll) sem autorização.
- [ ] Sem `eval`/`exec`/`pickle` sobre dados extraídos do jogo.
- [ ] Texto do jogo entra em prompts só dentro de campos de dados; instruções embutidas são tratadas como conteúdo.
- [ ] Agente tradutor limitado a `Read` do lote e `Write` da saída; saída validada por esquema.
- [ ] Parsers checam limites de tamanho/offset e tratam caminhos do contêiner (sem path traversal).
- [ ] Dependências/binários novos têm ADR, versão fixa e hash.
- [ ] `.gitignore` cobre conteúdo do jogo, corpora, backups e segredos; nada disso está rastreado.
- [ ] Nada contorna criptografia/DRM.
