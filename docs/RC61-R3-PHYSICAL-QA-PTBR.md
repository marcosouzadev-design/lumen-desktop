# RC6.1 R3 — homologação física Live (PT-BR)

**Candidata de engenharia, não Release 1.0.** Não instalar em nenhum SSD do Windows. Esta revisão substitui a RC6 para a nova rodada física; os resultados anteriores continuam como histórico.

- [ISO e SHA256SUMS (ZIP)](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/49028601010/artifacts/16640502855), artefato 16640502855, run 49028601010. Expiração: 2026-12-26T21:56:44Z.
- SHA256 da ISO: `f9846f9a7c188a97f859ae08acc42d2c831a8d6e42d0ce742bfbcb001dc9daa5`.
- [Finalização e instalação automatizada](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/49028601010): finalize, installed-secure, gui-secure e encrypted-secure PASS. Os quatro resultados originais de boot falharam por concatenação de marcadores, corrigida exclusivamente na ferramenta QA.
- [Reteste de boot da mesma ISO](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/49033094048): BIOS, UEFI, UEFI sem Secure Boot, Secure Boot PASS 4/4. Native first appearance, locale, branding, ldconfig condition skip, SELinux Enforcing, optional AV e integridade preservados.
- [Validação de fonte](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/49033094037): PASS.

## 1. Preparar pendrive

Extraia o ZIP. Abra PowerShell na pasta extraída, sem necessidade de administrador.

```powershell
$iso = Get-Item -LiteralPath '.\Lumen-RC61-ENGINEERING-x86_64.iso'
$expected = 'f9846f9a7c188a97f859ae08acc42d2c831a8d6e42d0ce742bfbcb001dc9daa5'
$manifest = (Get-Content -LiteralPath '.\SHA256SUMS' -Raw).Trim().Split(' ',[System.StringSplitOptions]::RemoveEmptyEntries)[0]
$actual = (Get-FileHash -LiteralPath $iso.FullName -Algorithm SHA256).Hash
if ($manifest -ne $expected -or $actual -ne $expected) { throw 'SHA256 divergente: nao use a ISO' }
'SHA256 OK'
```

Use pendrive dedicado (8 GB ou mais), com backup do conteúdo. Use o mesmo gravador de imagem confiável usado na RC6; selecione e confira somente o pendrive (a gravação apaga todo seu conteúdo). Não altere Secure Boot, ordem permanente de boot, modo do controlador de armazenamento, nem partições internas. Use menu de boot temporário do Acer, normalmente F12. Se não aparecer, registre o erro e não altere a configuração de segurança.

## 2. Primeiro boot: somente tela do notebook

- Desconecte HDMI antes de iniciar. Entre no modo Live sem abrir instalador.
- Registre tempo até desktop utilizável, splash/branding, idioma, wallpaper Aurora, barra superior, dock inferior e aparência nativa antes de mudar configurações.
- Abra Lumen Center, menu de aplicativos, pesquisa, visão geral, uma janela e confira botões à direita; teste teclado/touchpad, Wi-Fi, áudio, brilho. Não instale software, não execute atualizações e não altere discos.
- No terminal como usuário comum:
```bash
lumen-live-diagnostics
systemd-analyze critical-chain graphical.target
systemctl show ldconfig.service -p ConditionResult -p ExecMainStartTimestampMonotonic
locale
```
- Envie relatório revisado e vídeo/foto. Remova informações pessoais de capturas. Para salvar, use mídia removível ou copie o texto; não monte os SSDs do Windows para gravar relatórios.

## 3. HDMI e múltiplas telas

Conecte o monitor externo após o desktop estar estável. Registre detecção, ruído/estática, posição de barra e dock, wallpaper, comportamento ao desconectar. Se seguro, faça um segundo boot com HDMI conectado e compare primeira aparência. Em caso de falha, não aplique manualmente tema nem troque driver antes de registrar. Desligue normalmente e retire o pendrive para retornar ao Windows.

## 4. Desempenho: não confundir Live com instalado

Na VM instalada R3, systemd registrou 10.278 s (kernel+initrd+userspace), mediana de RAM 1,403,232 KiB = 1.436909568 GB (meta original <1 GB não atendida). KWin reportou renderer llvmpipe. PSS: plasmashell 382,850 KiB, kwin_wayland 199,365 KiB, plasma-keyboard 147,141 KiB. Isso identifica alvos de investigação, não economia garantida; PSS não é equivalente ao total MemTotal-MemAvailable. Não desabilitar acessibilidade, firewall, segurança, rede ou serviços essenciais indiscriminadamente. Comparar o renderer e uso real antes de alterar o produto. Live é apenas diagnóstico; para comprovar meta instalada no hardware, usar armazenamento separado autorizado, nunca os SSDs Windows.

## 5. Critérios pendentes

Aprovação física nativa (uma e duas telas), branding/idioma, HDMI/driver, instalação gráfica interativa em VM descartável, RAM/boot instalado em hardware, cobertura de compatibilidade e confiança do canal de atualizações de produção. Consulte [plano de fechamento](RELEASE-CLOSURE-1.0.md). A aprovação virtual não equivale à liberação final.
