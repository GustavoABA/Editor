# INSTRUÇÕES PRIORITÁRIAS PARA CODEX E OUTRAS IAs — BRANCH DE TESTE

> **LEIA ANTES DE PLANEJAR, VALIDAR, EDITAR OU COMMITAR.**
>
> **Branch única de desenvolvimento, implementação, correções e testes: `teste/implementacao`.** O nome usa ASCII no Git; a pronúncia “teste/implementação” refere-se à mesma branch.
>
> **Esta é a branch oficial de implementação e validação.** O Editor está **EM DESENVOLVIMENTO na `teste/implementacao`**, enquanto a `main` permanece como referência do planejamento. **Não editar código da `main` e não reabrir o desenvolvimento na branch antiga.**
>
> **Implementação inicial já existente na branch de teste:** F10 (arquitetura híbrida LAN: interação e preview imediatos no navegador, upload de mídia em segundo plano ao host, projetos com revisões e checkpoints de 3 min, Ctrl+S, aviso ⚠️ para mídias faltantes, abertura de projetos do host e exportação que tenta reutilizar originais sincronizados). **Ainda experimental, não 100% concluída**; não refazer o que já existe sem auditoria.
>
> **PR #4 foi mesclado na main em f00648b. Novo ciclo F30/F31 na teste/implementacao.** PR #2 é referência histórica. **PR #1 está encerrado e sua branch antiga `feature/lan-hybrid-sync` não deve receber novas mudanças.**

## Prioridade atual do produto — editor web na LAN com edição automática (02/12/2026)

**P0:** um editor de vídeo completo no navegador, servido por um computador na rede local. O fluxo principal é **importar o vídeo bruto → gerar uma primeira edição → revisar e ajustar a timeline → salvar o projeto editável no host → exportar**. A IA ajuda a editar o vídeo; não substitui os controles manuais nem altera o arquivo original. Instalação e atualização são infraestrutura de apoio; WhatsApp e Docker Mobile seguem no roadmap, mas não são pré-requisitos para esse fluxo. Esta prioridade prevalece sobre as ordens históricas abaixo.

| Etapa | Estado atual | Próximo aceite |
|---|---|---|
| Edição web na LAN e continuidade (F10) | Base de preview local, upload assíncrono, checkpoints e projetos no host; fluxo completo ainda não homologado. | Abrir, editar, salvar e reabrir o mesmo projeto em PC e celular na LAN. |
| Primeira edição: cortes e legendas (Auto Cut + F11) | **Na branch de testes**, em [`384195c`](https://github.com/GustavoABA/Editor/commit/384195c2e345c23a554177c61a2b43945f77a334): **IA & Automação → Montar primeira edição**. O preset propõe cortes de pausa e gera legendas editáveis em português **depois** dos cortes, sem precisar de conta de IA de chat. Build e 10 testes passaram; não promovido à `main`. | Testar um vídeo real em português pela LAN e confirmar sincronismo, revisão e exportação. |
| Ajuste automático de áudio e zoom (F02 + timeline) | **Próxima entrega:** incluir nivelamento de áudio e zoom/deszoom no mesmo plano revisável. | Volume e enquadramento ajustáveis na timeline e consistentes no export; manter o original intacto. |
| Visuais orientados pela fala (F04 / HyperFrames) | **Planejado no fluxo unificado.** Separar gerar a imagem/arte a partir da fala de compor, sincronizar e inserir essa arte pelo HyperFrames. Sobreposição de texto não conta como imagem gerada. | Vincular cada visual a um trecho da fala por timestamps; revisar, editar ou remover; validar preview e exportação 16:9 e 9:16. |
| Instalação e atualização no Windows | [Instalador publicado na main](https://github.com/GustavoABA/Editor/commit/31bdea0fd336d726ce143470a9256b2d0732c56e), para uma instalação local nova. ZIP, configuração do Compose e testes do atualizador validados; instalação inteira em Windows com Docker Desktop ainda pendente. | Validar em Windows real. O instalador local não substitui a configuração de acesso pela LAN. |

**Privacidade:** manter vídeo e transcrição na LAN por padrão. O uso de um provedor externo para análise ou geração de visuais deve ser opcional e explicitar o que sai da rede e possíveis custos.

**Validação de ponta a ponta:** usar um vídeo real com fala em português, revisar os cortes e as legendas, fazer ajustes manuais, salvar no host, reabrir em outro dispositivo e conferir a exportação. Não declarar a edição automática completa só porque o build passou.

## F30/F31 — Extensões Docker por projeto e Evolution API (em implementação; prioridade histórica)

**Decisão do proprietário:** primeira extensão Evolution API, instalação global por clique; cada edição ativa/desativa seu módulo independentemente. Após instalação, aba WhatsApp aparece automaticamente. Conectar pelo número do próprio telefone, retornar código de pareamento real (pode ser alfanumérico), sem QR na UI. Ao confirmar conexão, exibir seleção do número remetente e switch por projeto. Receber apenas novas mídias daquele remetente (não texto), persistir no projeto e tornar editável na biblioteca sem exigir importação manual. Não inserir automaticamente na timeline sem solicitação. Desligar mantém arquivos e sessão global.

- F30-A/B: catálogo fixo local e supervisor host separado, fila install autenticada por token LAN, Compose independente Evolution/Postgres/Redis, credenciais randômicas e volumes. Imagens com tags candidatas fixas, resolvidas a digest no primeiro pull; falta pin aprovado antecipadamente e homologação real AMD64/ARM64. Web sem Docker socket. Aba Extensões sempre disponível; WhatsApp aparece ao confirmar instalação. SDK genérico, desinstalação/atualizações e módulos adicionais pendentes.
- F31-A: UI telefone e código via Evolution v2.3.7 /instance/connect com number, criação de instância, webhook MESSAGES_UPSERT e consulta connectionState. Sem QR. Testar pareamento real, expiração/código e reconexão.
- F31-B/C: regras persistidas por ID de projeto no volume LAN, switch, filtro de remetente, mensagens recebidas após ativação, sem grupos/texto/histórico/outgoing, deduplicação por ID de mensagem. Um remetente ativo em um projeto de cada vez para evitar ambiguidade; remetentes diferentes podem alimentar projetos diferentes. Originais persistidos por API de chunks + SHA-256 e validação binária existente; inbox separado e importação automática pelo navegador, thumbnails e ID estável. Com navegador fechado, arquivo é preservado no inbox; manifesto é atualizado pelo fluxo de sync quando cliente reabre. Limite inicial 32 MiB por arquivo, 1 GiB/1000 itens por inbox; documentos apenas com MIME audiovisual suportado.
- F30/F31 pendências críticas: provisionamento inicial supervisor host (exemplo systemd timer, não universal Docker Mobile), autorização administrativa individual, testes reais Evolution API, política de pins, retenção e recuperação de filas, áudio OGG/iOS, persistência e backup dos volumes do módulo, integração com F13 e segurança de webhook, troca/logout da conta, UI switch/aba por projeto e testes E2E. A conexão Baileys não é oficial; risco de desconexão/restrição. Não declarar funcional em produção antes de homologação.
- Guia: `deploy/modules/README.md`. Testes unitários da política em `apps/web/src/modules/evolution/policy.test.ts`, adicionados ao Fast Build; execução ainda não confirmada. Preservar F13 P0, F06 adiado e demais features. Código somente na branch de testes.

### Segundo lote F30/F31 — fila durável, switch e supervisor (27/11/2026)

- PR #5, commit `63a5072`: Next Fast Build, Bun CI e Docker Production Smoke aprovados; multiarch ainda em execução quando consultado. Não confundir aprovação do Editor base com teste de WhatsApp.
- Webhook passa a enfileirar recebimentos persistentes no volume LAN; worker autenticado acionado pelo supervisor a cada ciclo, independente do navegador. Até cinco tentativas com backoff, recuperação de arquivo já finalizado, rechecagem da regra de projeto antes de gravar, fila limitada a 200. Desativar cancela itens pendentes daquela ativação; mídias já gravadas permanecem disponíveis. Um worker em uma instância web, sem suporte distribuído.
- UI de Extensões com switch por projeto, aviso de supervisor offline, reset de campos ao mudar de projeto, lista de fila e retry/descarte de falhas. Código de pareamento real sem QR permanece dependente de teste com telefone.
- Host: canonicalização dos nomes Docker Hub, validação de repositório dos pins, heartbeat e execução periódica da fila. `provision.py` provisiona timer systemd uma vez, explicitamente autorizado em checkout confiável; integração universal F13/Android pendente. Limite inicial 32 MiB mantido (base64), áudio original preservado.
- Novos testes: Python supervisor e smoke de inbox com HTTP Evolution simulado, validação Compose opcional em CI. Não declarar aprovados sem logs. Próximos: homologar supervisor e pareamento real, áudio OGG/iOS, expansão de limite com transferência streaming, segurança granular, backup Evolution e boot mobile. Main não alterada.

### Terceiro lote F30/F31 — arquivos maiores e prévia de áudio (27/11/2026)

- Evidência: [Fast Build do segundo lote](https://github.com/GustavoABA/Editor/actions/runs/46100058813/job/140840288043) aprovado, incluindo smoke de inbox simulado e compilação Next. Não equivale a integração real.
- Decodificador incremental `media-stream.ts`: Base64 JSON da Evolution gravado em disco por partes, metadados limitados, validação e limpeza; chunks e SHA-256 para originais; download do módulo via stream. A própria Evolution ainda pode alocar base64 integral. Arquivo padrão 32 MiB, configuração de host `EVOLUTION_MAX_MEDIA_MIB` de 1 a 128; UI mostra limite. Não presumir desempenho/limites upstream.
- Proxy LAN existente reutilizado para áudio OGG/WebM e mídias acima de 24 MiB (exceto GIF); AAC/M4A para áudio, original permanece no host; cliente marca remoteProxy/originalSize/originalMimeType. Homologação iOS e render final pendente.
- Testes novos: 33 MiB sintéticos em streaming, fragmentação arbitrária, rejeição de JSON/base64 inválidos, limites e cleanup; smoke com Evolution simulada e FFmpeg/FFprobe real para OGG→AAC e preservação do original. CI configurado; resultado deve ser confirmado.
- Revisão de 02/12/2026: a importação do inbox passa a conferir o ID estável no estado atual da biblioteca em vez de um marcador permanente em `localStorage`; uma mídia removida ou perdida no navegador pode ser importada novamente. Desativar ou trocar a regra agora remove os jobs do projeto, inclusive falhas, sem apagar arquivos recebidos. O teste estático do cache de textura foi alinhado ao contrato atual. Testes de host/supervisor e CI anterior aprovados; reimportação real em dois dispositivos ainda não homologada.
- Backup offline do host inclui a sessão, banco, Redis e configuração da Evolution quando instalada. Testado com Docker simulado e arquivos tar verificados; restauração e reconexão em host real seguem pendentes.
- Verificação adicional de backup: o recibo agora exige leitura integral dos dados de cada tar e rejeita entradas com caminhos inseguros, além de conferir hashes. Testes unitários passaram; restauração em host descartável ainda é necessária antes de considerar F13 concluída.
- Próxima prioridade: homologação real do pareamento por número e transferência, iOS/ARM64, ensaio real de restauração da Evolution e integração de supervisor no bootstrap final F13. Sem merge até aprovação do proprietário.

## F13 — Servidor Docker Mobile autônomo e atualização automática (prioridade histórica)

**Pesquisa e progresso de 03/12/2026:** [roteiro técnico F13](docs/f13-docker-mobile-research-roadmap.md) compara VM ARM64 via QEMU/Termux, APK com VM embutida e limites de PRoot/cgroups. A primeira rota de protótipo é VM Linux ARM64 com Docker Engine no guest e portas 3100/443 encaminhadas para a LAN do Android. As cinco imagens externas do Compose foram fixadas por digests reais de índices OCI AMD64/ARM64; o gate de release verifica essas plataformas no registry. Testes unitários e validação de Compose/manifestos passaram localmente; os quatro workflows da `main` do commit `0e71520`, inclusive smoke Docker AMD64 com HyperFrames/IA/HTTPS, passaram. **Ainda faltam** teste ARM64 do perfil completo com IA, imagem própria candidata publicada, instalação/boot em celular real, medição de desempenho e release estável. F13 continua em implementação, sem atualização automática habilitada.

**Validação complementar na branch de teste:** [smoke nativo ARM64 Lite](https://github.com/GustavoABA/Editor/actions/runs/47021531208) aprovado no commit `136d8d3` (build web/MCP, PostgreSQL/Redis/proxy/Caddy pelos digests fixados, saúde HTTP e HTTPS). O perfil completo com motores locais e o boot no Android real continuam pendentes.

**Pacote inicial do host em teste:** `deployment_bundle.py` produz bundle reproduzível de Compose/scripts; `installer_zipapp.py` produz instalador Python autocontido. O workflow de promoção anexa ambos e assina seus hashes no manifesto; `install.py` verifica assinatura e conteúdo, instala em diretório novo ou retoma uma tentativa pendente sem apagar dados, puxa imagens por digest e confere saúde. Um serviço OpenRC opcional inicia o stack depois que a VM sobe. A publicação do workflow estável, a chave pública oficial, o runtime Android/QEMU e a validação de instalação real ainda não ocorreram. Não marcar F13 concluída.

**Desligamento da VM em 04/12/2026:** o protótipo passou a solicitar `guest-shutdown` pelo QEMU Guest Agent e a esperar a saída do QEMU. O serviço OpenRC chama `host.py stop`, que para o Compose com prazo de 45 segundos antes do daemon Docker. O [smoke ARM64 do guest](https://github.com/GustavoABA/Editor/actions/runs/47435727755) validou boot e parada duas vezes; o [ensaio com Editor Lite instalado](https://github.com/GustavoABA/Editor/actions/runs/47436186367) validou HTTP, MCP e HTTPS após o reboot. Ainda falta testar no telefone Android real e verificar o novo `stop()` do OpenRC com um candidato atualizado dentro da VM.

**Decisão do proprietário — 27/11/2026:** F13 passa a ser a próxima feature prioritária, imediatamente após corrigir e homologar os bloqueios atuais do PR #4. Antecede novas funcionalidades e a retomada da ordem histórica F01–F12. Não é necessário concluir todo o backlog para iniciar F13; apenas estabilizar o build, os serviços essenciais e os fluxos em correção. Sounds permanece adiado. **Estado: EM IMPLEMENTAÇÃO na teste/implementacao (F13-A/B/C/D/E/F/G/H), não homologado.**

### Progresso da primeira implementação (27/11/2026)

Código experimental registrado no PR #4, exclusivamente na branch de testes. O Fast Build do commit `f879342` foi aprovado; Docker smoke e Bun CI desse commit foram cancelados após novos pushes. Não declarar estabilidade do PR #4 nem liberar imagens estáveis até CI completo e teste do host.

| Etapa | Entrega inicial | Ainda pendente |
|---|---|---|
| F13-A | `deploy/mobile/host.py`: preflight Docker Linux/arquitetura, criação exclusiva do .env com segredos aleatórios, start sem rebuild/download por padrão, status; exemplo systemd de boot | Instalação final com imagens aprovadas, boot no dispositivo real, health e recuperação offline |
| F13-B/C | `.github/workflows/mobile-candidate.yml`: matriz de imagens web/IA/transcrição/MCP para AMD64/ARM64, testes host/Compose, publicação manual de candidatos SHA somente na main, manifesto de digests e hashes | Builds reais, smoke nativo das duas arquiteturas, pin de terceiros, assinatura, publicação estável automática após CI |
| F13-D | Detecção inicial de IPv4 LAN e exibição HTTP/HTTPS; preservação de .env | DHCP/IP variável, mDNS, TLS, firewall e teste LAN real |
| F13-E | `release_monitor.py` + unidade/timer systemd de 15 min: consulta release pública, valida estrutura/digests e grava estado; nunca instala | Verificar assinatura/proveniência, comparar versão instalada, download, transação segura, coordenação de sessões e auto-aplicação |
| F13-F/G | Não implementado | Backup/restauração, rollback, painel autenticado e logs da atualização |
| F13-H | Override Compose Lite experimental, desabilita dependência obrigatória do web em local-ai e coloca parakeet/local-ai em perfil heavy-ai | Validação Compose e runtime, ativação sob demanda, performance e UX sem motores |
| F13-I | Testes unitários de bootstrap/monitor incluídos e workflow CI configurado | Execução confirmada, homologação ARM64 real e testes integrados |

**Segurança:** candidatos não são releases estáveis. Monitor somente leitura, sem Docker socket no web/MCP, sem aplicação automática de updates até homologação do gate, assinatura e rollback. Não alterar volumes ou chaves existentes. Guia: `deploy/mobile/README.md`. O código F13 está na `main`; os critérios de Android e release estável abaixo continuam abertos.

### Segundo lote — atualizador e backups (27/11/2026, horário de Brasília)

- F13-E: `deploy/mobile/updater.py` implementa staging de manifesto local ou release pública estável (manifesto + assinatura), verificação RSA/SHA-256 com chave pública instalada localmente, digests/arquitetura, sequência crescente, trava de concorrência, hashes Compose e schema compatível. Não executa conteúdo remoto arbitrário. Instalação experimental manual com manutenção confirmada; mantém estado e override ativo para reinicialização.
- F13-F: `backup.py` arquiva volumes Compose e configurações com containers parados, montagem somente leitura, tar e recibo SHA-256; ativação exige recibo íntegro do mesmo projeto e configurações. Rollback experimental por imagens locais anteriores, healthcheck web/MCP/IA/transcrição, journal e comando recover. Não restaura banco ou volumes automaticamente; exige compatibilidade de schema declarada e ensaio real de restauração.
- F13-A: host.py usa override ativo e recusa boot gerenciado se journal de transação pendente; ainda há risco de reinício autônomo pelo daemon e necessidade de validação de queda de energia.
- F13-B/C/H: CI testa também host e configuração Full/Lite. **Evidência:** job [host-tests](https://github.com/GustavoABA/Editor/actions/runs/46093189690/job/140818594293) do commit `37381a0` aprovado, 15 testes Python e validação Compose Full/Lite. Esses testes são unitários (incluindo OpenSSL real) e configuração, não execução do Docker updater/backup/rollback em host real.
- Próximas prioridades: release estável automatizada com gate CI, smoke nativo multiarch por digest, assinatura e gestão de chave, publicação atômica e dependências fixadas; instalar a chave pública por canal confiável. Depois, coordenação autenticada de manutenção/sessões/uploads/jobs e checkpoint confirmado, testes reais de restauração, painel de status, staging automático e aplicação ociosa. **Auto-instalação continua desabilitada**, timer somente leitura. Não publicar candidato como estável.
- Guia atualizado em `deploy/mobile/README.md`. Não executar manutenção em produção sem backup real e aprovação. PR #4 permanece aberto; não promover código enquanto CI completo e homologação estiverem pendentes.

### Terceiro lote — painel, atividade e promoção de release (27/11/2026, horário de Brasília)

- F13-G: aba Configurações > Atualizações implementada em modo leitura, com versão instalada/preparada, release encontrada, última consulta, perfil, recuperação e atividade observada. API GET /api/updates/status autenticada por token LAN ou token interno de automação. Exportador host sanitiza estado em .cut-editor-status, montado read-only; nunca montar .cut-editor privado nem Docker socket. Exemplo systemd status service/timer a cada 1 min; botão atualiza leitura, não dispara instalação.
- F13-E: ativação manual consulta sessões recentes (120 s) e render jobs queued/rendering pelo endpoint autenticado dentro do web antes de trocar imagens; recusa falha de observação/atividade. **Não é lock de manutenção**; ainda não cobre uploads, clientes offline, alterações não salvas ou novas operações concorrentes. Não habilitar auto-instalação. Baseline precisa conter a API de status.
- F13-C: opt-in F13_AUTO_CANDIDATES para gerar candidatos GHCR nos pushes funcionais da main. Novo workflow mobile-stable.yml manual e condicionado a F13_STABLE_ENABLED, confirmação de compatibilidade/rollback, ambiente protegido f13-stable e chave de assinatura configurada. Valida SHA exato da main, candidato da execução confiável, CI aprovado, hashes, dependências externas fixadas por digest, smoke em runners AMD64/ARM64 usando os digests candidatos. Prepara assinatura e publica release via draft; **workflow não executado nem release estável publicada**. Bloqueio intencional: Compose ainda contém terceiros sem digest (PostgreSQL, Redis, proxy Redis, Caddy, importer). Resolver com digests reais e testar; validar existência de runners ARM64, proteção do ambiente, configuração da chave e CI push main. Promoção automática ainda pendente.
- Evidência: [job host-tests](https://github.com/GustavoABA/Editor/actions/runs/46093548809/job/140819725679), commit f5d43bb, etapa de testes Python aprovada **21/21** (inclui gate de CI, status sanitizado, bloqueio de atividade, assinatura e backup); etapa Compose desse run cancelada por novos pushes. Full/Lite já passou no lote anterior, mas novo mount read-only ainda requer revalidação. Build completo e smoke real deste lote pendentes.
- Próxima ordem: (1) corrigir/validar pins reais de imagens externas e CI/ARM64; (2) implementar lease exclusivo de manutenção, confirmação de checkpoints e filas de uploads/render; (3) testar atualização, backup/restauração e rollback em Docker real; (4) habilitar pipeline estável somente após aprovação, automação de staging/aplicação e controles administrativos no painel. Não marcar F13 concluída.

### Estado verificado em 03/12/2026 — F13 na main

- Commit de runtime `87a85b5476c41f09306b233ff25e1ddda4a7632e`: [Bun CI](https://github.com/GustavoABA/Editor/actions/runs/47027581846), [Next Fast Build](https://github.com/GustavoABA/Editor/actions/runs/47027581793), [Docker production smoke](https://github.com/GustavoABA/Editor/actions/runs/47027581699), [F13 host + ARM64 Lite](https://github.com/GustavoABA/Editor/actions/runs/47027581737), [build candidato multiarch](https://github.com/GustavoABA/Editor/actions/runs/47027592244) e [primeira instalação assinada Lite em AMD64/ARM64](https://github.com/GustavoABA/Editor/actions/runs/47028435564) aprovados. O ensaio instalou o stack com imagens por digest e validou HTTP, MCP, estado instalado e HTTPS com CA local. O acesso por IPv4 sem SNI falhou no primeiro ensaio e foi corrigido no `Caddyfile` com `default_sni`.
- Digests OCI de índice do candidato: web `sha256:29df4bded425087eea2dd1e1be0b2db2c519b10c7c3c5552e73ae9083227755a`; MCP `sha256:9de8937f38430db85540ff4d0819c595f4028b2f4a7db2863e212fdd3b30011d`; Parakeet `sha256:1905f5532487daf4a1cdfd72a855fff1408bffa1274748cd4594832a1e2898f5`; IA local `sha256:09ad7b24395c9604abf22b82b8ba761ea4d6bdd421598331b8c0685101820e92`. São candidatos, não releases estáveis.
- Ambiente testado: runners GitHub Ubuntu AMD64 e Ubuntu ARM64, Docker Engine/Compose. **Dispositivo/Android: não testado**. Falta construir/integrar VM/QEMU ao Android, encaminhar portas no telefone, validar boot e LAN a partir de outro aparelho, medir recursos e ensaiar backup, restauração e rollback. Não há chave/release estável homologada nem atualização automática.
- Continuação F13: a main recebeu `--https-port 8443` para instalação móvel, Compose com porta HTTPS externa configurável e cliente de autenticação com origem do navegador. O [protótipo de guest ARM64](https://github.com/GustavoABA/Editor/actions/runs/47170331918) gerou disco Alpine de 8 GiB (cerca de 205 MB compactados), iniciou Docker/Compose via QEMU, executou `hello-world` ARM64, verificou as portas 3100/3101/8443 do guest ao host e repetiu o boot sem regenerar a senha inicial. O console é Unix privado. É prova em runner Linux ARM64, **não** em Android; Termux/QEMU ainda é protótipo, não APK integrado nem release estável.
- Em 04/12/2026, o [candidato multiarch nativo](https://github.com/GustavoABA/Editor/actions/runs/47174669266) e a [instalação assinada com HTTPS 8443 em AMD64/ARM64](https://github.com/GustavoABA/Editor/actions/runs/47239127142) passaram. O [ensaio dentro da VM ARM64](https://github.com/GustavoABA/Editor/actions/runs/47239930395) instalou o perfil Lite com assinatura temporária, ativou boot OpenRC e verificou HTTP, MCP e HTTPS pelas portas encaminhadas. Isso valida o guest em runner Linux; instalação e acesso Wi-Fi em telefone Android real, APK integrado, desempenho e recuperação continuam pendentes.

### Objetivo e experiência esperada

Instalar o Cut Editor uma única vez em um host Docker compatível (especialmente um celular Android ARM64 usado como servidor). Ao iniciar o Docker ou reiniciar o dispositivo, iniciar automaticamente o stack e disponibilizar o Editor na rede local, sem precisar executar comandos Git, reconstruir imagens ou abrir a aplicação manualmente. O servidor verifica continuamente as versões aprovadas originadas da branch `main` e aplica atualizações seguras de modo autônomo. Computador, telefone e tablet podem acessar o mesmo servidor via navegador. Não depender da internet para utilizar funcionalidades locais já instaladas; usar internet para atualizações e serviços externos opcionais.

### Arquitetura obrigatória

```text
GitHub main -> CI + testes -> build multiarch -> GHCR + manifesto de release aprovado
                                                      |
Host Docker -> supervisor/updater -> download -> checkpoint -> Compose -> health -> commit/rollback
                                                      |
                         web + banco + Redis + Caddy + MCP + serviços IA/transcrição
                                                      |
                    volumes persistentes + acesso LAN por navegador
```

Não executar `git pull` e build de produção diretamente no celular como mecanismo padrão. GitHub Actions deve construir imagens OCI pré-compiladas em `linux/amd64` e `linux/arm64` e publicá-las no GitHub Container Registry (GHCR). O canal estável acompanha a main, mas somente versões com CI aprovado e manifesto completo são elegíveis; merge sozinho não significa atualização liberada. Fixar imagens e versões por digest, vincular manifesto ao SHA de origem, incluir plataforma, versão de schema, hash do Compose e lista de serviços. Publicar manifesto/tag estável somente ao final da validação de todas as imagens necessárias; não promover build parcial, branch de testes ou imagem incompatível. Validar autenticidade e integridade do manifesto/imagens, preferencialmente com assinatura e verificação de proveniência. Mudanças apenas documentais sem impacto no runtime não devem gerar download/restart do stack; se features.md for incluído no roadmap exibido pela aplicação, prever atualização isolada do conteúdo ou classificar a mudança como artefato web, sem reconstruir todos os serviços.

### F13-A — Bootstrap e inicialização automática
- [ ] Criar fluxo de instalação único, idempotente, documentado em PT-BR: verificar Docker Engine/Compose, arquitetura, espaço disponível, portas, permissões, rede e recursos; preparar configuração privada e volumes estáveis; iniciar stack.
- [ ] Configurar política de reinício para serviços essenciais e supervisor de atualização; definir dependências e healthchecks, distinguir readiness de liveness. Garantir inicialização do daemon/VM no boot pelo mecanismo suportado pelo sistema escolhido; Docker restart policy não inicia o daemon por si só.
- [ ] Não depender de um terminal aberto ou sessão de navegador. Recuperar após queda de energia e reinício, com versão instalada funcional mesmo offline. Não sobrescrever .env existente, tokens ou volumes.
- [ ] Iniciar web, PostgreSQL, Redis, proxy Redis se necessário, Caddy e MCP conforme configuração local. IA local/transcrição devem estar disponíveis por perfil; falha de motor opcional não pode impedir a interface ou a LAN de subir. Ngrok continua opcional e desativado por padrão, nunca publicar automaticamente na internet.

### F13-B — Compatibilidade e distribuição multiarch
- [ ] Auditar todos os Dockerfiles e dependências: Bun/Next.js, Rust/WASM, Chromium, FFmpeg, HyperFrames CLI, ngrok, MCP, llama.cpp/Qwen, Parakeet/Photon, Faster Whisper, PostgreSQL, Redis e Caddy.
- [ ] Garantir imagens ou substitutos compatíveis com AMD64 e ARM64; não executar binário de outra arquitetura silenciosamente. Testar em runners nativos quando possível; QEMU é apenas verificação auxiliar, não homologação de desempenho mobile.
- [ ] Criar matriz de suporte de CPU (incluindo instruções necessárias), memória e armazenamento, com fallback CPU e avisos claros quando um motor não for compatível. Não presumir que Android padrão/Termux PRoot/iOS suporta Docker Engine; validar kernel, namespaces, cgroups, rede e possibilidade de iniciar a VM/daemon automaticamente. Acesso à LAN a partir de VM precisa de bridge/encaminhamento de portas testado.

### F13-C — Pipeline GitHub Actions / GHCR
- [ ] Separar CI de branch/PR de publicação estável pós-merge. Rodar lint, typecheck, testes, build e smoke de serviços antes de promover release. Build e teste de imagem por arquitetura; validar manifesto integrado.
- [ ] Publicar imagens versionadas por SHA e digest, manter tag/canal estável apenas para release aprovada; permitir download autenticado se registry privado com credencial mínima de leitura, nunca token de escrita no host. Não publicar .env, segredos, projetos ou mídias em imagens/artefatos.
- [ ] Definir pacote de deployment/Compose versionado para atualizar também mudanças de topologia, configuração e serviços, não só a imagem web. Pin de dependências; release incompleta ou falha deixa estável anterior intacta. Reutilizar camadas e baixar apenas imagens alteradas.

### F13-D — LAN automática
- [ ] Detectar IP da interface LAN pelo host (não confundir IP interno do container), divulgar URL HTTP na porta 3100 e HTTPS Caddy na porta 443 ou portas configuradas; lidar com mudança de IP/DHCP, múltiplas interfaces, firewall e portas ocupadas.
- [ ] Oferecer nome cuteditor.local via mDNS quando suportado; fallback IP/hostname configurável e mostrar URL real no painel. Atualizar OPENCUT_LAN_HOST e certificados de forma consistente; preservar autoridade certificadora Caddy e orientar confiança nos clientes. Não desabilitar verificação TLS.
- [ ] Restringir rede e firewall à LAN confiável; banco/Redis/serviços internos não devem ficar publicados desnecessariamente. Manter autenticação LAN/MCP e credenciais individuais conforme F10; ngrok separado e opt-in.

### F13-E — Updater autônomo
- [ ] Implementar supervisor separado da aplicação, preferencialmente serviço do host com permissões mínimas viáveis para operar o projeto Compose. NÃO montar Docker socket no web, em endpoints públicos, IA ou MCP; se um agente dedicado tiver acesso ao Docker, tratar como privilégio equivalente a root e isolar/restringir interface, comandos, projetos, imagens e manifestos aceitos. Não executar scripts arbitrários baixados da main.
- [ ] Verificar release estável no startup e a cada intervalo configurável (proposta padrão: 15 min; 5/15/30/60 min), comparar versão/digests com a instalada; backoff em falhas e trava de exclusão para evitar atualizações simultâneas. Se não houver rede, continuar versão atual.
- [ ] Baixar imagens em segundo plano e verificar integridade, arquitetura, espaço para versão anterior + nova + backup; não bloquear edição durante download. Opção Wi-Fi apenas quando o host conseguir determinar tipo de conexão; em ambiente sem essa informação, explicar indisponibilidade em vez de prometer detecção.
- [ ] Antes de aplicar, verificar sessões ativas, render/export, uploads, sincronização e saves pendentes. Adiar até ociosidade; usar modo manutenção/lock com checkpoint confirmado e impedir início de novas operações durante troca. Não destruir trabalho que esteja apenas no navegador; notificar clientes e aguardar confirmação ou adiar. Aplicar somente serviços necessários com Compose versionado, sem `down -v`.
- [ ] Persistir estado da transação, versão atual/anterior e progresso para recuperar atualizações interrompidas; validar healthchecks, schema e smoke funcional pós-upgrade; registrar resultado e não entrar em loop tentando uma release que falhou. Implementar atualização manual, pausar automáticas e escolher janela de manutenção. Supervisor deve sobreviver à recriação do web e ter estratégia de atualização própria.

### F13-F — Dados, backups e rollback
- [ ] Preservar namespace Compose existente, volumes e configuração: PostgreSQL, originais de mídia, projetos, revisões/checkpoints, jobs de render, modelos IA, tokens/chaves, Caddy CA e configurações do updater. Inventariar dados locais de navegador (ex.: stickers) e não prometer backup no host de dados não sincronizados.
- [ ] Antes de migração, backup consistente de banco e volumes críticos com manifesto/checksums, espaço e retenção configuráveis; proteger segredos e verificar restauração. Não usar limpeza global de imagens/volumes.
- [ ] Manter última versão saudável e Compose correspondente. Em falha de health/migração, rollback automático de imagens/configuração somente se schema compatível; caso contrário restaurar backup consistente com aprovação quando houver risco de perda de dados, ou manter modo recuperação seguro. Documentar migrações irreversíveis, RPO/RTO e recuperação manual. Não apresentar rollback como garantia incondicional.
- [ ] Testar perda de energia/rede em cada etapa, download incompleto, imagem inválida, falta de espaço, falha de health, migração incompatível e retorno à versão anterior. A atualização não deve apagar projetos ou originais.

### F13-G — Painel Configurações > Atualizações
- [ ] Exibir versão instalada (SHA/digest), versão estável disponível, arquitetura, última/próxima verificação, progresso por serviço, estado (ocioso/baixando/aguardando edição/instalando/verificando/revertendo/falhou), espaço e motivo de bloqueio.
- [ ] Controles: atualização automática (padrão ligada), verificar agora, instalar quando ocioso (padrão ligado), intervalo, Wi-Fi quando suportado, pausa, janela de manutenção, rollback quando seguro e histórico. Controle administrativo autenticado por interface restrita; não expor comandos Docker ou credenciais ao frontend.
- [ ] Logs persistentes e exportáveis, sem segredos; separar erros de download/registry, compatibilidade, espaço, migração, saúde e rede. Mostrar URLs LAN e status dos serviços. Não declarar sucesso antes dos checks.

### F13-H — Perfil Mobile Lite
- [ ] Definir perfil padrão mobile com web e serviços fundamentais imediatamente disponíveis, motores pesados sob demanda ou explicitamente selecionáveis, limites de CPU/RAM/concorrência/armazenamento e proteção térmica quando disponível no host. Modelos cacheados persistentemente; sem download repetido a cada boot.
- [ ] Medir boot frio, RAM ociosa, render, transcrição, tamanho de imagens e atualizações; testar multitarefa real sem matar o host. Não degradar preview ou thumbnails aprovadas. Perfil completo PC preservado.

### F13-I — Homologação e critérios de aceite
- [ ] Instalação limpa em AMD64 e dispositivo ARM64 real com Docker funcional; reboot sem terminal e acesso PC/celular pela LAN, inclusive sem internet após instalação.
- [ ] Publicar duas releases de teste aprovadas, demonstrar detecção, download, aplicação ociosa e versão exibida; alterar main com CI falho e confirmar que não há atualização. Testar alterações apenas documentais e de Compose.
- [ ] Durante edição, uploads e render ativos, updater adia troca; após save/checkpoint e ociosidade, atualiza. Projetos/mídias/modelos/tokens/certificados sobrevivem. Testar restauração e rollback, interrupções, arquitetura incorreta, atualização concorrente e autenticação do supervisor.
- [ ] Confirmar rede DHCP/IP variável, firewall, HTTPS confiável, mDNS quando disponível e ngrok desligado por padrão. Testar compatibilidade de Parakeet/Whisper, HyperFrames e IA conforme perfil, com degradação explícita.
- [ ] Aprovar CI e smoke multiarch; registrar no features.md commit, digest, dispositivo/OS, resultados, limitações e documentação de instalação/recuperação. Só marcar F13 concluída após evidência real. Até lá, manter status PLANEJADO/EM IMPLEMENTAÇÃO.

**Áreas propostas (nomes não existentes garantidos):** workflows CI/release GHCR, docker-compose.yml e manifesto de deployment, scripts de bootstrap/supervisor de host, documentação Docker Mobile, API administrativa de status e painel Configurações > Atualizações. Reaproveitar a infraestrutura existente; não reescrever serviços estáveis.

**Ordem de execução vinculante:** (0) estabilizar PR #4, corrigir build e validar base; (1) F13-A/B/C/D para instalação e distribuição; (2) F13-E/F para atualização segura; (3) F13-G/H/I para UX e homologação. Só então retomar o restante da fila de novas features. Nenhuma mudança de prioridade elimina bugs pendentes do ciclo atual.


---

## Estado atual e próxima fila de correções — 27/11/2026 (horário de Brasília)

> **Fonte de verdade para a próxima sessão do Codex e demais IAs.** A `main` recebeu o merge do [PR #3](https://github.com/GustavoABA/Editor/pull/3), commit `71624d5`. As novas implementações continuam no [PR #4](https://github.com/GustavoABA/Editor/pull/4), branch `teste/implementacao`, ainda aberto. Esta atualização documental na main NÃO equivale à publicação do código do PR #4. Não reimplementar recursos já aprovados; não marcar entrega como homologada sem CI e teste real. Priorizar os bugs abaixo; após estabilizar o PR #4, executar F13 (P0) antes das novas features. Preservar as prioridades relativas históricas F01–F12 e Sounds adiado.

### Evidência do proprietário (versão anterior ao PR #4)
- **Aprovado pelo usuário:** thumbnails na importação de vídeos; posição superior, preset Limpa, cor e animação das legendas. Preservar esses comportamentos. Demais presets de legenda ainda precisam de teste.
- **Funcionou parcialmente:** Whisper navegador gerou texto, mas Auto detect assumiu inglês; legendas ultrapassaram o áudio (~52 s de mídia e ~59 s de timeline). HyperFrames conseguiu analisar fala e música, mas geração HTML/CSS não concluiu. Ngrok exibiu túnel ativo e URL; conexão por cliente MCP ainda não homologada.
- **Falhou/ausente na instalação testada:** Parakeet Redux CPU, menu de salvar imagem como sticker, substituição Send feedback por Logs, importador dependente de profile Docker. A instalação ainda mostrava UI anterior ao PR #4.

### Fila de correção e aceite (ordem proposta para estabilização)

| Prioridade | Área | Código registrado na branch de teste | Falta corrigir ou validar |
|---|---|---|---|
| P0 | Build / Docker | Correção de variável duplicada no ngrok; smoke tests de HTTP/HTTPS, IA, transcrição, MCP | Último CI do commit `af3ece8` falhou nos três workflows. O Fast Build apontou chave JSX solta em `hyperframes-studio.tsx:357` (Unexpected token). Corrigir sintaxe na branch de testes, executar build/typecheck e Docker smoke completos e investigar erros subsequentes. Não mesclar enquanto falhar. |
| P0 | F11 Captions | Português padrão, timestamps por palavra, remoção do mínimo artificial de 0,8 s, limite pelo último clipe audível, grupos de palavras, fallback Whisper CPU host/navegador | Homologar PT-BR e detecção real de idioma (auto no navegador atualmente usa PT, não é detecção genuína); verificar fala rápida <1s, pausas, cortes, offsets, retiming, 3/5/7 palavras, duração do último cue <= áudio e preview/export. Validar Parakeet em CPU real, pesos e fallback; não exigir API paga. Regenerar legendas antigas após remover a trilha incorreta. |
| P0 | F03/F04 IA e HyperFrames | Diagnóstico por provedor/modelo/HTTP/tempo, fallback template opcional explícito, cancelamento, composições parciais; prompt local reduzido para contexto 2048 tokens; análise PT | Testar credenciais/modelo NVIDIA configurado e demais provedores reais, 401/403/404/429/timeout/JSON inválido; garantir fallback sem travar, progresso visível, erro legível e Logs sem chaves. Testar múltiplos trechos, retry sem repetir os concluídos, uso do roteiro editado, preview, transparência e render final sincronizado. Template não conta como sucesso de IA. |
| P1 | F07 Links / iframe na timeline | Prévia embutida e importação direta autorizada; captura consentida de aba para WebM, até 300 s/200 MB; sem dependência do profile importer na UI | **Requisito ainda aberto:** clipe de fonte externa com início, duração, reprodução sincronizada com playhead, pausa/seek/corte e export do intervalo. Exemplo: começar em 0 e cortar em 120 s deve produzir exatamente 120 s. Imagem/página estática permanece visualmente fixa; live usa o início da captura e não presume seek. Prototipar com fontes controladas e autorizadas; preferir cache/captura materializada para export reprodutível, com áudio, sem interface do navegador. Captura atual exige escolha manual de aba, não é reprodução automática durante render; não declarar requisito concluído. Respeitar políticas do provedor, CORS, DRM, X-Frame-Options/CSP e permissões; bloquear export com mensagem explícita se mídia não puder ser materializada. |
| P1 | F09 MCP externo / ngrok | Botão Copiar configuração MCP para IA, URL /mcp, Streamable HTTP, JSON e instruções; Bearer derivado específico sem expor authtoken ou segredo principal | Validar initialize/tools/list, leitura e edição autorizadas em cliente remoto compatível, token inválido rejeitado, desativação do túnel sem afetar LAN; documentar clientes que aceitam cabeçalhos. Verificar escopo, revogação/rotação da credencial e segurança do túnel. Não prometer conexão universal só colando texto em um chat. |
| P1 | F05 Stickers / identidade / Logs | Menu + Sticker, conversão PNG e biblioteca Salvos; página inicial, Gustavo, foto provisória, créditos e Sponsors, Blog desativado, roadmap lendo features.md, imagem Docker cut-editor-web:local, Logs no cabeçalho | Validar menu contextual PNG/JPEG/WebP, persistência entre projetos/reload (atualmente local ao navegador), scroll, remover Send feedback na instalação atualizada, copiar/baixar logs, rotas públicas e nome Docker sem perder volumes. Foto real a fornecer pelo mantenedor. |
| P1 | Automação/LAN | Backoff após 401/403, prevenção de save sem projeto ativo, remoção de telemetria herdada; LAN já incorporada parcialmente na main | Corrigir causa dos 401 de sessions/commands/n8n media (backoff não resolve autorização), manter autenticação, validar HTTPS, PC↔celular, originais, retomada de upload, persistência e render. |

### Portão de liberação
- [ ] Corrigir bloqueio JSX e quaisquer novos erros de build. Conferir [Fast Build](https://github.com/GustavoABA/Editor/actions/runs/46089726725), [Docker smoke](https://github.com/GustavoABA/Editor/actions/runs/46089726709) e [Bun CI](https://github.com/GustavoABA/Editor/actions/runs/46089726698) do último commit funcional verificado.
- [ ] CI verde para o HEAD funcional do PR #4; validar imagem Docker, saúde dos serviços e LAN no host sem apagar volumes.
- [ ] Homologar os fluxos acima com projeto descartável, registrar versão, testes e evidências no features.md; atualizar status em ambas as branches sem confundir implementação com implantação.
- [ ] Só depois promover o código à main conforme autorização do mantenedor. Não alterar thumbnails aprovadas nem Sounds neste ciclo.


---

## Situação da implementação — branch de teste (19/11/2026)

> **Registro de código entregue para validação, não homologação.** A tabela histórica de auditoria da `main` abaixo é um snapshot anterior e **não representa** o estado do código na `teste/implementacao`. Para testes e implantação, consulte [plano de validação](docs/test-plan.md) e [PR #2](https://github.com/GustavoABA/Editor/pull/2).

| Feature | Entrega registrada no código | Ainda pendente antes de marcar concluído |
|---|---|---|
| **F02 LUFS** | [x] Métricas EBU R128 no host e UI de ganho reversível por clipe | [ ] Medir mix final, fades/keyframes, fidelidade export |
| **F03 Roteador IA** | [x] NVIDIA, Kimi/Moonshot, OpenAI, Claude e DeepSeek por API, Ollama local, cofre AES-GCM, fallback | [ ] Executor Node isolado, autenticação granular, tests de modelos reais |
| **F04 HyperFrames** | [x] Modo simples por batidas + novo painel HTML/CSS editável, transcrição Parakeet/Whisper, IA semântica, CLI oficial instalada no mesmo contêiner `web`, sem daemon nem token adicional, e inserção WebM na timeline | [ ] Homologar render dentro da imagem web, transparência/export, preview fiel, HTML/JS completo e integração multimídia |
| **F07 Links** | [x] Iframes somente preview YouTube/Twitch; importação de URL direta com autorização e limite | [ ] Casos CORS, integrações adicionais, testes/licenças |
| **F05 Stickers** | [x] Ajuste CSS de scroll/touch | [ ] Reprodução de bug e confirmação desktop/mobile |
| **F09 MCP ngrok** | [x] Agente opcional, status e toggle de endpoint dedicado ao MCP | [ ] Teste real HTTPS, revogação, autenticação e observabilidade |
| **F01 Lock** | [x] Estado protegido persistente com gates em alterações centrais | [ ] Proteger fluxos adicionais de efeitos, duplicação, IA/MCP e Undo |
| **F08 Reframe** | [x] Converter proporção e posições em comando reversível | [ ] Tracking inteligente de sujeito, keyframes |
| **F10 LAN híbrida** | [x] Upload assíncrono com checksum ponta a ponta, persistência host, snapshots com retenção, cotas, HTTP Range, previews compactados e export host | [ ] Streaming segmentado/HLS, autenticação individual, UX mobile completa e E2E LAN real |
| **F11 Parakeet Redux** | [x] Serviço CPU opcional + rota autenticada + motor padrão na UI | [ ] Build do worker, download pesos, precisão PT-BR, E2E |
| **F12 C/V/X** | [x] Atalhos padrão e migração preservando customizações | [ ] Teste no navegador, colisões/contextos |
| **F06 Sounds** | **Adiado** pelo planejamento; não alterado nesta rodada | Aguardar autorização |
| **F13 Docker Mobile autônomo** | P0 em implementação: bootstrap, monitor somente leitura, Lite e CI multiarch experimental | [ ] Bootstrap, GHCR multiarch, updater seguro, rollback, painel e homologação mobile real |

**Critério geral:** até obter CI aprovado e testes reais, `[x]` nesta tabela significa **código existente**, não `CONCLUÍDO`. Não alterar a `main` sem aprovação.

---

## Fluxo obrigatório para qualquer agente (Codex/IA)

1. **Antes de ler ou modificar código, selecionar e confirmar a branch correta:**
   ```bash
   git fetch origin
   git switch teste/implementacao
   git pull --ff-only origin teste/implementacao
   git branch --show-current
   ```
   O último comando deve informar `teste/implementacao`. Se o ambiente não permitir trocar de branch ou não oferecer permissão de escrita, **parar a alteração e relatar o bloqueio**; não fazer fallback para a `main`.
2. Ler **o `features.md` da própria branch `teste/implementacao`** e os documentos [`docs/cross-device-project-sync.md`](docs/cross-device-project-sync.md) e [`docs/lan-hybrid-implementation.md`](https://github.com/GustavoABA/Editor/blob/teste/implementacao/docs/lan-hybrid-implementation.md). Eles especificam os requisitos, funções existentes, pontos pendentes e limitações.
3. **Primeiro validar, depois implementar**: conferir código, dependências, testes e CI da branch de teste; reproduzir problemas; reutilizar a infraestrutura existente e desenvolver/corrigir os itens que faltam. Não declarar uma feature concluída só porque há código ou documentação.
4. Salvar **código, testes, correções e atualização de status de implementação somente em `teste/implementacao`**; executar testes pertinentes, registrar evidências no plano da branch e vincular commits ao **PR #2**.
5. **Não fazer merge em `main`, não abrir PRs de merge automático, não alterar a branch antiga e não usar `git push --force`**, salvo autorização explícita do proprietário. A promoção à `main` ocorre apenas após aprovação e testes reais, inclusive em LAN.
6. A ordem histórica de F02–F12 permanece documentada adiante. **A F10 já foi iniciada em caráter experimental na branch de teste por solicitação posterior do proprietário**. O foco operacional imediato para IA é **validar e concluir a implementação nessa branch**, sem interpretar as instruções antigas de “não antecipar F10” como ordem de descartar o código que já existe.

---

# FEATURES.md — Roadmap priorizado do Editor (OpenCut Classic / ORUME)

> **Estado:** roadmap de desenvolvimento + auditoria estática da branch `main` em **19/11/2026**. Marcação **[x]** significa código-base localizado, não teste funcional completo. `CONCLUÍDO` só vale quando todos os critérios da feature forem atendidos e testados. Documentar não implementa código.
> **Decisão de arquitetura (19/11/2026):** F10 passa a especificar **edição híbrida LAN com resposta imediata no cliente, upload assíncrono de originais ao host e snapshots persistentes no servidor a cada 3 minutos**, além de Ctrl+S e continuidade PC/celular. **F10 permanece na fase 9**, sem mudança automática da ordem anterior.
> **Sequência histórica aprovada em 13/11/2026:** F02 → F03 → F04 → F07 → F05 → F09 → F01 → F08. **Exceção posterior:** F10 já iniciou implementação experimental em `teste/implementacao`; esta branch é o local de validação, conclusão e atualização do status. Sounds (F06) continua adiado.
> **A numeração Fxx identifica funcionalidades; NÃO indica prioridade.** A seção 10 preserva o histórico de fases e dependências; a prioridade vigente está no início deste arquivo. **F11 (Parakeet Redux) e F12 (atalhos rápidos) são novos itens de backlog, ainda sem fase fixada pelo proprietário**.
>
> **Criado em:** 2026-11-10
>
> **Repositório:** https://github.com/GustavoABA/Editor
>
> **Base consultada:** branch main na data indicada. O projeto já inclui Next.js/React, Rust/WASM, processamento e exportação local, MCP, Auto Cut, Ollama, n8n, Stickers, Sounds e controles de proporção de tela. O roadmap propõe **evoluir e corrigir** esses recursos, sem refazê-los desnecessariamente.

## 0. Objetivo, princípios e escopo

### Ordem histórica de entrega (13/11/2026)

| Fase | ID | Entrega determinada pelo proprietário |
|---|---|---|
| **1** | **F02** | Normalizar o áudio de todos os clipes e vídeos de maneira uniforme, com LUFS, controle de picos, prévia e exportação |
| **2** | **F03** | NVIDIA e outras IAs por API/token, fallback, **editor de código Node.js completo, executável e salvável**, inclusive scripts com axios/imports |
| **3** | **F04** | HyperFrames conectado à IA, com composição orientada/sincronizada por **trilha de áudio**, exportação horizontal e vertical |
| **4** | **F07** | Aba **Links e mídias** para imagens, GIFs, vídeos, YouTube, Twitch e lives, distinguindo prévia de importação/exportação |
| **5** | **F05** | **Corrigir apenas o scroll dos Stickers**; manter visual, categorias, pesquisa e catálogo atuais |
| **6** | **F09** | MCP externo **exclusivamente via ngrok**, ativação na UI, URLs LAN/remota, autenticação |
| **7 — penúltima** | **F01** | Proteção de camada/clipe e integração com as funções já implementadas |
| **8 — última do ciclo prioritário** | **F08** | Conversão inteligente de proporção/reposicionamento |
| **9 — futuro, sem antecipar** | **F10** | **Arquitetura híbrida LAN**: edição/preview local imediatos, upload assíncrono de mídias para host, snapshots a cada 3 min + Ctrl+S, indicadores ⚠️ para pendências, continuidade PC ↔ celular sem renderizar |
| **Backlog sem fase definida** | **F11** | **Substituir o motor de transcrição Whisper por Parakeet Redux (CPU) como padrão**, gerando legendas sincronizadas em português, com timestamps e comparação de qualidade |
| **Backlog sem fase definida** | **F12** | **Atalhos e ações rápidas editáveis:** Split element = **C**, Split left = **V**, Split right = **X**, com botões visíveis e preservação de configurações pessoais | 
| **Adiado, sem fase** | **F06** | **Sounds: não mexer agora**, sem ajustes ou expansão até nova decisão |

**Regra de dependências:** F01 **não é pré-requisito** para F02, F03, F04, F07, F05 ou F09. Até a fase 7, usar seleção de escopo, autorização, prévia, confirmação e Undo/Redo; após implementar F01, adaptar essas funções ao bloqueio. Não adiantar F08 nem F06 para antecipar melhorias opcionais. **F10 é fase futura, subordinada à conclusão das oito prioridades atuais; não bloqueia nenhuma delas. F11 e F12 foram solicitadas depois e entram no backlog SEM alterar as fases 1–9; sua posição de execução será definida na próxima revisão de prioridades.**


Transformar o Editor em um ambiente de edição de vídeo com **operações globais seguras**, automações por IA, animações HTML/HyperFrames, importação de mídias autorizadas, bibliotecas navegáveis e adaptação inteligente de formatos para vídeos horizontais e verticais. **Futuramente (F10)**, oferecer continuidade do mesmo projeto editável entre PC e celular com armazenamento no servidor e sem render antecipado.

Princípios obrigatórios:

1. **Edição não destrutiva:** preservar arquivos de origem e registrar as transformações como estado reversível; oferecer visualização antes de aplicar e Undo/Redo.
2. **A proteção de camadas será implementada somente na fase 7.** Antes disso, operações globais usam escopo/seleção explícitos, validação e reversibilidade; após F01, passam a respeitar bloqueios também em IA, MCP, Auto Cut, áudio e HyperFrames.
3. **Preview = exportação:** não declarar um elemento exportável apenas porque ele aparece no navegador; o render deve produzir o mesmo resultado ou explicar por que não é possível.
4. **Uma única representação de projeto/timeline:** evitar divergência entre preview web, exportação no servidor, Rust/WASM e comandos MCP.
5. **IA assistiva e verificável:** roteador multi-provedor, planos validados, checkpoints, confirmação de alterações e comportamento determinístico.
6. **Segurança, direitos e custos:** credenciais só no backend, permitir apenas fontes autorizadas, proteger acesso de rede, expor custos/limites dos provedores e não presumir acesso gratuito ilimitado.
7. **Acessibilidade e performance:** painéis com rolagem real, busca funcional, navegação por teclado, listas grandes virtualizadas e telas responsivas.
8. **Compatibilidade:** preservar projetos anteriores, carregar corretamente projetos com novos campos e suportar o self-host Docker/LAN.


### Auditoria de implementação — branch `main`, 19/11/2026

**Critério:** `CONCLUÍDO` = implementação integral demonstrada por código **e testes**; `PARCIAL` = blocos já existentes, mas entrega não completa; `PENDENTE` = requisito novo não localizado; `VALIDAR` = indício no código sem reprodução do bug/aceite; `ADIADO` = não iniciar. **Nenhuma das features F01–F12 foi declarada integralmente concluída nesta auditoria.**

| Feature | Status da entrega solicitada | Componentes já implementados / evidência | Lacuna para concluir |
|---|---|---|---|
| F02 — Normalizar áudio LUFS | **PENDENTE** | **[x]** limiter, detecção e controle de picos em `apps/web/src/media/audio-mastering.ts` | **[ ]** medição LUFS/true peak, normalizar clipes/faixas/mix, UI e concordância preview/export |
| F03 — Roteador de IA | **PARCIAL (base)** | **[x]** assistente Ollama com revisão de plano em `apps/web/src/automation/components/ollama-assistant.tsx` | **[ ]** múltiplos provedores, fallback, cofre/chaves UI, presets NVIDIA, runner Node personalizável |
| F04 — HyperFrames | **PENDENTE** | **[x]** base genérica de timeline, clipes, preview e render (não equivale a HyperFrames) | **[ ]** componente/gerador HyperFrames, contexto de áudio, integração de IA e export coerente |
| F07 — Aba Links | **PENDENTE** | **[x]** importação de arquivos locais (`apps/web/src/media/processing.ts`) | **[ ]** aba Links, embeds autorizados, GIF/URL, distinção preview vs export |
| F05 — Scroll Stickers | **VALIDAR** | **[x]** catálogo/busca/abas e `overflow-y-auto` já estão no componente `apps/web/src/stickers/components/assets-view.tsx` | **[ ]** reproduzir o defeito, confirmar se rolagem realmente funciona e testar correção sem mexer no catálogo |
| F09 — MCP ngrok | **PARCIAL (base LAN)** | **[x]** MCP Streamable HTTP LAN, ferramentas e bearer token em `apps/mcp/src/http.ts` e `docker-compose.yml` | **[ ]** ngrok liga/desliga pela UI, URL externa verificada, token exclusivo, hardening e testes |
| F01 — Proteção de camadas | **PENDENTE** | **[x]** ações de timeline e Undo/Redo já existem; não implicam bloqueio | **[ ]** proteção persistente e respeito em edições gerais, IA e MCP |
| F08 — Conversão de formato | **PARCIAL (base)** | **[x]** mudança manual de tamanho de canvas em `apps/web/src/components/editor/panels/assets/views/settings/index.tsx` | **[ ]** auto-reenquadramento inteligente, tracking e preview/export coerentes |
| F10 — LAN híbrida PC/celular | **PARCIAL (infraestrutura)** | **[x]** web LAN/Docker; preview e edição local; autosave local; render final no host | **[ ]** biblioteca e documento de projeto no host, upload em segundo plano, snapshots 3 min, sinalização ⚠️, reabertura multiaparelho |
| F11 — Parakeet Redux CPU | **PENDENTE (substituição)** | **[x]** pipeline de captions com Whisper em Web Worker (`apps/web/src/transcription/models.ts`) | **[ ]** Parakeet Redux CPU no host, integração/transcrição e testes PT-BR |
| F12 — Atalhos C/V/X | **PARCIAL (base)** | **[x]** ações `split`, `split-left`, `split-right` e remapeamento configurável; defaults atuais **S/Q/W** (`apps/web/src/actions/definitions.ts`) | **[ ]** defaults **C/V/X**, migração segura e botões rápidos na timeline |
| F06 — Sounds | **ADIADO** | **[x]** base de Sons/Freesound já existe | **[ ]** não executar melhorias até ordem expressa |

**Itens estruturais concluídos no código (não reabrir como se faltassem):**
- [x] Aplicação web acessível via Docker/LAN (porta 3100 configurada no Compose); disponibilidade real depende da instalação/firewall.
- [x] Edição, manipulação de timeline e prévia local no navegador; comportamento e desempenho ainda requerem teste real.
- [x] Persistência **local ao navegador** de projetos no IndexedDB e mídias no OPFS, com fallback IndexedDB. **Não confundir com host**.
- [x] Autosave local com debounce de 800 ms em `apps/web/src/core/managers/save-manager.ts`.
- [x] Endpoint de export que recebe manifest + arquivos e renderiza no **host** usando Chromium headless; upload dos originais ocorre **na exportação**, não na importação normal (`apps/web/src/server-render/client.ts`).
- [x] Integrações básicas Ollama, MCP LAN, Auto Cut e envio/recepção n8n. Os requisitos novos de cada fase continuam pendentes.

**Limite desta auditoria:** conferência de código e documentação, **sem executar aplicativo, testes de integração, build, benchmarks ou simular LAN entre dispositivos**. Não marcar checkbox de aceite de feature apenas porque existe código parecido.

### Estado atual identificado no código (não confundir com implementação nova)

| Área | Já existe no código | Lacuna proposta |
|---|---|---|
| Áudio | apps/web/src/media/audio-mastering.ts: limitador de picos e tratamento de buffer | **Fase 1:** normalização LUFS de clipes/faixas/mix, sem depender de F01 |
| Stickers | Busca, abas All/Flags/Shapes e contêiner overflow-y-auto | **Fase 5:** corrigir SOMENTE o scroll; NÃO alterar categoria, catálogo ou visual |
| Sounds | Pesquisa, Freesound, ScrollArea, busca paginada e favoritos | **F06 adiado:** manter o recurso inalterado até nova decisão |
| Automação | Ollama, Auto Cut e conexões n8n/MCP | **Fase 2:** NVIDIA preferida, IAs por token e personalizada JS/Node.js; **fase 3:** HyperFrames com áudio |
| MCP remoto | Endpoint Streamable HTTP/LAN na porta 3101 e bearer token | F09: túnel ngrok liga/desliga, URL MCP remota, credenciais configuradas na UI e acesso seguro |
| Proporção | Project info/Settings permite trocar o tamanho do canvas | Reposicionar inteligentemente **todos os elementos editáveis** da composição |
| HyperFrames | Integração dedicada não confirmada na inspeção anterior; revisar e reaproveitar a base existente antes de codificar | **Fase 3:** composição com IA, sincronização por áudio, exportação horizontal/vertical |
| Importação por link | Não foi localizada aba específica de Links na inspeção | Importadores autorizados, embeddings e captura exportável quando tecnicamente possível |

> **Não implementado** significa que a integração nova não foi identificada na inspeção; sempre pesquisar novamente o código antes de abrir PR. **Problema reportado** (como ausência de scroll na prática) não significa que o código correspondente não exista.

---

## F02 — Normalizador global de áudio por loudness (FASE 1 — máxima prioridade)

> **Status da branch `teste/implementacao` (19/11/2026):** **PARCIAL: medição LUFS/dBTP no host, proposta de ganho não destrutivo e aplicação com Undo; pendentes mix final, fades e comparação preview/export.** Não declarar concluído sem testes e aceites; a auditoria antiga reflete a `main` antes desta implementação.

### UX

- Novo comando **“Normalizar áudio”** no grupo de operações gerais e na aba IA & Automação.
- **Padrão: todo o projeto** (clipes/vídeos/faixas de áudio), buscando loudness percebido consistente entre origens diferentes. Permitir normalização por clipe, por faixa ou pelo mix, com opção de incluir/excluir manualmente clipes e de normalizar apenas a seleção. **Não aguardar F01**: proteção automática de faixa/clipe será integrada na fase 7.
- Perfis iniciais configuráveis (valores sugeridos, não obrigação de plataforma):
  - **Voz/vídeo online:** alvo inicial -16 LUFS integrados, true peak máximo -1,5 dBTP;
  - **Podcast/voz estéreo:** alvo inicial -16 LUFS; mono opcional -19 LUFS;
  - **Personalizado:** LUFS integrado, limite de true peak, loudness range e método.
- Exibir análise **antes/depois**: LUFS integrados, true peak, ganho previsto, faixas incluídas/protegidas e possibilidade de clipping.
- Medir e ajustar **por clipe, por faixa ou pelo mix**; oferecer conferência do mix final. Normalização por elemento isolado não garante volume uniforme quando há várias trilhas sobrepostas.
- Manter música e voz com balanço coerente: prévia A/B, controle de volume, opção futura de ducking de trilha; não comprimir dinâmicas sem avisar.
- Preservar sincronização, fade, mixagem e keyframes de volume sempre que possível.

**Meta de qualidade:** tornar fala e vídeos de origens diferentes perceptualmente consistentes, com limite de true peak e comparação antes/depois. Mesmo LUFS não elimina ruído ou timbres distintos; não prometer 'perfeição' automática sem tratamento adicional.

### Implementação proposta

1. Reaproveitar o pipeline atual de áudio. **audio-mastering.ts implementa limiter/clamping de picos, não medição de LUFS**.
2. Utilizar análise de loudness EBU R128, com opção de cálculo em **duas passagens** via FFmpeg/loudnorm no serviço de render, conferindo suporte real no ambiente Docker.
3. Salvar parâmetros de normalização como efeito/ganho não destrutivo por faixa ou clipe, sem regravar o vídeo original.
4. Definir ponto de aplicação na cadeia: áudio original -> volume/keyframes e efeitos por faixa -> normalização conforme escopo -> mix -> limiter/true peak final (ordem exata validada em testes).
5. Compartilhar as mesmas configurações no **preview** e no **render final**; se a implementação de preview diferir do render, indicar e medir o desvio.
6. Casos especiais: áudio sem sinal, fontes corrompidas, vídeo com múltiplos canais, silêncio, voz muito baixa, arquivos enormes, troca de sample rate.
7. Implementar controles e operação desde a fase 1, com escopo, confirmação e Undo/Redo. Expor às integrações compatíveis quando estáveis; só adicionar a validação de F01 na fase 7, sem bloquear o normalizador.

### Critérios de aceitação

- [ ] Um botão executa a análise e oferece aplicar/cancelar.
- [ ] Clipes/faixas excluídos manualmente do escopo não são alterados; quando F01 existir (fase 7), respeitar também a proteção automática.
- [ ] Resultado respeita alvo e limite de pico dentro de tolerância definida nos testes.
- [ ] Preview e export são coerentes; nenhuma alteração de duração/sincronização.
- [ ] Undo/Redo, persistência e reabertura funcionam.
- [ ] Testes com diálogo, música, silêncio, clipes concatenados e faixas sobrepostas.

**Áreas iniciais:** apps/web/src/media/audio-mastering.ts, apps/web/src/core/managers/audio-manager.ts, apps/web/src/timeline/audio-state.ts, apps/web/src/server-render, apps/web/src/automation.

**Referência técnica:** https://ffmpeg.org/ffmpeg-filters.html#loudnorm

---

## F03 — Settings > IA: provedores, modelos e roteamento com fallback (FASE 2)

> **Status da branch `teste/implementacao` (19/11/2026):** **PARCIAL: cofre AES-256-GCM e UI de chaves, fallback NVIDIA/Kimi/OpenAI/Claude/DeepSeek/Ollama, consentimento para API paga; pendente executor Node isolado e homologação das APIs.** Não declarar concluído sem testes e aceites; a auditoria antiga reflete a `main` antes desta implementação.

### Localização e aparência

- Na **engrenagem/Settings**, adicionar área **IA**, próxima às configurações de integração/MCP. Usar seção dedicada, sem ocultar o MCP existente.
- Listar provedores em cartões configuráveis e ordenáveis:
  - **Ollama (local)**;
  - **NVIDIA NIM / API Catalog**: incluir obrigatoriamente presets individuais **Nemotron 3 Nano Omni**, **Kimi K3** e **Gemma 4 31B**, cada qual com seleção, status, configuração de API key herdada da conta NVIDIA, teste de chamada e botão **Gerar/copiar código Node.js**;
  - **OpenAI API**;
  - **Anthropic (Claude API)**;
  - **DeepSeek API**;
  - **Moonshot AI / Kimi API (Kimi K3.1 Pro)**: provedor oficial separado da NVIDIA, usando token próprio;
  - **IA personalizada (JavaScript/Node.js)**: além de configurar URL/token, permitir **colar/escrever um arquivo JavaScript/Node.js completo, executá-lo de verdade num runner isolado**, visualizar retorno/erros, salvar como provedor e selecioná-lo nas automações HyperFrames. Compatível com `import axios from 'axios'`, `async function main()`, `axios.post(...)`, JSON e streaming mediante runner configurado.
- **Outros** por adaptador que atenda contrato do roteador.
- Cada item deve oferecer: habilitar/desabilitar, modelo, status de conexão, configuração de chave no servidor, teste de conexão, prioridade de fallback, capacidade suportada, limite de custo/tokens e indicação se o serviço é local ou em nuvem.
- Modelo padrão **por tipo de tarefa** (planejamento de edição, entendimento de texto, visão/análise visual, geração de composição HyperFrames, revisão de resultados); não presumir que todos suportam imagens/áudio.
- Modos: automático por prioridade/capacidade, preferir modelos locais, menor custo e manual. **NVIDIA deve ser o provedor preferido por padrão**, se autenticação, capacidade e quota estiverem válidas; os demais e as IAs personalizadas podem ser ordenados pelo usuário. **Kimi K3.1 Pro é priorizado para análise visual, programação e composição HyperFrames quando houver API funcional**, mas sua entrada por NVIDIA ou Moonshot é configurada **por provedor**, sem supor que chaves de um funcionem no outro.
- Mostrar provedor efetivamente utilizado e eventos de troca (“NVIDIA indisponível; retomado no Ollama a partir do checkpoint 3”).
- Sem cobrança surpresa: sinalizar quando um modelo pode consumir créditos ou ter cobrança; permitir exigir confirmação para uso pago.

### Acesso às credenciais na interface (obrigatório, sem editar arquivos manualmente)

- **Todas as credenciais necessárias a recursos opcionais devem ter campo próprio na interface**: NVIDIA NIM, **Moonshot (MOONSHOT_API_KEY para Kimi K3.1 Pro)**, OpenAI API (ChatGPT não equivale automaticamente a créditos da API), Anthropic/Claude, DeepSeek, ngrok quando aplicável e provedores futuros. Campos devem trazer o nome exato do segredo, link para documentação oficial, opção **Salvar / Testar / Alterar / Remover**, status e mensagem de erro útil.
- Para **NVIDIA**, apresentar um campo **NVIDIA_API_KEY** compartilhado pelos três modelos (e demais modelos da mesma conta), com opção de usar credencial/perfil alternativo por preset, sem exigir três chaves diferentes. Todos os três modelos devem aparecer na interface mesmo quando a API de um estiver indisponível; nesse caso desabilitar apenas sua chamada e mostrar motivo, nunca ocultar o preset.
- Para Ollama, oferecer **URL do servidor e modelo**, com credenciais somente se o endpoint configurado realmente exigir autenticação. Não presumir API key obrigatória para Ollama local.
- O campo pode aparecer em **Settings > IA** e, por atalho contextual, em **HyperFrames > Gerar com IA**. Os dois lugares usam a **mesma configuração persistida no backend**, sem duplicar segredos nem armazená-los no projeto.
- Ordenação padrão de fallback para geração HyperFrames: **NVIDIA (somente modelos com API funcional) -> Moonshot/Kimi K3.1 Pro (se habilitado e com créditos) -> OpenAI -> Anthropic/Claude -> DeepSeek -> Ollama (último recurso)**, sujeita a disponibilidade, credenciais, modalidade da tarefa, capacidade do modelo e confirmação dos custos. Permitir prioridade manual. **A seleção por tarefa é obrigatória:** modelos de texto não podem receber diretamente vídeo/áudio se não oferecerem essa capacidade; usar transcrição e quadros extraídos como alternativa autorizada.
- **Modelo e provedor escolhidos aparecem perto do botão Gerar**, juntamente com status de conexão, indicação local/nuvem, seletor de modo (automático/manual) e atalho **Configurar API**. Sem chave válida, mostrar configuração necessária e nunca prometer que uma chamada será realizada.
- Credenciais são enviadas somente por HTTPS (exceto loopback confiável), ficam criptografadas/armazenadas no servidor por mecanismo apropriado, são mascaradas após salvar e **nunca retornam em respostas de leitura para o navegador**. Os campos UI servem para cadastrar/substituir/remover; requests de geração usam configuração server-side.

### Presets NVIDIA obrigatórios + criador de chamadas Node.js copiáveis

**Requisito do proprietário, 13/11/2026: a tela de IA deve aceitar os três modelos abaixo explicitamente, não depender de campo genérico ou de código editado à mão.**

| Nome exibido na interface | ID exato para `model` | Entrada anunciada | Status encontrado na documentação em 13/11/2026 |
|---|---|---|---|
| **Nemotron 3 Nano Omni** | `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning` | texto, imagem, vídeo, áudio | `Free Endpoint: Available` |
| **Kimi K3** (não confundir com K3.1 Pro) | `moonshotai/kimi-k3` | texto, imagem; saída texto | A **página individual** exibe `Free Endpoint: Deprecated`; documentação de chamada ainda existe. Manter o preset, mas **não prometer uso gratuito nem disponibilidade** até teste real com chave |
| **Gemma 4 31B** | `google/gemma-4-31b-it` | texto, imagem, vídeo anunciados | `Free Endpoint: Available`; testar payload real de vídeo antes de habilitar esse formato |

**Endpoint padrão dos três presets:** `POST https://integrate.api.nvidia.com/v1/chat/completions`, `Authorization: Bearer <NVIDIA_API_KEY>`, `Content-Type: application/json`. Para uma mesma conta NVIDIA, reutilizar **uma chave compartilhada**, com status **por modelo** (a chave válida para a conta não garante modelo liberado).

**Experiência de interface em Settings > IA > NVIDIA:**
1. Campo único e seguro **API key NVIDIA** com Salvar / Alterar / Remover / Testar, sem mostrar o segredo salvo; permitir credenciais distintas opcionais por perfil.
2. Três cartões visíveis, habilitar/desabilitar, modelo/ID, modalidade suportada, status **Disponível / Indisponível / Descontinuado / Sem acesso / Não testado**, e botão **Testar chamada** (real, não apenas validar formato da chave).
3. **Aba "Chamada API (Node.js)"** para cada cartão: usuário pode escrever/editar o **prompt**, parâmetros compatíveis (`max_tokens`, temperatura, `stream`), selecionar modelo, montar mensagens JSON e visualizar **código Node.js completo**, com ações **Copiar código**, **Copiar cURL** (opcional), **Testar com backend** e **Copiar resultado**. Mostrar erros HTTP 401, 403, 404, 410, 429, 5xx sem falsos sucessos.
4. **Suporte a código Node personalizado**: além dos presets, permitir ao usuário colar/editar o formato de uma chamada customizada para outra IA, salvar como preset e testar sem gravar chave no snippet. Não executar JS arbitrário no navegador; funções personalizadas somente em executor backend isolado conforme seção seguinte.
5. **O código copiado nunca contém token real**: usar `process.env.NVIDIA_API_KEY` e indicar como defini-la no ambiente Node. O Editor faz chamadas internas pelo backend usando o cofre de credenciais. Nunca inserir chave em `localStorage`, commit, log, histórico MCP ou HTML HyperFrames.
6. Compatibilidade mínima do gerador: **Node.js 18+**, `fetch` nativo, JSON sem streaming por padrão (`stream: false`). Só exibir parâmetros particulares de cada modelo depois de validar a documentação; testes de conteúdo multimodal por modalidade, sem confundir `image_url` com upload de vídeo/áudio.
7. Na automação/HyperFrames, deixar escolher **Nemotron Omni para análise audiovisual**, **Kimi K3 para análise de imagens e geração de código** (somente se endpoint disponível), **Gemma 4 31B para texto/imagens e tarefas compatíveis**, com escolha manual ou fallback baseado em **capabilities realmente testadas**. Nunca afirmar que Kimi K3 lê vídeo diretamente.

**Modelo de código Node copiável:** `docs/nvidia-api-node.md` contém a referência de implementação e os três identificadores. O gerador na interface deve preencher automaticamente `model`, `messages` e parâmetros com base na escolha do usuário, sem expor credenciais.

**Testes obrigatórios deste recurso**
- [ ] Três cartões aparecem mesmo quando uma rota está descontinuada ou sem API.
- [ ] Uma mesma NVIDIA API key é armazenada com segurança e pode ser usada nos três, **se** autorizado pelo serviço.
- [ ] Teste de texto individual com cada ID registra status HTTP e erro real; no Kimi K3 `Deprecated`, mostrar status/alternativa, sem rotular falsamente como grátis.
- [ ] Botão **Copiar código Node.js** produz programa sintaticamente válido com `fetch`, variável de ambiente e modelo escolhido, sem segredo real.
- [ ] Usuário edita prompt e parâmetros, copia código atualizado e pode testar a mesma chamada pelo backend sem colocar chave no frontend.
- [ ] Modelos são selecionáveis em HyperFrames conforme capacidade documentada/testada; falha faz fallback ou erro compreensível, nunca edição fictícia.
- [ ] Gerador não afirma entrada de áudio/vídeo onde apenas texto/imagem foi verificado.

**Fontes primárias consultadas (a disponibilidade pode mudar):**
- Nemotron: https://build.nvidia.com/nvidia/nemotron-3-nano-omni-30b-a3b-reasoning
- Kimi K3: https://build.nvidia.com/moonshotai/kimi-k3
- Kimi K3 API Reference (documentação ≠ disponibilidade): https://docs.api.nvidia.com/nim/reference/moonshotai-kimi-k3-infer
- Gemma 4: https://build.nvidia.com/google/gemma-4-31b-it
- Políticas de prototipagem NVIDIA NIM: https://docs.api.nvidia.com/nim/docs/product

### Requisito OBRIGATÓRIO: opção "Personalizada" com editor e executor real de código Node.js COMPLETO

**Correção de escopo solicitada pelo proprietário:** "Personalizada" **NÃO é apenas um formulário URL/modelo/headers, um gerador de snippets, um template limitado nem um código para executar fora do Editor.** O usuário precisa **colar um script Node.js inteiro na caixa de texto e clicar em EXECUTAR**, como o exemplo fornecido com `import axios from 'axios'`, `headers`, `payload`, `async function main()`, `axios.post`, `console.log`, tratamento de erros e `stream`. O Editor deve realmente executar o código em backend/runner controlado, exibir o resultado e poder aproveitar a chamada como provedor IA para o HyperFrames.

#### Interface — Settings > IA > Chamada API > **Personalizada**

1. Manter dois modos distintos e visíveis: **Gerar código (Node.js)** para presets prontos e **Personalizada — colar/executar código Node.js**. Nenhum substitui o outro.
2. Área grande de edição com **código completo**, quebra de linha, realce de sintaxe JavaScript, número de linhas, scroll, colar código da documentação de fornecedores, erros por linha e autosave de rascunho seguro. **Não exigir que o usuário reescreva seu exemplo num formulário declarativo.**
3. **Campo Nome do provedor** e opção **Salvar como provedor personalizado**, com lista de scripts salvos, editar, duplicar, remover e escolher como destino de tarefas/HyperFrames.
4. Botões reais: **Validar sintaxe**, **Executar / Testar chamada**, **Cancelar execução**, **Salvar**, **Copiar código**, **Copiar resposta** e, quando aplicável, **Usar esta IA no HyperFrames**.
5. Painel de execução: status (não testado/executando/êxito/erro/cancelado), **stdout/stderr**, resultado JSON/texto, erro HTTP e status, tempo de resposta, início/fim, resposta de streaming progressiva; não marcar como conectado só porque código foi salvo.
6. **Scripts com `import axios from 'axios'` (ES modules) são requisito de aceitação**. Runner deve ter uma versão de Node.js documentada (Node 20+ recomendado), com o pacote `axios` previamente incluído e outras dependências apenas se explicitamente aprovadas/instaladas de modo controlado. Suportar `fetch` nativo e `async/await`. Não executar instalação de pacotes automaticamente ao colar código.
7. **Segredos**: interface para cadastrar `NVIDIA_API_KEY` e tokens dos demais serviços; runner recebe SOMENTE variáveis de ambiente autorizadas para aquele script. No código do usuário, preferir `process.env.NVIDIA_API_KEY`, nunca inserir segredo no texto salvo ou copiado. **Atenção: a string literal `"Bearer $NVIDIA_API_KEY"` do exemplo não expande variáveis em Node.js**. Exibir aviso e sugerir interpolação via template literal usando `process.env.NVIDIA_API_KEY` (exemplo completo em `docs/custom-node-api-runner.md`), com confirmação antes de ajustar o código; jamais substituir segredo no editor em texto claro.
8. **Entrada/saída para automação:** além do teste manual, estabelecer um contrato mínimo para usar o script como conector IA: entrada estruturada (prompt, mensagens, contexto visual/áudio autorizado, parâmetros), envio por parâmetros/variáveis controladas, e saída normalizada para o roteador. Aceitar retorno da função exportada ou capturar/parsear a saída declarada, **sem presumir que qualquer `console.log` seja uma resposta IA válida**. Quando o script só faz teste solto, pedir mapeamento da resposta antes de habilitar HyperFrames.
9. **Streaming**: suportar tanto `stream: false` e resposta JSON quanto `responseType: 'stream'` com processamento de chunks, cancelamento e limites. Não afirmar que todo provedor suporta streaming.
10. **Segurança necessária para executar código arbitrário**: executar apenas com autorização explícita, em **processo/contêiner isolado descartável**, sem permissões de administrador, sem volume/arquivos do host, sem Docker socket, sem execução de comandos de sistema, com CPU/RAM/tempo limitados, rede restrita a endpoints externos aprovados e proteção SSRF/DNS/redirecionamento. Não usar a mesma execução/processo do backend de credenciais ou do renderizador. Expor apenas os segredos autorizados por execução, redigir logs, limitar tamanho de saída, proteger contra abuso e impedir execução de scripts por clientes MCP/remotos sem autorização específica.
11. Mostrar erros de importação de dependência, sintaxe, token ausente, 401/403/404/429/5xx, bloqueio de rede e timeout **com mensagens compreensíveis**, sem mascarar como sucesso.
12. Persistir script/versionamento, escopo, variáveis permitidas e adaptador de resposta no backend; informar se o script salvo está testado e disponível para fallback do roteador IA.

#### Exemplo real de comportamento esperado

Usuário cola o exemplo NVIDIA `import axios from 'axios'; ... main().catch(...);` exatamente como um arquivo `.mjs`. Seleciona a credencial NVIDIA já salva, autoriza `integrate.api.nvidia.com`, valida/corrige o placeholder literal `$NVIDIA_API_KEY` para leitura segura de `process.env`, clica **Executar**, vê resposta ou erro HTTP real e pode salvar a chamada como **"Nemotron customizado"**. Se a saída puder ser adaptada a `AI Provider Router`, pode escolher essa IA para criar planos de edição/animações HyperFrames.

**Referência de UX, contrato e exemplo completo:** `docs/custom-node-api-runner.md`.

#### Critérios de aceitação obrigatórios (não basta gerador/copiar)

- [ ] O editor aceita **o código Node completo do exemplo do proprietário**, inclusive `axios`, `import`, `async/await`, JSON, `console.log` e `catch`.
- [ ] Botão **Executar** dispara execução REAL num runner isolado e mostra saída, erro e status HTTP; o código não fica meramente armazenado nem apenas copiável.
- [ ] Chave cadastrada na UI chega ao script como `process.env.NVIDIA_API_KEY` sem ser exibida no código ou logs; snippet literal `$NVIDIA_API_KEY` recebe aviso de que não é expansão automática.
- [ ] Modo **Personalizada** funciona para outros fornecedores, com endpoint e credenciais próprios, sem restringir o usuário a NVIDIA.
- [ ] Scripts podem ser salvos, reabertos, testados, duplicados e usados como provedores HyperFrames **quando saída/capacidade forem compatíveis**.
- [ ] Testes cobrem resposta JSON, streaming, importação de `axios`, falta de chave, dependência não permitida, timeout, cancelamento, URLs internas bloqueadas e isolamento do host.
- [ ] Gerador Node.js dos três presets NVIDIA **continua existindo separadamente** da caixa de código executável.



### Arquitetura

- Serviço **AI Provider Router** exclusivamente backend; interface padronizada de capabilities, modelos, invocação, limites, erro e cancelamento.
- Credenciais em cofre/variáveis protegidas no servidor, mascaradas na UI, nunca incluídas no projeto, no browser bundle, nos logs ou na timeline.
- Distinguir falhas **retriáveis** (timeout/5xx/429, com backoff e respeito ao Retry-After) de falhas **não retriáveis** (sem permissão, parâmetros inválidos, custo bloqueado); circuit breaker e cooldown.
- Persistir **jobs estruturados**, checkpoints e eventos: job ID, snapshot/revisão do projeto, etapa executada, entrada saneada, saída validada, ações já confirmadas e ações pendentes.
- **Fallback não “continua magicamente” uma geração interrompida.** A transferência acontece no último checkpoint validado; o novo modelo recebe um resumo de estado, dados necessários e o contrato de saída. Respostas parciais inválidas são descartadas.
- JSON/schema de plano com validação estrita, operação idempotente quando aplicável, limite de tentativas, prevenção de duplicidade e aprovação antes de mutação da timeline; **revalidar F01 quando a proteção existir (fase 7)**.
- Concorrência: fila por projeto, lock de versão/revisão otimista, interrupção/cancelamento, persistência após reload; não deixar duas IAs editarem o mesmo projeto simultaneamente sem isolamento.
- Verificar privacidade: arquivos de mídia NÃO devem ser enviados à nuvem por padrão; solicitar opt-in por tipo de mídia.
- Observabilidade sem vazamento: métricas de latência, quantidade de tokens/custo quando fornecidos, motivo do fallback e logs redigidos.

### Kimi K3.1 Pro — NVIDIA vs. Moonshot (verificação documental em 13/11/2026)

**Modelo:** `kimi-k3.1-pro` (Moonshot) / `moonshotai/kimi-k3.1-pro` (identificador indicado pela referência NVIDIA). Usar IDs exatos da rota escolhida, **não trocar prefixes indiscriminadamente**.

**ATENÇÃO — endpoint NVIDIA ainda não é integrável por API programática:** apesar da página Build oferecer playground/indicar "Free Endpoint", o exemplo da própria página https://build.nvidia.com/moonshotai/kimi-k3_1-pro declara: **"API access for this model is not available yet"**, e diz que nenhuma chave autoriza acesso programático. A referência técnica da NVIDIA descreve o modelo, mas **não comprova acesso liberado**. Portanto, mostrar NVIDIA/Kimi como **"aguardando API"**, sem fazer chamadas fictícias ou marcá-lo como conectado; liberar somente após **smoke test autenticado real e atualização da disponibilidade**.

**Alternativa concreta já documentada: Moonshot API oficial**
- Plataforma/chave: https://platform.kimi.ai/ (campo `MOONSHOT_API_KEY` na interface).
- Base URL: `https://api.moonshot.ai/v1`.
- Endpoint de chat: `POST https://api.moonshot.ai/v1/chat/completions`.
- Model ID: `kimi-k3.1-pro` (e `kimi-k3.1-pro-highspeed` opcional, se habilitado pelo plano).
- Autenticação no servidor: `Authorization: Bearer <MOONSHOT_API_KEY>`.
- **Entende vídeo como entrada e produz texto, NÃO renderiza vídeo:** a API oficial documenta upload de vídeo com `purpose: "video"`, depois envio de `{ type: "video_url", video_url: { url: "ms://<id-do-arquivo>" } }` dentro de `messages[].content`; `ms://` é **exclusivo do armazenamento Moonshot**, não uma URL genérica da NVIDIA.
- A documentação oficial aceita MP4/WebM e vários outros formatos na **Moonshot**; vídeo e imagens podem consumir muitos tokens. Fazer estimativa de custo/quota, perguntar antes de upload, mostrar progresso e limpar arquivos remotos após o job se possível.
- **Kimi K3.1 Pro requer liberação da conta e cobrança por uso**; o quickstart oficial informa recarga mínima de US$ 1 para liberar esse modelo (verificar regras vigentes na ativação). Não prometer API gratuita para uso contínuo.
- **Checagem de vídeo:** se a rota NVIDIA suportar futuramente vídeo, validar **formato real do payload** e upload da NVIDIA; a referência atual `integrate.api.nvidia.com/v1/chat/completions` documenta `image_url`, mas não demonstra o `video_url` da Moonshot. Não presumir equivalência.
- **Áudio:** a documentação de entrada visual não confirma que Kimi transcreva/entenda o áudio do vídeo. Para sincronização de HyperFrames, manter análise de trilha, batidas/energia e transcrição **por ferramentas próprias/autorizadas**, fornecendo os resultados com timestamps. Não alegar compreensão de áudio nativa até teste/documentação específicos.

**Referências verificadas**
- NVIDIA Build/Playground: https://build.nvidia.com/moonshotai/kimi-k3_1-pro
- NVIDIA model card: https://docs.api.nvidia.com/nim/reference/moonshotai-kimi-k3_1-pro
- NVIDIA endpoint de referência (disponibilidade não garantida): https://docs.api.nvidia.com/nim/reference/moonshotai-kimi-k3_1-pro-infer
- Moonshot guia K3.1 Pro e endpoint: https://platform.kimi.ai/docs/guide/kimi-k3-1-pro-quickstart
- Moonshot envio de vídeo e imagens: https://platform.kimi.ai/docs/guide/use-kimi-vision-model

**Critérios de aceitação extras para F03**
- [ ] UI distingue claramente **"Kimi via NVIDIA: indisponível"** de **"Kimi via Moonshot: não configurado / testado / conectado"** e mostra endpoint/modelo reais.
- [ ] Adicionar chave Moonshot, testar inferência de texto com `kimi-k3.1-pro` e exibir custo/erro sem mostrar segredo; não considerar sucesso apenas ao salvar chave.
- [ ] Testar, **com autorização explícita**, upload de um MP4 curto e solicitação multimodal `video_url` pela Moonshot, incluindo limpeza posterior do arquivo; marcar capacidade `video_input=true` só após teste do provedor.
- [ ] Fallback não manda vídeo bruto para um modelo só textual; em falta de visão, usar frames/transcrição autorizados ou informar limitação.

### NVIDIA: condição real, não promessa

A NVIDIA documenta acesso gratuito a endpoints NIM para **prototipagem** mediante Developer Program, o que **não equivale** a APIs irrestritas, disponibilidade para qualquer modelo ou uso gratuito ilimitado em produção. Conferir elegibilidade, quotas, termos, modelos e tarifas atuais antes de ativar.

Fonte oficial: https://docs.api.nvidia.com/nim/docs/product

### Critérios de aceitação

- [ ] Usuário cadastra e testa Ollama, **presets NVIDIA Nemotron 3 Nano Omni, Kimi K3 e Gemma 4 31B**, **Moonshot/Kimi K3.1 Pro** (rota independente), OpenAI, Anthropic, DeepSeek e pelo menos **uma IA personalizada por adaptador JS/Node**, com token quando necessário e disponibilidade real do endpoint.
- [ ] Ranking e escolha de modelo persistem por usuário/servidor, com configuração clara.
- [ ] Em falha retriável, um segundo provedor compatível recebe somente o estado validado e conclui o próximo passo.
- [ ] Erros de autenticação, custo ou capacidade inadequada produzem mensagens compreensíveis sem loop infinito.
- [ ] Nunca expor chaves no navegador, código-fonte, logs ou histórico MCP.
- [ ] A IA não aplica plano não validado; após F01 (fase 7), também deve respeitar itens protegidos.
- [ ] Job pode ser retomado após reiniciar a interface sem repetir ações já aplicadas.

**Áreas iniciais:** apps/web/src/automation, apps/web/src/app/api/automation, apps/web/src/server-automation, apps/web/src/env, apps/mcp/src/server.ts, componentes da área de Settings.

---

## F04 — HyperFrames dentro de IA & Automação (FASE 3)

> **Status da branch `teste/implementacao` (19/11/2026):** **PARCIAL EM TESTE: componentes de texto por batidas + composição HTML/CSS editável e gerada por IA a partir de transcrição semântica Parakeet/Whisper e contexto da timeline; CLI oficial empacotada na própria imagem `web` executa sob demanda, renderiza WebM e insere como clipe de vídeo, com fontes HTML/CSS salvas nos parâmetros do clipe. Ainda não homologados: build da imagem web com CLI e E2E, alfa no navegador/export, preview por seek, JS arbitrário, mídias externas, edição DOM por objeto e E2E. Consulte `docs/hyperframes-integration.md`.** Não declarar concluído sem testes e aceites; a auditoria antiga reflete a `main` antes desta implementação.

**Prioridade imediata após o roteador IA:** confirmar e reaproveitar o que já estiver construído de HyperFrames, conectá-lo aos provedores da fase 2 e colocá-lo para funcionar na edição e na exportação. **Não depender de F01**, F09 ou F08.

### Posição exigida

Na aba **IA & Automação**, manter Assistente e Auto Cut. **Depois do bloco Auto Cut**, ao rolar para baixo, mostrar uma seção expansível ou subaba **HyperFrames**; a lista deve permitir rolagem independente quando necessário.

### Fluxos pretendidos

1. Criar uma **composição animada** com HTML/CSS/JS e/ou por instrução textual à IA.
2. Escolher duração, resolução, FPS, fundo transparente quando disponível e **orientação horizontal/vertical** com presets **16:9 e 9:16** mais formato personalizado.
3. Editar/visualizar propriedades e templates: títulos, lower thirds, anúncios, stickers animados, contadores, banners, composição de GIF/HTML, overlays para vídeo.
4. Pré-visualizar com controles Play/Pause/Seek e inserir a composição como um **clipe temporizado na timeline** do Editor.
5. Movimentar, cortar duração, organizar sobre outras faixas, pré-compor, alterar escala e parâmetros; **após a fase 7**, respeitar também F01.
6. **Usar a camada de áudio da timeline para criar e sincronizar animações**: leitura de waveform/energia, batidas e marcações temporais; opcionalmente fala/transcrição com consentimento, para orientar a geração de elementos por IA.
7. **Exportar vídeo e áudio sincronizados**, incluindo o som da timeline e eventual áudio próprio da composição sem duplicação, com alinhamento de início/fim, FPS e offset.
8. Garantir reprodução e exportação em **horizontal (16:9) e vertical (9:16)** com o mesmo enquadramento visto no preview.
9. Permitir que IA gere/edite **uma representação declarativa de composição** e solicite renderização; sempre exigir revisão e permitir desfazer.
10. Guardar templates reutilizáveis locais, com miniaturas e metadados de versão. Criar no futuro biblioteca ORUME para anúncios de live.

**Integração com scripts personalizados de F03:** o seletor IA do HyperFrames deve listar os **provedores personalizados salvos e testados**, não só NVIDIA/Moonshot/OpenAI. Ao usar o script, enviar ao runner parâmetros da tarefa e contexto de vídeo/áudio explicitamente autorizado, normalizar a resposta num plano de edição validável e permitir prévia/aprovação. Se o script apenas imprime informação sem contrato de saída, avisar que ele serve para teste manual até configurar o adaptador.

### Configuração da IA no próprio bloco HyperFrames

- Dentro da seção **HyperFrames**, imediatamente abaixo dos controles de **Gerar com IA**, incluir painel compacto **IA conectada** com seletor de provedor/modelo, estado **Conectado / Não configurado / Indisponível**, botão **Configurar API** e **Testar conexão**.
- No primeiro uso, permitir cadastrar o segredo diretamente em um modal dessa seção, reutilizando o armazenamento e as validações de **F03**. Nunca obrigar o usuário a abrir `.env`, Docker ou código-fonte para adicionar uma chave.
- Permitir escolher entre **Automático (NVIDIA disponível -> Moonshot/Kimi -> OpenAI -> Claude -> DeepSeek -> Ollama)** e **Manual**, com mensagens claras para falha/limites/quotas, aprovação de custos e compatibilidade de modelo com geração de composição. O modelo específico **Kimi K3.1 Pro via NVIDIA** fica indisponível enquanto não existir API liberada; selecionar o Kimi via Moonshot quando configurado.
- Geração de HTML/CSS/JS e planos de alteração passam por backend F03, sanitização, prévia e aprovação; **na fase 7**, integrar também as proteções F01. **A chave jamais deve ser interpolada no HTML/JS gerado**.

### Plano de edição automática com Kimi K3.1 Pro e HyperFrames

**Objetivo funcional:** botão **"Analisar vídeo e criar animações com IA"** na seção HyperFrames, com modelo/provedor configurável. A IA **propõe** edições; o Editor valida, pré-visualiza, aplica à timeline e renderiza. O Kimi não modifica MP4 diretamente, não gera vídeo como saída e não executa HTML no cliente com credenciais.

Fluxo:
1. Usuário seleciona vídeo/clipe(s), escopo, orientação (16:9 ou 9:16) e estilo de edição (ex.: memes, legendas, transições, overlays). Exibir estimativa de custo antes de enviar mídia.
2. No backend, extrair metadados, duração, FPS, dimensões e **trilha de áudio**. Detectar batidas/energia, obter transcrição com timestamps quando disponível e selecionar quadros relevantes. **Não assumir que a entrada de vídeo carrega áudio interpretável pelo Kimi**.
3. Com consentimento explícito para enviar mídia a serviço externo, usar Moonshot `kimi-k3.1-pro`: upload permitido de MP4/WebM, referência `ms://<file-id>`, contexto com transcrição/tempos e instrução de edição. Se vídeo não for suportado pela rota atualmente configurada, recorrer a frames autorizados e texto estruturado. **NVIDIA/Kimi só é opção quando sua API for comprovadamente liberada.**
4. Solicitar ao modelo **plano estruturado** por intervalos de tempo (start/end/asset/tipo de overlay/duração/posição/ritmo e transcrição vinculada) e **composições HTML/CSS/JS HyperFrames** ou representação declarativa compatível. Validar JSON Schema/contrato, limites, assets, permissões e sincronização em servidor; nunca executar código arbitrário gerado sem sandbox.
5. Mostrar prévia/diff e pedir confirmação antes de criar clipes HyperFrames, textos, stickers ou ações de timeline. Preservar reversibilidade, escopo e projeto original.
6. Renderizar no pipeline próprio do Editor/HyperFrames com áudio original/mix correto em **horizontal e vertical**, comparando preview e export. Salvar checkpoint para fallback de IA e limpeza de arquivos remotos.
7. Permitir ajuste manual e replanejamento de um trecho sem pagar/processar todo o vídeo de novo; exibir custos, tokens e motivo de falhas.

**Separação de responsabilidades:**
- **Kimi (Moonshot/NVIDIA se disponível):** compreensão visual, identificação de momentos, planejamento temporal, geração de instruções/código HyperFrames e, quando compatível, chamadas estruturadas de ferramentas.
- **Serviços locais ou modelos adequados:** separação de áudio, transcrição, detecção de beats, metadados, cortes de frame e cálculo de timestamps.
- **Editor + HyperFrames:** aplicação de alterações, criação dos clipes, preview, sincronização, composição e exportação final de vídeo/áudio.

**Critérios de aceitação extras para F04**
- [ ] Um vídeo autorizado curto gera proposta de pelo menos um clipe HyperFrames com **start/end** verificáveis e áudio alinhado; usuário pode aprovar ou rejeitar antes de alterar timeline.
- [ ] Mesmo projeto testa **16:9 e 9:16** com preview/export consistentes.
- [ ] Execução sem acesso à NVIDIA funciona com **Kimi via Moonshot** quando configurado e aprovado; falha de API retorna mensagem legível, não uma animação fictícia.
- [ ] Envio de MP4 à nuvem exige consentimento explícito e sinalização de custos; não incluir chaves no HTML da composição.
- [ ] Falha de análise visual não inviabiliza edição manual nem corrompe projeto, e serviço não presume análise de áudio nativa.

### Integração técnica proposta

- Validar licença/versão da distribuição HyperFrames e compatibilidade com Node/Bun e ambiente Docker.
- Pesquisar uso combinado dos pacotes documentados:
  - **@hyperframes/studio**: editor/preview incorporável;
  - **@hyperframes/core**: parsing, validação e composição estruturada;
  - **@hyperframes/player**: reprodução de composições;
  - **@hyperframes/producer** ou CLI: conversão HTML -> MP4/WebM via FFmpeg.
- Não simplesmente colocar outro editor desconectado: criar **HyperFramesClip** ou objeto de composição associado a assets/versionamento e timeline.
- Mapeamento temporal: frame rate, início/fim, keyframes, transições, trilhas de áudio, sincronização A/V, waveform/beat markers, dimensões **16:9/9:16**, offset de tempo.
- Estratégia de render: composição HTML segura -> serviço isolado/captura determinística -> asset cacheado com hash -> compositor da timeline -> export final.
- Pré-renderizar quando a renderização interativa ficar pesada. Invalidar cache quando composição, fonte, duração, tamanho ou parâmetros mudarem.
- Isolar HTML/JS de terceiros em sandbox, com allowlist de recursos e sem acesso à rede interna, tokens ou filesystem do host. Definir política CSP; proibir scripts arbitrários não confiáveis por padrão.
- Quando uma composição tiver assets remotos, exigir resolução prévia ou mostrar dependência externa e seus efeitos na exportação.

### Critérios de aceitação

- [ ] HyperFrames aparece abaixo de Auto Cut com rolagem funcional.
- [ ] Composição HTML pode ser criada, editada, pré-visualizada e adicionada à timeline em **16:9 e 9:16**.
- [ ] Render e preview exibem mesmos elementos, tempos e posições em testes determinísticos.
- [ ] Render final em **horizontal ou vertical** funciona sem gravar a tela e preserva sincronismo de áudio da timeline.
- [ ] Undo/Redo funciona para composições; integração à proteção de F01 será feita depois, na **fase 7**.
- [ ] Conteúdo malicioso e URLs internas não obtêm acesso à infraestrutura.

**Referências oficiais:**
- https://hyperframes.app/docs/5-packages/studio
- https://hyperframes.app/docs/5-packages/core
- https://hyperframes.app/docs/5-packages/producer
- https://hyperframes.app/docs/3-guides/4-rendering

---

## F07 — Links: YouTube, Twitch, Pinterest/GIF, arquivos externos e iframe (FASE 4 — essencial)

> **Status da branch `teste/implementacao` (19/11/2026):** **PARCIAL: painel Links com prévias YouTube/Twitch e importação direta autorizada por CORS; pendentes fontes adicionais e testes de export/licenciamento.** Não declarar concluído sem testes e aceites; a auditoria antiga reflete a `main` antes desta implementação.

**Objetivo imediato:** carregar fotos, GIFs e vídeos diretamente de links permitidos; permitir prévia de **vídeos YouTube, Twitch e lives** dentro do editor. A aba é parte central do fluxo de edição, **não depende de F01**. Distinguir claramente `visualizável`, `importável` e `exportável`: embeds de players podem funcionar como prévia mas não podem ser presumidos exportáveis ou baixáveis.

### Nova aba **Links**

Adicionar seção de mídia **Links** no painel de assets, com input para URL, identificação do tipo, validação, preview e modalidades distintas:

| Tipo | Comportamento proposto | Exportabilidade |
|---|---|---|
| URL direta de arquivo MP4/WebM/MP3/WAV/GIF/PNG etc. | Importar asset autorizado (servidor ou upload) e adicionar à timeline | Sim, se arquivo obtido e decodificado legalmente |
| YouTube | Player incorporado oficial para consulta/prévia; opção de obter arquivo original por **canal de entrega autorizado** pelo titular | Não prometer capturar vídeo do player incorporado no render |
| Twitch | Player/clip embed conforme SDK e termos; para mídia própria, usar método oficial/autorizado de obtenção | Somente com asset exportável autorizado |
| Pinterest | Link externo/pin/preview, resolver GIF/mídia quando existir URL do arquivo com permissão de uso | Sim somente com asset local válido e direitos adequados |
| Redes sociais/posts | Prévia incorporada se permitida pelo site | Não garantida; fallback visual autorizado/estático |
| Iframe/website | Elemento “Web embed” com URL/tempo/escala/posição, avisos de suporte | Apenas se captura server-side autorizada, segura e reprodutível |

### Interface e fluxo

1. Usuário cola URL.
2. O backend classifica fonte com **adaptadores por provedor**, valida URL e direitos declarados, consulta metadados permitidos.
3. O UI informa explicitamente: **“Visualizável”**, **“Importável”**, **“Exportável”** ou **“Não suportado”** (atributos independentes).
4. Usuário escolhe **Adicionar ao projeto** ou **Inserir na timeline**; item visual tem início, duração, dimensões, crop, posição e opções de refresh.
5. GIF deve se comportar como mídia animada (loop, velocidade, duração e transparência quando disponível), não como imagem estática.
6. Para iframe, disponibilizar campo URL e modos: visualização interativa; snapshot estático quando autorizado; captura determinística de página **somente** quando suportada.
7. Projetos salvos devem preservar URL, licença/declaração de direitos, tipo de origem e asset resolvido; ao reabrir, não depender silenciosamente de URL que expirou.

### Limitações técnicas e jurídicas inegociáveis

- **Iframe não é arquivo de vídeo.** Nem todo site permite incorporação (CSP frame-ancestors / X-Frame-Options), e um iframe visível na UI **não será automaticamente renderizável** num MP4 local.
- Conteúdos cross-origin e embeds podem impor CORS, DRM, cookies, autenticação, anúncios, navegação, bloqueio de autoplay e conteúdo variável. Nunca remover restrições por artifício.
- **YouTube:** a API oficial de embed serve para reprodução; políticas de API restringem baixar/importar/armazenar conteúdo audiovisual sem aprovação. Não implementar um “baixar qualquer link” baseado em extractor para contornar regras.
- O mesmo cuidado vale para Twitch, Pinterest e demais plataformas: verificar termos e direitos de cada caso e fornecer caminho para importar **arquivo próprio/fornecido legalmente**.
- Para páginas de terceiros, capturas no servidor só quando houver autorização, isolamento, recursos acessíveis e tempo de render previsível; se não, o item permanece somente prévia, com aviso antes de exportar.
- Segurança: proteção anti-SSRF (bloquear localhost, IPs privados/metadata e redirects perigosos), tamanho/duração máximo, MIME real, quotas, antivírus quando necessário, sandbox do render, sanitização de links e rate limits.

### Critérios de aceitação

- [ ] Aba Links com input e detecção do tipo de URL.
- [ ] URLs diretas de **foto/imagem (PNG/JPEG/WebP), MP4 e GIF** autorizado são importadas para a timeline e renderizam.
- [ ] GIF animado com loop, timing e transparência compatíveis.
- [ ] **YouTube, vídeos/lives Twitch** abrem em embed oficial quando permitido; informar que visualização não significa que o vídeo possa ser exportado no MP4 sem asset e direitos válidos.
- [ ] Link Pinterest não promete GIF caso o pin não exponha arquivo permitido.
- [ ] Iframe retorna aviso quando o site bloqueia incorporação; render não produz vídeo vazio silenciosamente.
- [ ] Falhas de URL, permissão, CORS, timeout e export mostram diagnóstico claro.
- [ ] Testes de SSRF, URLs encurtadas/redirects e embeds maliciosos passam.

**Referências:** 
- https://developers.google.com/youtube/iframe_api_reference
- https://developers.google.com/youtube/terms/developer-policies
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/frame-ancestors

---

## F05 — Stickers: apenas corrigir scroll (FASE 5)

> **Status da branch `teste/implementacao` (19/11/2026):** **IMPLEMENTADO NO CÓDIGO, VALIDAR: contenção de altura/scroll independente e touch-pan-y; validar navegador desktop/mobile.** Não declarar concluído sem testes e aceites; a auditoria antiga reflete a `main` antes desta implementação.

**Decisão:** não modificar categorias, catálogo, aparência, busca nem organização do painel Stickers. A única mudança solicitada é **corrigir a rolagem vertical**: ao ter muitos itens, a lista cresce, mas não permite rolar até o fim.

### Investigação e correção restrita

- Reproduzir bug com muitos stickers e viewport pequeno.
- Corrigir altura e overflow do contêiner correto; inspecionar `min-h-0`, layout flex, barras de abas e sobreposição.
- Permitir rolar por mouse, touchpad, toque e teclado; manter busca e categorias visíveis.
- Não introduzir nova aba Stickers, bibliotecas extras, redesign, imagens ou filtros além do necessário para solucionar o bug.

### Critérios de aceitação

- [ ] Scroll chega do primeiro ao último sticker.
- [ ] Abas, catálogo, busca, drag-and-drop e visual existentes permanecem iguais.
- [ ] Sem regressão em telas menores.

**Áreas iniciais:** `apps/web/src/stickers/components/assets-view.tsx` e ancestrais do layout.

---

## F09 — MCP externo via ngrok, controlado pela interface (FASE 6)

> **Status da branch `teste/implementacao` (19/11/2026):** **PARCIAL: ngrok agent em contêiner opcional e botão para ativar/desativar túnel exclusivamente MCP; falta teste público/HTTPS/autenticação e fail-safe.** Não declarar concluído sem testes e aceites; a auditoria antiga reflete a `main` antes desta implementação.

**Ordem:** executar depois de F05 e antes de F01 e F08. A fase 6 reaproveita o cofre de credenciais de F03 e aplica permissões atuais sem esperar o sistema de bloqueio de camadas. Atualizar política de proteção quando F01 for implementada.

### Objetivo e restrição obrigatória

Permitir que clientes MCP externos autorizados (incluindo agentes de IA em outra rede) se conectem ao **MCP Streamable HTTP já existente** para ler o projeto e aplicar edições no editor aberto. **Não substituir o endpoint LAN, não criar ponte MCP de outro fornecedor e não usar Cloudflare, Tailscale ou outro túnel: o único provedor de túnel remoto nesta feature é o ngrok.** O túnel não significa, por si só, disponibilizar a interface web completa do editor em outra rede: isso seria outro escopo, com autenticação própria.

### Localização e experiência de uso

- Na aba existente **MCP**, inserir no topo um controle visível **Acesso pela rede / ngrok**. Preservar status atual do servidor, URL MCP LAN, bearer token e bloco de configuração copiável.
- Apresentar **dois endereços distintos**, cada um com botão Copiar e com sua configuração MCP pronta:
  1. **MCP local (LAN):** URL atual `http://IP_DA_REDE:3101/mcp`, sempre disponível enquanto o serviço local estiver ativo.
  2. **MCP externo (ngrok):** `https://DOMINIO_REAL_GERADO_PELO_NGROK/mcp`, exibido **somente depois que o túnel estiver realmente ativo e testado**. Nunca inventar uma URL ou mostrar o endereço LAN como se fosse externo.
- Botões **Iniciar túnel**, **Desligar túnel**, **Copiar URL externa**, **Copiar configuração MCP remota** e **Testar conexão**; estado visível: Desligado, Iniciando, Online, Desligando, Erro. Mostrar último erro e opção Tentar novamente.
- Área recolhível **Configurar ngrok** dentro da própria aba: **Authtoken do agente** (necessário para abrir o túnel), **API Key ngrok** (somente quando for necessária para gerenciar recursos da conta; não exigir para o túnel simples), domínio reservado opcional **se a conta permitir**, Salvar / Testar credenciais / Trocar / Remover e indicação de limites/plano. Incluir links oficiais para obtenção de cada segredo.
- Exibir o **caminho /mcp**, transporte **Streamable HTTP**, indicador de autenticação, origem do serviço e aviso de que o editor/sessão deve permanecer aberto para comandos interativos. O fluxo de cópia deve usar a URL efetivamente retornada pelo ngrok, sem adivinhar subdomínio.
- Diferenciar explicitamente **acesso ao MCP por IA remota** de **acesso ao editor web por navegador**. O túnel padrão expõe apenas o MCP da porta 3101, **não** o frontend na porta 3100 nem endpoints n8n.

### Implantação e comportamento do túnel

- O backend administra o agente ngrok (SDK oficial ou processo gerenciado verificado na plataforma/contêiner), direcionando o tráfego HTTPS externo ao serviço MCP interno na **porta 3101**. No Docker Compose, resolver corretamente os endereços internos; no Windows, documentar a opção de execução e sua persistência.
- O botão liga/desliga deve iniciar ou encerrar **efetivamente a sessão ngrok**, com idempotência, mutex/controle de processo e limpeza após falha. Desligar deve derrubar o acesso externo sem interromper o MCP LAN nem o editor.
- Consultar o ngrok para recuperar **URL pública real e status atual**. Ao reiniciar o serviço, reconciliar o estado; não mostrar “Online” por haver processo vivo sem teste do encaminhamento. Reconexões não devem criar túneis duplicados.
- Permitir definir se o túnel volta ativo após reiniciar (padrão **desligado**), persistindo somente a preferência; nunca ligar o túnel silenciosamente após reset/erro de autenticação.
- Preservar transporte MCP Streamable HTTP, métodos, headers, requisições longas e streaming conforme comportamento do servidor. Verificar compatibilidade do cliente MCP remoto com autenticação por Bearer/custom headers; alguns clientes podem exigir transporte ou autenticação específica.
- Configurações copiáveis para **LAN** e **Remoto** não devem conter segredos por padrão: oferecer ação separada e explícita **Copiar com token** com alerta de confidencialidade. Em caso de troca/revogação de token, as configurações copiáveis devem refletir a nova credencial apenas após autenticação.

### Credenciais e segurança obrigatória

- **Authtoken ngrok não é API Key ngrok.** O authtoken autentica o agente que cria o túnel; a API Key administra recursos via API. Campos independentes e opcionais conforme necessidade, nunca solicitar uma API Key para substituir indevidamente o authtoken.
- Reutilizar o cofre de credenciais backend de F03, com escopo de administrador, masking, rotação, remoção, redaction de logs e sem retornar valores em GET. Não guardar chaves em localStorage, payload do projeto, bundles, logs, erros, MCP outputs ou GitHub.
- **Pré-requisito de exposição pública:** bearer token MCP próprio, forte e rotacionável, desvinculado de `BETTER_AUTH_SECRET`. O Compose atual deriva `OPENCUT_AUTOMATION_TOKEN` de `BETTER_AUTH_SECRET`; separar esses valores antes de publicar o túnel. Não usar credencial administrativa genérica como chave pública.
- Aplicar autenticação e autorização em **todas as ferramentas MCP e endpoints relevantes**, não apenas na interface. Impedir acesso anônimo, reforçar controles contra brute force, limitar taxa, validar Origin/Host quando pertinente e reduzir superfície de rede. Em caso de credencial ausente/segurança falha, **bloquear o botão Iniciar** com orientação para resolver.
- Separar, quando viável, token de leitura de token com permissão de **editar/exportar** e oferecer revogar/rotacionar sessões. Alterações remotas exigem validação de plano, confirmação de ações sensíveis e auditoria; **após a fase 7**, passam a respeitar também F01.
- Exibir alerta ao ativar: **“O MCP ficará acessível pela internet para quem possuir as credenciais autorizadas.”** Não divulgar link e token juntos em prompts, vídeos, prints ou repositório.
- Encerramento do túnel deve invalidar rota remota ativa; um domínio reservado pode permanecer reservado na conta, mas não deve estar encaminhando para a aplicação após desligar.
- Tratar limites, disponibilidade e custos ngrok de acordo com a conta real; não pressupor domínio estático ou recursos pagos no plano gratuito.

### Critérios de aceitação

- [ ] Aba MCP exibe URL LAN e, após ativação bem-sucedida, URL pública ngrok HTTPS distinta, ambas com ações Copiar/Configuração.
- [ ] Usuário configura **Authtoken** e, se realmente necessário, **API Key ngrok** diretamente na UI; segredos nunca retornam em leitura.
- [ ] Botões Iniciar/Desligar executam operações reais, são idempotentes e exibem status/erros confiáveis.
- [ ] MCP remoto autenticado lê a sessão e executa comandos permitidos, inclusive após atravessar o ngrok, sem alterar o comportamento LAN.
- [ ] Sem token MCP dedicado ou com autenticação mal configurada, o túnel **não inicia**.
- [ ] Desligar encerra o acesso externo mas preserva serviços/URLs LAN; reinício respeita a política de não reativação automática.
- [ ] O frontend web, a API geral e os webhooks n8n **não** ficam expostos acidentalmente pelo túnel MCP.
- [ ] MCP remoto, IA e ações globais exigem confirmação, autorização e logs sanitizados; respeitarão também F01 após a fase 7.
- [ ] Testes de URL dinâmica/reservada, perda de conexão, troca de chaves, 401/403, vários cliques, reinício Docker/Windows e streaming MCP.
- [ ] Guia PT-BR de configuração e revogação, com aviso de custos e segurança, acompanhado de teste real cliente externo.

**Áreas iniciais:** componentes da aba MCP atualmente utilizada pelo editor (reidentificar no código antes de implementar), `apps/mcp/src/server.ts`, transporte HTTP do MCP, `docker-compose.yml`, serviços/backend de integrações e credenciais, `docs/lan-automation.md`.

**Fontes primárias para implementação:**
- https://ngrok.com/docs/start
- https://ngrok.com/docs/gateway/endpoints/http
- https://ngrok.com/docs/gateway/endpoints/agent-cli-quickstart

---

## F01 — Proteção de camada/clipe contra edição geral (FASE 7 — penúltima do ciclo prioritário)

> **Status da branch `teste/implementacao` (19/11/2026):** **PARCIAL: flag persistente 🔒 com bloqueio inicial de updates/move/split/delete; faltam todas as rotas de alteração, duplicação, efeitos e testes E2E.** Não declarar concluído sem testes e aceites; a auditoria antiga reflete a `main` antes desta implementação.

**Regra:** implementar este recurso **somente após F02, F03, F04, F07, F05 e F09**. Não é dependência para nenhum deles. Ao adicionar bloqueio, integrar retroativamente com comandos de edição, IA, MCP e HyperFrames já existentes, preservando compatibilidade e Undo/Redo.

### Experiência de uso

- Na lateral de cada **layer/faixa** da timeline, adicionar botão com cadeado/escudo e tooltip **“Não afetar por edição geral”**.
- Oferecer mesma ação no menu contextual do clipe ou seleção de clipes.
- Estados claros: **Livre**, **Protegido contra edição geral** e **Proteção herdada da faixa**; ícone visível mesmo com painel compacto.
- Quando protegido, o item deve permanecer **inalterado** diante de comandos globais: normalizar, Auto Cut, ajuste de proporção, efeitos em massa, IA, MCP, transições em massa, alinhamento automático, exclusões gerais etc.
- A proteção de **faixa** tem precedência e protege todos os seus clipes; desmarcar clipe isolado não pode ultrapassar faixa protegida.
- Edição manual explícita de item protegido deve solicitar **desbloqueio antes de alterar**; não remover proteção silenciosamente.
- A opção “proteger seleção”, com indicador de quantidade, deve ficar disponível no menu de contexto.

### Semântica obrigatória

- Modelar proteção persistente no documento para faixa e elemento (ex.: globalEditProtected; nome final sujeito à modelagem).
- Definir um serviço/predicado central de permissão para alterações com contexto: origem (manual/global/IA/MCP), alvos, tipo de comando e estado de proteção.
- **Não basta desativar botões de UI:** validar novamente no command handler e na aplicação dos planos IA/MCP. Backend e render não devem ignorar os flags.
- Antes de executar operações globais, criar snapshot dos alvos elegíveis e dos protegidos; exibir quantidade: “X elementos serão modificados; Y protegidos serão ignorados”.
- Auto Cut exige atenção adicional: **não encurtar, mover, dividir ou desalinhar** elementos protegidos. Em cortes de silêncio que alteram a duração da timeline, não deslocar material protegido sem autorização. Se houver conflito estrutural, bloquear o corte específico, informar o motivo e permitir ajustar a seleção; não prometer que basta “pular” o clipe.
- Em operações de resize de canvas, a cena/projeto pode mudar, mas posição, tamanho, keyframes e transform dos elementos protegidos devem permanecer matematicamente inalterados; avisar sobre possível perda de enquadramento.
- Preservar status na duplicação, salvamento, importação/exportação do projeto, undo/redo e reconstrução do histórico.
- Proteções não são DRM: servem para garantir comportamento do editor, não para impedir que o proprietário altere o arquivo de origem.

### Critérios de aceitação

- [ ] Botão visível por faixa e ação por clipe/seleção.
- [ ] Uma faixa protegida permanece bit a bit igual em suas propriedades após ações gerais (exceto dados voláteis de UI).
- [ ] Auto Cut não altera nem desloca mídia protegida e informa conflito.
- [ ] Chamadas MCP e planos IA respeitam exatamente as mesmas regras.
- [ ] A edição individual de item protegido exige desbloqueio.
- [ ] Flag persiste após salvar, fechar e reabrir e passa por Undo/Redo corretamente.
- [ ] Testes unitários da matriz de permissões e testes de integração com múltiplas faixas.

**Áreas iniciais:** apps/web/src/commands/timeline, apps/web/src/timeline, apps/web/src/core/managers/timeline-manager.ts, apps/web/src/automation, apps/mcp/src/server.ts, modelos de projeto.

---

## F08 — Project Info > **Auto-converter formato** (FASE 8 — última entrega do ciclo prioritário)

> **Status da branch `teste/implementacao` (19/11/2026):** **PARCIAL: reframe geométrico proporção+escala com Undo e respeito a 🔒; faltam tracking de assunto e quadros-chave.** Não declarar concluído sem testes e aceites; a auditoria antiga reflete a `main` antes desta implementação.

### UX

- Em **Settings > Project info**, manter o seletor manual de Aspect ratio que já existe e acrescentar botão **“Auto-converter”**.
- Clicar abre modal com:
  - Origem atual (ex.: 1920x1080).
  - Destino **16:9, 9:16, 1:1, 4:3** ou **Personalizado** (largura, altura, orientação).
  - Estratégia: **Inteligente (IA)**, **Centralizar**, **Conter (sem cortes)**, **Preencher (com crop)**.
  - Opções: preservar itens protegidos, preservar relação de aspecto do conteúdo, respeitar margens seguras para TikTok/Reels/Shorts, duração/FPS inalterados por padrão.
  - Contador de elementos protegidos, previsão de itens que precisam de recorte e orçamento de processamento estimado quando possível.
- Mostrar **prévia lado a lado antes/depois** com navegação por trechos, indicadores de crop e botão **Aplicar conversão**.
- O resultado transforma a **composição inteira**, não apenas troca o tamanho de fundo.

### Modelo geométrico e comportamento

- Converter transformações de todos os elementos elegíveis: vídeos, imagens, texto, stickers, shapes, máscaras, legendas, posições, âncoras, transições, grupos, keyframes e composições HyperFrames quando compatíveis.
- Cada elemento possui transform normalizado (posição relativa ao canvas, escala, rotação, âncora, crop, constraints) para facilitar remapeamento.
- Algoritmo determinístico primeiro: adaptar a área útil com regras de contenção/preenchimento, preservar âncoras, impedir corte de textos e respeitar **safe areas**.
- Em vez de assumir que “centro em um formato sempre é centro no outro”, detectar importante conteúdo visual (face/objeto/texto) e inferir focal point; manter contexto quando possível.
- **IA é sugestão, não coordenada sem validação**: solicitar lista estruturada de deslocamentos/crops com confiança e motivo; validar limites de canvas, manter aspecto e permitir ajustes manuais.
- Diferenciar:
  1. **Reflow de elementos editáveis** (textos, overlays, stickers);
  2. **Reframing de pixels dentro de um clipe de vídeo** (tracking/crop de rostos e objetos ao longo do tempo);
  3. **Reframing da composição/cena**.
- Para vídeo em movimento, preparar trajetória suavizada por keyframes (interpolação/easing, limites de velocidade/acceleração), evitando saltos de câmera. Detectar troca de plano e reavaliar foco por cena.
- Se IA de visão não estiver disponível ou não houver confiança, aplicar fallback geométrico e avisar onde ocorreu crop não ideal.
- Não alterar itens protegidos; como a tela muda, avisar que item protegido pode ficar parcialmente fora do novo quadro. Não violar proteção para “consertá-lo”.
- Compatibilizar com resoluções fora do padrão e múltiplos aspect ratios por projeto; garantir estabilidade na conversão reversa quando possível.
- Preservar áudio, duração, sincronização e FPS por padrão. A escolha de resolução do destino deve ser independente do aspect ratio quando possível.
- Gerar uma única transação reversível para toda a conversão e registrar transform de origem, de destino e decisões tomadas.

### Exemplos de comportamento esperado

- **16:9 -> 9:16:** acompanhar sujeito principal do vídeo; reorganizar texto para linhas legíveis e inserir legendas em região segura; elementos sobrepostos deixam de se cobrir.
- **9:16 -> 16:9:** manter sujeito em enquadramento adequado, usar fundo estendido/blur opcional quando não há imagem suficiente, redistribuir overlays horizontalmente.
- **16:9 -> 1:1:** cortar laterais apenas quando inevitável, com prévia clara.
- **Qualquer formato -> Custom:** respeitar dimensões específicas sem deformar faces, fontes ou adesivos.

### Etapas técnicas

1. Extrair regras de transform/canvas atuais e criar inventário dos tipos de elemento suportados.
2. Implementar conversão **sem IA** com constraints determinísticas e testes geométricos.
3. Adicionar heurísticas de centro de interesse e saliência/rostos/objetos por solução aprovada, priorizando processamento local quando viável.
4. Criar contrato de roteador IA para propostas de layouts e validação; sem depender de um provedor específico.
5. Adicionar tracking temporal + suavização e editor de ajustes manuais.
6. Conectar preview, serviço de render e MCP, respeitando F01 e histórico.
7. Medir visualmente em cenas reais: pessoas, gameplay, textos longos, vários elementos, movimentos e mudanças de plano.

### Critérios de aceitação

- [ ] Modal com 16:9, 9:16, 1:1, 4:3 e Custom.
- [ ] Altera o tamanho do canvas **e** rearranja elementos elegíveis, não apenas crop global.
- [ ] Foco central e sujeito principal permanecem corretamente posicionados nos exemplos de referência, ou há aviso de baixa confiança.
- [ ] Elementos protegidos mantêm transform original.
- [ ] Textos e legendas respeitam margens seguras, sem deformação.
- [ ] Preview antes/depois e desfazer integral funcionam.
- [ ] Export final corresponde à prévia; não altera sincronização nem mixagem.
- [ ] Conversão funciona mesmo sem IA (fallback geométrico).
- [ ] Tracking não provoca deslocamentos bruscos entre quadros em testes de vídeo.

**Áreas iniciais:** apps/web/src/components/editor/panels/assets/views/settings/index.tsx, apps/web/src/commands/project/update-project-settings.ts, apps/web/src/commands/timeline, apps/web/src/preview, apps/web/src/animation, apps/web/src/rendering, apps/web/src/server-render, apps/web/src/services/renderer.

---

## F10 — Arquitetura híbrida LAN e continuidade PC ↔ celular (EM DESENVOLVIMENTO NA BRANCH DE TESTE)

> **Decisão atualizada pelo proprietário em 19/11/2026:** a edição interativa deve acontecer **imediatamente no cliente**, enquanto os originais são enviados ao **host em segundo plano**. O host é a fonte persistente de projetos/mídias e executa render final e tarefas pesadas quando necessário. **Snapshot do projeto a cada 3 minutos no servidor**, além de **Ctrl+S / botão Salvar agora**. Se uma mídia não foi sincronizada, representar o item com **⚠️ pendente** sem perder as edições.
>
> **Status após primeira implementação em branch `teste/implementacao`: PARCIAL, NÃO CONCLUÍDO.** Existem agora uma API de projetos no host com revisões e checkpoints, volume persistente, upload automático por chunks, botão LAN/Salvar e importação de projeto remoto. **IMPLEMENTADO NA BRANCH, AINDA SEM TESTE REAL:** reutilização de originais verificados do host na exportação e placeholder ⚠️ para clipes sem mídia. **PENDENTE:** proxies de vídeo grande, UI mobile completa, segurança granular e testes de ponta a ponta. **Esses itens ainda não estão em `main`.**
>
> **Evidência da implementação experimental:** [PR #2](https://github.com/GustavoABA/Editor/pull/2) e [documentação de setup](docs/lan-hybrid-implementation.md). Verifique CI antes de promover componentes a concluídos.
>
> **Prioridade atual de validação:** desenvolver e testar a implementação já iniciada **exclusivamente nesta branch**. A sequência anterior do roadmap é histórica e não é motivo para abandonar a F10 existente. Sounds continua adiado.

### Divisão de responsabilidade

| Componente | Cliente remoto (web PC/celular) | Host na LAN |
|---|---|---|
| Importação | Drag-and-drop, mostra mídia/thumbnail e insere na timeline **imediatamente**, sem aguardar upload | Recebe originais pela fila assíncrona, com validação e persistência |
| Edição | Interações instantâneas: mover, cortar, reposicionar, alterar texto/efeitos/keyframes, Undo/Redo; cache e preview locais | Aceita comandos/alterações versionadas, mantém snapshot persistente e histórico |
| Visualização | Render/preview local leve e cacheado para baixa latência; usar proxies quando apropriado | Armazena/gera proxies e executa tarefas pesadas quando necessário, sem bloquear gestos |
| Projeto | Rascunho local de recuperação, fila offline e status de upload/sync | Estado editável autoritativo, revisões e checkpoint completo **a cada 3 minutos** |
| Arquivos | Originais locais podem existir até upload verificado, mas não são a fonte universal | Biblioteca de originais e derivados em armazenamento persistente; backup |
| Exportação | Solicita render e recebe progresso/download | Usa assets verificados que já estão no host e executa render final; não reenvia todos desnecessariamente |

**Não prometer "100% sem uso de CPU" no cliente:** interface, decodificação, cache e preview leve consomem recursos. A prioridade é reduzir a latência percebida de edição sem deslocar armazenamento definitivo ou render final para o dispositivo remoto.

### Fluxo obrigatório de importação e edição não bloqueante

1. Arrastar/selecionar uma foto, vídeo, áudio ou GIF no cliente. Criar um `assetId` estável e um item de timeline **imediatamente**; usar `File`/`blob:` local para visualizar e mover sem depender da rede. Preservar o original em rascunho/cache local até confirmação do host.
2. Enfileirar upload assíncrono do **original** ao host, sem bloquear cliques/seek/drag. Mostrar progresso, velocidade quando mensurável, pausa/cancelamento/retry, erros de cota/rede e indicador por arquivo. Priorizar chunks com retomada, checksum/hash, validação de MIME/tamanho, idempotência e deduplicação segura.
3. O host emite o `serverAssetId` e só confirma `verificado` depois de gravar em armazenamento persistente e validar integridade. Relacionar `assetId` local ↔ `serverAssetId`, mantendo referências em cortes, duplicações e faixas.
4. Mostrar estados claros por asset: `local_only`, `uploading`, `verified`, `failed`, `missing_on_device`. Enquanto ainda houver mídia pendente, indicar **⚠️** na biblioteca/timeline, mas **não impedir edição local**. O ⚠️ não substitui a prévia de quem tem o arquivo; é uma marca de sincronização.
5. Em outro aparelho sem o original sincronizado, mostrar **placeholder com ⚠️ Arquivo não enviado ao servidor**, preservando nome, posição, duração, cortes e demais ajustes editáveis. Oferecer reenvio a partir do dispositivo que possui o arquivo; **nunca apagar o item nem substituir definitivamente a mídia por emoji**.
6. Se cliente perder conexão, a edição local continua quando possível, com fila pendente e indicador **"Não sincronizado"**. Retomar uploads após reconectar e ao reabrir no mesmo navegador, se os bytes continuarem disponíveis. Ao limpar o cache do navegador ou perder o dispositivo antes do envio, deixar claro que originais pendentes não estão recuperáveis do servidor.

### Salvamento e consistência — 3 minutos + salvar manual

1. Manter o autosave local rápido já existente para recuperação. Separadamente, enviar mudanças de timeline/metadados leves ao host por uma API de projeto autenticada (debounce/eventos, com controle de revisão). **Não reenviar vídeo a cada ajuste**.
2. O host cria **snapshot/checkpoint persistente a cada 3 minutos (180 segundos)** de projetos ativos, além do comando **Ctrl+S / Cmd+S / botão Salvar agora** que solicita um checkpoint imediato. Para salvar o estado mais recente, fazer flush dos eventos pendentes antes do checkpoint; se não houver conexão, salvar rascunho local e nunca declarar sucesso remoto.
3. O checkpoint contém toda a edição **não renderizada**: cenas, faixas, ordem, recortes, posicionamento, transformações, efeitos, animações, legendas, áudio, presets e fontes HyperFrames; inclui `assetId`, `serverAssetId` (quando existente), estado de sync e referências válidas. Guardar snapshots mesmo que algum original esteja pendente: **"Projeto salvo — N mídias pendentes"**, nunca **"Tudo sincronizado"**.
4. O servidor é a fonte de verdade **da última revisão confirmada**; alterações locais ainda não recebidas não são milagrosamente salvas. Guardar `projectId`, `revision`, timestamps e dispositivo, com bloqueio ou resolução explícita de conflitos se dois clientes editarem.
5. Separar **Salvo localmente**, **Projeto salvo no servidor**, **Mídias pendentes** e **Sincronizado**. Somente usar **Sincronizado** quando o snapshot e **todos** os originais obrigatórios estiverem verificados. Prever snapshot no fechamento quando possível, sem depender apenas de evento `beforeunload`.
6. Persistir projetos/originais em volumes ou storage self-hosted independente da sessão e da vida do contêiner. Oferecer recuperação, backups, cota/limpeza, logs sem segredos e tratamento de espaço insuficiente.

### Troca de aparelhos e exportação

1. Navegador de qualquer PC/celular autorizado na LAN lista projetos do **servidor**, abre última revisão consistente e permite continuar a **editar**. UI mobile precisa gestos touch, layout responsivo, controle de seek/corte e Salvar visível; não apenas vídeo exportado.
2. A timeline resolve `serverAssetId` em URLs autenticadas/proxies para o cliente que não possui os originais. Originais de alta qualidade ficam no host; derivados podem ser cacheados e expiram/invalidam quando necessário.
3. Ao pedir exportação, o host reutiliza a biblioteca persistente e a revisão confirmada, sem novo upload integral de cada arquivo. Se houver mídia obrigatória pendente, **bloquear render final com lista de faltantes** (ou permitir prévia explicitamente incompleta, nunca exportação silenciosamente errada).
4. Continuar separando `Salvar projeto` de `Exportar MP4/WebM`; Ctrl+S e checkpoints **não** geram vídeo final. O render existente é ponto de partida e precisa ser adaptado para consultar os assets centralizados.
5. Acesso fora da LAN, caso solicitado futuramente, exige frontend + mídia sobre HTTPS com autenticação independente; **não reutilizar ngrok da F09**, que é apenas MCP. Não enviar mídias a nuvem pública sem opção/autorização.

### Implementação por marcos (todos pendentes; reaproveitar o que foi marcado [x] acima)

- [ ] **F10-A — Modelos e storage do host:** **[x] base criada na branch (API/volume/revisões); [ ] falta testes, migração e autorização por usuário.** Mapear o `StorageService`, evoluir schema e migração do IndexedDB/OPFS.
- [ ] **F10-B — Importação instantânea + fila assíncrona:** **[x] preview local preservado, fila de chunks automática, retry manual/automático e SHA-256 ponta a ponta por chunk; [ ] falta cancelar/prioridade e teste real de retomada entre aparelhos.**
- [ ] **F10-C — Mudanças + snapshots 180 s:** **[x] revisão/snapshot no host, Ctrl+S, timer cliente e preservação de rascunho local na branch; [ ] falta delta incremental e resiliência/offline comprovada.**
- [ ] **F10-D — Reabertura PC/mobile:** **[x] código experimental de listagem/importação, aviso ⚠️ no clipe, geração de proxies compactados por FFmpeg no host e HTTP Range para seek; [ ] validar reprodução/sincronismo em celulares, arquivos extremamente longos, HLS/proxy segmentado, UX touch completa e segurança.** O proxy é cacheado/baixado no navegador; **ainda NÃO é streaming adaptativo por segmentos.**
- [ ] **F10-E — Render integrado e resiliência:** **[x] prevenção de sobrescrita, token dedicado, cotas configuráveis, retenção de checkpoints e exportação reaproveitando originais verificados no host; [ ] auth por usuário, backup automatizado e testes LAN.**

### Critérios de aceitação (não marcar [x] sem teste real)

- [ ] Arrastar foto/vídeo insere na timeline e permite editar **antes** de terminar o upload; interface não congela durante transferência.
- [ ] Upload em background persiste original no host com hash e associa asset à edição; não transmite original a cada movimento/corte.
- [ ] Um checkpoint é criado no **servidor** a cada 180 s de projeto ativo, e Ctrl+S cria checkpoint imediato, sem renderização.
- [ ] Snapshot guarda clipes/efeitos e referências de mídias ainda não enviadas com aviso ⚠️; não marca tudo sincronizado incorretamente.
- [ ] Arquivo pendente continua editável no cliente que possui original; em outro aparelho aparece placeholder ⚠️ sem destruir cortes ou timeline.
- [ ] Falha de rede e reinício retomam uploads elegíveis; projeto/arquivos verificados permanecem após reiniciar host e cliente.
- [ ] Mesmo projeto abre em PC e celular, pode ser editado e salvo nos dois com revisão/conflitos controlados.
- [ ] Preview local mantém baixa latência de interação; render final acontece no host usando originais verificados, sem reupload total.
- [ ] Export bloqueia mídia faltante de forma explícita e não substitui arquivos por placeholder no resultado final.
- [ ] Autenticação/autorização, backup, quotas, migração do armazenamento do navegador e testes de segurança passaram.

**Especificação complementar atualizada:** [docs/cross-device-project-sync.md](docs/cross-device-project-sync.md). Documentar esta arquitetura **não é implementá-la**.

---

## F11 — Transcrição local por Parakeet Redux (BACKLOG — prioridade a definir)

> **Status da branch `teste/implementacao` (19/11/2026):** **PARCIAL: serviço opcional Parakeet Redux CPU + UI padrão + transcrição por palavras; manter Whisper como fallback; faltam build/execução do modelo e teste PT-BR.** Não declarar concluído sem testes e aceites; a auditoria antiga reflete a `main` antes desta implementação.

**Solicitação do proprietário:** substituir a geração de transcrição de fala usada para legendas por **Moondream Parakeet Redux** (`moondream/parakeet-redux`), com execução **pela CPU**, sem exigir GPU nem API paga, mantendo conversão **vídeo → áudio → texto → legendas sincronizadas**. A troca efetiva do motor só deve ser declarada concluída depois de implementação e testes no Editor.

### Estado do código verificado em 13/11/2026

- O fluxo atual em `apps/web/src/subtitles/components/assets-view.tsx` extrai áudio da timeline (`extractTimelineAudio`), decodifica e chama `transcriptionService.transcribe`, depois cria legendas.
- `apps/web/src/transcription/models.ts` lista modelos **Whisper** com default `whisper-small`.
- `apps/web/src/services/transcription/worker.ts` usa `@huggingface/transformers` no **Web Worker do navegador**. **Não basta trocar o nome/ID Whisper para Parakeet Redux** nesse pipeline; é outra arquitetura/runtime.
- A implementação de F11 deve preservar UI e pipeline de captions já existentes, trocando o backend de reconhecimento de fala por um adaptador que produza o mesmo contrato de segmentos/tempos.

### Comportamento e arquitetura propostos

1. **Motor principal de legendagem: Parakeet Redux CPU**, executado localmente no **PC/servidor self-hosted** do Editor, de preferência por serviço de transcrição isolado em Python com `moondream>=2.4.1` / Photon, usando `md.photon("moondream/parakeet-redux", device="cpu")`. Avaliar alternativa Rust/CPU somente após benchmark e compatibilidade. **Não assumir que o navegador tem esse pacote Python**.
2. Extrair áudio do vídeo/timeline do mesmo modo atual, reamostrar/normalizar o formato conforme runtime (FFmpeg se necessário) e enviar ao motor local. Não renderizar MP4 final para transcrever.
3. Usar **`timestamps="word"`** para ter tempos por palavra e segmentos; adaptar ao contrato `TranscriptionResult`/`TranscriptionSegment` e aos chunks de legenda existentes, preservando sincronização, pontuação, caixa e idioma detectado; oferecer ajuste fino de deslocamento no editor.
4. Manter **português (pt)** e autodetecção de língua. Português brasileiro deve ser testado com falas reais; não afirmar que modelo reconhece variantes perfeitamente.
5. Mostrar progresso (`extração de áudio` → `modelo em CPU` → `transcrição` → `legendas`), cancelamento, uso de threads/limites de memória, download único dos pesos/caching offline, tratamento de áudio sem voz e arquivos extensos.
6. Interface `Captions/Legendas`: indicar **"Parakeet Redux (CPU local)"** como padrão após migração concluída. Disponibilizar revisão do texto, correção de palavras e tempos, quantidade de palavras por legenda e exportação/edição de SRT/ASS quando suportada. **Não sobrescrever legendas corrigidas manualmente** sem confirmação.
7. Durante a transição, manter Whisper como **fallback de compatibilidade reversível**, opcional e claramente identificado; objetivo final é Parakeet Redux como **método padrão**. Não retirar compatibilidade de projetos antigos ou perder captions anteriores.
8. Integração com F04/HyperFrames: disponibilizar transcrição com timestamps como contexto de edição animada, sem exigir enviar áudio para modelos em nuvem.
9. Licença do modelo e atribuição: verificar termos **CC-BY-4.0** e dependências do runtime; usar documentação oficial. Testar **Windows (Docker/self-host)**, Linux e persistência dos pesos, inclusive sem GPU. Se a CPU do servidor for fraca, apresentar aviso de desempenho, nunca inventar tempo.
10. **Objetivo de maior fidelidade deve ser medido, não presumido.** Comparar com Whisper atual em vídeos reais **PT-BR** (fala, música de fundo, microfone ruim, nomes próprios e cortes), medindo WER, precisão de timestamps, tempo de CPU e memória. A ficha do modelo não prova vantagem automática contra Whisper em todo cenário.

**Critérios de aceitação**
- [ ] Captions gera transcrição local com `moondream/parakeet-redux` em modo **CPU explícito**, sem GPU, com português e tempo por palavra.
- [ ] Legendas inseridas na timeline seguem os tempos certos, permanecem editáveis e podem ser revisadas antes/depois.
- [ ] Extração de áudio, progresso/cancelamento, memória, caching offline e retomada em erros são testados no sistema self-hosted.
- [ ] Os vídeos usados nos testes apresentam WER/tempo/custos comparados aos do fluxo Whisper existente, sem prometer precisão universal.
- [ ] O motor exibido é realmente o invocado; não marcar Parakeet instalado apenas por trocar um rótulo.
- [ ] Não há regressões no normalizador F02, no HyperFrames F04 ou em projetos com captions antigas.

**Documentação oficial:** https://moondream.ai/blog/introducing-parakeet-redux-and-ultra e https://huggingface.co/moondream/parakeet-redux
**Plano técnico adicional:** `docs/parakeet-redux-shortcuts.md`.

---

## F12 — Ações rápidas e atalhos personalizáveis (BACKLOG — prioridade a definir)

> **Status da branch `teste/implementacao` (19/11/2026):** **IMPLEMENTADO NO CÓDIGO, VALIDAR: C/V/X defaults, botão existente rotulado, migração só de perfil não personalizado; falta verificação de atalhos no navegador.** Não declarar concluído sem testes e aceites; a auditoria antiga reflete a `main` antes desta implementação.

**Solicitação do proprietário:** edição ágil com teclas simples e **botões de ação rápida** na timeline. Os três comandos já existem no código: **não reimplementar operações de corte**, somente alterar *defaults*, oferecer botões/dicas e manter opção de personalizar teclas.

| Comando real no Editor | Padrão atual verificado | Novo padrão solicitado |
|---|---|---|
| `split` — Split element (dividir no playhead) | **S** | **C** |
| `split-left` — Split left / dividir e remover lado esquerdo | **Q** | **V** |
| `split-right` — Split right / dividir e remover lado direito | **W** | **X** |

### Implementação e comportamento

1. `apps/web/src/actions/definitions.ts` já registra `split`, `split-left`, `split-right` e os atalhos **S/Q/W**; o projeto também tem `keybindings-store.ts`, persistência, migrações de atalhos e diálogo `shortcuts-dialog.tsx`. **Reutilizar esse sistema**, não codificar handlers duplicados nas teclas.
2. Alterar os **atalhos padrão de novos perfis para C / V / X**; disponibilizar **S/Q/W** como alternativas configuráveis, com botão **Restaurar padrões** e indicação visual do atalho.
3. **Configurações já personalizadas devem ser preservadas.** Migrar com cuidado somente os binds antigos que ainda correspondam a valores padrão, evitando sobrescrever atalhos atribuídos pelo usuário; informar alterações padrão no changelog. Não fazer atualização cega de `localStorage`.
4. Criar uma **barra compacta de ações rápidas na timeline** com botões de Split, Split left e Split right, tooltips `C`, `V`, `X`; clicar chama o **mesmo registro de ação** usado pelo teclado, com estado de seleção, desabilitação e feedback.
5. O `V` simples **não pode consumir Ctrl+V (colar)**; o `C` simples **não pode consumir Ctrl+C (copiar)**; `X` simples **não deve consumir Ctrl+X** caso seja adicionado posteriormente. Não disparar atalhos quando foco estiver em input, prompt de IA, formulário, editor de código Node, edição de legendas ou campo de texto.
6. Distinguir precisamente ações: `split` divide clipe(s); `split-left` remove o lado esquerdo no playhead; `split-right` remove o direito, segundo implementação existente. Testar clip selecionado, múltiplas faixas, áudio sincronizado e Undo/Redo.
7. Deixar painel **Configurações → Atalhos** para personalizar qualquer comando elegível, detectar conflito entre teclas, pesquisar ações, exportar/importar perfil de hotkeys e mostrar atalhos em tooltips. **C/V/X são valores padrão solicitados, não bloqueios fixos.**
8. Atalhos são voltados ao **PC/teclado**; botões devem funcionar também por toque, útil ao trabalho mobile futuro (F10), sem depender de teclado físico.

**Critérios de aceitação**
- [ ] Pressionar **C / V / X** com foco na timeline executa as três ações respectivas e Undo/Redo restaura o estado.
- [ ] Clicar nos **botões de ação rápida** aciona exatamente os mesmos comandos e mostra o atalho configurado.
- [ ] Em input/editor Node/legenda, digitar C/V/X insere texto normalmente, sem cortar a timeline.
- [ ] Ctrl+C/Ctrl+V e outros atalhos existentes continuam funcionais.
- [ ] Usuários com atalhos próprios não perdem as configurações após atualização.
- [ ] Painel de atalhos permite remapear e resolver conflitos, inclusive em teclado PT-BR.
- [ ] Divisão à esquerda/direita não provoca alterações imprevistas em outras faixas.

**Áreas atuais:** `apps/web/src/actions/definitions.ts`, `apps/web/src/actions/keybindings-store.ts`, `apps/web/src/actions/keybindings/migrations/`, `apps/web/src/actions/components/shortcuts-dialog.tsx`, `apps/web/src/actions/use-editor-actions.ts` e UI da timeline.
**Plano técnico adicional:** `docs/parakeet-redux-shortcuts.md`.

---

## F06 — Sounds (ADIADO: NÃO MODIFICAR AGORA)

> **Status da branch `teste/implementacao` (19/11/2026):** **ADIADO: Sounds intencionalmente não alterado.** Não declarar concluído sem testes e aceites; a auditoria antiga reflete a `main` antes desta implementação.

**Decisão de 13/11/2026:** a aba Sounds fica **inteiramente fora deste ciclo de trabalho**. Não alterar pesquisa, rolagem, favoritos, layout, filtros, catálogo ou fontes. A expansão planejada anteriormente permanece apenas como ideia de backlog, **sem prioridade, implementação ou PR nesta etapa**.

**Retomada:** somente após nova solicitação do proprietário. F06 não é pré-requisito de F02 (normalização) nem de F04 (HyperFrames).

---

## 9. Contratos transversais entre recursos

### Timeline e comandos

Definir **global-edit transaction** com:
- idempotency key, job ID, versão do projeto e timestamp;
- conjunto de faixas/clipes explicitamente incluídos/excluídos antes da operação; na fase 7, acrescentar conjunto de elementos protegidos;
- tipo de ação, parâmetros validados, prévia/diff e rollback;
- ações atômicas para Undo/Redo (ou rollback explícito ao falhar);
- validação em UI + command handler + servidor para autorização e escopo desde a fase 1; integrar política de proteção F01 na fase 7.

Criar comandos MCP assim que cada recurso estiver estável, sem aguardar F01 para áudio/IA/HyperFrames/Links. Comando ilustrativo de proteção apenas na fase 7 e conversão apenas na fase 8. Nomes exemplificativos (normalize_audio, set_global_edit_protection, convert_aspect_ratio, import_link_asset, create_hyperframes_composition, route_ai_job), **não ferramentas já existentes**.

### Render e assets

- Serviço de assets central com checksum, origem, licença, MIME, metadados, duração, disponibilidade offline e cache invalidável.
- Render offline em fila com status/progresso/cancelamento, observabilidade e segurança contra execução de páginas externas arbitrárias.
- Resolver áudio e gráficos com presets reprodutíveis; exportar usando um caminho de composição coerente com preview.
- Preservar funcionalidades n8n: mídia recebida, webhook de export, MCP e Docker/LAN.

### IA e continuidade

Pipeline sugerido:

**Solicitação -> Planejamento estruturado -> Validação de política/credenciais/capacidade -> Prévia -> Aprovação -> Execução por etapas -> Checkpoint -> Export ou conclusão.**

Em falha: registrar etapa idempotente concluída -> escolher outro modelo compatível -> reconstruir o contexto a partir do checkpoint -> validar a saída -> continuar. Não tentar transportar estado interno de streaming ou “pensamento” proprietário entre provedores.

### Segurança e privacidade

- Segredos nunca no frontend, commits ou export do projeto.
- URLs remotas processadas no backend sob allowlist, DNS revalidation, proteção anti-SSRF, quotas e limitação de rede.
- HTML/HyperFrames isolado de credenciais e rede interna.
- Usuário deve poder desligar processamento em nuvem e manter IA local.
- Direitos de mídia devem ser visíveis e auditáveis; não criar promessa de download universal.

---

## 10. Roadmap de implementação e dependências — histórico

**Ordem histórica de 27/11/2026: estabilização PR #4 > F13 (P0) > fases abaixo.** A prioridade vigente é a edição automática via LAN, descrita no início deste arquivo. F01 não é fundação; Sounds está congelado. A F13 tem precedência sobre novas funcionalidades, sem exigir conclusão integral de F10.

| Fase | ID | Entrega | Dependências obrigatórias |
|---|---|---|---|
| **0** | PR #4 | Estabilizar build e correções atuais | CI e testes de aceite da fila prioritária |
| **0.5 (P0)** | F13 | Host Docker Mobile autônomo, LAN, GHCR multiarch, updater, rollback e Mobile Lite | Base estável do PR #4; homologação em host compatível |
| **1** | F02 | Normalização LUFS uniforme de clipes, faixas e mix; preview A/B e exportação | Áudio/render existentes; **sem F01** |
| **2** | F03 | **Presets NVIDIA obrigatórios Nemotron 3 Nano Omni, Kimi K3 e Gemma 4 31B**, com API key, teste real, **gerador de chamadas Node.js copiáveis**; Moonshot/Kimi K3.1 Pro independente, outros provedores e fallback | Backend de credenciais/roteador; **sem F01** |
| **3** | F04 | HyperFrames: edição assistida por Kimi com análise de vídeo, contexto de áudio/transcrição, clipes e render sincronizado horizontal/vertical | F03 para IA; pipeline de composição; **sem F01** |
| **4** | F07 | Links para imagens, GIFs, vídeos e prévia YouTube/Twitch/lives | URLs/autorização/assets; **sem F01** |
| **5** | F05 | Somente bug de rolagem dos Stickers; não alterar aparência/catálogo | Painel atual; **sem F01** |
| **6** | F09 | MCP via ngrok, URLs LAN/remota e controles de acesso na UI | MCP atual e credenciais F03; **sem F01** |
| **7 (penúltima)** | F01 | Proteção persistente de camadas/clipes, aplicada aos recursos anteriores | Áudio, IA, HyperFrames, Links, MCP já prontos |
| **8 (última do ciclo prioritário)** | F08 | Conversão inteligente com geometria, IA, tracking e proteção | F01 + F03 |
| **9 (futuro, baixa prioridade)** | F10 | **LAN híbrida: edição local imediata, upload original assíncrono, snapshots a cada 3 min + Ctrl+S, ⚠️ pendentes e continuidade PC ↔ celular** | Reutilizar editor/preview local e render host; implementar storage persistente, fila de upload, revisão, UI mobile, segurança. **Só depois das fases 1–8** |
| **Backlog, sem fase** | F11 | Trocar motor de transcrição Whisper por **Parakeet Redux CPU** para legendas com tempos por palavra; comparar qualidade PT-BR | Auditoria do worker atual e adapter CPU local; prioridade ainda não definida |
| **Backlog, sem fase** | F12 | Atalhos C/V/X para split/left/right, barra de ações rápidas e remapeamento seguro | Sistema de actions/keybindings já existente; prioridade ainda não definida |
| **Adiado** | F06 | Sounds: não alterar nada neste ciclo | Nenhuma |

### Lotes de trabalho sugeridos, na mesma ordem

**Na ordem histórica:** estabilizar PR #4 e executar F13-A a F13-I. Esta lista preserva fases e dependências anteriores; não substitui a prioridade vigente.

1. **F02:** medidor LUFS e true peak, operação global/por clipe, seleção manual, preview, ajustes reversíveis e export.
2. **F03:** Settings IA, três presets NVIDIA (Nemotron 3 Nano Omni, Kimi K3 e Gemma 4 31B), chave NVIDIA compartilhada, gerador Node para copiar **E opção Personalizada com editor livre de código Node completo e EXECUÇÃO real isolada**, suporte a `axios`/`import`, output JSON/stream, armazenamento de scripts e integração como provedor no HyperFrames, Moonshot/Kimi K3.1 Pro por rota própria, outros provedores e fallback. Verificar disponibilidade de cada endpoint, sem prometer Kimi K3 descontinuado ou Kimi K3.1 Pro por NVIDIA.
3. **F04:** confirmar/reaproveitar base HyperFrames, **permitir selecionar também provedor Node personalizado testado na fase F03**, análise visual via Kimi/Moonshot com consentimento, transcrição e beats por serviço adequado, geração de plano de animação com timestamps, clipe na timeline, formatos 16:9/9:16 e render sincronizado.
4. **F07:** aba Links, importação permitida de imagens/GIFs/vídeos e previews YouTube/Twitch/lives, com status real de exportação.
5. **F05:** corrigir apenas o scroll dos Stickers e executar testes de não regressão.
6. **F09:** gestão ngrok, segurança, token MCP dedicado, URL LAN/remota e controles de iniciar/desligar.
7. **F01:** proteção de faixa/clipe e integração retroativa ao que já funciona; testes de comandos, IA e MCP.
8. **F08:** auto-conversão por regras geométricas, depois IA/tracking e suavização, com preview/export consistente.
9. **F10 (somente depois):** aproveitar edição/preview local já existentes; drag/drop com edição imediata; fila de upload de originais em background; ⚠️ por mídia pendente; API de alterações leves, snapshots no host a cada **180 segundos** + Ctrl+S; armazenamento persistente; projetos PC/celular, acesso autenticado, export usando originais no host, recuperação e testes de concorrência. **Não refazer editor local nem render do host já existentes.**

**F10 é backlog futuro após o ciclo prioritário**, sem implementações antecipadas nem bloqueios das fases anteriores. **F11 e F12 são ideias aprovadas para o planejamento, com prioridade de execução ainda não definida**; não antecipar ou bloquear as fases 1–9. **F06 Sounds: NÃO criar tarefas, PRs ou dependências neste ciclo.** Adiar até uma instrução posterior explícita.

---

## 11. Estratégia de testes e definição de pronto

Um recurso só é considerado **concluído** quando:

1. Há testes unitários dos modelos, restrições e transformações.
2. Há testes de integração que percorrem UI -> estado do projeto -> ação -> preview -> render final.
3. Nas fases 1–6, validar escopo manual, autorização e reversibilidade **sem exigir F01**. Na fase 7 em diante, verificar também proteção F01 nas edições globais, IA, MCP, Auto Cut e conversão.
4. Persistência após save/reload, histórico Undo/Redo e projetos antigos foram verificados.
5. Há testes com timeline complexa, mídias ausentes, áudios em múltiplas faixas e dimensões diferentes.
6. Há testes de performance/memória dos recursos efetivamente modificados; testar stickers na fase 5, **sem exigir testes de expansão de Sounds** (adiado). Definir limites ao iniciar cada fase.
7. A exportação final não ignora silenciosamente nenhum elemento; se um embed não for exportável, erro pré-exportação é explícito.
8. Segurança do render, das URLs e dos tokens está coberta; falhas não deixam servidor/container acessível externamente.
9. Existe documentação de uso em PT-BR, migração de projeto e configuração Docker/LAN.
10. Passam lint, typecheck, testes automatizados e build compatíveis com o projeto; nenhuma regressão nos fluxos atuais de n8n/Ollama/MCP.

### Cenários de teste (executar por fase; os testes F01 só passam a ser exigidos na fase 7)

- **Fase 1:** 3 faixas de áudio com loudness desigual e clipes excluídos manualmente; conferir LUFS/true peak e integridade da exclusão. **Após fase 7**, repetir com uma faixa protegida.
- Auto Cut remove silêncio ao lado de faixa protegida: deve preservar sincronização ou bloquear trecho conflitante.
- Roteamento IA: modelo A responde 429 na etapa 3; modelo B recebe checkpoint 2, conclui só a etapa 3 sem repetir alterações.
- **Fase 5:** 1.000 stickers: chegar ao fim por scroll sem encobrir abas e sem alterar layout/catálogo.
- **Sounds adiado:** não executar alterações de pesquisa, filtros, scroll ou catálogo neste ciclo.
- Converter gameplay 16:9 para short 9:16 com webcam, legenda e overlay protegido; verificar centro de interesse e não sobreposição.
- **Fase 3:** HyperFrames HTML animado sincronizado ao áudio, em 16:9 e 9:16, comparando quadros da prévia/exportação e sincronismo A/V.
- Sem NVIDIA disponível, HyperFrames exibe a falha, retoma do checkpoint validado via OpenAI, depois Claude e somente por último Ollama compatível; todas as chaves são cadastradas pela UI.
- MCP remoto: entrar com token próprio por URL ngrok, executar leitura/edição autorizada, desligar túnel e confirmar inacessibilidade externa sem interromper a LAN.
- GIF local animado com transparência; iframe de site bloqueador deve mostrar erro claro.
- Tentativa de link em endereço privado/loopback redirecionado: importador bloqueia e registra erro seguro.

---

## 12. Questões técnicas a decidir durante a implementação

Essas decisões **não impedem o planejamento**, mas precisam ser documentadas em PR/ADR antes do código correspondente:

- **Decisão somente para fase 7:** a proteção do clipe prevalece sobre desbloqueio de faixa? **Padrão proposto:** faixas protegidas prevalecem e ações manuais exigem desbloqueio.
- O normalizador atua na faixa individual ou no mix completo? **Padrão proposto:** usuário escolhe; preview e metering deixam o escopo explícito.
- Quais modelos NVIDIA e provedores suportam os recursos visuais realmente necessários? **Validar capabilities, preço e quota antes de listar como disponíveis.**
- O HTML HyperFrames será guardado como fonte por projeto ou asset versionado? **Preferir fonte versionada + render cacheado.**
- Embeds externos suportam reprodução sem export; o que fazer ao renderizar? **Padrão:** impedir export silencioso e oferecer substituição por asset autorizado/snapshot quando permitido.
- Reframing de vídeo será totalmente local ou usará modelos remotos? **Priorizar local + opt-in remoto**, sempre com fallback geométrico.
- Licenças de terceiros e obras importadas: registrar por asset, bloquear redistribuição automatizada quando incompatível.

---

## 13. Fontes verificáveis e caminhos de referência

### Arquivos atuais do repositório

- apps/web/src/media/audio-mastering.ts
- apps/web/src/stickers/categories.ts
- apps/web/src/stickers/components/assets-view.tsx
- apps/web/src/sounds/components/assets-view.tsx
- apps/web/src/app/api/sounds/search/route.ts
- apps/web/src/automation/components/assets-view.tsx
- apps/web/src/automation/components/ollama-assistant.tsx
- apps/web/src/automation/components/connections.tsx
- apps/web/src/components/editor/panels/assets/views/settings/index.tsx
- apps/web/src/project/components/project-info-dialog.tsx
- apps/mcp/src/server.ts
- docs/lan-automation.md

### Documentação externa (revalidar versões no começo de cada fase)

- FFmpeg loudnorm/EBU R128: https://ffmpeg.org/ffmpeg-filters.html#loudnorm
- NVIDIA NIM Developer FAQ: https://docs.api.nvidia.com/nim/docs/product
- ngrok Quickstart (authtoken x API Key): https://ngrok.com/docs/start
- ngrok HTTP Agent Endpoints e segurança: https://ngrok.com/docs/gateway/endpoints/http
- HyperFrames studio: https://hyperframes.app/docs/5-packages/studio
- HyperFrames producer: https://hyperframes.app/docs/5-packages/producer
- HyperFrames core: https://hyperframes.app/docs/5-packages/core
- YouTube official IFrame Player API: https://developers.google.com/youtube/iframe_api_reference
- YouTube API developer policies: https://developers.google.com/youtube/terms/developer-policies
- MDN CSP frame-ancestors: https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/frame-ancestors

---

## 14. Histórico e status

- **2026-12-02 (prioridade do produto):** edição automática no navegador pela LAN é o foco. Cortes e legendas editáveis apenas na branch de testes; áudio, zoom e visuais orientados pela fala são próximos passos. Esta revisão da `main` altera somente o roadmap.

- **2026-11-23 (F10 — robustez de sincronização/Docker):** checksums SHA-256 calculados no cliente e validados por chunk/finalização no host, assinatura binária/MIME, cotas configuráveis, retenção de checkpoints, HTTP Range, retry explícito e ajustes responsivos. O build deixou de baixar Google Fonts e ganhou smoke CI da imagem/Compose/healthcheck para proteger a executabilidade Docker da `main`. Testes automatizados e build Bun 1.4.3 passaram; **ainda pendem autenticação individual, HLS, UX touch completa e teste LAN PC↔celular**, portanto sem promoção à `main` nesta etapa.
- **2026-11-19 (F10-D — proxies remotos e proteção de originais):** implementação experimental **somente na `teste/implementacao`**: FFmpeg gera proxies de vídeo (MP4 H.264), áudio (M4A) e imagem (PNG) no host; importação de projeto em outro navegador passa a usar proxy para originais acima de 80 MB. Persistido `remoteProxy` + tamanho/MIME originais para **nunca enviar a prévia como original**, nem usá-la no render final. Ajustada permissão do volume Docker, incluídos testes de formatos e correção CI de compatibilidade wasm-opt. **PENDENTE:** validar execução FFmpeg real, proxies grandes/streaming, testes E2E, performance, mobile e validação dos jobs CI. Não declarar F10 concluída.
- **2026-11-19 (F10 — implementação inicial em branch):** criada branch `teste/implementacao` e PR #1 com persistência no host, revisão otimista, upload assíncrono em chunks, UI LAN/Salvar, checkpoints e listagem/importação de projetos remotos; adicionados testes de servidor e instruções. **PARCIAL, experimental, sem merge em main nem teste E2E.** Seguem pendentes proxies, export usando originais no host, validações/security granular e mobile.
- **2026-11-19 (auditoria e arquitetura híbrida LAN):** revisão estática da branch `main` de F01–F12, com tabela de status e subtarefas `[x]` de infraestrutura já existente. **Nenhuma feature integral foi declarada concluída sem os critérios/testes correspondentes.** Atualizada F10 para **edição imediata no cliente, upload assíncrono dos originais ao servidor, checkpoints de 3 minutos e Ctrl+S, placeholders ⚠️ somente para mídias indisponíveis em outro dispositivo, continuidade PC/celular**. Prioridades anteriores mantidas; somente planejamento/documentação alterados, sem implementar código novo.
- **2026-11-13 (Parakeet Redux e atalhos rápidos):** adicionados **F11** (troca do Whisper pelo **Parakeet Redux CPU** para gerar legendas localmente, incluindo timestamps por palavra, testes PT-BR e integração com captions/HyperFrames) e **F12** (remapeamento de Split/Left/Right para **C/V/X**, barra de ações rápidas, conflitos e preservação de atalhos pessoais). Verificados no código atual **Whisper-small** e atalhos **S/Q/W**. Ambos backlog sem prioridade definida; **somente documentação, nenhum código funcional alterado**. Detalhes em `docs/parakeet-redux-shortcuts.md`.
- **2026-11-13 (continuidade PC ↔ celular):** adicionada **F10**, após todas as oito prioridades existentes. Planejado **Ctrl+S salva estado editável e todos os arquivos originais no servidor sem render**, status de sincronização, reabertura e edição real por celular, retorno ao PC, autenticação, versionamento, upload resumível, armazenamento persistente e preview/proxy mobile; detalhes em `docs/cross-device-project-sync.md`. **Apenas documentação; nenhuma implementação.**
- **2026-11-13 (execução Node personalizada):** esclarecimento do requisito: usuário deve poder **colar um arquivo Node.js inteiro e executar de verdade no Editor**, com `axios`, imports, streaming, credenciais por variáveis de ambiente, logs, salvar como provedor e usar no HyperFrames. Apenas gerar/copiar código **não atende**. Planejado runner isolado com segurança; referência `docs/custom-node-api-runner.md`. **Somente documentação, sem implementação.**
- **2026-11-13 (presets NVIDIA e código Node):** estabelecida inclusão obrigatória de **Nemotron 3 Nano Omni**, **Kimi K3** e **Gemma 4 31B** nos cartões NVIDIA; um token NVIDIA configurado na UI, teste real e **gerador/copiador de chamadas Node.js** com prompt editável. Página individual Kimi K3 indica **Free Endpoint Deprecated**, portanto modelo fica listado sem promessas até teste autenticado. Criada referência `docs/nvidia-api-node.md`. **Somente documentação, nenhum editor/integração implementado.**
- **2026-11-13 (integração Kimi):** verificada documentação oficial de **Kimi K3.1 Pro**, suporte a entrada de vídeo e texto como saída. A página NVIDIA Build ainda declara API programática indisponível para esse modelo; incluído **adaptador Moonshot API** com token pela UI, endpoint/modelo verificados, e plano F04 para análise visual + transcrição/áudio separado + geração/execução de HyperFrames. **Somente documentação, sem código, credenciais ou chamadas pagas.**
- **2026-11-13:** **reorganização de planejamento conforme proprietário:** F02 > F03 > F04 > F07 > F05 > F09 > F01 > F08; F06 (Sounds) adiado. F01 não bloqueia as primeiras seis fases. F03 ganhou IA personalizada em JavaScript/Node.js e preferência NVIDIA; F04 ganhou áudio sincronizado e 16:9/9:16; F05 limitado a scroll; F07 priorizado para mídias e links. **Somente documentação: nenhum código de funcionalidade alterado.**
- **2026-11-12:** adicionado **F09** (MCP externo por **ngrok exclusivamente**, com ativação/desativação pela aba MCP, URLs LAN/remota, gestão de Authtoken/API Key, segurança e testes); detalhados F03/F04 para configuração de IA por interface e fallback de HyperFrames NVIDIA -> OpenAI -> Claude -> Ollama. **Somente documentação; código não alterado.**
- **2026-11-10:** criada primeira especificação consolidada a partir dos requisitos do proprietário e inspeção dos arquivos da branch main. **Somente documentação planejada; nenhum recurso implementado, instalação iniciada ou teste executado nesta etapa.**
- Os próximos PRs devem atualizar este arquivo com status de cada Fxx: Planejado / Em andamento / Testado / Concluído / Bloqueado, link para PR/commit, data e evidência de teste.


## Atualização de interface — 27/11/2026

Solicitação do mantenedor Gustavo. Implementação registrada em teste/implementacao, aguardando CI e validação visual; não altera a ordem histórica das fases F01–F12.

- Página inicial: identidade Cut Editor, foto substituível do mantenedor, GitHub próprio, créditos MIT preservados.
- Contributors: Gustavo em destaque; Sponsors: reconhecimento dos patrocinadores originais; Blog desativado.
- Roadmap: conteúdo integral deste arquivo durante o build, sem lista paralela.
- Projetos: marca Cut Editor; imagem Docker web `cut-editor-web:local`; manter namespace/volumes da instalação existente.
- Mídias: primeiro quadro na importação e recuperação de thumbnails ausentes usando o decodificador nativo do navegador.
- Stickers: menu contextual para salvar imagens na categoria Salvos, mantendo a biblioteca PNG existente.
- Logs: acesso direto no cabeçalho, cópia/download e limpeza local.
- [ ] Validar build/CI, rotas, PNG/JPEG/WebP, vídeos curtos e já importados, logs e persistência após atualização. Não marcar como homologado até testar.



## Correção F11 — transcrição CPU (27/11/2026)

- Serviço parakeet inicializado no Compose padrão; token interno herda BETTER_AUTH_SECRET se não definido.
- Parakeet Redux/Photon preferencial quando o caminho CPU é compatível; fallback Faster Whisper CPU INT8 no host e Whisper navegador se host indisponível. Preserva autenticação LAN.
- Interface exibe motor, mensagens específicas, logs e agrupamento de palavras por timestamp.
- [ ] Validar CI com fala sintetizada em português, primeira descarga de pesos e CPU real do servidor. Não homologado até teste real.

## Ajustes de homologação — Captions, links e diagnósticos (27/11/2026)
- Captions: português explícito como padrão, Whisper navegador selecionável sem host, timestamps por palavra, grupos de 3/5/7 sem duração mínima artificial e limite no último clipe audível (exclui legendas anteriores).
- Links: a aba Importar link exibe o player/iframe dentro do editor, sem exigir downloader ou profile Docker; arquivos diretos autorizados podem ser importados; embeds externos são somente referência/preview, sem exportação automática.
- Stickers: menu de imagem + Sticker; Logs substitui Send feedback (alterações no PR #4, ainda não implantadas na main). Não alterar thumbnails aprovadas.
- Diagnósticos: salvar sem projeto ativo não deve lançar exceção; reduzir polling de automação após 401/403, sem desativar autenticação; remover telemetria herdada.
- [ ] Validar transcrição PT-BR e sincronismo com fala rápida, 3/5/7 palavras, arquivos diretos e embeds, menu Sticker, logs, CI e Docker no host.

## HyperFrames, MCP e mídia externa — revisão de homologação
- HyperFrames: histórico de tentativas por provedor/modelo, motivo HTTP/JSON/timeout, limite por requisição, cancelar, preservar trechos concluídos, fallback de template explícito e identificável. Português explícito na análise de fala. Validar com provedor real e render WebM.
- MCP ngrok: botão de copiar instruções e JSON de conexão Streamable HTTP com Authorization Bearer específico para MCP, derivado do segredo do host (não envia o segredo principal nem o authtoken). Validar initialize/tools/list a partir de cliente compatível e autenticação negativa.
- Links: prévia iframe e captura de aba com consentimento em HTTPS/localhost, limite de duração (até 300s) e tamanho (200 MB), importação WebM editável. Reprodução/corte/exportação usam arquivo gravado, sem depender de live ou iframe durante render. Não contornar DRM, restrições de incorporação ou permissão de captura. Reprodução automática de iframe diretamente no render não homologada.
