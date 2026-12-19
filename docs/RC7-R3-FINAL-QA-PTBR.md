# Lumen Desktop RC7 R3 — roteiro único de homologação final (PT-BR)

**Estado em 19/12/2026: candidata de engenharia congelada, qualificação virtual 13/13 acumulada mais a validação integrada LUKS2/bootc aprovada; diagnóstico e ensaio GRUB concluídos; necessidade de correção em produto ainda em análise. Não é a versão 1.0 de produção.** Este guia substitui os links e hashes de RC6/RC7/R2 para novos testes; os resultados antigos permanecem históricos.

## 1. Baixar e verificar a candidata exata

- [ZIP da ISO RC7 R3 — artefato 17230525430](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50288415508/artifacts/17230525430) (GitHub Actions, acesso autenticado; expira em 01/01/2027 às 10:22 BRT).
- Build: commit `d8b9b255162b89c32c25c366986ee8d43e7f4eac`. Requalificação QA-only: `a4b84ce11270d3ef4639245a49cafb492e8220c3`, sem alteração da ISO.
- Arquivo extraído: `Lumen-RC7-CONSOLIDATED-ENGINEERING-x86_64.iso`.
- SHA-256 do **ZIP** (4.004.381.100 bytes): `222ea2623e26db3f8c106d0e84940a57c5321d5978ba6fa6805d63b0e373ac41`.
- SHA-256 da **ISO**: `49ee9ea55088e94a84fd1dd8165b627afcbb2e1a708c832437b521774feeca4e`.
- Guardar uma cópia verificada localmente antes da expiração. O nome de arquivo é igual ao de outras candidatas; o hash diferencia R3.

No PowerShell, na pasta da ISO extraída:

```powershell
$iso = ".\Lumen-RC7-CONSOLIDATED-ENGINEERING-x86_64.iso"
$expected = "49ee9ea55088e94a84fd1dd8165b627afcbb2e1a708c832437b521774feeca4e"
$actual = (Get-FileHash -Algorithm SHA256 -LiteralPath $iso).Hash
if ($actual -ieq $expected) { "ISO RC7 R3: integridade OK" } else { "HASH DIVERGENTE: NAO UTILIZAR"; throw "ISO incorreta ou corrompida" }
```

## 2. Teste Live rápido no Acer Nitro 5 (sem alterar SSDs)

Usar pendrive dedicado >= 8 GB sem dados a preservar; verificar o alvo no Rufus pelo tamanho/modelo, selecionar a ISO validada, persistência zero; se perguntado, modo DD. Não formatar o pendrive depois de gravá-lo. Iniciar pela entrada UEFI do pendrive (F12, quando habilitado), Secure Boot ligado. **Não iniciar instalação nos SSDs do notebook.** Kingston A2000 (Windows) e HP S700 (secundário) permanecem intactos.

Testar primeiro somente a tela nativa, sem monitor externo:

- [ ] Boot até desktop com PT-BR, Aurora, Fusion Dark padrão e barra inferior única.
- [ ] Super com logo, busca, favoritos, relógio/data e teclado ABNT2; Sobre, Configurações e Center com identidade correta.
- [ ] Dolphin e Firefox novos exibem controles Lumen à direita; no Firefox a barra de título nativa é padrão editável (não política bloqueada). Testar opção oposta e restauração, se desejado.
- [ ] No controle nativo de brilho/cor do KDE, alternar escuro → claro → escuro; nome/cores, ícones, decoração e painéis mantêm identidade Lumen. Não trocar manualmente para Breeze.
- [ ] Lumen Center, rede Wi-Fi, áudio, Bluetooth, touchpad e suspensão/retorno, quando seguro.
- [ ] Desligamento completo e retorno ao Windows pelo NVMe, retirando o pendrive.
- [ ] HDMI e monitor Philips pelo switch: **pendente por indisponibilidade do monitor**, não bloqueia a execução dos outros testes; quando disponível, testar boot/hotplug, estendido, espelho, reconexão, desligamento e estática. Não tratar preflight virtual de dois monitores como aprovação física.

Salvar as evidências antes de desligar (Live não persistente):

```bash
lumen-live-diagnostics | tee ~/lumen-rc7-r3-fisico.txt
```

Fechar aplicações dispensáveis, aguardar estabilização antes das medições. O Live é diagnóstico, não comprova RAM/boot instalados. Não enviar senhas, dados pessoais ou identificadores privados.

## 3. Instalação gráfica/OOBE em VM descartável

Executar as duas rodadas descritas no [procedimento gráfico manual](RC7-INTERACTIVE-QA-PTBR.md) (guia já atualizado para o link e hash R3 acima). Usar VM nova, UEFI/Secure Boot com confiança compatível quando suportado, 4 vCPU/6 GiB RAM e um disco virtual vazio de pelo menos 40 GiB por rodada, sem discos físicos/passthrough/pastas compartilhadas; nenhum disco real deve estar acessível ao instalador. Se houver dúvida de destino, cancelar.

- [ ] Não criptografada: destino explícito, revisar, instalar, retirar ISO e iniciar pelo disco virtual, concluir OOBE/conta QA e verificar login.
- [ ] Criptografada: nova VM/disco virtual, selecionar LUKS2, senha temporária que não será registrada; duas inicializações após retirar ISO, desbloqueio e persistência de arquivo de teste.
- [ ] Na sessão instalada: alternância nativa Claro/Escuro, tema persiste após logout e reinício; confirmar configurações, menu, busca, Center e backup/restauração em pasta de teste.
- [ ] Verificações do guia: Secure Boot, SELinux enforcing, firewalld, bootc, /usr montado somente leitura, mídia Live ausente.
- [ ] VM de Windows licenciada e aplicativos Windows/jogos representativos em ambiente autorizado, com limitações registradas. O PE sintético e convidado de QA já passaram; não equivalem a compatibilidade comercial completa nem Windows real.

## 4. Desempenho e produção — ainda pendentes

Em instalação física dedicada, autorizada e isolada (não os SSDs atuais), medir boot <=15 s e RAM instalada ociosa <1 GB decimal com metodologia comparável, aceleração gráfica e aplicações fechadas; não reduzir segurança ou acessibilidade para atingir meta. Em QA virtual R3, boot instalado 8,250 s (baseline) e 8,832 s (experimento); mediana 1.365.956 e 1.244.584 KiB (~1,399 e 1,274 GB decimais). Perfis experimentais são QA-only, não padrão da ISO; resultados de VMs separadas são descritivos, não prova causal.

Canal permanente e custódia de assinatura dependem de decisão explícita do proprietário; veja [produção](PRODUCTION-UPDATES.md). Chaves QA jamais podem ser reutilizadas. LUKS2 e bootc assinado passaram em cenários separados e também combinados no registro TLS privado de QA. O teste combinado com o canal de produção, rotação, revogação/rejeição e recuperação/interrupção continuam em aberto. O scanner AV permanece opcional após instalação; ISO sem AV residente conforme escopo aprovado.

## 5. Evidência automatizada congelada

| Critério | Resultado / referência |
| --- | --- |
| Build/finalize, 4 tipos de firmware, GUI não destrutiva, LUKS2, bootc assinado | 9 jobs PASS no [run 50288415508](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50288415508); 4 reprovados pela leitura de configuração da sessão QA |
| Sessão padrão, experimental, Wine PE/sandbox, libvirt convidado | 4/4 PASS no [run 50311034200](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50311034200), mesma ISO/hash; temas efetivos claro/escuro, paletas e IDs de painéis preservados |
| Fast source | [50311034163](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50311034163) PASS |

Arquivos de evidência da requalificação expiram em 25/12/2026 (BRT): [baseline](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50311034200/artifacts/17235051754), [experimento](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50311034200/artifacts/17233803336), [Wine](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50311034200/artifacts/17234467655), [VM](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50311034200/artifacts/17234710718). [LUKS2](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50288415508/artifacts/17232480075) e [bootc assinado](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50288415508/artifacts/17232742270).

Reportar cada item como aprovado, falhou ou não testado. Não declarar Release 1.0 enquanto critérios originais e aprovação final não forem atendidos. Não repetir CI já aprovado ou reconstruir ISO sem bloqueio real; preservar esta mídia exata para os testes manuais.

## 6. Resultado físico reportado pelo proprietário — 18/12/2026

Checklist inicial na sessão Live RC7 R3: 15/15 itens reportados como aprovados pelo operador, não inferidos do CI.

- Aparência/UX (10/10): Dark aplicado automaticamente, wallpaper Aurora correto, barra inferior centralizada, menu Super, contraste na bandeja, ícones distintos de Configurações e Lumen Center, controles Lumen à direita no Dolphin, Firefox com barra de título e controles Lumen desde o início sem ajuste manual, relógio/data/ABNT2 corretos, Sobre identifica Lumen.
- Hardware funcional (5/5): Wi-Fi/navegação, áudio, Bluetooth, touchpad, suspensão e retorno.
- A confirmação específica da alternância pelo controle nativo Brilho e cor (escuro/claro/escuro), readback efetivo de tema, diagnóstico de segurança/RAM/boot, desligamento e HDMI físico continuam aguardando evidência; não equiparar este checklist à homologação física ou release 1.0 completa. Nenhum teste em SSD físico ou mudança de driver autorizado.

### Diagnóstico físico Live complementar — 18/12/2026

- UEFI, Secure Boot enabled, SELinux Enforcing, firewalld active, Wayland; Intel UHD 630/i915 com hardware rendering Mesa 26.2.8 e EGL, NVIDIA GTX 1050/nouveau detectada (offload não verificado). Wi-Fi conectado; áudio disponível e teste funcional aprovado anteriormente.
- Boot 57,719 s (firmware 7,081; loader 26,677; kernel 0,952; initrd 4,801; userspace 18,205); R2 56,359 s, diferença +1,360 s, não medida instalada.
- RAM samples 3527276/3488296/3520096 KiB de 16196504 KiB, mediana 3520096 KiB (~3,36 GiB, 3,60 GB decimal); Firefox e systemsettings presentes na lista RSS, memória compartilhada não deduzida; swap 0 B, 12 GiB disponíveis. Não é benchmark em repouso nem comparação causal.
- 0 unidades de sistema em falha; duas unidades de usuário em falha: grub-boot-success.service e plasma-ksplash.service. Causa e impacto ainda não estabelecidos. Antes de encerrar Live, solicitar status/Result/ExecMainStatus e journal da sessão atual, sem restart, reset-failed, sudo ou alterações de bootloader. O critério específico de alternância nativa ainda aguarda confirmação física; HDMI continua adiado. Não alterar a ISO até interpretar os logs.

### Triagem das unidades de sessão — logs físicos e instalados

- Live: grub-boot-success.service executou grub2-set-bootflag boot_success e falhou status=1 por ausência de /boot/grub2/grubenv. Não criar ou editar esse arquivo no Live.
- Live: plasma-ksplash.service terminou por timeout (SIGTERM, 40,087 s de wall time, pico 232,9 MiB) após erro de registro do ID de app no portal D-Bus ("Connection already associated with an application ID"); relação causal não demonstrada. Sessão gráfica chegou ao desktop e checklist funcional passou. Não reiniciar nem mascarar o serviço; impacto na sessão instalada ainda deve ser verificado.
- Revisão das quatro execuções instaladas aprovadas no run 50311034200 (jobs 155189055440, 155189055434, 155189055342, 155189055699): todas mostram grub-boot-success.service failed na listagem de unidades de usuário; os gates existentes verificavam zero falhas de sistema e não exigiam zero falhas de usuário. plasma-ksplash.service não consta como failed nessas listagens. Sem journal específico, não presumir que a causa do GRUB instalado seja a mesma do Live. O gate de boot funcional permanece aprovado, registro de sucesso do boot instalado fica pendente.
- Workflow QA-only diagnose-rc7-r3-session-units reusa exatamente o artefato R3 verificado, uma instalação baseline descartável, adicionando status, unidade, journal específico, timer, tipo/montagem de /boot, metadados do grubenv e pacote dono do binário; nenhuma alteração de flags ou arquivos de boot, serviços ou ISO. A execução comprova coleta, não correção. A decisão de corrigir/reconstruir depende da causa instalada e risco efetivo.

### Reteste físico da alternância nativa — 18/12/2026

O proprietário confirmou que a alternância escuro/claro/escuro pelo menu **Brilho e cor** funcionou perfeitamente, preservando a identidade visual Lumen. Este resultado encerra o item funcional de regressão observado na R2 para a tela nativa: 15/15 do checklist inicial mais a alternância nativa aprovada. Não há readback KConfig físico adicional informado; a afirmação é aceitação visual do operador, complementada pelo readback automatizado anterior. Desligamento físico da R3, HDMI/múltiplas telas físicas e diagnóstico das unidades instaladas seguem como itens distintos. Não requer nova compilação por aparência.


### Resultado CI de 18/12/2026 — conferido em 19/12/2026

- [Fast source 50382159739](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50382159739) PASS, fonte 45a3da7f41eab295bd99102df931d3adaf8e13b0.
- [LUKS2 + bootc assinado 50382159669](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50382159669/job/155437591194) PASS, [evidência 17268230602](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50382159669/artifacts/17268230602). Quatro boot IDs distintos; mesmo UUID LUKS2 nas quatro inicializações; canário criado e verificado nas três subsequentes. Rejeições reais de switch e upgrade sem assinatura, switch A, upgrade B e rollback para o digest exato A. Secure Boot, SELinux, firewall, raiz ro e desligamentos verificados. ISO e ZIP fixados e hash original preservado. Registro privado TLS e chave efêmera, não canal de produção.
- [Diagnóstico 50379516766](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50379516766/job/155427962282) PASS de coleta, [evidência 17264536860](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50379516766/artifacts/17264536860). Na instalação: grub-boot-success.service failed (status 1); grubenv existe, root:root, modo 0600, 1024 bytes; /boot ext4 ro; journal "Creating tmpfile failed: Read-only file system". Causa instalada diferente do Live (arquivo ausente). plasma-ksplash.service inactive/dead, Result=success, status 0, mesmo aviso portal apareceu sem timeout. Não mascarar serviço nem remover a proteção de /boot.
- Boot instalado VM 14,975 s (kernel 0,995; initrd 1,658; userspace 12,321), sem medir firmware/loader; mediana 1.353.256 KiB (~1,386 GB decimal), target RAM não atingido. Não é aferição física.
- Novo ensaio QA-only na mesma ISO: namespace privado de montagem, somente se /boot for ro no VFS e rw no superbloco, chamar o binário GRUB existente com permissão root exclusiva do guest descartável; comparar variável boot_success, demais variáveis, metadados, hash grub.cfg e manter /boot ro no namespace principal, raiz ro e segurança. Não mudar fstab, não remount global, não resetar falha, não mascarar, não publicar nova ISO. Ensaio pendente e não equivale a correção do serviço da sessão, nem aprova boot recovery/ocultação automática/menu. Se o superbloco estiver ro ou qualquer pré-condição falhar, interromper sem abrir escrita global.


### Ensaio GRUB — 19/12/2026

- [50507584408 / job 155844474230](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50507584408/job/155844474230) PASS, [artefato 17317888277](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50507584408/artifacts/17317888277), evidência expira 26/12/2026 16:10:55 UTC. ISO R3 original e hash preservados. O VFS de /boot estava ro e o superbloco rw. Namespaces privados permitiram a chamada ao binário existente e confirmaram `boot_success` de ausente para 1; /boot no namespace principal continuou ro, demais variáveis e grub.cfg preservados, segurança verificada. O serviço original de usuário ainda falha; este é um ensaio isolado, não uma correção distribuída.
- O arquivo principal grub.cfg apresentou zero referências diretas a boot_success/boot_indeterminate. Isso não prova ausência de referências indiretas em arquivos sourced, ESP, configurações de fallback ou BLS. Não instalar um novo helper privilegiado nem desabilitar/mascarar o serviço com base apenas nesse resultado. O Bootupd upstream utiliza configurações estáticas que podem não incluir 12_menu_auto_hide (https://github.com/coreos/bootupd/issues/746). Recolher inventário de configuração efetiva do bootloader no próximo teste gráfico instalado, sem nova VM CI dedicada, e decidir a correção de produto apenas após confirmar o comportamento. Mantido o requisito de boot/recovery e rollback.
- Boot virtual 11,013 s (kernel 0,972; initrd 1,528; userspace 8,512; sem firmware/loader); mediana idle 1.369.008 KiB (~1,402 GB decimal), meta RAM não atingida. Não é teste físico nem comparação causal.
- [Fast source 50507584364](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50507584364) falhou por variável ausente no teste de composição AST. Commit QA-only a6dac5bc2849d1ac7de758db0f8246b2aab8ab50, 12/12 cenários locais e [50507802701](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50507802701) PASS. Sem mudança na ISO ou no ensaio em execução.
- Próximo: instalação gráfica/OOBE em VM descartável (sem criptografia e LUKS2) com a ISO atual, seguindo o guia atualizado, e decisão explícita de registro permanente e custódia de chave de produção. Não iniciar publicação ou nova compilação por este ensaio; não repetir Live físico já aprovado. HDMI ainda pendente.
