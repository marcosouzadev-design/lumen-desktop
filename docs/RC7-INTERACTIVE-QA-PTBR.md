# Lumen Desktop RC7 R2 — homologação gráfica manual (VM isolada)

## Candidata de engenharia e segurança

- ISO congelada: [artefato R2 17157251212](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50134113905/artifacts/17157251212).
- Arquivo: Lumen-RC7-CONSOLIDATED-ENGINEERING-x86_64.iso
- SHA256: 5ce4d96f36426881e5479ecea93fc197e1adddb31b122756410b25a52fc6c7fa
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
```

## Teste 2 — instalação gráfica criptografada

Repetir em outra VM/disco virtual vazio independente, ativando criptografia, usando senha temporária sem registrá-la. Conferir revisão e destino, concluir instalação e desligar; retirar ISO. Confirmar duas inicializações com desbloqueio e persistência de um arquivo de teste. Identificar a partição correta com lsblk -f; se necessário verificar LUKS2 com cryptsetup luksDump na partição virtual identificada (somente leitura). Nunca executar comandos de particionamento no host.

## Evidências e limites

Registrar por etapa: aprovado, falhou ou não testado; hash, plataforma da VM, idioma/layout, telas de destino e revisão, conclusão, boot sem ISO, primeiro login e persistência. Remover senhas, UUIDs e dados pessoais das evidências. Teste automatizado Kickstart/LUKS2 e abertura do instalador já passaram; não equivalem à instalação gráfica. R3 automática avançou até Destinação sem disco selecionado e parou sem particionar. Este guia é procedimento pendente, não resultado. Hardware físico, HDMI, RAM instalada e release trust têm gates separados. Não instalar nos discos internos para homologação física Live.
