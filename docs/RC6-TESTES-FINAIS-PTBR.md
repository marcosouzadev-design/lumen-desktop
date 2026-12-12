# Lumen Desktop RC6 — roteiro único de homologação manual

**Candidato de engenharia congelado. Não é a versão 1.0.** [Download da ISO](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48926920136/artifacts/16599847173) | [Controle de pendências](RELEASE-CLOSURE-1.0.md).

ISO: Lumen-RC6-ENGINEERING-x86_64.iso

SHA-256: `507e70b95ecf91d982827a495e1a0475315fd0bdd6aa99cf369425fe82721b92`

Extraia o ZIP, preserve uma cópia local verificada (o artefato tem retenção limitada) e execute no PowerShell na pasta extraída:

```powershell
$expected = '507e70b95ecf91d982827a495e1a0475315fd0bdd6aa99cf369425fe82721b92'
$actual = (Get-FileHash -Algorithm SHA256 -LiteralPath '.\Lumen-RC6-ENGINEERING-x86_64.iso').Hash
if ($actual -ne $expected) { throw 'ISO divergente. Nao utilize.' }
'SHA256 OK'
```

## A. Primeiro teste: Live, sem instalar

Use um pendrive de pelo menos 8 GB que possa ser apagado. Confira a unidade antes de gravar a imagem. Não use o SSD interno Kingston NVMe nem o HP SATA. Mantenha backup e informações de recuperação do Windows. Inicialize pelo menu de boot temporário do Acer Nitro 5 (geralmente F12). Não altere Secure Boot, modo de armazenamento, partições ou ordem de boot permanentemente. Se não iniciar, registre o erro e pare. No Live, não abra o instalador nem aplique atualizações.

- [ ] Inicialização Live e desktop Signature (dock, barra, resolução).
- [ ] Wi-Fi, áudio, teclado, touchpad, brilho, Bluetooth quando disponível.
- [ ] Busca, overview, menu global em aplicativos KDE compatíveis e gestos.
- [ ] Suspensão e retorno, se seguro.
- [ ] No terminal, executar `lumen-live-diagnostics`; revisar e guardar a saída em mídia removível.
- [ ] Desligar, retirar o pendrive e confirmar retorno normal ao Windows.

O consumo no Live é diagnóstico, não aprova a meta do sistema instalado.

## B. Instalação manual em VM isolada

Siga [o roteiro detalhado](RC6-INTERACTIVE-QA.md). Use UEFI/Secure Boot compatível com Linux, 4 vCPUs, 6 GiB RAM, disco virtual novo de pelo menos 40 GiB, sem discos físicos ou pastas compartilhadas. Esses valores são para QA, não requisitos mínimos finais. Se o computador não tiver recursos suficientes, registre a limitação. Use dois discos virtuais novos, um por cenário.

- [ ] Instalação gráfica completa sem criptografia, revisar destino vazio, sucesso, retirar ISO, primeiro login e criação de usuário.
- [ ] Instalação gráfica completa com LUKS2; confirmar desbloqueio e dois boots do disco virtual.
- [ ] Confirmar Signature automático e persistência após novo login.
- [ ] Testar Center: rede, usuários, data/hora, armazenamento em consulta, processos, serviços, impressoras, energia e atualizações em consulta.
- [ ] Backup em pastas de teste: criar repositório criptografado, copiar arquivo, restaurar em nova pasta, comparar conteúdo, conferir integridade e cancelar uma operação. Não usar dados pessoais.
- [ ] Abrir virtualização pelo Center e conferir conexão qemu:///session.
- [ ] Testar aplicações Windows/jogos representativos e VM Windows com mídia/licença próprias quando houver recursos; registrar nome, versão, método, sucesso/falha. Não inferir compatibilidade universal.
- [ ] Registrar identificação visual atual do instalador (upstream Fedora Kinoite) e problemas encontrados.

Não instalar em SSDs do Windows. Não enviar senhas ou chaves em relatórios.

## C. Desempenho físico instalado

Somente em disco de testes isolado, sem acesso de escrita aos discos existentes do Windows. Se não houver disco adequado, registrar como bloqueado; não substituir por benchmark Live ou VM. Primeiro faça login, conclua a configuração inicial, feche os aplicativos de teste e mantenha a sessão desbloqueada. Não desative serviços, segurança ou acessibilidade. Abra um terminal e execute, como usuário comum:

```bash
python3 - <<'PY'
import pathlib, statistics, time
if "rd.live.image" in pathlib.Path("/proc/cmdline").read_text().split():
    raise SystemExit("Modo Live: nao qualifica RAM instalada")
time.sleep(30)
samples=[]
for i in range(3):
    m={}
    for line in pathlib.Path("/proc/meminfo").read_text().splitlines():
        if line.startswith(("MemTotal:", "MemAvailable:")):
            k,v,u=line.split()
            assert u=="kB"
            m[k]=int(v)
    assert 0<m["MemAvailable:"]<=m["MemTotal:"]
    n=m["MemTotal:"]-m["MemAvailable:"]
    samples.append(n)
    print(f"AMOSTRA_{i+1}_KiB={n}",flush=True)
    if i<2: time.sleep(15)
median=int(statistics.median(samples))
print(f"RAM_MEDIANA_BYTES={median*1024}")
print("META_RAM="+("PASS" if median*1024<1000000000 else "NAO_ATINGIDA"))
PY
systemd-analyze time
```

Registrar renderizador GPU, condições de medição, se a tela bloqueou, e tempo de inicialização. Repetir três boots frios para observar variação, sem incluir espera deliberada de digitação de senha na comparação; registrar separadamente o tempo total percebido com senha. Meta de RAM abaixo de 1.000.000.000 bytes; boot até 15 s, sem flexibilização. Não declarar aprovação com dados Live/VM. Não inferir que GPU física resolverá o consumo antes da medição.

## D. Relatório único (preencher apenas o que foi realizado)

| Item | PASS / FAIL / NÃO TESTADO | Observação/evidência |
|---|---|---|
| SHA-256 | | |
| Live e retorno Windows | | |
| GPU, rede, áudio, entrada e energia | | |
| Menu global e gestos | | |
| Instalação normal e primeiro login | | |
| Instalação LUKS2 e dois boots | | |
| Center, backup e restauração | | |
| Virtualização e apps/jogos Windows | | |
| RAM/boot físico instalado | | |
| Problemas de identidade visual | | |

Envie o relatório junto das capturas essenciais e do diagnóstico revisado. Não é necessário enviar uma mensagem após cada etapa. A configuração do canal permanente de atualizações e a assinatura de produção são etapas separadas, dependentes de aprovação do proprietário. Não há publicação autorizada nem mudança nos critérios originais.
