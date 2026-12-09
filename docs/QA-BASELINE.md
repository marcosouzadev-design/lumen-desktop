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

### 0.1.4 — resultado 47817039511

- Reconstrução e integridade aprovadas. Artifact ISO 16059832394.
- Quatro modos iniciam KDE/Wayland, SELinux Enforcing e firewalld; bootupd inativo por condição Live, resultado success em todos.
- BIOS e UEFI com SB desativado: FAILED_COUNT=0. UEFI comum e SB ativado: FAILED_COUNT=1 exclusivamente por mcelog.service.
- Hipótese: variação de CPU ou dispositivo MCE em KVM; ainda não comprovada. Não desabilitar o serviço nem relaxar a asserção. Novo diagnóstico usa a mesma ISO e captura status, journal, configuração, CPU e dispositivos MCE.

### 0.1.4 — diagnóstico MCE 47823612115

- BIOS: Intel Xeon Platinum 8573C, CPU support rc=0, mcelog ativo, FAILED_COUNT=0.
- UEFI: AMD EPYC 9V45 (família 26); UEFI SB on/off: AMD EPYC 7763 (família 25). Todos rc=1, mcelog exit 1 e FAILED_COUNT=1. /dev/mcelog presente nos quatro casos.
- Causa comprovada: mcelog não suporta essas CPUs AMD; mensagem recomenda edac_mce_amd. Rasdaemon não está instalado.

## 0.1.5 candidata

Drop-in [Service] ExecCondition=/usr/sbin/mcelog --is-cpu-supported no squashfs Live. Preserva mcelog nas CPUs compatíveis e usa o resultado explícito da condição para CPUs incompatíveis. QA mantém FAILED_COUNT=0, SELinux Enforcing, firewalld e os quatro firmwares; exige evidência de guard efetivo e estado MCE coerente com CPU/dispositivo. Coleta disponibilidade e carga EDAC, sem forçar módulo em VM. Não modifica o payload OCI: a condição e a estratégia RAS precisam ser integradas e homologadas também na imagem instalada. Avaliar rasdaemon como solução RAS multiplataforma na reconstrução integral; não alegar monitoramento AMD completo até validar em hardware. Aprovação da ISO não é aprovação de instalação ou release.

### 0.1.5 — baseline Live aprovada

- [Execução 47827559974](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/47827559974): rebuild e 4/4 boots aprovados, zero serviços failed. ISO artifact 16064716383. Commit 4af1615.
- Próxima etapa: QA funcional em BIOS e Secure Boot na ISO intacta, usando scripts reais instalados e mocks locais para diálogos, scanner controlado e dispatch externo; teste real ClamAV com fixture inofensiva e sem rede. Instalador apenas cancelamento, sem disco de destino, sem sudo real. Não equivale a testar GUI completa, assinaturas, instalação, execução Windows ou hardware físico.
- Preparação de fontes separada: integração dos drop-ins bootupd (somente Live) e mcelog (payload e Live), sem reconstruir ou publicar a ISO. Relabel/hardlinks e RAS AMD ainda precisam de integração/validação completa.

### 0.1.5 — QA funcional 47841830980

- [Execução](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/47841830980): 3/3 jobs aprovados. Fonte preparada: 12 testes; BIOS e Secure Boot: 17 verificações funcionais em cada ambiente, APPS_TEST_RC=0, FAILED_COUNT=0, SELinux Enforcing, firewalld ativo.
- ClamAV real: ausência de assinaturas oficiais, comportamento fail-closed comprovado nos dois modos. Não é homologação de detecção com base oficial.
- Próxima etapa: testes do motor real com base sintética temporária e fixtures textuais inofensivas; validação read-only do kickstart e instalador. ISO 0.1.5 permanece intacta, sem rede e sem disco de destino. Base oficial, bootstrap de assinaturas e instalação real ainda pendentes.

### 0.1.5 — motor AV e preflight 47846099167

- [Execução](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/47846099167): BIOS e Secure Boot aprovados; motor ClamAV real retorna 0/1/2 com base sintética temporária e bloqueia compatibilidade em detecção/falha. Base oficial ausente; fail-closed confirmado. Anaconda e kickstart verificados somente em leitura; instalação não testada. FAILED_COUNT=0, SELinux Enforcing e firewall ativo.
- Próxima etapa: extrair etapa reutilizável de separação de hardlinks e relabel do reparo comprovado, testar em cópia descartável do squashfs com hardlink artificial e verificar integridade da ISO original. Não altera ISO nem payload; integração em build completo ainda pendente.

### Integração relabel — 47849067622

- [Execução](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/47849067622): 1/1 aprovado, artifact 16073153452. Separação do hardlink artificial, conteúdo preservado, tipo SELinux selinux_config_t validado, hash do systemd e SHA256 da ISO original confirmados.

## 0.1.6 — reconstrução integral candidata

- Nova pipeline isolada: extrair kit original, executar preparação dos drop-ins antes de construir payload e Live, verificar guard MCE no payload sem guard bootupd ou instalador, compor ISO, finalizar os rótulos SELinux (relabel geral excluindo armazenamento OCI e etapa /etc reutilizável aprovada), validar squashfs comprimido, estrutura híbrida, integridade e kernel/initramfs inalterados durante finalização. Base Fedora pinada ao digest observado no build 47590433019; digest do Image Builder e manifestos de pacotes registrados em cada execução, repositórios RPM ainda variáveis.
- Repetir os quatro modos com critérios estritos e QA funcional controlado. ISO 0.1.5 permanece referência aprovada, 0.1.6 não homologada até CI. Assinaturas oficiais, monitoramento RAS AMD completo, branding e instalação real não fazem parte desta mudança. Não publicar release.

### 0.1.6 — baseline Live aprovada (47854149225)

- [Execução](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/47854149225): 6/6 jobs aprovados, incluindo build integral, finalização SELinux e quatro firmwares. Artifact ISO 16078808985 (retenção temporária de 7 dias), commit 4981eba. 12 testes de fonte aprovados; guard MCE confirmado no payload e guard bootupd/instalador restritos ao Live.
- BIOS AMD 22,812s; UEFI AMD 17,205s; SB OFF Intel 17,970s; SB ON Intel 12,904s. Todos FAILED_COUNT=0, KDE/Wayland, SELinux Enforcing, firewall ativo, MCE guard correto, APPS_SAFE_TESTS=pass. Tempo de systemd-analyze, não tempo total de firmware. RAS AMD físico ainda não validado.
- ClamAV real continua sem assinaturas de produção, falha fechada comprovada. Nova etapa usa apenas uma VM Secure Boot, rede NAT, sem disco de instalação, freshclam real como liveuser e banco temporário; requer CVD oficiais verificados e detecção EICAR, bloqueio Lumen Compat e arquivo limpo. Não altera ISO, payload ou base instalada; acesso CDN e bootstrap de produção não comprovados. Sem contornar bloqueios/rate limits. Instalação real, branding e RAS seguem pendentes.

### 0.1.6 — assinaturas oficiais (47868933982)

- [Execução](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/47868933982) aprovada, artifact 16085560171. FreshClam real obteve main v63 (3287027), daily v28204 (355834), bytecode v339 (80); sigtool Verification OK nas três. ClamAV 1.4.7, EICAR detectado e Lumen Compat bloqueado, OFFICIAL_AV=pass, APPS_TEST_RC=0, FAILED_COUNT=0, SELinux Enforcing, firewall ativo e Secure Boot enabled. Banco temporário, não integrado à ISO.

## 0.1.7 — gerenciamento de assinaturas candidato

- Fonte versionada em features/av-017, aplicada sobre kit original após correções 0.1.6. FreshClam existente, config oficial em /etc/freshclam.conf e base em /var/lib/clamav; build exige conta/grupo clamupdate, diretório gravável por essa conta, ausência de outro updater habilitado, validação dos units. Serviço oneshot sem root, endurecido, timer periódico com jitter e persistência apenas no instalado, Live sem atualização automática para não depender de rede. Manual via systemctl/Polkit (sem ampliar permissões). CLI e submenu Lumen Center informam disponibilidade e estado; não alegam sucesso ao apenas solicitar. Scanner fail-closed original preservado. Sem baixar assinaturas durante build.
- Novo build experimental isolado, base Fedora e Image Builder fixados aos digests da 0.1.6. Repetir finalização e quatro boot modes, testes funcionais e novos testes offline de configuração e estado; teste real do serviço com rede e autorização Polkit e persistência no disco instalado ainda pendentes. ISO 0.1.6 intacta. RAS, instalação, branding e release permanecem pendentes.

### 0.1.7 — falha de finalização (47881670313)

- [Execução](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/47881670313): build aprovado, ISO bruta artifact 16091767791; finalize falhou com systemd default_t em vez de init_exec_t, boot não executado. Logs confirmam conflitos explícitos de /usr/lib/systemd/systemd e /usr/bin/bash com objetos OSTree. Evidências artifact 16095383516.
- Correção candidata restrita à finalização: reutilizar RAW 0.1.7, separar os hardlinks Live que precisam de contextos diferentes usando política SELinux da própria imagem, excluir repositórios OSTree e OCI do relabel, exigir ausência de conflitos (-E), conferir hashes dos repositórios com metadados/xattrs antes/depois e no squashfs, manter todos os critérios de rótulos e acrescentar units AV. Kernel/initramfs comparados byte a byte. Testar quatro firmwares e QA AV já existente. Não reconstruir payload nem alterar ISO 0.1.6. Hipótese de correção ainda exige CI; integração ao build permanente após aprovação.

### 0.1.7 — baseline Live aprovada (47917670977)

- [Execução](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/47917670977): finalização e 4/4 firmwares aprovados. ISO experimental artifact 16104043988, commit dbc3103; retenção até 2026-12-14. 172860 caminhos de hardlinks conflitantes isolados, hashes dos stores protegidos preservados, kernel/initramfs inalterados. SELinux Enforcing, firewall ativo, Plasma/Wayland, zero serviços failed e QA de aplicativos/AV offline aprovados nos quatro modos. ClamAV 1.4.7 sem bases de produção na sessão Live, falha fechada validada; não implica detecção com bases oficiais na 0.1.7 instalada.
- Próxima etapa 0.1.8-A: reutilizar a ISO aprovada com SHA256, uma VM Secure Boot isolada sem rede, disco QCOW2 novo de 40 GiB, Anaconda com kickstart restrito ao disco virtual identificado por serial e payload bootc local. Após instalação, desligar e iniciar nova VM com mesmo disco/variáveis EFI, sem ISO ou USB. Exigir evidência de bootc/OSTree instalado, Btrfs, Secure Boot, SELinux, firewall, unidades systemd e timer AV. Usuário e probe descartáveis de QA injetados apenas no disco de teste; não publicar disco nem alterar ISO. Não representa aprovação da interface gráfica Anaconda, rede, detecção real ou rollback. Todos os resultados ainda pendentes de CI.

### 0.1.8-A — autorização bloqueou o lançamento (47941017564)

- [Execução](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/47941017564) falhou em 13m03s: liveuser (wheel), sudo -n bash retornou "a password is required"; Anaconda não iniciou. Evidências 16115217042. Fast source [47941616698](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/47941616698): 12 testes, 12 scripts embutidos e sintaxe aprovados em 11s.
- Separar autorização do fluxo gráfico e teste do backend instalado. Próxima tentativa usa uma derivada privada e descartável da ISO aprovada com apenas configuração GRUB de diagnóstico (systemd.debug_shell=1 no Live). Preserva kernel/initramfs e payload, exige Secure Boot e SELinux Enforcing. Primeiro registra consulta read-only à autorização do comando gráfico original; depois executa instalação backend em console de QA, sem conceder sudo amplo nem alterar a política do produto. A ISO derivada jamais é publicada. Exigir ausência do argumento/debug-shell no sistema instalado; disco não publicado. Aprovação desta etapa não homologa autorização, interface Anaconda, rede ou criptografia. Todos os resultados pendentes.

### 0.1.8-A — revisão 3 (47950441360)

- Fast source 47950441334 aprovado em 10s, 12 testes. Instalação em 6m23s falhou após início real do Anaconda 45.30-1.fc45, na ativação do teclado/localização (AnacondaError: 'LANG'). Secure Boot, SELinux Enforcing, disco virtual de 40 GiB e presença do payload local verificados antes da falha. SHA256 da ISO original preservado. A consulta sudo do instalador gráfico também retornou autenticação exigida; autorização gráfica ainda pendente.
- Revisão 4: estabelecer locale UTF-8 disponível no ambiente do processo e do gerenciador systemd da VM Live descartável, validar locale antes do lançamento e remover opção Kickstart --nontp descontinuada. Sem alterar ISO de produto, permissões, payload ou critérios de aprovação. Resultado pendente.

### 0.1.8-A — revisão 4, regressão de automação

- Fast source 47955535151 falhou em 8s por SyntaxError: unterminated string literal em qa/install-018a.py; a substituição textual expandiu referências especiais de replacement e duplicou trechos do script. Não é falha da ISO nem do Anaconda. Recuperar fonte da revisão 3 e aplicar locale por substituição literal, mantendo as demais verificações. Gate obrigatório de compilação Python e sintaxe dos quatro scripts Bash antes de baixar ISO no próprio workflow de instalação. Resultados da correção ainda pendentes.

### 0.1.8-A — revisão 5 (47956020678)

- Fast source 47956020810 aprovado em 9s (12 testes). Gate antes do download aprovado. Locale UTF-8 confirmado; Anaconda criou GPT/EFI, EXT4 e Btrfs em vda e iniciou deployment bootc. Falha: processo unconfined_service_t não entrou em install_t. ISO original verificada após falha. Evidências 16122057829. Autorização GUI ainda não aprovada.
- Referência upstream: https://github.com/fedora-selinux/selinux-policy/issues/3349 e https://github.com/fedora-selinux/selinux-policy/pull/3327 descrevem a ausência de transição de unconfined_service_t, em contraste com init_t. Revisão 6: lançar o executável Anaconda diretamente via unidade transitória systemd, registrar labels/pacotes/processos, logs e AVC; manter Enforcing, não usar BOOTC_SETENFORCE0_FALLBACK, não instalar política local permissiva. Hipótese a testar, não garantia de correção. Sem alteração da ISO de produto.

### 0.1.8-A — revisão 6 (47961843262)

- Instalação Anaconda/bootc e primeiro boot pelo disco virtual confirmados, ambos Anaconda e bootc em install_t. Digest instalado sha256:7714e3c7be465fe137cefbb8bdbafc68bdfb96780a7fd7f98c82a9111c85cc60; Secure Boot, Enforcing, firewall, ComposeFS ro, Btrfs, bootupd, mcelog e timer AV confirmados. Reprovação em graphical.target, acesso clamupdate e systemd-remount-fs. Evidências 16123708635. Captura final em console de login texto. GUI de instalação não homologada, bases offline indisponíveis.
- Próxima execução: reproduzir baseline, coletar fstab, default target, logs remount/SDDM e permissões. Ensaio controlado de recuperação no MESMO disco descartável, apenas quando as falhas se limitarem aos sintomas conhecidos. Corrigir fstab somente com erro ComposeFS confirmado, UUID/subvolume correspondentes e opções preservadas nos kargs; não mascarar serviço. Testar SDDM/default target e tmpfiles de AV; reiniciar sem ISO e repetir verificações, incluindo display-manager ativo e raiz ro. Se o ensaio passar, ainda não aprova o baseline; incorporar correções comprovadas ao próximo build integrado. Não modificar produto nesta etapa. Referência: https://gitlab.com/fedora/ostree/sig/-/issues/72.

### 0.1.8-A — revisão 7 (47967319058)

- Fast source 47967319078: 12/12 em 10s. Instalação e dois boots reais em 22m33s. Baseline reprovado; ensaio corrigiu systemd-remount-fs (zero serviços falhos) e criou /var/lib/clamav, clamupdate:clamupdate, 0755, antivirus_db_t; permissão de escrita e persistência aprovadas. Rootflags passou a subvol=/root,compress=zstd:1, mantendo raiz ComposeFS ro. Não confundir o novo deployment de kargs com rollback funcional de versão. Evidências 16127693305.
- Diagnóstico gráfico: default multi-user.target; SDDM inexistente; plasmalogin.service instalado, habilitado e inativo; display-manager alias. Revisão 8: usar alias real e verificar plasmalogin, ajustar target exclusivamente no disco QA e repetir ensaio; exigir default gráfico, target e serviços ativos. Não declarar baseline aprovado por recuperação. Login de usuário no desktop ainda não testado.
- Fonte da próxima Beta: features/beta-installed/lumen-clamav.conf e qa/prepare-installed-beta.sh preparam tmpfiles no overlay, preservando serviço protegido. Fast validation passa a testar integração desse overlay. Nenhum rebuild iniciado; próximo build integrado deve chamar script explicitamente após prepare-managed-av-017.sh. Correção de fstab/kargs comprovada no disco QA, mas integração ao fluxo de instalação do produto ainda pendente; não aplicar uma alteração genérica de fstab em outros layouts/discos. Autorização gráfica, rede, assinaturas oficiais e demais funcionalidades continuam pendentes.

### Revisão 8 e Beta 1 de engenharia (48022493338)

- 48022493268: 12/12 em 8s, integração tmpfiles aprovada em fonte. Instalação 48022493338 em 14m33s: baseline ainda falha; recuperação aprovada com LUMEN_INSTALLED_QA_RC=0, incluindo plasmalogin, graphical.target, ComposeFS ro, SELinux Enforcing, Secure Boot, firewall, diretório clamupdate e zero serviços falhos. Evidências 16150682932. Login de usuário, GUI Anaconda e AV online ainda não homologados. Não repetir ISO antiga sem nova hipótese.
- Beta 1 de engenharia: pipeline integrado novo com build único, finalizador SELinux comprovado da 0.1.7, matriz Live e instalação em paralelo após finalização. Integra tmpfiles de ClamAV, default graphical.target no payload, Plasma Login Manager, primeiro conjunto de defaults Lumen Fusion (aplicativos claros, painel Breeze Dark, acento petróleo/turquesa e botões à direita). Layout refinado/dock e aparência final ainda não implementados. O installer cmdline pode alterar default target; fstab/kargs e autorização gráfica ainda exigem integração definitiva. O ensaio de recuperação permanece separado, não transforma falha original em aprovação. Artefato de engenharia, não release pública/estável. Não modifica ISO anterior nem adiciona debug shell à ISO distribuível. Ações de atualização assinada e compatibilidade Windows ampliada continuam pendentes. Nenhum resultado do novo build presumido.

### Beta 1 — build 48025328354, recuperação de publicação

- Fast source 48022493268 e 48025328240 aprovados (12 testes cada; o segundo inclui BETA_SOURCE_TESTS=pass). Build e finalização de 48025328354 aprovados; SHA256 da ISO gerada confirmado no runner. Erro de automação: finalizador gerou Lumen-Beta1-ENGINEERING-x86_64.iso, mas upload e matriz Live usavam EXPERIMENTAL; artefato 16155396923 de 235 bytes contém somente SHA256SUMS, não a ISO. Nenhuma VM de homologação Beta chegou a executar. Não usar o artefato incompleto como ISO.
- RAW 16152168541 preservado (4023345523 bytes ZIP, expira 2026-12-22T09:20:58Z), origem commit 59d9e0f51ba7011cf8bfa1ef1747754b0fccfb7d. Reutilizar RAW do run 48025328354, verificar checksum, refazer somente finalização e matriz de quatro boots + instalação em paralelo. Padronizar ENGINEERING em caminhos, nomes e consumidores; exigir ISO >1 GiB e manifesto SHA256 exato antes de upload. Workflow build-beta-1 passa a despacho manual para impedir rebuild por correção do próprio YAML; recovery tem gatilho próprio. Nenhuma mudança no payload. Resultados pendentes.

### Beta 1 — Live aprovado (48036695484)

- Finalização e quatro boots Live aprovados em 50m40s, Secure Boot/SELinux Enforcing/firewall, zero serviços falhos, testes de apps e AV offline. Artefato 16159735899 (4024631691 bytes ZIP, expira 2026-12-22T10:41:24Z). Instalação real e boot confirmados; diretório ClamAV passou já no baseline (tmpfiles integrado); default multi-user e conflito ComposeFS persistem. Recuperação RC=0, baseline reprovado. Evidências 16161420623. Não declarar aparência visual, login de usuário, AV online ou GUI aprovados.
- Próximo teste reutiliza ISO final, sem rebuild/novos boots Live. Patch upstream de Anaconda 0d116015d7a1010ecc221a65261f28ccb675bcaf em três módulos de produção, aplicação EXCLUSIVAMENTE na sobreposição Live privada QA: validar todos os contextos exatos e compilar antes de escrever; abortar se versão não corresponder. Acrescentar xconfig --startxonboot ao kickstart QA. Exigir primeiro boot sem reparo, sem entrada raiz em fstab, compressão zstd:1 em /sysroot, demais critérios de segurança. Não instalar patch no produto até validar, nem considerar GUI interativa comprovada. Correção upstream pode não cobrir caminho bootc nesta versão; resultado pendente. Workflow antigo 0.1.8-A passa a manual para evitar repetir ISO anterior.

### Beta 1 — upstream trial 48054075668

- Fast source 48054075694 aprovado (12 testes + Beta). Instalação interrompida em 9m13s antes de iniciar Anaconda: sysconfig.get_path("purelib") retornou /usr/local/lib/python3.15/site-packages, não o diretório do RPM. Nenhum módulo alterado; SHA256 original preservado. Evidência 16164148957. Não comprova nem refuta a correção upstream.
- Resolver caminhos a partir de rpm -ql dos pacotes anaconda instalados, exigir árvore completa e única sob /usr/lib ou /usr/lib64, conferir import origin de pyanaconda e propriedade RPM de cada arquivo. Manter correspondência exata dos hunks e compilação antes de escrever. Se incompatível, abortar sem alterar módulos. Adicionar seis testes de descoberta/rejeição e preparação sem mutação, executados no gate antes do download e fast validation. Continuar com mesma ISO e primeiro boot sem recuperação. GUI de instalação ainda bloqueada por autorização; não aprovada. Resultado pendente.

### Beta 1 — upstream trial R2 (48061292795)

- Fast source 48061292796: 6 novos testes + 12 existentes + Beta aprovados em 10s. Instalação e primeiro boot sem recuperação em 17m18s. graphical.target e plasmalogin ativos; fstab sem entrada raiz; systemd-remount-fs ativo; zero serviços falhos; SELinux Enforcing, Secure Boot, firewall, ComposeFS ro e AV persistente aprovados. Única reprovação: /sysroot sem compress=zstd:1; cmdline rootflags=subvol=/root. /home e /var mantêm compress=zstd:1 no fstab. Evidência 16169850309. Não equivale à homologação do produto original; patch privado e xconfig QA.
- Anaconda upstream 0d116015d7a1010ecc221a65261f28ccb675bcaf altera ConfigureBootloaderTask._set_kargs e exclusão do fstab. DeployBootcTask usa autodetecção bootc que gera apenas subvol em rootflags. R3 acrescenta hunk separado Lumen QA com contexto exato no DeployBootcTask: consultar GetFstabSpec/GetDeviceMountOptions, exigir UUID e subvolume Btrfs único com compressão, rejeitar argumentos conflitantes, passar --root-mount-spec e --karg=rootflags com opções preservadas. Referência código bootc install.rs (root_info.kargs vazio quando root_mount_spec explícito). Hipótese a validar na VM; não extrapolar a LUKS, layouts personalizados ou outros sistemas de arquivos. Não reduzir critérios, reconstruir ISO ou repetir Live. GUI e login real do usuário ainda pendentes.

### Beta 1 — R3 aprovada (48113531953)

- Fast 48113531916: 18 testes + Beta aprovados em 20s. Instalação R3: SUCCESS em 42m38s, QA_STAGE=baseline, LUMEN_INSTALLED_QA_RC=0, rootflags=subvol=root,compress=zstd:1; /sysroot com compressão, sem entrada / em fstab, gráfico, zero serviços falhos, AV persistente, Secure Boot e Enforcing. Evidências 16194737910. Patch aplicado apenas na Live privada. Sem homologação GUI, LUKS, login do usuário, rollback ou hardware físico.
- Beta 2 engineering: integrar exatamente o patch R3 no build Live, validar contexto RPM e compilar todos os módulos antes de escrita, criar manifesto SHA256, remover ferramentas temporárias de build; payload instalado não contém instalador. Adicionar apenas xconfig --startxonboot ao kickstart interativo, sem seleção de disco ou particionamento automático. Teste Beta2 exige manifesto e diretivas do produto, não injeta patch nem recupera boot; QA mantém console privado exclusivamente para backend. Novo build único e quatro boots Live + instalação em paralelo. Patch R3 é restrito ao layout Btrfs testado e recusa casos ambíguos: não liberar como instalador universal. Autorização do GUI ainda não corrigida, aparência final não implementada. Beta1 preservada. Próximo candidato ainda não homologado.

### Beta 2 — plataforma aprovada (48192073107)

- Build 7/7 em 1h41m44s; Fast 48192072744 18 testes + verificações Beta em 9s. LUMEN_INSTALLER_BUILD_PATCH=pass, QA_BAKED_INSTALLER=verified, QA_STAGE=baseline, LUMEN_INSTALLED_QA_RC=0. Quatro boots Live aprovados, segurança e AV offline. ISO 16237796761 (4024631691 bytes ZIP, expira 2026-12-23T01:30:07Z), evidência instalada 16238398724. Build 0d402ca364b7398cab7cd25586cf98ab4340f6f8. Referência preservada; sem teste de instalador gráfico interativo, sessão de usuário comum, LUKS, AV online, rollback ou físico. Console de diagnóstico exclusivamente privado ainda utilizado para automação.
- Próximo candidato: features/signature, qa/prepare-signature.sh implementam layout opcional de um monitor com barra superior e dock central fit-content, preservando painéis anteriores até criação bem-sucedida dos novos, backup local, sem autostart; global menu depende de suporte do aplicativo. Central de administração usa ferramentas nativas e relatórios em diálogo, sem sudo direto, preserva AV gerenciado e bloqueia particionamento em Live. Testes mock de 4 cenários layout e 5 de central, além da regressão existente. Referência API https://develop.kde.org/docs/plasma/scripting/api/. Não confundir mock com aparência/runtime aprovados. Overlay não incorporado à ISO Beta2; próximo build deve chamar prepare-signature.sh explicitamente após preparação Beta2. Nenhum rebuild disparado nesta etapa; agrupar funcionalidades restantes. Multi-monitor, restauração guiada, interface visual final, GUI instalador, compatibilidade ampliada e atualização continuam pendentes.

### Signature source aprovado (48208328266) e Beta 3

- 27 cenários (12 regressão, 6 Anaconda, 4 layout mock, 5 Center mock), 19s. Beta2 preservada. Beta3 integra Signature/Center e central Compatibility: diagnóstico de Flatpak e KVM, instalar/abrir apps opcionais mediante confirmação, reutilizar scanner EXE/MSI fail-closed, VM qemu:///session sem sudo, ISO/licença do usuário. Não afirmar execução Wine/Proton ou Windows VM homologada. Cinco testes adicionais de despacho sem rede.
- Pipeline Beta3 reutiliza build e finalização comprovados, 4 modos Live + instalação automatizada em paralelo; Secure Boot Live exige aplicação do layout real com QDBus e leitura independente dos painéis/widgets e modos, não apenas mock. Sessão descartável com um monitor, sem autostart e sem modificar ISO anterior. Capturas existentes documentam sessão mas não substituem revisão visual. Se falhar, não aprovar runtime. Instalador gráfico interativo, LUKS, rollback, AV online, hardware físico e desempenho continuam pendentes. Beta3 não é release final.

### Beta 3 — integração aprovada (48209613748)

- SUCCESS 7/7 em 2h02min, 32 cenários de fonte, quatro boots Live e instalação automatizada com patch incorporado, QA_STAGE=baseline e LUMEN_INSTALLED_QA_RC=0. Secure Live: LUMEN_SIGNATURE_LAYOUT=applied, SIGNATURE_REAL_READBACK=pass, SIGNATURE_RUNTIME_RC=0. ISO 16246249115 (4024631691 bytes ZIP, expira 2026-12-23T03:47:00Z); evidência Live 16246977113; instalação 16247582787. Captura 09-result-1.png mostra barra/dock reais, ainda branding Fedora e terminal sobre desktop. installed-screen.png mostra Plasma Setup; logs de autorização Live sudo password required (RC=1). GUI interativa NÃO aprovada. Live Secure: systemd-analyze 13.613s kernel+initrd+userspace, exclui firmware/bootloader; free 2206 MiB used, não representa repouso instalado. ClamAV real sem assinaturas, falha fechada.
- Próxima execução dirigida usa a Beta3 existente, sem novo build nem matriz Live. Instalação QA com usuário existente, marca documentada /etc/plasma-setup-done e configuração de autologin APENAS no disco descartável para testar sessão comum (não valida OOBE ou senha). Verifica loginctl ativo local Wayland seat0, plasmashell/kwin do usuário, aplica layout real e readback, mede RAM por MemTotal-MemAvailable e free, systemd-analyze e cadeia crítica antes/depois; metas de desempenho reportadas, não gate de aprovação. Não altera ISO, sem rede e sem disco do host. Não adicionar autologin ou marca de setup ao produto. Referências https://github.com/KDE/plasma-setup e https://github.com/KDE/plasma-login-manager. Próximos bloqueios: autorização GUI segura, onboarding e identidade visual, LUKS, AV online, updates assinados/rollback, Windows real. Resultados pendentes.

### Beta 3 — sessão instalada R1 (48261568251)

- Fast 48261568166: SUCCESS 32 cenários, 9s. Sessão instalada 48261568251: FAILURE 26m52s, evidência 16264279469. ISO original SHA256 OK, módulos integrados verificados, Anaconda executou em install_t e terminou com result success no desligamento. Boot do disco chega à tela de bloqueio gráfica (installed-screen.png), mas installed-serial.log contém apenas firmware/GRUB, sem LUMEN_INSTALLED_QA_BEGIN. Não confirma autenticação, sessão de usuário, consumo RAM nem tempo de boot. Não há evidência conclusiva da causa do coletor ausente.
- Fragilidade encontrada no harness R1: injeção de fixture QA (setup/autologin/restorecon) ANTES do link do timer, com set -e. Uma falha nessa preparação poderia impedir a criação do coletor. R2 mantém %post baseline e link intactos, separa fixture em %post com log, marker de conclusão obrigatório, verifica sintaxe das duas seções efetivamente montadas e do shell dentro do heredoc, coleta diagnóstico da sessão e log do fixture, salva relatório parcial e captura adicional no timeout. Não diminuir critérios nem considerar autologin um teste de senha. Sem alteração de payload ou rebuild. Hipótese de causa a confirmar; sessão e desempenho permanecem pendentes.

### Beta 3 — sessão instalada R2 (48270282187)

- Fast 48270281908 SUCCESS, 32 cenários em 11s. R2 em 15m49s: coletor independente funcionou; todos os 33 checks de plataforma anteriores passaram, incluindo zero unidades falhas, Secure Boot, Enforcing, ComposeFS ro, compressão e AV persistente. Dois checks de sessão falharam. Log do %post termina precisamente em test ! -e /etc/plasmalogin.conf; arquivo preexistente de 1041 bytes, root, etc_t. Flag de setup existe, greeter Wayland do usuário plasmalogin ativo, não sessão lumenqa. Sem medição de desempenho de usuário. Evidência 16268246359. ISO SHA256 OK.
- R3: preservar configuração existente e guardar backup root-only no disco descartável; alterar apenas User, Session, Relogin de Autologin via kwriteconfig6 e validar via kreadconfig6 antes de prosseguir. Referência oficial KDE/plasma-login-manager src/common/mainconfig.kcfg e src/common/Session.cpp. Falhar se utilitários ou arquivo esperado não existirem. Manter prova loginctl de sessão ativa seat0 e leitura real do layout; medir tempo de boot instalado independentemente da sessão, distinguir memória pré-sessão de repouso do usuário. Nenhuma alteração no produto, nenhuma redução de gates, nenhuma recompilação. Autenticação normal e GUI instalador não aprovadas. Resultado R3 pendente.

### Beta 3 — sessão instalada R3 (48279790031)

- Fast 48279790022 SUCCESS 32 cenários em 21s. R3 FAILURE 12m40s; evidência 16271472537. Log completo installer-console.log comprova User=lumenqa, Session=plasma.desktop gravados/lidos corretamente; kreadconfig6 --type bool retorna stdout vazio e test '' = false aborta %post (ScriptError 241). Anaconda registra instalação falha; mensagem posterior de retorno success e corrida poweroff não são prova de instalação concluída. Nenhuma medição instalada obtida. ISO anterior preservada.
- R4: contrato oficial KDE KConfig src/kreadconfig/kreadconfig.cpp: bool usa exit status 0 verdadeiro, 1 falso, sem stdout. Exigir leitura textual explícita false com default MISSING e status 1 com default true; não aceitar chave ausente nem erro arbitrário. Extrair o mesmo trecho de gravação/verificação para preflight Live em arquivo temporário, antes do lançamento do Anaconda, sem tocar configuração Live. Manter os demais gates, disco privado, coleta independente e checksum. Sem rebuild e sem mudança de produto. Sessão real, desempenho e autenticação interativa ainda pendentes.

### Beta 3 — sessão instalada R4 (48292024121)

- Fast 48292024273 SUCCESS em 18s; R4 FAILURE em 12m19s, evidência 16278973830. Logs completos confirmam QA_KCONFIG_PREFLIGHT=pass, QA_AUTOLOGIN_CONFIG=verified, ambos %post com RC=0, session-fixture-ready criado, fila 19/19 concluída, Anaconda "The installation has succeeded." e LUMEN_ANACONDA_RETURNED_SUCCESS. Anaconda solicitou poweroff com RC=0. O wrapper solicitou novamente systemctl poweroff, que falhou por transação já em andamento, emitindo LUMEN_INSTALL_ERROR. Host não executou cold boot; desempenho e sessão não homologados. ISO preservada.
- R5 elimina exclusivamente a segunda solicitação de desligamento: Kickstart poweroff continua responsável. Gate AST verifica ausência de systemctl poweroff no wrapper, mantém traps/RC e verifica também o serial final após encerramento para não perder falhas no intervalo de polling. Exige QEMU exit 0, cold boot e todos os gates de sessão e segurança anteriores. Se não desligar, timeout continua sendo falha. Sem novo build, sem alterar ISO, sem aprovar por mensagem de sucesso isolada. Resultado pendente.

### Beta 3 — sessão instalada R5 aprovada (48357963529)

- Fast 48357963441: SUCCESS 32 cenários, 13s. Sessão R5 SUCCESS 16m33s. QA_INSTALL_VM_EXIT=clean, QA_STAGE=baseline, QA_AUTOLOGIN_CONFIG=verified, loginctl Name=lumenqa UID1000 Type=wayland Class=user Seat=seat0 Active=yes Remote=no, SIGNATURE_REAL_READBACK=pass, LUMEN_INSTALLED_QA_RC=0. Evidência 16310354924. Segurança e zero falhas preservadas. Autologin exclusivo do disco QA; não valida senha, OOBE nem GUI instalador.
- systemd-analyze 14.549s (kernel 0.831 + initrd 1.423 + userspace 12.294), sem firmware/bootloader; mandb-update 7.250s na cadeia crítica. Antes layout 2083648 KiB (1.987 GiB), depois 2164488 KiB (2.064 GiB), diferença 80840 KiB (~79 MiB). plasma-welcome ativo (RSS 592108 KiB); RSS de processos não soma memória exclusiva. Meta abaixo de 1 GiB não comprovada. VM 4 vCPU, 6144 MB, rede desligada.
- Próxima medição dirigida: mesma Beta3, QA opcional LUMEN_QA_IDLE_PROFILE exige sessão R5, encerra apenas plasma-welcome do usuário QA via SIGTERM, registra ausência, espera 30s e três amostras MemTotal-MemAvailable com mediana e PSS por nome de processo. Não parar acessibilidade, firewalld, AV, serviços de atualização ou segurança. PSS parcial conforme permissões e processos transitórios. Sem garantir redução ou target. Próximo candidato: adicionar intro-customization.desktop PT-BR/EN e marca SVG inicial conforme mecanismo documentado upstream https://github.com/KDE/plasma-welcome#customizing-the-first-page; manter reconhecimento Fedora/KDE, sem alterar os-release, sem suprimir boas-vindas. Fonte e testes adicionados, ainda não incorporados à ISO; próximo build deve chamar prepare-onboarding.sh depois de Signature. Nenhum novo build disparado. GUI instalador, LUKS, AV online, rollback, autenticação normal e hardware pendentes.


### Beta 3 — perfil de repouso aprovado (48416924881)

- Fast 48416924852 SUCCESS. Instalação e sessão automatizada, Secure Boot, Enforcing, firewall, raiz ro, compressão, zero serviços falhos e layout real aprovados. ISO SHA256 OK. Evidência 16340773648.
- Mediana MemTotal-MemAvailable 1738932 KiB (1.658 GiB), três amostras após encerrar apenas plasma-welcome. PSS: plasmashell ~683.5 MiB, kwin_wayland ~191.2 MiB, plasma-keyboard ~150.1 MiB. Boot 23.204s sem firmware/bootloader; mandb-update 10.761s na cadeia crítica. Metas de RAM e boot NÃO aprovadas. Comparação com R5 não é experimento controlado.
- Beta4: um build integrado com onboarding PT-BR/EN e marca SVG já preparados, teste de fonte e confirmação no payload; quatro boots Live e instalação com sessão/repouso em paralelo. Coletar unidade vendor mandb, dependências, detalhes PSS e renderer KWin sem alterar serviços; diagnóstico de autorização do instalador Live sem executar instalação nem mudar privilégios. Preservar todos os gates e Beta3. Não considerar personalização, desempenho ou GUI aprovados antes da evidência. Sem remoção de teclado virtual ou acessibilidade, firewall, AV ou SELinux; nenhuma otimização de RAM/boot presumida. Próximo passo após evidência: alterações direcionadas e agrupadas, validar LUKS, GUI, autenticação, atualizações assinadas/rollback, AV online, compatibilidade e hardware antes de release estável.
