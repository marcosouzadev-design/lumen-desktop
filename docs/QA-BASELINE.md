# Lumen Desktop — baseline de homologação

## 0.1.3 experimental — 2026-12-07

- ISO: workflow [47729756503](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/47729756503), artifact 16021679195.
- Homologação: [47814945581](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/47814945581), commit df00c53.
- BIOS, UEFI sem SB, UEFI SB desativado e UEFI SB ativado: 4/4 aprovados no QEMU/KVM.
- Todos: SELinux Enforcing, firewalld ativo, KDE Plasma, Wayland e ambiente Live.
- bootloader-update.service falhou nos quatro modos: bootupctl não encontra dispositivo de bloco de /boot ou /sysroot no Live.
- Instalador e aplicativos ainda não homologados. Identidade visual e os-release ainda Fedora.
- Artefatos de Actions são temporários (retenção configurada em 7 dias); não são release oficial.

## 0.1.4 candidata

Correção restrita ao squashfs Live: drop-in systemd com ConditionKernelCommandLine=!rd.live.image, sem desabilitar o serviço no sistema instalado. Revalidar os quatro firmwares e exigir zero serviços de sistema em failed. Não modifica kernel, initramfs ou payload OCI. A correção precisa ser incorporada também à fonte de composição Live antes de uma futura reconstrução integral. Não constitui homologação de instalação ou release.
