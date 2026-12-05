# Adendo normativo M5a v1.1 — complementação de A1–A7

Data: 04/12/2026. Pesquisador responsável: Guilherme Gonçalves Machado (ORCID 0009-0008-1083-0784). Assistência instrumental: ChatGPT e Claude. Este documento complementa `m5a-adendo-normativo-v1.md`; preservar a especificação M5a original e o adendo v1. Em caso de conflito, v1.1 prevalece sobre v1, que prevalece sobre M5a. Não é relatório de execução.

## A1 — Delimitação do resultado matemático das quotas

O limite de 32 entradas `seen` deve ser condicionado a estado inicial vazio, relógio monotônico, configuração padrão e ausência de sessões concluídas em nome da identidade atacada. Não constitui um limite universal da ocupação de `seen` em tráfego misto. A análise é condicionada aos caminhos do motor, sem reinício, alteração de configuração ou saltos de relógio. A campanha deve distinguir saturação de `pend_R`, saturação de `seen` e indisponibilidade por identidade declarada. Não exigir que um cenário de M1 sem chave alcance 64 registros `seen` na configuração padrão.

## A3 — Timeout intencional versus acidental

Um timeout inesperado da instrumentação torna o cenário INVALID. Entretanto, quando o próprio objetivo experimental é verificar o tratamento de um timeout, como na variante de APP-05, sua ocorrência pode constituir PASS. Além disso, a exceção `no pending` não demonstra isoladamente que houve expiração: é necessário comprovar a existência prévia da pendência. Fixar tempos e veredictos por etapa e participante antes da execução.

## A5 — Evidência das quotas

O motivo da rejeição precisa ser acompanhado pela contagem controlada das admissões anteriores. A mensagem de exceção, isoladamente, não demonstra que o limite configurado foi corretamente respeitado. Correlacionar operações, barreiras e estado observável; falta de evidência causal implica INCONCLUSIVE.

## A7 — Classificação científica

O resultado sobre as quotas da A1 deve ser classificado como DERIVED por inspeção do motor, não como HYPOTHESIS. Sua confirmação experimental permanece NOT TESTED.

## Gate A

A redução de GA-09 não dispensa os demais controles GA-01 a GA-12, particularmente o controle negativo GA-05, que verifica se o analisador consegue detectar uma aceitação indevida. Duas campanhas reduzidas qualificam a instrumentação; Gate B e a campanha integral pertencem à M5c. Nenhuma reivindicação de TRL 4.
