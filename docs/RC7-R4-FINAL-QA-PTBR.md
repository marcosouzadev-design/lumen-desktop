# Lumen Desktop RC7 R4 — candidata congelada e roteiro único de homologação (PT-BR)

**Estado em 23/12/2026:** 14/14 jobs da compilação consolidada aprovados em 21/12/2026, em 1h29min05s. Candidata de engenharia; não é Release 1.0 de produção. Mantém-se a ISO R4 exata até concluir a homologação manual e decidir correções de produto com evidência.

## 1. ISO exata

- [Execução 50910654027](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50910654027) — commit de build `72e2d9f724fdefeecd95e78cdbbcec38811ee4e5`.
- [Baixar ZIP da ISO final — artefato 17488237459](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50910654027/artifacts/17488237459), 4.017.488.300 bytes; expira em **04/01/2027, 19:51 BRT**. Preservar cópia verificada antes da expiração.
- SHA-256 do ZIP: `717cbfb317191f1d6965f58965f94243b8e7c85b5f52d1caf0150f7785d25907`.
- Arquivo após extrair: `Lumen-RC7-CONSOLIDATED-ENGINEERING-x86_64.iso`.
- SHA-256 da ISO: `fc00635c1c21b123da905de3d888eebadf69d77d691f31879426bc3743a8a122`. O nome é igual ao das revisões anteriores; conferir hash, não apenas nome. O SHA-256 foi observado nos jobs que baixaram a ISO final, não calculado novamente localmente neste registro.

No PowerShell, no diretório da ISO extraída:

```powershell
$iso = ".\Lumen-RC7-CONSOLIDATED-ENGINEERING-x86_64.iso"
$expected = "fc00635c1c21b123da905de3d888eebadf69d77d691f31879426bc3743a8a122"
$actual = (Get-FileHash -Algorithm SHA256 -LiteralPath $iso).Hash
if ($actual -ieq $expected) { "ISO RC7 R4: integridade OK" } else { throw "HASH DIVERGENTE: NAO UTILIZAR" }
```

## 2. Resultado automatizado congelado

| Critério | Resultado |
| --- | --- |
| Build/finalize, BIOS, UEFI, Secure Boot e UEFI sem Secure Boot | PASS (6 jobs) |
| Instalação e sessão Wayland baseline/experiment | PASS (2 jobs) |
| Abertura e cancelamento do instalador gráfico, disco inalterado | PASS (1 job; não é instalação gráfica completa) |
| LUKS2 em duas inicializações frias | PASS (1 job) |
| Wine PE sintético com restrições de sandbox | PASS (1 job; não é compatibilidade universal) |
| Guest transitório de QA no libvirt | PASS (1 job; não é Windows real) |
| Bootc assinado, rejeição de não assinados, rollback | PASS (1 job; registro e chave QA) |
| LUKS2 + bootc assinado e persistência em quatro boots | PASS (1 job; registro e chave QA) |

Preflight anterior: [fonte 50906238142](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50906238142) e [Wayland 50906238334](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50906238334), commit `a3935cc2c6db3861f3c95966b3a10fad11a39fb7`. O build contém os assets R4 e confirma `FUSION2_R4_PAYLOAD_ASSETS=pass`. Em quatro sessões instaladas (baseline, experiment, Wine, VM guest): primeiro login automático e recuperação do layout stock com o próprio serviço nativo, idempotência e tema nativo aprovados. O fallback é uma fixture sintética no Plasma real; a criação de conta pelo OOBE gráfico manual ainda não foi verificada.

Evidências úteis (guardar cópia antes da expiração):
- [Baseline](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50910654027/artifacts/17489074014) e [experimento](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50910654027/artifacts/17488993745) — expiram 28/12/2026.
- [LUKS2](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50910654027/artifacts/17491860141), [Wine](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50910654027/artifacts/17490811174), [VM](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50910654027/artifacts/17491155302) — expiram 28/12/2026.
- [GUI](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50910654027/artifacts/17489167808), [bootc assinado](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50910654027/artifacts/17491497890), [LUKS2 + bootc assinado](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50910654027/artifacts/17491392371) — expiram 04/01/2027.

## 3. Teste físico Live direcionado (Acer Nitro 5)

Usar pendrive dedicado de pelo menos 8 GB, sem dados a preservar; Rufus com alvo identificado pelo modelo/tamanho (modo DD se solicitado), UEFI e Secure Boot ligado. Não formatar o pendrive após gravação. Não iniciar instalação nos SSDs internos Kingston A2000/HP S700. Testar primeiro tela nativa.

- [ ] Fusion Dark automático, Aurora, barra inferior única, menu Super e logo correto.
- [ ] Tema claro/escuro pelo controle nativo Brilho e cor; voltar ao escuro.
- [ ] Firefox e Dolphin com controles de janela Lumen à direita, preferências preservadas.
- [ ] Lumen Center/Configurações, relógio e teclado ABNT2, rede, áudio, touchpad.
- [ ] HDMI: se monitor estiver disponível, hotplug, estendido, espelhado, reconexão e ausência de estática; caso contrário registrar não testado.
- [ ] Desligar, retirar pendrive e voltar ao Windows.

Salvar/transferir as evidências antes de desligar (Live não persistente). Se possível, executar `lumen-live-diagnostics | tee ~/lumen-rc7-r4-live.txt` e copiar o arquivo para outra mídia autorizada. Não tratar Live como teste de RAM/boot instalado.

## 4. Prioridade: instalação gráfica e OOBE — duas VMs descartáveis

Usar VM nova por rodada, UEFI/Secure Boot com confiança UEFI Linux compatível, 4 vCPU, 6 GiB RAM, disco virtual vazio >= 40 GiB; sem discos físicos, sem passthrough e sem pastas compartilhadas. Se a plataforma não suportar algum recurso, registrar a limitação. **Nunca instalar no Kingston A2000, HP S700 ou outro disco real para esta homologação.**

1. Iniciar Live, abrir o instalador, cancelar e reabrir. Conferir Português (Brasil), teclado ABNT2, fuso e destino.
2. Confirmar apenas o disco virtual vazio da rodada. Instalar pela interface, gravar revisão sem informações sensíveis. Primeira VM sem criptografia; segunda com LUKS2 e senha temporária não registrada.
3. Ao finalizar, desligar, ejetar ISO, iniciar pelo disco virtual e criar a conta via OOBE. Aguardar a sessão por até 60 s; **não aplicar tema ou layout manualmente antes de observar o resultado.**
4. Confirmar Fusion Dark, Aurora, barra única com logo Lumen, menu Super, busca, Center, tema de ícones, decoração de janelas e idioma. Se aparecer KDE stock, aguardar recuperação automática e registrar duração; se persistir, tirar foto e não modificar a configuração.
5. Alternar tema pelo controle nativo, reiniciar, conferir persistência, depois retornar ao Dark. Fazer logout e login. Verificar backup/restauração em pasta de teste. Em LUKS2, fazer dois boots e confirmar desbloqueio e arquivo de teste persistente.
6. Confirmar segurança no terminal da VM instalada, somente leitura:

```bash
grep -w rd.live.image /proc/cmdline || true
mokutil --sb-state
getenforce
systemctl is-active firewalld
bootc status
findmnt -no SOURCE,OPTIONS /
findmnt -no SOURCE,OPTIONS /usr
systemd-analyze
free -b
systemctl --failed --no-pager
systemctl --user --failed --no-pager
kreadconfig6 --file lumen-fusion2rc --group General --key FirstLoginPending
systemctl --user status lumen-fusion-displays.service --no-pager
```

Relatar cada item aprovado, falhou ou não testado. Preservar capturas da primeira sessão antes de intervenções. Remover senhas e identificadores pessoais do material enviado.

## 5. Desempenho e falhas de serviços

| VM instalada | Kernel + initrd + userspace | RAM ociosa mediana (KiB) | GB decimais |
| --- | ---: | ---: | ---: |
| baseline padrão | 10,282 s | 1.420.700 | 1,455 |
| experimento QA-only (software/allocator) | 12,003 s | 1.266.580 | 1,297 |

A meta de RAM <1 GB decimal não foi atendida; redução descritiva de 10,85%, sem inferência causal entre VMs distintas. Os tempos excluem firmware/loader, não aferem boot físico completo e não demonstram ganho em relação a R3. Preservar aceleração gráfica, acessibilidade e segurança. No baseline, maiores PSS: plasmashell 373316, kwin_wayland 200313, plasma-keyboard 147306 KiB; investigar experiência controlada e funcionalidade antes de alterar padrões. `ldconfig.service` gastou 1,458 s no caminho crítico baseline e 1,266 s experiment; remote-fs.target não explica todo o caminho e nenhum mount NFS/CIFS foi observado. Não desligar serviços indiscriminadamente com base no blame. Medição instalada física em disco dedicado, isolado e autorizado continua pendente.

`plasma-ksplash.service` terminou com sucesso nas duas VMs. `grub-boot-success.service` ainda falhou (status 1, criação de tmpfile em filesystem somente leitura); /boot ext4 ro, grubenv existe root:root 0600 1024 bytes. bootupctl confirma EFI com GRUB2/shim e arquivos cfg identificados na ESP e /boot. A busca ampla só lista arquivos com qualquer termo de boot/sourcing, não prova que boot_success é efetivamente usado. Recolher evidência seletiva na **VM descartável instalada**, após pelo menos três minutos, sem remount, alterações de flag, reset-failed ou mascaramento:

```bash
systemctl --user show grub-boot-success.service -p ActiveState -p Result -p ExecMainStatus
findmnt -n -M /boot -o FSTYPE,VFS-OPTIONS,FS-OPTIONS
sudo bootupctl status
sudo find /boot/grub2 /boot/efi/EFI -type f -name '*.cfg' -exec grep -HcE 'boot_success|boot_indeterminate|menu_auto_hide|menu_hide_ok|boot_counter|boot_count|fallback' {} +
sudo find /boot/grub2 /boot/efi/EFI -type f -name '*.cfg' -exec grep -HcE 'source|configfile|blscfg' {} +
```

O ensaio R3 de namespace privado continua apenas um experimento; não é correção distribuída. Decidir produto após análise da cadeia real do GRUB e recuperação. Não declarar zero falhas de sessão.

## 6. Fechamento de produção

São critérios separados: OOBE gráfico, HDMI/hardware, boot físico <= 15 s e RAM instalada <1 GB, aplicativos Windows representativos/guest Windows licenciado, canal permanente e custódia de chaves, rotação/revogação e interrupção/recuperação em canal real, aprovação do proprietário. Ver [Production updates](PRODUCTION-UPDATES.md). Nenhuma publicação de produção ou reutilização das chaves QA.

Priorizar a homologação da R4 congelada; nenhuma nova compilação ou repetição dos jobs verdes necessária neste momento. R3 fica como histórico e fallback, não como mídia de teste atual.
