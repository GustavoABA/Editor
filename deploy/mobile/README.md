# Cut Editor — F13, distribuição experimental

**Status:** código de deployment também na `main`, com instalador assinado para Linux/VM e smoke nativo ARM64 Lite aprovado. Ainda não é uma release estável nem um instalador Android; faltam VM/partida no telefone e homologação em aparelho real. O monitor é somente leitura; `updater.py` oferece staging e ativação manual experimental de release assinada. Instalação automática desabilitada. O Editor web/MCP não recebe o socket Docker.

Pesquisa de projetos Android/QEMU, decisão técnica e critérios de homologação: [roteiro F13 Docker Mobile](../../docs/f13-docker-mobile-research-roadmap.md).

O [protótipo de guest ARM64 para Android](android/README.md) constrói uma VM Alpine com Docker/Compose e oferece um iniciador QEMU para Termux. Ainda não constitui o APK final nem substitui o ensaio no telefone.

Ao parar a VM do protótipo, use `bash start_vm.sh stop <diretório-dos-assets>`. O QEMU Guest Agent solicita o desligamento do Alpine; o serviço OpenRC do Cut Editor executa `docker compose stop --timeout 45` antes de o daemon Docker encerrar. O comando aguarda a saída do QEMU e não remove volumes. `force-stop` serve apenas para recuperar um guest que não respondeu ao desligamento; depois dele, verifique os dados antes de reiniciar.

## Pré-requisitos

- Host Linux/VM com Docker Engine e Compose >= 2.24.4, Python 3, iproute2, espaço suficiente e rede LAN acessível.
- `host.py check` confere a versão mínima do Compose, a arquitetura e a RAM informada pelo daemon. O espaço exibido é o do filesystem do projeto; confira separadamente o disco do daemon, especialmente quando ele está em uma VM.
- AMD64 ou ARM64 do daemon; o suporte real ao ARM64 depende dos builds e dos testes. Android/Termux PRoot não garante suporte ao Docker Engine. Configure o daemon/VM para iniciar no boot pelo mecanismo do sistema.
- Para VM, confirme bridge/port forwarding. Não exponha portas à internet. Preserve o nome Compose e diretório originais para instalações existentes.
- A geração de .env usa segredos novos apenas se o arquivo não existir; configure credenciais opcionais separadamente e mantenha o arquivo privado.

## Desenvolvimento em host compatível

Execute da raiz do checkout de desenvolvimento:

```sh
python3 deploy/mobile/host.py check
python3 deploy/mobile/host.py init
# Se a detecção de IP falhar:
# python3 deploy/mobile/host.py init --lan-host 192.168.1.10
docker compose config --quiet
# Primeira compilação de desenvolvimento em PC/host com recursos suficientes:
python3 deploy/mobile/host.py start --build
python3 deploy/mobile/host.py status
```

O comando start sem --build usa imagens já presentes e não tenta baixá-las. Ainda não há um pacote de distribuição estável pré-compilado; não é necessário compilar em celular para validar a proposta. O build inicial é pesado. Não execute o comando de teste sobre produção sem backup.

Para testar Mobile Lite em uma instalação descartável:

```sh
python3 deploy/mobile/host.py start --lite --build
docker compose -f docker-compose.yml -f deploy/mobile/compose.lite.yml ps
```

O override inicia serviços essenciais sem local-ai/parakeet; o web deixa de depender do container de IA. Não desliga serviços pesados que já estejam rodando: em uma instalação existente, planeje a parada deles depois de terminar jobs. A indisponibilidade dos motores deve ser testada na UI. O modo Lite não ativa modelos automaticamente sob demanda ainda.

O script imprime os endereços LAN HTTP e HTTPS. Configure firewall privado, confiança na CA local e atualize OPENCUT_LAN_HOST/NEXT_PUBLIC_SITE_URL manualmente se o IP mudar. Em um Android sem root, use `--https-port 8443` na criação da configuração e encaminhe a porta 8443 do telefone à porta 8443 do guest; o Compose liga essa porta à porta 443 interna do Caddy. DHCP automático e mDNS são próximos passos. O ngrok continua opt-in.

O `Caddyfile` define `default_sni` para o endereço LAN: clientes TLS que acessam diretamente um IPv4 podem omitir SNI, e o proxy precisa selecionar o certificado local correto. Depois de trocar o IP, recrie/recarregue o Caddy junto com a configuração. O certificado deve ser validado no cliente com a CA local.

## Inicialização no boot (exemplo systemd)

Ajuste os caminhos dos arquivos de unidade para o checkout real e preserve o usuário/projeto Docker. A unidade principal opera Docker (acesso privilegiado); o monitor usa DynamicUser e não tem acesso a Docker. Selecione start --lite no ExecStart somente se desejar perfil Lite e se as imagens já estiverem instaladas. Teste primeiro a execução manual; não habilite unidades em hosts sem systemd. Os arquivos são exemplos, não ativam serviços por conta própria.

```sh
sudo install -m 0644 deploy/mobile/cut-editor.service /etc/systemd/system/
sudo install -m 0644 deploy/mobile/cut-editor-monitor.service /etc/systemd/system/
sudo install -m 0644 deploy/mobile/cut-editor-monitor.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now cut-editor.service
sudo systemctl enable --now cut-editor-monitor.timer
systemctl status cut-editor.service cut-editor-monitor.timer
journalctl -u cut-editor-monitor.service -n 20
```

## Monitor de versões (somente leitura)

```sh
python3 deploy/mobile/release_monitor.py
python3 -m unittest discover -s deploy/mobile -p 'test_*.py' -v
```

O monitor consulta a release pública mais recente do repositório e procura `cut-editor-stable.json`. Valida estrutura, nomes de imagens por digest, serviços e plataformas; grava status atomicamente. Sem release pública, registra `no-public-stable-release`. A verificação de assinatura é feita pelo instalador/atualizador antes de executar uma release; o monitor, sozinho, não autentica uma release nem executa pull, build, up, rollback ou script remoto.

## CI / GHCR

O workflow F13 Docker multiarch candidates valida testes Python e Compose, e constrói web, local-ai, parakeet e MCP para linux/amd64 e linux/arm64. Em PR não publica imagens. Após o workflow chegar à main, o disparo manual com publish_candidate pode publicar tags candidate-SHA no GHCR e reunir manifesto de candidatos. O manifesto é artefato de CI, NÃO release estável; candidato parcial ou falho não pode ser consumido pelo updater.

O mesmo workflow agora executa um smoke **nativo ARM64** do perfil Lite em `ubuntu-24.04-arm`: compila web/MCP para o runner ARM, puxa dependências pelos digests fixados, inicia os serviços e testa saúde HTTP/HTTPS. Esse teste demonstra compatibilidade de runtime Linux ARM64 do perfil Lite quando aprovado; não mede consumo ou boot de um Android real. O perfil completo e os motores locais ainda requerem smoke ARM64 próprio.

Após a publicação de um candidato completo, o workflow manual **F13 Signed install smoke** recebe o ID da execução candidata. Em runners descartáveis AMD64 e ARM64, ele confirma a origem do candidato, monta pacote e instalador do checkout, assina um manifesto **temporário apenas para CI**, executa a primeira instalação Lite com imagens reais por digest e verifica HTTP/HTTPS e `active.json`. A chave temporária é descartada; esse ensaio não publica release estável nem aprova rollback de produção.

## Primeira instalação sem Git ou build no host

Quando houver uma **release estável assinada**, o workflow anexa `cut-editor-stable.json`, `cut-editor-stable.sig`, `cut-editor-deploy.tar.gz` e `cut-editor-installer.pyz`. O manifesto assinado contém os hashes SHA-256 dos dois últimos. Obtenha a chave pública de release por canal confiável; não a aceite da própria release que será verificada. Baixe os quatro artefatos da **mesma** release. No Linux guest ou host com Docker Engine/Compose, verifique antes de executar o instalador:

```sh
openssl dgst -sha256 -verify trusted-release.pem -signature cut-editor-stable.sig cut-editor-stable.json
python3 - <<'PY'
import hashlib, json
from pathlib import Path
manifest = json.loads(Path('cut-editor-stable.json').read_text())
for name, field in [('cut-editor-deploy.tar.gz', 'bundleDigest'), ('cut-editor-installer.pyz', 'installerDigest')]:
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == manifest[field], name
print('Artefatos verificados')
PY
python3 cut-editor-installer.pyz \
  --manifest cut-editor-stable.json --signature cut-editor-stable.sig \
  --bundle cut-editor-deploy.tar.gz --trusted-key trusted-release.pem \
  --target /opt/cut-editor --lan-host 192.168.1.20 --https-port 8443 --lite --enable-boot
```

Substitua o IPv4 pelo endereço Wi-Fi **do telefone** se ele encaminha as portas da VM; o IP interno do guest não serve para os outros clientes. Execute como root para `--enable-boot`. O instalador exige no mínimo 2 GiB de RAM e 4 GiB livres para Lite; para Full, 6 GiB de RAM e 8 GiB livres. Esses são limites mínimos operacionais, não medições de desempenho. `--enable-boot` requer Alpine/OpenRC e `/opt/cut-editor`; registra o stack para iniciar depois do daemon Docker **quando a VM já estiver ligada**. O arranque da VM pelo Android, o encaminhamento das portas 3100/3101/443 e a política de bateria ainda precisam ser configurados e ensaiados no aparelho.

O instalador só aceita diretório novo ou uma tentativa anterior da **mesma** release. Uma falha deixa `.cut-editor/install-pending.json` e os volumes para diagnóstico/reexecução; não executa `down -v`. Use o mesmo comando após corrigir a causa. Instalações ativas devem usar `updater.py`, nunca o instalador inicial. Nenhuma release estável/chave pública oficial foi publicada até esta documentação; o comando acima descreve o fluxo quando esses artefatos existirem.

### Verificação a partir de outro aparelho na LAN

Depois da instalação e do encaminhamento de portas da VM, copie **somente** `deploy/mobile/lan_probe.py` e o certificado `root.crt` da CA Caddy para um PC na mesma Wi-Fi. No guest, o certificado pode ser extraído com `docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt ./root.crt`. No PC, execute `python3 lan_probe.py --host 192.168.1.20 --https-port 8443 --ca root.crt`. O probe verifica o Editor em HTTP/HTTPS com validação real do certificado e a saúde do MCP na porta 3101. Um teste dentro da VM não substitui este teste externo. Guarde a CA em local confiável; não use opção que desabilite TLS.

## Atualizador experimental (F13-E/F, ativação manual)

O administrador precisa instalar em `.cut-editor/trusted-release.pem` a chave pública de assinatura obtida por canal confiável. Nunca usar a chave privada no host de distribuição. Ainda não existe uma release estável assinada publicada pelo workflow. O gate CI foi implementado, mas a homologação da promoção estável, dos backups/rollback e a gestão de chaves são pendentes; não usar manifestos de candidatos para produção.

O formato exigido é o manifesto estável schema 1, com imagens por digest, hashes dos três arquivos Compose/Caddy/Lite, plataformas, SHA de origem, sequência inteira crescente, `dataSchema` e `rollbackSafe: true`. A assinatura é binária RSA/SHA-256 verificada por OpenSSL. O protótipo só aceita releases com a mesma topologia e schema; mudanças exigem migração manual. Não presumir compatibilidade sem teste.

```sh
# Consultar estado, sem alterar containers
python3 deploy/mobile/updater.py status
# Baixar imagens somente de release assinada, quando existir
python3 deploy/mobile/updater.py stage-latest
# Alternativa: artefatos locais assinados
python3 deploy/mobile/updater.py stage --manifest /caminho/manifest.json --signature /caminho/manifest.sig
```

No modo Lite, incluir --lite nos comandos de staging, backup, ativação e inicialização; não trocar perfil durante uma instalação gerenciada. Staging valida assinatura, topologia, sequência, arquitetura e digest; não recria containers. Para primeira homologação use host descartável.

### Backup e ativação

Feche todos os clientes, finalize render/uploads e sincronize/salve os projetos antes de parar os containers. O mecanismo automático de exclusão de novas sessões ainda não existe. Não reabra o Editor até acabar a manutenção. Use o mesmo nome Compose, perfil e .env da instalação. Exemplo perfil completo:

```sh
# Execute o stop abaixo apenas se a Evolution estiver instalada.
docker compose --project-name cut-editor-evolution --env-file .cut-editor/modules/evolution.env -f deploy/modules/evolution/compose.yml stop
docker compose stop
python3 deploy/mobile/backup.py /caminho/privado/backup-novo --maintenance-confirmed
python3 deploy/mobile/host.py start
# O primeiro upgrade exige identificar o schema do baseline após auditoria.
# Substitua SCHEMA_CONFIRMADO pelo identificador efetivamente validado.
python3 deploy/mobile/updater.py activate --maintenance-confirmed --backup-receipt /caminho/privado/backup-novo/receipt.json --baseline-schema SCHEMA_CONFIRMADO
```

Se detectar a Evolution instalada, o backup inclui automaticamente os volumes de sessão, PostgreSQL e Redis do módulo e sua configuração local. Se o módulo estiver rodando, com configuração ausente ou com volumes incompletos, o comando para sem emitir um recibo. Backups anteriores não incluem o módulo. Ao fim da manutenção, após confirmar que o Editor voltou, retome os containers existentes da Evolution com o mesmo comando Compose acima, trocando `stop` por `start`. Não use `down -v`.

O backup usa a imagem PostgreSQL existente somente para executar tar com volumes montados em leitura, sem rede, após verificar que não há containers ativos do projeto ou usando os volumes. Arquiva .env e configurações: os arquivos contêm segredos, guarde em armazenamento privado e preferencialmente criptografado. Não contém dados exclusivos do navegador. Verifica hashes, lê todo o conteúdo dos arquivos tar e rejeita caminhos de extração inseguros; ainda não comprova restauração integral. O backup deve ser feito imediatamente antes da ativação, sem reabrir clientes ou executar jobs entre etapas.

A ativação valida o recibo, projeto Compose e configuração, guarda tags locais das imagens em execução, registra transação e recria apenas web/MCP e, no perfil completo, IA e transcrição. O Compose não usa build nem pull durante a troca. Healthchecks básicos verificam web, MCP e motores ativos; ainda não validam edição/export real. Se falhar, tenta voltar às imagens antigas quando schema compatível. Não restaura banco automaticamente. Se interrompido, o bootstrap recusa iniciar uma transação não resolvida; o Docker daemon pode reiniciar containers sozinho conforme restart policy, portanto a recuperação após perda de energia ainda precisa de homologação.

```sh
# Se houver transação interrompida e após fechar clientes:
python3 deploy/mobile/updater.py recover --maintenance-confirmed
python3 deploy/mobile/updater.py status
```

O override ativo permanece local em .cut-editor e é reaplicado pelo host.py no boot. Não apagar esse diretório, tags de rollback ou backups. Não executar docker compose diretamente para recriar uma instalação gerenciada sem o override. Ainda não há aplicação automática por timer; o timer existente apenas verifica versões públicas.

Próximas etapas: homologar builds (inclusive imagens de terceiros, runtime e ARM64 real), fixar digests de todas as dependências e bundle Compose, gate estável automatizado após testes, assinatura/verificação, comparação com versão instalada, transação de download/instalação, backup e rollback seguros, coordenação com sessões e jobs ativos, painel autenticado e testes de energia/rede. Não habilitar auto-instalação até essas etapas.


## Terceiro lote — painel e publicação estável protegida

A aba Configurações > Atualizações consulta GET /api/updates/status com token LAN já configurado. A rota também aceita o token interno de automação para leitura pelo supervisor. Retorna somente estado sanitizado e contagens de sessões recentes (janela conservadora de 120 s) e renderizações queued/rendering; não devolve projetos, nomes, caminhos de backup ou credenciais. Ausência de atividade observada NÃO significa que o host esteja seguro para atualização automática. Clientes offline/antigos, uploads e alterações não sincronizadas ainda precisam de coordenação exclusiva.

O bootstrap cria .cut-editor-status; somente essa pasta é montada read-only no web, nunca o diretório privado .cut-editor. Execute manualmente `python3 deploy/mobile/status_export.py --monitor /caminho/monitor.json` para publicar estado, ou instale os exemplos cut-editor-status.service/timer (ajuste paths, execute como administrador e habilite o timer; o exporter é isolado sem rede nem acesso Docker intencional). O timer atualiza a cada minuto a leitura do monitor de 15 minutos. O painel Atualizar status consulta o snapshot; não dispara download/instalação. A ativação manual recusa estado desconhecido, sessões recentes ou renders pendentes; requer versão base com a rota nova, todos os clientes fechados, manutenção confirmada e backup. Essa checagem não impede corrida com novas sessões e não é lease.

### Distribuição

- F13_AUTO_CANDIDATES=true (Actions repository variable): opt-in de builds e publicação de candidatos em pushes relevantes na main. A branch de testes não publica. Atualização somente documental não dispara candidato; o roadmap embutido será renovado no próximo build funcional.
- Workflow F13 Stable promotion (guarded): execução manual na main, ID da execução de candidatos bem-sucedida do mesmo SHA, schema auditado e confirmação de restauração/rollback. Exige F13_STABLE_ENABLED=true, ambiente protegido f13-stable com aprovação de mantenedor e secret de assinatura F13_RELEASE_SIGNING_KEY (PEM RSA privada; nunca colocar no repositório). A chave pública correspondente deve ser instalada no host por canal confiável.
- Gate valida proveniência do candidato, hashes, três workflows CI aprovados no SHA exato da main, imagens de terceiros pinadas por digest e smoke nativo AMD64/ARM64 com imagens candidatas exatas. Assina manifesto com OpenSSL, cria release draft e só então publica os dois artefatos. O código da promoção é experimental; não habilitar variáveis antes de homologar e configurar proteção de ambiente.
- As cinco imagens externas do Compose estão fixadas por digest de índice OCI, consultado com `docker buildx imagetools inspect` em 03/12/2026. O gate de promoção agora confere no registry as variantes AMD64/ARM64. O smoke Docker AMD64 da main passou no commit `0e71520`; faltam smoke nativo ARM64, disponibilidade dos runners ARM64 para promoção e homologação mobile real. Nenhuma release estável foi publicada nesta etapa.

Pendente: manutenção exclusiva com confirmação de saves/uploads/clientes e bloqueio de novas operações; restauração real e testes de atualização/rollback; pin e teste de terceiros; ativar pipeline seguro após homologação; automatizar staging/aplicação somente quando seguro; controle administrativo de atualização e histórico completo no painel.
