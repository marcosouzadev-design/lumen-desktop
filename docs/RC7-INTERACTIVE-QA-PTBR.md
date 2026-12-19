# Lumen Desktop RC7 R3 — homologação gráfica manual (VM isolada)

## Candidata de engenharia e segurança

- ISO congelada: [artefato R3 17230525430](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50288415508/artifacts/17230525430).
- Arquivo: Lumen-RC7-CONSOLIDATED-ENGINEERING-x86_64.iso
- SHA256: 49ee9ea55088e94a84fd1dd8165b627afcbb2e1a708c832437b521774feeca4e
- No PowerShell, executar Get-FileHash -Algorithm SHA256 -LiteralPath ".\Lumen-RC7-CONSOLIDATED-ENGINEERING-x86_64.iso" no diretório da ISO extraída e comparar o hash.
- VM nova: UEFI, Secure Boot com confiança UEFI CA Linux compatível, 4 vCPU, 6 GiB RAM, um disco virtual vazio de pelo menos 40 GiB e a ISO em unidade óptica virtual. Sem rede inicialmente, sem discos físicos, sem passthrough, sem pastas compartilhadas. Esses recursos são de QA, não requisitos mínimos do produto. Registrar limitações do hipervisor.
- NUNCA instalar nos SSDs internos do notebook, em pendrive com dados ou em disco virtual existente. Se houver outro destino além do disco descartável recém-criado, cancelar.

## Teste 1 — instalação gráfica sem criptografia

1. Iniciar a sessão Live, conferir idioma, teclado brasileiro e Fusion Dark. Abrir o instalador, cancelar uma vez e reabrir.
2. Na tela de boas-vindas, confirmar Português (Brasil) e teclado desejado; clicar Próximo.
3. Em Destinação, clicar Alterar destino se nenhum disco estiver selecionado. Conferir o único disco virtual novo pelo tamanho e identificação. Selecioná-lo explicitamente; cancelar se houver dúvida.
4. Selecionar Usar todo o disco apenas nesse disco descartável. Na configuração de armazenamento deixar criptografia desmarcada nesta rodada.
5. Na revisão, conferir o destino, tipo de instalação e armazenamento antes de confirmar. Registrar captura sem dados pessoais.
6. Aguardar sucesso real. Desligar pelo próprio sistema, retirar a ISO, iniciar somente pelo disco virtual. Concluir o primeiro acesso com credenciais temporárias de QA. Não registrar senhas.
7. Confirmar desktop, menu, busca, Lumen Center, rede/áudio conforme o ambiente, logout e novo login. Alternar Fusion Claro, reiniciar e conferir persistência; voltar ao Dark se desejado.
8. Registrar as verificações abaixo no terminal do sistema instalado (somente leitura):

```sh
grep -w rd.live.image /proc/cmdline || true
mokutil --sb-state
getenforce
systemctl is-active firewalld
bootc status
findmnt -no SOURCE,OPTIONS /usr
systemd-analyze
free -b
systemctl --failed --no-pager
systemctl --user --failed --no-pager
```

## Teste 2 — instalação gráfica criptografada

Repetir em outra VM/disco virtual vazio independente, ativando criptografia, usando senha temporária sem registrá-la. Conferir revisão e destino, concluir instalação e desligar; retirar ISO. Confirmar duas inicializações com desbloqueio e persistência de um arquivo de teste. Identificar a partição correta com lsblk -f; se necessário verificar LUKS2 com cryptsetup luksDump na partição virtual identificada (somente leitura). Nunca executar comandos de particionamento no host.

## Evidências e limites

Registrar por etapa: aprovado, falhou ou não testado; hash, plataforma da VM, idioma/layout, telas de destino e revisão, conclusão, boot sem ISO, primeiro login e persistência. Remover senhas, UUIDs e dados pessoais das evidências. Teste automatizado Kickstart/LUKS2 e abertura do instalador já passaram; não equivalem à instalação gráfica. R3 automática avançou até Destinação sem disco selecionado e parou sem particionar. Este guia é procedimento pendente, não resultado. Hardware físico, HDMI, RAM instalada e release trust têm gates separados. Não instalar nos discos internos para homologação física Live.


## Diagnóstico adicional GRUB — somente na VM instalada

O ensaio automatizado de 19/12/2026 demonstrou que é possível escrever o indicador `boot_success` em namespace privado mantendo /boot global ro. Porém, a configuração principal apresentou zero referências diretas ao indicador. Antes de decidir uma correção para o serviço original, coletar apenas estas evidências **na VM descartável instalada e sem ISO conectada**, depois de pelo menos 3 minutos de sessão:

```bash
printf '%s\n' '=== Bootloader/status ==='
systemctl --user show grub-boot-success.service -p ActiveState -p Result -p ExecMainStatus
findmnt -n -M /boot -o FSTYPE,VFS-OPTIONS,FS-OPTIONS
sudo bootupctl status
printf '%s\n' '=== Inventario dos arquivos GRUB (sem UUIDs ou conteudo integral) ==='
sudo find /boot/grub2 /boot/efi/EFI -type f -name '*.cfg' -exec grep -HcE 'boot_success|boot_indeterminate|menu_auto_hide|menu_hide_ok|boot_counter|boot_count|fallback' {} +
sudo find /boot/grub2 /boot/efi/EFI -type f -name '*.cfg' -exec grep -HcE 'source|configfile|blscfg' {} +
```

A listagem e contagens são triagem, não análise completa da cadeia ativa. Se bootupctl não estiver disponível, se diretório estiver ausente ou grep retornar zero, registrar o resultado; não criar arquivos nem alterar montagem. A etapa seguinte pode solicitar leitura seletiva dos includes, com UUIDs removidos. Não executar grub2-set-bootflag, editar variáveis, remontar /boot, reiniciar/mascarar unidades ou modificar UEFI. Fazer isso com os dois tipos de instalação se viável; não trocar os discos físicos por uma VM raw.
