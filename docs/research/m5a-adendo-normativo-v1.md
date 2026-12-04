# Adendo normativo à especificação M5a — Digital Laboratory Twin (HSL Auth v2)

| Item | Valor |
|---|---|
| Documento afetado | `hsl-v2-digital-laboratory-twin-spec-2026-12.md` (segunda chamada M5a, `stop_reason=end_turn`) |
| Natureza | Adendo normativo. Prevalece sobre o documento afetado onde houver conflito. O documento original é preservado sem alterações, como evidência. |
| Origem dos achados | Revisão independente (ChatGPT) e conferência contra o motor integrado na `main` (Claude Chat) |
| Autoria | Guilherme Gonçalves Machado (ORCID 0009-0008-1083-0784). Ferramentas: Claude (Anthropic) e ChatGPT (OpenAI), sob direção do autor. |

## A1. Quotas efetivas do adversário sem chave (corrige CAP-07; M5a-R01)

**Fato derivado do motor (configuração padrão).** Uma M1 forjada em nome de A cria uma entrada em `pend_R` (validade W a partir da criação) e uma em `seen` (validade até `tA + W`, no máximo 2W). Sem `sk_A`, o adversário não conclui sessões, e cada entrada de `pend_R` só sai por expiração. Como a capacidade de `pend_R` é verificada antes da de `seen`, o adversário cria no máximo `pending_responder_per_peer = 16` entradas por janela W. Mesmo escolhendo `tA = agora + W` para maximizar a retenção, o número de entradas `seen` de A fica limitado a cerca de 2 × 16 = 32, abaixo de `seen_per_peer = 64`. **O limite que de fato se esgota é o de `pend_R`, não o de `seen`.**

**Norma.** CAP-07 é substituído por três cenários, cada um com sua causa de rejeição esperada:

| ID | Objetivo | Procedimento | Rejeição esperada |
|---|---|---|---|
| CAP-07a | Saturação de `pend_R` por identidade declarada | M1 forjadas em nome de A até a rejeição | `pending_responder capacity exhausted (per identity)` |
| CAP-07b | Saturação de `seen` por identidade | Sessões **legítimas e concluídas** de um par registrado (que liberam `pend_R` e mantêm `seen`), ou configuração experimental reduzida declarada no manifesto | `seen capacity exhausted (per identity)` |
| CAP-07c | Indisponibilidade de A causada por terceiros | Medir, sob CAP-07a, a rejeição de M1 legítimas de A e a admissão de C | Caracterização (CHARACTERIZED), sem veredicto de aprovação |

O relatório da campanha deve registrar este resultado como achado sobre a configuração padrão da M4: contra um adversário sem chave, `seen_per_peer` não é o limite ativo.

## A2. Origem das rejeições em concorrência (corrige CAP-02; M5a-R02)

`pending_initiator_per_peer = 16` também limita o iniciador. Com k > 16 handshakes paralelos de A para B, parte é rejeitada **em A**, antes de chegar a B.

**Norma.** Separar CAP-02 em:
- **CAP-02a:** k ≤ 16, dentro de todas as quotas; critério: 100% de conclusão e nenhuma aceitação duplicada.
- **CAP-02b:** k > 16; critério: o número de rejeições no iniciador e no respondente é registrado separadamente, cada uma com o motivo de `HSLCapacityError`; nenhuma aceitação indevida.

## A3. Tempo: transporte, janela e estado (corrige APP-03; M5a-R03)

**Norma.** Cada cenário declara no manifesto, separadamente: o timeout de leitura do envelope TCP, o atraso aplicado por mensagem e o atraso acumulado previsto até cada passo. O analisador classifica toda falha temporal em uma única categoria:

1. **timeout de transporte** (instrumentação, não é veredicto sobre o motor);
2. **rejeição por timestamp** (`challenge timestamp outside window`);
3. **expiração de pendência** (`no pending challenge` ou `no pending session` após o prazo).

Em cenários com atraso maior que W, o timeout de transporte deve exceder o atraso acumulado máximo. Uma falha da categoria 1 torna o cenário INVALID, nunca PASS ou FAIL.

## A4. Veredictos por participante (corrige CLK-03 e os demais negativos; M5a-R04)

O HSL Auth v2 tem aceitação assimétrica: A aceita em `finish()`, antes de B receber M3.

**Norma.** Todo cenário negativo especifica o veredicto esperado **por participante e por papel**: quem pode aceitar, quem deve rejeitar e com qual motivo. "Nenhuma aceitação" só é critério quando nenhuma das partes pode aceitar. Em CLK-03, a aceitação de A antes do salto de relógio de B é comportamento esperado; o critério é a rejeição de M3 por B, com o motivo correspondente.

## A5. Evidência de ocupação e concorrência (corrige CDC e CAP-11; M5a-R05)

`occupancy()` retorna apenas contagens agregadas, sem expirar estado e sem detalhar por identidade.

**Norma.**
- As quotas por identidade são verificadas pelos **motivos de rejeição** observáveis (`global` ou `per identity`), não pela reconstrução da ocupação.
- Toda operação registrada no JSONL carrega um identificador de operação e um contador monotônico por processo. As fases concorrentes começam por uma barreira controlada pelo executor de campanha.
- Onde a ordem causal entre operações concorrentes não puder ser estabelecida por esses dados, o veredicto é **INCONCLUSIVE**, nunca PASS presumido.

## A6. Separação entre M5b e M5c (corrige GA-09; M5a-R06)

**Norma.** A implementação e a validação ficam em missões distintas:

| Missão | Entrega | Gate |
|---|---|---|
| **M5b** | Implementação do laboratório e qualificação da instrumentação | **Gate A** |
| **M5c** | Campanha experimental completa com todos os cenários obrigatórios | **Gate B** |
| Posterior | Reprodução independente e revisão para reavaliação do TRL | Decisão do pesquisador principal |

GA-09 passa a exigir, na M5b, **duas campanhas reduzidas de qualificação**, cada uma com pelo menos: um controle positivo (POS-01), um controle negativo de autenticação (NEG-01), um cenário de capacidade (CAP-02a), um de transporte (com timeout declarado) e a reexecução determinística do analisador sobre a mesma evidência bruta, com resultado idêntico. Permanecem obrigatórios: backend real, sem fallback simulado, e CodeScene sem regressão nos arquivos alterados.

## A7. Encerramento

Este adendo não altera o objeto avaliado, a arquitetura selecionada nem a fronteira do futuro gate TRL 4. Nenhum resultado experimental é reivindicado: todo o conteúdo é HYPOTHESIS ou NOT TESTED até a execução da M5b e da M5c.