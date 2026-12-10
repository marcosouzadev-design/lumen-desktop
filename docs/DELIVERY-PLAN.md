# Lumen Desktop — plano de entrega acelerada

## Baseline e objetivo

- 0.1.7: Live aprovada em BIOS, UEFI, Secure Boot ligado/desligado ([47917670977](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/47917670977)); ISO experimental artifact 16104043988, retenção até 2026-12-14 21:23 UTC. Preservar backup e SHA256 antes do vencimento.
- 0.1.8-A: instalação em disco ainda não aprovada; revisão 2 [47941017564](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/47941017564) em andamento na data deste plano. Não confundir timeout de automação com defeito confirmado do produto.
- Objetivo: uma candidata integrada utilizável para testes, seguida de release estável apenas após portões obrigatórios. Nenhum prazo garantido nem redução silenciosa de escopo.

## Frentes independentes, em paralelo

| Frente | Entrega em lote |
|---|---|
| A — plataforma e segurança | Anaconda/bootc, instalação offline Btrfs, LUKS2 selecionável, boot instalado, SELinux Enforcing, firewall, Secure Boot, atualizações assinadas, rollback e recuperação |
| B — desktop e administração | Lumen Signature / Fusion, painel/dock, busca, visão geral, gestos, controles de janela à direita, central administrativa e configuração gráfica |
| C — apps e compatibilidade | Flatpak/sandbox, Wine/Bottles, Proton, suporte EXE/MSI com fail-closed, NTFS/exFAT/FAT32, opção VM Windows com licença do usuário; matriz de compatibilidade documentada |
| D — qualidade | ClamAV oficial e EICAR, atualização persistente, RAS, drivers, desempenho, documentação, testes automatizados e checklist físico |

## Três marcos de entrega, não uma versão por correção

1. Base instalada: comprovar instalação e boot em VM isolada. Desenvolver B/C/D sem depender desse resultado para código, protótipos e testes rápidos.
2. Beta integrada: combinar mudanças de produto num único build candidato, com identidade visual e funcionalidades prioritárias; executar smoke Secure Boot e ensaios instalados em paralelo com matriz Live quando aplicável. Usar o mesmo disco virtual dentro do job para instalação, AV online, reinicialização e rollback quando os respectivos pré-requisitos existirem. Não baixar assinaturas em múltiplas VMs sem necessidade; respeitar limites oficiais do CDN.
3. RC/final: matriz completa de firmware, instalação e recuperação, segurança, assinatura de atualizações, criptografia, aplicativos, desempenho, documentação e testes físicos. Aprovação em VM não substitui hardware real. Não publicar release de produção com portão obrigatório pendente.

## Política CI econômica

- Mudança de script, documentação ou configuração: validação estática e testes de fonte sem ISO. Não reconstruir a distribuição quando só muda a automação.
- Correção isolada: repetir somente job/caso afetado na mesma ISO verificada; manter evidência do resultado e commit de origem. Alterações que possam afetar outros requisitos exigem regressão correspondente.
- Alteração no payload/ISO: agrupar mudanças compatíveis antes de compor novo candidato. Não depender de artefato mutável; registrar origem, SHA e validade.
- Matriz completa uma vez por candidato de release, e novamente se mudança material invalidar evidência anterior. Nunca dispensar testes de segurança.
- Coletar marcadores e logs desde o início da fase; falhar cedo se a automação não iniciou. Timeout de instalação não é aprovação nem diagnóstico completo.
- Utilizar execuções concorrentes independentes sem criar duplicatas da mesma homologação. Não alterar o job 47941017564 enquanto executa.
- Desenvolvimento é feito por commits agrupados; o usuário não precisa disparar manualmente cada microteste quando o push já inicia CI.
- Medir duração de build, download, preparação, instalação e QA antes de alegar ganho quantitativo.

## Critérios de lançamento

Preservar o escopo original: Live USB, instalação gráfica e atômica, raiz protegida, criptografia selecionável, Secure Boot, SELinux, firewall, atualização assinada/rollback, ClamAV e sandbox; administração, desktop e compatibilidade Windows com limitações explícitas. Boot <=15 s e RAM ociosa <1 GiB são metas a medir em hardware de referência, sem VM Windows e scanner residente; não alegar cumprimento sem evidência. Drivers e periféricos exigem hardware representativo. Nenhum software proprietário de Windows ou licença incluído.

Este documento estabelece estratégia, não comprova implementação das funcionalidades pendentes. A primeira execução 0.1.8-A continua sob diagnóstico.

## Revisão de escopo aprovada — Beta6

Antivírus complementar passa a ser opcional e não bloqueia o lançamento da ISO base. Preservar firewall, SELinux, Secure Boot, LUKS2, raiz imutável, sandbox e atualização assinada/rollback como requisitos nativos. A central informa ausência de scanner, sem falso resultado de arquivo limpo, e a associação EXE/MSI mantém fail-closed. Módulo ClamAV e compatibilidade comercial têm homologação própria após instalação. Não prometer instalação de RPM em raiz imutável ou alterar política de segurança para viabilizar scanner. O guia inicial informa a pendência; nenhuma opção comercial é certificada.

## Convergência RC1 — 10/12/2026

Agrupar as próximas mudanças efetivas em uma RC1 integrada; não produzir novas Betas por alterações de QA. Reutilizar Beta6 verificada para testes independentes de LUKS2, rollback local e diagnóstico GUI. Portões de lançamento: instalação gráfica real com confirmação do disco e LUKS2, login por senha, atualização remota com assinatura confiável e rejeição de imagem não autorizada, rollback com preservação de dados, regressão de firmware e segurança, desktop/admin, compatibilidade Windows real, desempenho e hardware físico. Medições e provas por commit e ISO, não inferir resultado de testes unitários. Antivírus opcional não é portão da ISO base. Não publicar stable sem evidência dos portões acordados; defeitos identificados devem convergir em RC1/RC2 conforme necessidade técnica.
