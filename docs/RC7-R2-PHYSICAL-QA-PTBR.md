# RC7 R2 — homologação física Live (PT-BR)

## Imagem exata — 17/12/2026

- [Baixar ZIP da candidata consolidada](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50134113905/artifacts/17157251212). Disponível até 31/12/2026 às 16:49 BRT.
- ISO: Lumen-RC7-CONSOLIDATED-ENGINEERING-x86_64.iso
- SHA256 da ISO extraída: 5ce4d96f36426881e5479ecea93fc197e1adddb31b122756410b25a52fc6c7fa
- ZIP SHA256 (distinto da ISO): c9fbac11ba19e096bcf4c353597b6ef9e0b432f7169ac22cc9fcb7041382db76
- 15 jobs aprovados na sequência R2 (incluindo Wine, VM de teste e atualizações assinadas em ambiente privado); não é release 1.0. Decoração Lumen Fusion e herança Breeze Dark são padrões; conferir sem alterar configurações manualmente. Otimização experimental de RAM não faz parte dos padrões da ISO.

## Preparação

1. Extrair ZIP no Windows. Em PowerShell, no diretório da ISO:

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath ".\Lumen-RC7-CONSOLIDATED-ENGINEERING-x86_64.iso"
```

2. Conferir hash completo. Usar pendrive dedicado >=8 GB, sem dados a preservar. Rufus: selecionar exclusivamente o pendrive e a ISO; manter persistência em zero; quando oferecido, escolher modo DD. Não formatar depois da gravação. 
3. Acer Nitro: iniciar pelo pendrive em UEFI, Secure Boot habilitado, menu F12 (se habilitado). Não iniciar instalação em hardware físico. Nunca selecionar SSDs internos Kingston A2000 ou HP S700 como destino; manter Windows e dados intactos.

## Checklist rápido

Prioridade nesta rodada: verificar aparência automática sem selecionar temas manualmente. Comparar ícones do Dolphin, bandeja e decoração; alternar Claro/Dark e conferir contraste nos dois modos. Os demais itens aprovados na R1 só precisam ser repetidos se houver regressão.

- [ ] Boot Live na tela nativa, sem HDMI: logo, sessão PT-BR, Dark padrão e Aurora.
- [ ] Barra única inferior, Super com logo, favoritos Lumen, busca e abertura dos apps, controles de energia.
- [ ] Ícones distintos de Configurações, Center e Aparência; Center responsivo e pesquisa RAM/Wine; Sobre este sistema com identidade Lumen e base técnica Fedora.
- [ ] Alternar Claro/Dark e voltar ao Dark, sem duplicar painéis ou alterar wallpaper. Controles Lumen à direita desde o primeiro login.
- [ ] Relógio e data locais; testar teclado físico ABNT2: ç Ç á é ã õ â ê ô à ü / ? @.
- [ ] HDMI: conectar após iniciar, testar imagem, estender/espelhar, desligar e reconectar. Registrar estática, se houver, e comportamento em boot com HDMI conectado.
- [ ] Wi-Fi, áudio, Bluetooth, touchpad, suspensão/retorno se seguro.
- [ ] Fechar navegador, Center e outros apps; aguardar estabilização, abrir terminal e executar (sem sudo):

```bash
lumen-live-diagnostics | tee ~/lumen-rc7-fisico.txt
```

Salvar relatório antes de desligar (Live não persistente). Não registrar senhas, identificadores pessoais ou redes privadas. Capturas de desktop, Super, Sobre, Center e problemas observados são suficientes. O relatório é somente leitura e não instala pacotes. Medição Live não equivale à meta de memória/boot do sistema instalado.

## Instalação manual e próximos gates

A instalação gráfica integral será verificada em VM descartável, usando o procedimento [RC7-INTERACTIVE-QA-PTBR.md](RC7-INTERACTIVE-QA-PTBR.md), já atualizado para a mesma ISO e SHA256 R2. Não use discos físicos do host. Testar também persistência do tema após reboot e instalação criptografada em VM separada. Manter gates de segurança, compatibilidade Windows, atualização assinada e rollback, e medir desempenho instalado em ambiente autorizado. Não declarar Release 1.0 até fechamento e aprovação.

## Evidência física recebida em 17/12/2026

- Dark automático, contraste da bandeja e do Dolphin, alternância Claro/Escuro, ícones Lumen e Super: aprovados. Dolphin já mostra controles Lumen à direita. Firefox 161.0 passou a mostrar os mesmos controles após habilitar manualmente Barra de título; preferência observada `browser.tabs.inTitlebar=0`. Seleção automática no Firefox pendente em nova compilação; manter opção editável.
- KWin: `__aurorae__svg__LumenFusion`, `org.kde.kwin.aurorae.v2`. UEFI, Secure Boot, SELinux, firewall, Wayland, Intel i915 acelerado, GTX 1050 nouveau detectado e Wi-Fi conectado.
- Boot Live 56,359 s; userspace 17,982 s; mediana RAM 3.325.484 KiB (~3,17 GiB); swap 0 B. Não é benchmark instalado. HDMI, offload, áudio funcional e suspensão não foram comprovados por este relatório; resultados anteriores continuam restritos aos artefatos testados.
- Próxima compilação consolidada: validar Firefox em perfil novo sem intervenção (barra de título visível, controles Lumen), desmarcar a opção, fechar/abrir Firefox, confirmar que respeita a escolha e restaurar o padrão. Não exigir configurações travadas ou sobrescrever perfil preexistente. Não regravar ISO somente por esse ajuste.

### Regressão posterior — dois monitores durante o boot

- eDP-1 1920x1080@60,05 Hz primário e HDMI-A-1 1920x1080@74,97 Hz secundário: ambos conectados/ativos, modo estendido. Plasma: 2 telas, 1 painel, Aurora apenas na tela 0; tela 1 com configuração Image vazia e wallpaper KDE.
- Tema efetivo retornou a Breeze Dark (LookAndFeelPackage=org.kde.breezedark.desktop, ColorScheme=BreezeDark, Icons=breeze-dark, decoração Breeze/org.kde.breeze, estilo Plasma default). Operador esclareceu depois que usou o alternador nativo Claro/Escuro de Brilho e cor (bandeja Plasma). Os três parâmetros DefaultLightLookAndFeel, DefaultDarkLookAndFeel e AutomaticDarkLightLookAndFeel estavam indefinidos no perfil; /etc/xdg/kdeglobals preservava Lumen. O seletor aplicou Breeze e perdeu a identidade Lumen, não há evidência de alternância automática. A perda dos controles Lumen no Firefox também foi observada, mas não foi demonstrado reset da preferência browser.tabs.inTitlebar. A aceitação anterior de 7 itens foi funcional e parcial para Firefox; não fecha o gate de múltiplos monitores ou persistência da identidade.
- Memória adicional coletada com processos Firefox ativos; 0 unidades systemd em falha. Não equivale a RAM ociosa instalada.
- Correção de fonte Firefox passou em 50178020277; não disparar compilação separada antes de reunir correções da regressão de tema e múltiplos monitores.

### Regressão HDMI — desligamento da sessão Live (17/12/2026)

- Operador relatou novamente tela com estática multicolorida no Philips via HDMI ao desligar com ambos os monitores conectados; evidência fotográfica. Em 18/12/2026 o operador confirmou: estática somente no monitor externo Philips, notebook desligou completamente na sequência, a imagem desapareceu sozinha após o desligamento, e o HDMI passa por um switch. Desligamento funcional aprovado nesta observação; transição visual ainda pendente. Switch/cabos e perda de sincronismo no encerramento são hipóteses, não diagnóstico confirmado. Não atribuir a falha ao tema, a um driver específico ou ao hardware sem isolamento.
- Evidência anterior: eDP-1 1920x1080@60,05 Hz e HDMI-A-1 1920x1080@74,97 Hz; Intel UHD 630/i915 acelerado na sessão Wayland, GTX 1050/nouveau detectada. Driver que controla fisicamente o conector HDMI ainda não identificado. Ruído/transição durante desligamento é gate distinto de layout/tema.
- Próxima rodada física (somente candidata R3 após preflight aprovado): priorizar ligação HDMI direta (sem switch), mantendo 1920x1080@74,97 Hz se o modo estiver disponível. Se o ruído persistir, testar 60 Hz na conexão direta; se desaparecer, repetir via switch na mesma resolução/frequência e, se necessário, via switch a 60 Hz. Comparar também conexão durante o boot e hotplug conforme necessário. Alterar uma variável por vez. Registrar se a tela interna também apresenta ruído, se o notebook finaliza o desligamento, quando surge o artefato e se o monitor passa a indicar ausência de sinal. Fazer os testes incrementalmente, sem montar SSDs internos nem alterar drivers, firmware ou parâmetros de segurança. Se a estática for persistente ou o desligamento não concluir, tratar separadamente antes do aceite físico.
- O preflight gráfico virtual pode validar os painéis, wallpapers e a seleção de temas, mas não comprova ausência de corrupção de sinal no desligamento HDMI físico. Não retirar este item do gate de homologação.
