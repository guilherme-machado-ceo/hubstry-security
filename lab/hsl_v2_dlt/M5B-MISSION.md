# M5b — continuação e qualificação obrigatória do Gate A

Revisão de planejamento: ChatGPT + Claude Chat, aprovada com as correções I-1, I-2, N-1 a N-3.
PR existente #39, branch validation/hsl-v2-dlt-m5b. Head revisado 4ab226930dca79514ee2ba96424e240e82810f0a.
Este arquivo consolida as instruções e o complemento aprovado; não é evidência de execução nem substitui a especificação normativa.

## Fontes e limites
Ler na própria branch:
- docs/research/evidence/hsl-v2-m5a/original/hsl-v2-digital-laboratory-twin-spec-2026-12.md
- docs/research/evidence/hsl-v2-m5a/original/m5a-complemento-metadados.json
- docs/research/m5a-adendo-normativo-v1.md
- docs/research/m5a-adendo-normativo-v1.1.md
- docs/research/hsl-v2-dlt-gate-a-2026-12.md
- lab/hsl_v2_dlt/criteria.json e evidências em docs/research/evidence/hsl-v2-dlt/.

Precedência v1.1 > v1 > especificação original. Concluir somente M5b, GA-01 a GA-12. Não iniciar M5c, Gate B, TRL 4 ou nova infraestrutura. Preservar documentos e evidências históricas byte a byte; não alterar motor, provedor, modelos formais, quantum, testes preexistentes, workflows, thresholds ou ledger TRL. Respeitar cerca M5b. Manter a PR existente em draft; sem merge. Se necessário integrar main por merge, nunca rebase/force push; registrar SHA e verificar que motor e critérios históricos permanecem intactos.

## Correções
R01 — Proxy: completar as oito ações GA-04/RL-05 exclusivamente no laboratório local (descarte, duplicação, atraso, reordenação, adulteração, repetição, injeção, segmentação de aplicação). Autotestes determinísticos com efeito no fio, bytes e mensagens efetivamente transmitidos. Não inferir segmentação física a partir de escritas TCP.
R02 — Analisador: verificar participante, papel, etapa, aceitação/rejeição, motivo, entrega efetiva, causalidade e recuperação prevista. Ausência de aceitação não é PASS. Evidência insuficiente INCONCLUSIVE; falha de instrumentação INVALID. Timeout intencional só PASS se pré-declarado e comprovado na etapa/participante; inesperado INVALID. Fixtures devem demonstrar que rejeição ausente ou incorreta não produz PASS. Aceitação indevida FAIL crítico; interromper campanha honesta e preservar evidência conforme §11.3.
R03 — Identificadores: executor atribui attempt_id único, transmite pelo canal de controle; proxy registra connection_id e digest da M1. Correlacionar os três, distinguindo tentativas, mensagens e repetições; insuficiência causal INCONCLUSIVE. Não alterar chave de replay do motor.
R04 — Configuração: aplicar explicitamente configuração do protocolo, janela e capacidade do manifesto; verificar valores efetivos, rejeitar inconsistências, testar configuração não padrão. As campanhas 05/06 usaram critérios iguais aos defaults; preservar evidências.
R05 — Procedência: complementar os hashes já registrados da liboqs e commit da compilação com hashes do provedor e componentes relevantes de liboqs-python efetivamente usados. Verificar checksums e correspondência entre código, critérios e registros. Distinguir versão declarada de procedência verificada.

## Controles reais obrigatórios
NEG-01: cumprir especificação, ML-DSA-65 real, processos independentes e TCP loopback. Exigir rejeição com motivo exato response authentication failed antes da aceitação legítima subsequente na mesma operação; demonstrar preservação de pendência I-H1. Sem rejeição comprovada, INCONCLUSIVE.
NEG-02: executar com B honesto conforme especificação, demonstrar rejeição da M3 adulterada e conclusão legítima posterior, PASS esperado.
GA-05/RL-04: wrapper local de instrumentação (subclasse ou chamável externo) exclusivamente em lab/hsl_v2_dlt/, ativado só no cenário de controle declarado. Conforme especificação, B instrumentado aceita M3 sem verificação; executar NEG-02 no controle isolado e exigir FAIL crítico do analisador por aceitação indevida. Não ativar em campanhas honestas. Não modificar nem copiar motor de produção para adulteração. Verificar SHA-256 do motor e provedor antes/depois. Resultado do controle esperado é detecção da falha deliberada, não PASS de autenticação.
GA-09: duas campanhas reduzidas completas após correções: POS-01, NEG-01, NEG-02 honesto, CAP-02a, timeout intencional declarado. GA-05 separado e rotulado. Manter os demais GA-01 a GA-12, conforme §12.8. Conferir interfaces §12.3 (canal de controle, parâmetros, cenários) e justificar desvios demonstrando equivalência experimental. Testes §12.5, inclusive reconstrução CDC, ações do proxy, smoke real NEG-01/02; general sem backend obrigatório, PQC real obrigatório.
GA-11: motivo da rejeição mais contagem controlada de admissões, não motivo isolado; correlacionar operações e estado. A1 limite 32 DERIVED condicionado, confirmação NOT TESTED até efetivamente executada; não confundir com saturação universal ou exigir 64 seen via M1 não autenticada.

## Evidência e execução
Pré-registrar critérios complementares em commit anterior às novas campanhas. Preservar critérios históricos. Explicar qualification-03/04: se existiram, versionar artefatos remanescentes ou registrar perda/indisponibilidade sem fabricar registros. Novas campanhas com IDs inéditos 07, 08 etc. Não sobrescrever. Publicar manifestos, eventos brutos, registros, SHA256SUMS e varredura de segredos. Demonstrar reanálise idêntica byte a byte e concordância dos veredictos das duas campanhas.
Commits separados por componente R01–R05, NEG-01/02, GA-05, campanhas/relatório. Se CodeScene reprovar, decompor código; nunca relaxar gates. Executar compileall, testes específicos, suíte geral e PQC com HUBSTRY_REQUIRE_PQC=1, checks remotos e CodeScene. Preservar os 860 testes anteriormente aprovados, acrescentando os necessários.
Atualizar relatório e descrição PR #39: SHA-base, SHA final, matriz GA-01…12, evidências, checks remotos, limitações. Se algum critério obrigatório não for cumprido, Gate A pendente. Não alegar Gate B, TRL 4 ou verificação integral. Encerrar com revisão independente ChatGPT e Claude Chat; decisão humana de merge.

---

# Complemento normativo — última rodada de qualificação M5b

**Revisão:** ChatGPT e Claude Chat; complemento aprovado, incluindo o acréscimo sobre a procedência dos eventos do proxy.
**Head revisado:** ae12bbfff19463e74d1e7f2ce47518ce755d2346.
**PR:** #39, branch validation/hsl-v2-dlt-m5b.

Este complemento prevalece sobre instruções operacionais conflitantes acima. A especificação M5a e seus adendos continuam normativos.

## Decisão dos revisores

A continuação anterior está aprovada como avanço parcial, sem merge e sem Gate A. R04, R05 e I-2 estão encerrados; preservar implementações e evidências. R02 permanece parcialmente atendido. R01, R03 e R06 são dependências da qualificação experimental. Esta é a última rodada de implementação prevista para M5b.

## Ordem obrigatória

### Etapa 1 — R01

Completar os requisitos de instrumentação local do GA-04 e RL-05, conforme a especificação versionada. Restringir a execução ao laboratório isolado em loopback, com participantes, dados e chaves descartáveis de teste. Demonstrar cobertura por autotestes determinísticos e registros verificáveis das mensagens.

Os eventos do proxy para adulteração, injeção, repetição e duplicação devem registrar attempt_id, connection_id, tipo de mensagem, ação aplicada e o SHA-256 do quadro antes e depois da ação. Esses campos são o insumo obrigatório do R06. Quando um campo não for aplicável, registrar explicitamente essa condição, sem inventar um digest; ausência de evidência causal necessária não autoriza PASS.

### Etapa 2 — R03

Concluir a correlação entre attempt_id, connection_id e digest da M1. Distinguir tentativas independentes, mensagens individuais e operações do protocolo. Preservar a semântica e a implementação original do motor.

### Etapa 3 — R06

Corrigir a classificação das aceitações no analisador. A contagem por papel é necessária, mas não suficiente. Cada aceitação deve possuir vínculo causal inequívoco com a mensagem efetivamente processada, incluindo o digest dessa mensagem.

Distinguir aceitação legítima prevista; aceitação indevida de entrada inválida (FAIL crítico); evidência causal insuficiente (INCONCLUSIVE); e evidência ou instrumentação inválida (INVALID). Não inferir causalidade exclusivamente pela proximidade temporal.

Adicionar fixtures sintéticas que comprovem a detecção de aceitação indevida mesmo quando a quantidade total de aceitações coincide com a expectativa registrada. Migrar o fixture antigo de timeout para o formato estruturado e remover legacy_timeout(), sem alterar evidências históricas. Esta migração pontual é autorizada; não excluir testes nem reduzir cobertura.

### Etapa 4 — Qualificação dos controles

Executar os controles NEG-01, NEG-02 e GA-05 conforme a seção Controles reais obrigatórios deste documento e a especificação normativa, exclusivamente no laboratório local autorizado. Demonstrar que o analisador distingue corretamente rejeições legítimas, recuperação prevista e falhas críticas. Preservar integralmente o motor de produção e o provedor. Caso alguma execução esteja indisponível por restrições do ambiente ou da ferramenta, registrar explicitamente o impedimento. Não contornar restrições nem substituir resultados reais por resultados simulados.

### Etapa 5 — Campanhas finais

Pré-registrar critérios complementares. Realizar qualification-07 e qualification-08 conforme GA-09: POS-01, NEG-01, NEG-02 honesto, CAP-02a e timeout declarado. GA-05 separado conforme a seção normativa anterior. Preservar evidências brutas, manifestos, hashes, resultados negativos e limitações. Demonstrar determinismo da reanálise e verificar concordância dos veredictos. Não sobrescrever campanhas anteriores.

## Gates obrigatórios

Sintaxe, suíte geral, suíte PQC com backend obrigatório, aprovação efetiva dos três gates do CodeScene, integridade do motor e provedor, preservação das evidências anteriores. Não reduzir thresholds, excluir testes ou alterar workflows para obter aprovação.

## Critério de encerramento

Se todos os requisitos experimentais e de instrumentação forem atendidos, submeter o Gate A à revisão independente de ChatGPT e Claude Chat. Caso contrário, encerrar M5b como qualificação parcial documentada, especificando objetivamente os requisitos pendentes. A transferência de pendências para M5c não constitui aprovação do Gate A. Nenhuma atividade de Gate B poderá começar antes da resolução dos requisitos obrigatórios de Gate A. Não iniciar M5c nesta execução.

## Entrega

Atualizar exclusivamente a PR #39 existente. Publicar SHA final, matriz GA-01 a GA-12, resultados, evidências, checks e impedimentos. Manter em draft. Não fazer merge. Não alterar o ledger TRL. A decisão final permanece com os dois revisores independentes e o pesquisador principal.
