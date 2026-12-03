# Protótipo de VM ARM64 para Android

Este diretório produz um **guest Linux Alpine** com Docker Engine e Compose e oferece um iniciador QEMU para Termux. É uma etapa de validação do runtime; **ainda não é um APK do Cut Editor**, não inclui uma release estável do editor e não substitui o teste em um telefone real. O processo usa a arquitetura [`virt` e encaminhamento de portas do QEMU](https://www.qemu.org/docs/master/system/invocation.html) e os pacotes [Alpine ARM64](https://pkgs.alpinelinux.org/packages?arch=aarch64&branch=v3.23).

## Build e teste de boot

No Linux ARM64 com Docker, rode `ROOTFS_GIB=10 bash deploy/mobile/android/build_guest.sh ./vm-assets`. O script recusa sobrescrever uma imagem existente. Ele cria `vmlinuz-virt`, `initramfs-virt`, `rootfs.img`, `rootfs.img.gz` e `SHA256SUMS`. O disco é esparso no builder, mas **a cópia descompactada ocupa até 10 GiB no telefone**. O [workflow F13 Android guest prototype](../../../.github/workflows/mobile-guest-prototype.yml) executa build e dois boots em runner ARM64 descartável, confirma `docker info`/`docker compose version` dentro da VM, roda `hello-world` ARM64 pelo console privado e testa as três portas encaminhadas do guest ao host. O artefato de CI é um protótipo de curta retenção, sem assinatura de release.

O guest inicia Docker com socket Unix interno, sem listener TCP. Não há senha fixa de root na imagem: no primeiro boot uma senha aleatória é gerada e aparece **uma vez no console serial local**. Preserve `serial.log` com acesso restrito; ele contém essa senha. O disco `rootfs.img` guarda containers, banco, volumes, CA Caddy e configuração. Faça backup dele com a VM parada.

## Ensaio em telefone ARM64

No Termux, instale os pacotes `qemu-system-aarch64-headless`, `procps` e `socat`, copie os três assets para uma pasta privada, confira `sha256sum -c SHA256SUMS` antes de descompactar e rode `gzip -dk rootfs.img.gz`. Em seguida, copie `start_vm.sh` e execute `bash start_vm.sh start /caminho/privado/vm-assets`. Os comandos `status`, `console` e `stop` usam o mesmo diretório. `console` abre uma conexão local interativa para instalar o Editor no guest; leia a senha do primeiro boot no `serial.log`. Use espaço interno confiável, não armazenamento compartilhado com outros aplicativos.

O iniciador seleciona KVM quando `/dev/kvm` está acessível; caso contrário usa TCG. O padrão é 3072 MiB e 2 CPUs, ajustáveis por `CUT_EDITOR_VM_RAM_MB` e `CUT_EDITOR_VM_CPUS`. Ele encaminha **3100, 3101 e 8443** do guest para as mesmas portas do telefone. O guest precisa receber o Cut Editor por uma release estável assinada; instale com `--lan-host <IPv4 Wi-Fi do telefone> --https-port 8443 --lite --enable-boot` conforme o [guia de instalação](../README.md). O serviço OpenRC inicia o stack após o daemon no próximo boot da VM. Uma instalação já feita funciona offline com as imagens locais.

Teste de outro aparelho na mesma Wi-Fi: `python3 lan_probe.py --host <IPv4 Wi-Fi do telefone> --https-port 8443 --ca root.crt`. Confirme também reboot, perda de rede, espaço e desempenho. Não exponha as portas por roteador ou túnel público sem configuração específica. O protótipo via Termux ainda depende de iniciar o processo Android e de permissões de bateria/segundo plano; a integração direta em um APK permanece aberta.
