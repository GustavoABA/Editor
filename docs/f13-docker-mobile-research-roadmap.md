# F13 — pesquisa e roteiro para servidor Docker em celular

Pesquisa feita em 03/12/2026; estado atualizado em 06/12/2026. Na `main`, `deploy/mobile/host.py` prepara um host **Linux com Docker Engine e Compose**; `compose.lite.yml` separa motores pesados; o instalador assinado prepara uma instalação nova no Linux/VM; o pipeline compila candidatos multiarch em runners nativos. O protótipo Alpine ARM64 com QEMU via Termux passou por boot, reboot e instalação do Editor Lite dentro da VM em runner Linux ARM64. Monitor, backup e atualização assinada ainda são experimentais. Não existe APK com runtime Android integrado, instalador de celular completo nem release estável homologada. O Compose usa volumes persistentes e publica a interface em 3100/443 por padrão ou 8443 no protótipo móvel. O web não recebe o socket Docker.

## O que os projetos semelhantes demonstram

| Referência | Solução observada | Decisão para o Cut Editor |
| --- | --- | --- |
| [termux-qemu-docker](https://github.com/luisdavim/termux-qemu-docker) | VM Alpine ARM64 no QEMU via Termux, daemon real, encaminhamento de portas e compartilhamento por Virtio-9p | Fazer protótipo **dentro da VM Linux**, executar Compose no guest e encaminhar 3100/443 ao IP Wi-Fi do telefone. Auditar persistência e permissões antes de adotar o gerenciador como dependência. |
| [android-docker-qemu](https://github.com/sulthonzh/android-docker-qemu) | VM Debian no QEMU em Android sem root, Docker/Compose no guest e boot automatizado | Usar como segunda referência para boot e recuperação; validar em aparelho próprio, sem presumir desempenho. |
| [docker-mobile](https://github.com/farzanshibu/docker-mobile) | APK com VM Alpine embutida e QEMU/KVM, Compose e portas; demonstra `hello-world`/nginx em emulador ARM64 | Referência para embalagem futura. Não copiar daemon TCP `0.0.0.0:2375`: acesso ao Docker equivale a controle do host. Preferir comandos dentro da VM ou canal local protegido. |
| [Termux:Boot](https://github.com/termux/termux-boot) | Inicia scripts após o boot Android | Testar como mecanismo de partida do protótipo; medir restrições de bateria e reinício do processo em dispositivo real. |
| [Termux PRoot](https://github.com/termux/proot-distro) e [falha cgroups no Stack Overflow](https://stackoverflow.com/questions/61947192/dockerd-error-on-android-failed-to-start-daemon-devices-cgroup-isnt-mounted) | PRoot fornece userland; um relato de `dockerd` no Android falha por cgroups | PRoot sozinho não é critério de suporte ao Engine. Uma instalação Android com kernel/root modificados é rota separada e específica por aparelho. |
| [Docker multi-platform](https://docs.docker.com/build/building/multi-platform/) | Índices OCI permitem variantes AMD64/ARM64; emulação não substitui execução nativa para medir desempenho | Publicar imagens próprias multiarch fora do telefone e testar as variantes no CI e em aparelho ARM64. |

## Arquitetura escolhida para o primeiro protótipo

```text
Android ARM64 + Termux:Boot
  -> QEMU ARM64 (KVM se existir; TCG caso contrário)
    -> Linux guest + Docker Engine + Compose + volumes no disco persistente da VM
      -> Cut Editor Lite: web, banco, Redis, proxy Redis, Caddy, MCP HTTP
  -> encaminhamento explícito de 3100/3101/8443 no Android/Wi-Fi
  -> navegador de outro dispositivo na mesma LAN
```

O `host.py` deve rodar **no guest**, no mesmo filesystem visível ao daemon, com `--lan-host` apontando para o IPv4 Wi-Fi do Android quando necessário e `--https-port 8443`. O autodetector de rota do guest pode retornar IP privado da VM, que não é o endereço do telefone. Publicar 3100/3101/8443 no telefone exige teste a partir de outro dispositivo; `curl localhost` dentro da VM não prova LAN. HTTPS exige certificado/CA confiável nos clientes. Não abrir a API Docker na LAN.

O perfil Lite atual inicia sem o modelo local e sem transcrição; ele serve para medir bootstrap e edição básica, mas **não comprova o fallback HyperFrames ou a análise de áudio**. Essas funções exigem teste posterior com os motores ativos e medições de RAM, tempo, temperatura e armazenamento. O fallback CPU no perfil completo pode ser inviável em celulares com pouca memória; a interface deve informar a indisponibilidade de forma explícita.

Para transformar o protótipo em APK, o QEMU precisa de um executável ARM64 construído para Android/Bionic e de suas bibliotecas nativas empacotadas; o ELF Linux usado no runner não é um binário Android. O projeto `docker-mobile` ilustra a extração de pacotes Termux e a execução a partir de `nativeLibraryDir`, mas o Cut Editor ainda precisa de empacotamento reproduzível, licenças/fontes correspondentes, verificação dos assets e um serviço Android que mantenha a VM ativa. O APK também deve preparar o disco e instalar uma release assinada sem expor o socket Docker na rede.

## Roadmap com critérios de saída

1. **Base reproduzível (Linux validado):** imagens externas fixadas por digest de índice OCI com AMD64 e ARM64; CI valida Compose Full/Lite e build das imagens próprias. Cinco índices foram consultados com `docker buildx imagetools inspect` em 03/12/2026, e o smoke AMD64 passou. O [smoke nativo ARM64 Lite](https://github.com/GustavoABA/Editor/actions/runs/47027581737) também passou: compilou web/MCP, iniciou dependências pinadas e verificou HTTP/HTTPS por IPv4. O [novo candidato multiarch](https://github.com/GustavoABA/Editor/actions/runs/47174669266) compilou cada arquitetura em runner nativo e reuniu os digests num índice verificado; a [instalação assinada em AMD64 e ARM64](https://github.com/GustavoABA/Editor/actions/runs/47239127142) validou HTTPS em 8443. Falta executar no telefone.
2. **Protótipo Android ARM64 (parcial):** `deploy/mobile/android/build_guest.sh` cria o disco Alpine ARM64 sem senha fixa nem Docker TCP; `start_vm.sh` liga QEMU com portas 3100/3101/8443 e console Unix privado. O [CI ARM64](https://github.com/GustavoABA/Editor/actions/runs/47170331918) iniciou o guest duas vezes, confirmou `docker info` e `docker compose version` em ambos os boots, executou `hello-world` ARM64 dentro da VM, verificou as três portas encaminhadas ao host e publicou assets candidatos com cerca de 205 MB compactados (disco descompactado de 8 GiB). O [ensaio de instalação na VM](https://github.com/GustavoABA/Editor/actions/runs/47703378162) instalou o Editor Lite por manifesto temporário assinado, comprovou a parada do Compose pelo serviço OpenRC na primeira desligada e verificou HTTP, MCP e HTTPS pelo host após reboot. O [CI do desligamento via Guest Agent](https://github.com/GustavoABA/Editor/actions/runs/47435727755) confirmou dois boots e duas paradas solicitadas ao guest. Falta registrar modelo/Android/RAM/armazenamento, iniciar no telefone, medir espaço real do daemon, testar as três portas a partir de PC na mesma Wi-Fi com `lan_probe.py`, inclusive após reboot e sem internet, e medir TCG/KVM. Não alegar compatibilidade Android a partir do runner Linux.
3. **Pacote instalável (parcial no Linux guest):** o pipeline prepara `cut-editor-deploy.tar.gz` e `cut-editor-installer.pyz`, vinculados por hash ao manifesto assinado; o instalador cria configuração e Compose novos, puxa imagens pré-compiladas, testa saúde e oferece boot OpenRC após o daemon. Workflows manuais testaram a primeira instalação com imagens candidatas reais em runners AMD64/ARM64 e dentro da VM ARM64. Para Android sem root, o instalador aceita `--https-port 8443` e o Compose publica essa porta. Falta publicar release estável/chave confiável, empacotar VM/QEMU num APK, testar o encaminhamento de portas no telefone, boot do app e recuperar falhas reais. Preservar volumes, tokens e CA Caddy. Evitar `git pull` e compilação inicial no telefone.
4. **Atualização segura:** passar pelo gate CI na `main`, assinar manifesto, instalar apenas release aprovada. Implementar exclusão de novas edições durante manutenção, confirmar saves/uploads e testar backup/restauração/rollback em host descartável. Simular queda de energia, rede, espaço e imagem incompatível.
5. **Homologação do editor:** importação, preview, edição em dois clientes LAN, exportação, HyperFrames, transcrição e fallback IA em Android real. Registrar RAM, tempo de boot, geração e render, tamanho de imagens, temperatura, consumo de bateria e comportamento após horas em segundo plano. Só então marcar F13 concluída e habilitar atualização automática.

## Imagens externas verificadas nesta pesquisa

Os digests abaixo são **índices multiarch**, não digests de uma variante isolada. Foram consultados no registry em 03/12/2026, e o Compose os fixa para impedir mudança silenciosa do conteúdo do deployment.

| Serviço | Referência | Digest do índice |
| --- | --- | --- |
| db | `postgres:17` | `sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9` |
| redis | `redis:7-alpine` | `sha256:7f7d30b7fdd09467bac58198a1f166dd69789d348d4fe859cccb20e0cf287fbe` |
| serverless-redis-http | `hiett/serverless-redis-http:latest` | `sha256:5b0bb9239fce53abf87b2018a7a0deb9ec7bd900c5360738fe5fbeeb426f9150` |
| caddy | `caddy:2-alpine` | `sha256:003a97808e781aa9f7e75cc2f43d34d461099031faf5e20faefb9f61126836f0` |
| importer opcional | `ghcr.io/justayden/ytdl-ui:2.5.0` | `sha256:1a6778778343565b56936d0b825121179c2faa16f9d3aca70f21bc142b3e42b9` |

Fixar o digest torna o deploy reproduzível, mas não prova saúde funcional. Antes de trocar qualquer imagem em uma instalação existente, testar com cópia dos dados e guardar backup. O importador é opcional e deve ter smoke próprio antes de ser incluído no pacote do telefone.

**Validação local em 03/12/2026:** 34 testes Python do F13 passaram (um skip), os perfis Compose Full/Lite validaram e o gate consultou os cinco índices no registry com AMD64/ARM64. A criação/verificação local do pacote e do instalador com manifesto temporário assinado passou. O smoke Docker local não foi concluído: `docker pull` do PostgreSQL falhou ao registrar camada por falta de espaço (`no space left on device`; filesystem com cerca de 450 MiB livres). Nenhuma imagem ou volume existente foi removido para liberar espaço. O CI executou o stack Lite em ARM64 nativo e o workflow separado aprovou a primeira instalação em AMD64/ARM64 com um candidato publicado.

**CI da `main` em 03/12/2026, commit `0e71520`:** [F13 host-tests](https://github.com/GustavoABA/Editor/actions/runs/47002927359), [Next Fast Build](https://github.com/GustavoABA/Editor/actions/runs/47002927337), [Bun CI](https://github.com/GustavoABA/Editor/actions/runs/47002927308) e [Docker production smoke](https://github.com/GustavoABA/Editor/actions/runs/47002927265) concluíram com sucesso. O smoke Docker em AMD64 subiu o stack e verificou saúde, HyperFrames, IA local, MCP, transcrição e HTTPS. Nesse commit ainda faltava execução nativa ARM64 e no telefone Android, inclusive desempenho e boot.

**CI adicional na `main` em 03/12/2026, commit `87a85b5`:** [Next Fast Build](https://github.com/GustavoABA/Editor/actions/runs/47027581793), [Bun CI Linux/macOS/Windows](https://github.com/GustavoABA/Editor/actions/runs/47027581846), [Docker production smoke](https://github.com/GustavoABA/Editor/actions/runs/47027581699), [F13 host-tests + ARM64 Lite](https://github.com/GustavoABA/Editor/actions/runs/47027581737), [candidato multiarch](https://github.com/GustavoABA/Editor/actions/runs/47027592244) e [instalação assinada Lite em AMD64/ARM64](https://github.com/GustavoABA/Editor/actions/runs/47028435564) passaram. O primeiro ensaio de instalação havia revelado falha TLS para cliente IPv4 sem SNI; `default_sni` corrigiu o problema e o segundo ensaio validou HTTPS com a CA local. Esses testes não comprovam boot, encaminhamento LAN ou desempenho em Android.
