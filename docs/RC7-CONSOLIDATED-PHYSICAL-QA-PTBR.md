# RC7 Consolidated — homologação física Live (PT-BR)

## Imagem exata — 17/12/2026

- [Baixar ZIP da candidata consolidada](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50048984138/artifacts/17121779894). Disponível até 31/12/2026 às 10:41 BRT.
- ISO: Lumen-RC7-CONSOLIDATED-ENGINEERING-x86_64.iso
- SHA256 da ISO extraída: 402a4a8d532117392f71484c828d59c243e868b7399c8b365d03af9f8488f2ef
- ZIP SHA256 (distinto da ISO): 917fab92690c5510b73e85e129fb5173b030d7e0fe3154dd73a83e17f916d004
- 11 jobs aprovados em ambiente virtual; não é release 1.0. Decoração Breeze padrão; recursos Lumen Aurorae opcionais. Otimização experimental de RAM não faz parte dos padrões da ISO.

## Preparação

1. Extrair ZIP no Windows. Em PowerShell, no diretório da ISO:

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath ".\Lumen-RC7-CONSOLIDATED-ENGINEERING-x86_64.iso"
```

2. Conferir hash completo. Usar pendrive dedicado >=8 GB, sem dados a preservar. Rufus: selecionar exclusivamente o pendrive e a ISO; manter persistência em zero; quando oferecido, escolher modo DD. Não formatar depois da gravação. 
3. Acer Nitro: iniciar pelo pendrive em UEFI, Secure Boot habilitado, menu F12 (se habilitado). Não iniciar instalação em hardware físico. Nunca selecionar SSDs internos Kingston A2000 ou HP S700 como destino; manter Windows e dados intactos.

## Checklist rápido

- [ ] Boot Live na tela nativa, sem HDMI: logo, sessão PT-BR, Dark padrão e Aurora.
- [ ] Barra única inferior, Super com logo, favoritos Lumen, busca e abertura dos apps, controles de energia.
- [ ] Ícones distintos de Configurações, Center e Aparência; Center responsivo e pesquisa RAM/Wine; Sobre este sistema com identidade Lumen e base técnica Fedora.
- [ ] Alternar Claro/Dark e voltar ao Dark, sem duplicar painéis ou alterar wallpaper. Controles à direita; Breeze ainda padrão.
- [ ] Relógio e data locais; testar teclado físico ABNT2: ç Ç á é ã õ â ê ô à ü / ? @.
- [ ] HDMI: conectar após iniciar, testar imagem, estender/espelhar, desligar e reconectar. Registrar estática, se houver, e comportamento em boot com HDMI conectado.
- [ ] Wi-Fi, áudio, Bluetooth, touchpad, suspensão/retorno se seguro.
- [ ] Fechar navegador, Center e outros apps; aguardar estabilização, abrir terminal e executar (sem sudo):

```bash
lumen-live-diagnostics | tee ~/lumen-rc7-fisico.txt
```

Salvar relatório antes de desligar (Live não persistente). Não registrar senhas, identificadores pessoais ou redes privadas. Capturas de desktop, Super, Sobre, Center e problemas observados são suficientes. O relatório é somente leitura e não instala pacotes. Medição Live não equivale à meta de memória/boot do sistema instalado.

## Instalação manual e próximos gates

A instalação gráfica integral será verificada em VM descartável, usando o procedimento [RC7-INTERACTIVE-QA-PTBR.md](RC7-INTERACTIVE-QA-PTBR.md), mas substituindo ISO e SHA256 antigos pelos identificadores consolidados acima. Não use discos físicos do host. Testar também persistência do tema após reboot e instalação criptografada em VM separada. Manter gates de segurança, compatibilidade Windows, atualização assinada e rollback, e medir desempenho instalado em ambiente autorizado. Não declarar Release 1.0 até fechamento e aprovação.
