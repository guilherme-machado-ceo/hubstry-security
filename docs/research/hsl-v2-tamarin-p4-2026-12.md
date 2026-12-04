# Relatório científico — M2-F: Tamarin e a lacuna P4 do HSL Auth v2

**Data:** 2026-12-04  
**Executor:** Kiro  
**Classificação do repositório:** experimental, TRL 3 avançado; esta análise não declara TRL 4.  
**SHA-base examinado:** `6e642b0e94ea56f9bcb8e276342a96b51e00f81f` (main, PR #32 já integrada).

## 1. Resumo executivo

A missão produziu um modelo Tamarin do HSL Auth v2, dois modelos de controle, instruções de reprodução e saídas brutas. A execução válida observou alcançabilidade de um handshake honesto A→B. As tentativas automatizadas das correspondências P1 e P2 atingiram o limite de 120 s; uma tentativa global foi terminada pelo ambiente após 277 s. Assim, esta entrega **não corrobora P1–P3 como provas Tamarin concluídas** e **não fecha P4**.

A contribuição observada é uma base Tamarin reproduzível, com transcrito de 14 campos, estado linear e uma representação explícita da consulta de ausência. A contribuição DERIVED é a explicação de que a unicidade de registro no modelo principal depende da semântica combinada da consulta de ausência e da transição atômica protegida por `ReplayLock`; ela não é uma descoberta independente produzida por uma restriction que proíba diretamente duplicações.

## 2. Objetivos científicos e referência à PR #32

A PR #32 demonstrou em ProVerif P1, P2, P3 e o consumo único dos estados pendentes, mas deixou inconclusiva a unicidade de `RecordChallenge` para a mesma chave de M1. A razão documentada foi a abstração por cláusulas de Horn: duas instâncias podem passar abstratamente pela ausência da tabela, embora a implementação serializada impeça a intercalação. Esta missão usa reescrita de multiconjuntos para tornar esse estado linear explícito.

## 3. Diagnóstico da base

P1 é autenticação do respondente: `finish()` de A aceita M2 apenas com assinatura de B sobre T. P2 é autenticação do iniciador: `complete()` de B aceita M3 apenas com assinatura de A sobre `CT(L_VER, T || lp(sigmaB))`. P3 é separação de papéis, por rótulos direcionais e identidade de par distinta. P4 abrange consumo único de pendências e antirreplay.

M1 é `(versão, challenge, algoritmo, idA, slotA, nA, tA)`. M2 acrescenta `idB`, `slotB`, `nB`, `sigmaB`; M3 contém `nB`, `sigmaA`. T tem: `HSL-v2`, `f0`, `base`, `idA`, algoritmo A, fingerprint A, slot A, `nA`, timestamp, `idB`, algoritmo B, fingerprint B, slot B e `nB`. O modelo conserva `sigmaB = Sign(skB, CT(L_RESP,T))` e `sigmaA = Sign(skA, CT(L_VER,T || lp(sigmaB)))` como termos simbólicos.

R-01 mudou a chave de replay de nonce para `SHA-256(M1 completa)`. R-02 insere a chave somente após assinatura bem-sucedida. A implementação possui `_pending_initiator`, `_pending_responder`, `_seen` e `RLock`; a análise abstrata não modela exceções do backend, bytes, TTL, expiração ou reinício.

## 4. Ambiente experimental

- Sistema: Amazon Linux 2023, Linux 6.1, x86_64, 8 CPUs, aproximadamente 30 GiB RAM disponíveis.
- Tamarin: 1.12.0; instalação temporária a partir do release oficial, SHA-256 `201be06f469e47cff554df6ca93db8366fc2c69d70c61fcbd1370a1074b469c6`.
- Maude: 3.5.1; release oficial, SHA-256 `72ed1ca87e3b3d0dfc6ee1436baf154bf04c45ff97d521bec040c5e8dfc8f92c`.
- Não havia Tamarin/Maude preinstalados. O helper baixa, valida e remove os binários temporários por execução.
- Limites aplicados: 120 s nas consultas isoladas e 600 s no lote. O uso acumulado aproximado do verificador foi 11 min 19 s, abaixo de 90 min.

## 5. Correspondência semântica

| Aspecto | Especificação | Python | ProVerif | Tamarin |
|---|---|---|---|---|
| Assinaturas | ML-DSA-65 | liboqs via PQCProvider | assinatura ideal aleatorizada | assinatura ideal determinística |
| T | 14 campos LP | bytes canônicos | tupla injetiva | `transcript/14` |
| M1 replay | nó, id declarada, H(M1) | `_seen` com TTL | tabela, conclusão inconclusiva | `digest(M1)`, restriction de miss e estado linear |
| Estados | pendências e `seen` | dicionários sob `RLock` | processos/tabela | fatos lineares |
| Tempo | janela W | relógio real | timestamp simbólico | não modelado |

A mudança para assinatura determinística é uma aproximação. Ela pressupõe codificação injetiva, hashes sem colisão, ausência de falsificação de chaves honestas e ausência de maleabilidade na abstração. Ela não prova ML-DSA-65, nem permite inferir que uma assinatura concreta é única.

## 6. Estado mutável, restriction e circularidade

`RespondAtomic` consome e recria `ReplayLock(node)` numa única transição que emite `CheckMiss`, constrói `sigmaB`, insere `ReplayInsert`/`RecordChallenge` e cria `R_Pending`. O registro é por `digest(M1)`, não por nonce. A restriction é:

```text
All node id_a d #i. CheckMiss(node,id_a,d) @ #i ==>
  not (Ex #j. ReplayInsert(node,id_a,d) @ #j & #j < #i)
```

Ela representa a resposta de consulta: não havia inserção **anterior** para a mesma chave. Não afirma que dois registros não podem existir. No controle não atômico, duas consultas podem obedecer a essa mesma condição antes de quaisquer inserções posteriores. Assim, se a prova de unicidade principal terminar, sua interpretação será **DERIVED** da restriction mais a linearidade/atomicidade de `ReplayLock`, mesmo que a execução do verificador seja OBSERVED.

R-02 permanece uma hipótese de modelo: a inserção só aparece na regra que também constrói a assinatura. Não há regra de falha de backend; isso não demonstra atomicidade em caminhos de erro.

## 7. Formalização P1–P4 e alcançabilidade

O modelo declara correspondências P1 e P2 nos dois sentidos, consultas de injetividade de aceitação, quatro consultas P3 e três consultas P4. Também declara traços para handshake A→B, B→A, aceitação de ambos os lados, sessão A→C e duas variantes M1 de mesmo nonce com digests distintos.

**OBSERVED:** `executable_honest_handshake_a_b` encontrou traço em `main-attempt-05-executable.*`, sem aviso de wellformedness, em 38 s.  
**NOT TESTED/conclusivo:** as demais consultas de alcançabilidade, P1–P4 e P3 não possuem prova concluída nesta execução.

## 8. Controles negativos

**Controle A — `control_v2_nonatomic_replay.spthy`.** A intenção é separar `CheckMiss` e `ReplayInsert`, preservando a mesma restriction de ausência, para permitir duas consultas antes dos commits. A tentativa `nonatomic-attempt-01-duplicate.*` expirou em 121 s. Logo não há contraexemplo OBSERVED nem alegação de que a atomicidade foi demonstrada experimentalmente nesta entrega.

**Controle B — `control_v2_no_verify.spthy`.** Remove a verificação de M3 e consulta a aceitação de um `bad_signature`. A tentativa `noverify-attempt-01-p2.*` terminou, mas o stdout registra falhas de wellformedness; portanto o resultado não é interpretável como evidência. Não se reivindica contraexemplo OBSERVED.

## 9. Resultados observados e inconclusivos

| Execução | Evidência | Resultado | Classe |
|---|---|---|---|
| main-attempt-05-executable | stdout/stderr/metadata | handshake honesto A→B encontrado; sem warning | OBSERVED |
| main-attempt-06-all | arquivos brutos | encerrada pelo ambiente, exit 137, 277 s | OBSERVED impedimento |
| main-attempt-07-p1 | arquivos brutos | timeout em 121 s | OBSERVED impedimento |
| main-attempt-08-p2 | arquivos brutos | timeout em 121 s | OBSERVED impedimento |
| nonatomic-attempt-01-duplicate | arquivos brutos | timeout em 121 s | OBSERVED impedimento |
| noverify-attempt-01-p2 | arquivos brutos | warnings de wellformedness | OBSERVED impedimento |

Não há contraexemplo válido preservado. A ausência de contraexemplo não é prova.

## 10. Hipóteses, exclusões e TRL

A análise não estabelece propriedades através de expiração, fronteiras temporais, reinício ou persistência após reinício. Nonces/timestamps simbólicos não são relógios reais. H-1, preservação de pendências após mensagens inválidas, falhas de assinatura, disponibilidade/DoS, canais laterais, parser/codificação concreta e segurança pós-quântica integral não foram verificados. A distribuição de chaves públicas é assumida autenticada. Isto não é prova computacional de ML-DSA-65, segurança pós-quântica integral, nem verificação integral do Python.

A contribuição para futura avaliação TRL 4 é uma evidência formal complementar **parcial e reproduzível**, ainda sujeita a reprodução independente. Não altera o ledger nem declara TRL 4.

## 11. Reprodução e revisão independente

Os comandos estão em [`formal/tamarin/README.md`](../../formal/tamarin/README.md); stdout, stderr e metadata ficam em [`formal/tamarin/results/`](../../formal/tamarin/results/). A revisão deve verificar primeiro a correção/wellformedness dos dois controles e repetir as consultas P1–P4 sob limites documentados. A evidência produzida por um agente requer reprodução independente conforme `CONTRIBUTING.md`.
