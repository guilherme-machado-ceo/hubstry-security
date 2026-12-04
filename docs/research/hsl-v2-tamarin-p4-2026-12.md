# Relatório científico — M2-F: Tamarin e a lacuna P4 do HSL Auth v2

**Data:** 2026-12-04  
**Executor:** Kiro  
**Classificação do repositório:** experimental, TRL 3 avançado; esta análise não declara TRL 4.  
**SHA-base original examinado:** `6e642b0e94ea56f9bcb8e276342a96b51e00f81f` (main pré-M4).
**M2-F-R:** branch atualizada por merge de `30bec922c104ed71251240ed200e79a5a77d37dd`; o merge de preservação de histórico é `1534dc4f0b753a1ddf5306d129b17e3b494b6964`.

## 1. Resumo executivo

### Estado histórico M2-F

Na execução original, somente a alcançabilidade A→B válida foi observada. P1 e P2 atingiram limites, P3/P4 não tinham prova concluída, e os controles negativos não forneciam contraexemplos válidos.

### Estado atual M2-F-R

Os resultados Tamarin desta investigação foram obtidos por um único agente executor, não foram reproduzidos independentemente e não constituem evidência de linha de base.

Após o saneamento, os três modelos passaram no wellformedness e A→B/B→A são alcançáveis. Uma única consulta P3 e uma única consulta P4 concluíram, com escopo estrito: `p3_response_signature_cannot_be_accepted_as_verify` e `p4_replay_registration_unique`. P1, P2, as demais consultas P3, as consultas de consumo de pendências de P4, C, variantes M1 e os controles negativos permanecem inconclusivos. Portanto, a entrega não corrobora P1/P2 de modo concluído, não fecha P4 integralmente e não estabelece segurança contra os controles negativos.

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
| Assinaturas | ML-DSA-65 | liboqs via PQCProvider | assinatura ideal aleatorizada | assinatura ideal aleatorizada `sign(m,sk,r)` + `Eq` restrito |
| T | 14 campos LP | bytes canônicos | tupla injetiva | `transcript/14`; M1/M2/M3 publicamente projetáveis |
| M1 replay | nó, id declarada, H(M1) | `_seen` com TTL | tabela, conclusão inconclusiva | `digest(M1)`, restriction de miss e estado linear |
| Estados | pendências, `seen` e quotas M4 | dicionários sob `RLock`, capacidade e expiração | processos/tabela | fatos lineares; sem quotas, expiração ou `occupancy()` |
| Tempo | janela W | relógio real | timestamp simbólico | não modelado |

A abstração agora é aleatorizada: `sign(m,sk,r)` admite valores simbólicos distintos para o mesmo corpo quando `r` difere. `Eq(verify(m,sig,pk),ok)` é uma action, nunca uma premissa sem produtor; a restriction `equality` a interpreta como igualdade. As hipóteses continuam sendo codificação injetiva, hashes sem colisão, ausência simbólica de falsificação/maleabilidade e chaves honestas secretas. Isto não prova SUF-CMA, não é modelagem computacional de ML-DSA-65 e não converte uma propriedade simbólica de assinatura em garantia concreta.

## 6. Estado mutável, restriction e circularidade

`RespondAtomic` consome e recria `ReplayLock(node)` numa única transição que emite `CheckMiss`, constrói `sigmaB`, insere `ReplayInsert`/`RecordChallenge` e cria `R_Pending`. O registro é por `digest(M1)`, não por nonce. A restriction é:

```text
All node id_a d #i. CheckMiss(node,id_a,d) @ #i ==>
  not (Ex #j. ReplayInsert(node,id_a,d) @ #j & #j < #i)
```

Ela representa a resposta de consulta: não havia inserção **anterior** para a mesma chave. Não afirma que dois registros não podem existir. No controle não atômico, duas consultas podem obedecer a essa mesma condição antes de quaisquer inserções posteriores. Assim, se a prova de unicidade principal terminar, sua interpretação será **DERIVED** da restriction mais a linearidade/atomicidade de `ReplayLock`, mesmo que a execução do verificador seja OBSERVED.

R-02 permanece uma hipótese de modelo: a inserção só aparece na regra que também constrói a assinatura. Não há regra de falha de backend; isso não demonstra atomicidade em caminhos de erro.

## 7. Formalização P1–P4 e alcançabilidade

O modelo declara correspondências P1 e P2 nos dois sentidos, consultas de injetividade de aceitação, quatro consultas P3 e três consultas P4. Também declara traços para handshake A→B, B→A, aceitação de ambos os lados, sessão A→C e duas variantes M1 de mesmo nonce.

**Estado histórico M2-F:** `main-attempt-05-executable.*` observou A→B em 38 s, sem warning. As outras consultas não concluíram.

**Estado atual M2-F-R:** `r-main-03-a-b.*` e `r-main-04-b-a.*` observaram A→B e B→A. `p3_response_signature_cannot_be_accepted_as_verify` e `p4_replay_registration_unique` concluíram sem warnings. Isso não se estende às demais consultas P3 ou P4. P1/P2, C e variantes M1 permanecem inconclusivas.

## 8. Controles negativos — estado histórico M2-F

**Controle A — `control_v2_nonatomic_replay.spthy`.** A intenção é separar `CheckMiss` e `ReplayInsert`, preservando a mesma restriction de ausência, para permitir duas consultas antes dos commits. A tentativa `nonatomic-attempt-01-duplicate.*` expirou em 121 s. Logo não há contraexemplo OBSERVED nem alegação de que a atomicidade foi demonstrada experimentalmente nesta entrega.

**Controle B — `control_v2_no_verify.spthy`.** Remove a verificação de M3 e consulta a aceitação de um `bad_signature`. A tentativa `noverify-attempt-01-p2.*` terminou, mas o stdout registra falhas de wellformedness; portanto o resultado não é interpretável como evidência. Não se reivindica contraexemplo OBSERVED.

## 9. Resultados observados e inconclusivos — histórico M2-F

| Execução | Evidência | Resultado | Classe |
|---|---|---|---|
| main-attempt-05-executable | stdout/stderr/metadata | handshake honesto A→B encontrado; sem warning | OBSERVED |
| main-attempt-06-all | arquivos brutos | encerrada pelo ambiente, exit 137, 277 s | OBSERVED impedimento |
| main-attempt-07-p1 | arquivos brutos | timeout em 121 s | OBSERVED impedimento |
| main-attempt-08-p2 | arquivos brutos | timeout em 121 s | OBSERVED impedimento |
| nonatomic-attempt-01-duplicate | arquivos brutos | timeout em 121 s | OBSERVED impedimento |
| noverify-attempt-01-p2 | arquivos brutos | warnings de wellformedness | OBSERVED impedimento |

Não há contraexemplo válido preservado no estado histórico. A ausência de contraexemplo não é prova. O estado atual dos controles está registrado na seção 12.2.

## 10. Hipóteses, exclusões e TRL

A análise não estabelece propriedades através de expiração, fronteiras temporais, reinício ou persistência após reinício. Nonces/timestamps simbólicos não são relógios reais. H-1, preservação de pendências após mensagens inválidas, falhas de assinatura, disponibilidade/DoS, canais laterais, parser/codificação concreta e segurança pós-quântica integral não foram verificados. A distribuição de chaves públicas é assumida autenticada. Isto não é prova computacional de ML-DSA-65, segurança pós-quântica integral, nem verificação integral do Python.

A contribuição para futura avaliação TRL 4 é uma evidência formal complementar **parcial e reproduzível**, ainda sujeita a reprodução independente. Não altera o ledger nem declara TRL 4.

## 11. Reprodução e revisão independente

Os comandos estão em [`formal/tamarin/README.md`](../../formal/tamarin/README.md); stdout, stderr e metadata ficam em [`formal/tamarin/results/`](../../formal/tamarin/results/). A revisão deve confirmar primeiro o wellformedness atual dos três modelos e distinguir as consultas concluídas das inconclusivas. A evidência produzida por um agente requer reprodução independente conforme `CONTRIBUTING.md`.

## 12. Saneamento M2-F-R após a M4

A branch foi atualizada por **merge**, sem rebase, da main `30bec922c104ed71251240ed200e79a5a77d37dd`; a base/histórico originais permanecem preservados. A M4 não altera o fio, T, fingerprints, rótulos, pontos de aceitação, R-01, R-02 nem H-1. Ela adiciona limites locais de `pending_initiator`, `pending_responder` e `seen`, por total e identidade, além de expiração e `occupancy()`.

O Tamarin continua sem quotas, expiração, relógio ou rejeições por capacidade. A correspondência com M4 é **DERIVED** somente para o recorte de traços admitidos antes de qualquer readmissão posterior à expiração: sob configuração fixa, relógio monotônico, sem reinício, sem falha de backend e sem reentrada não modelada, os novos ramos de rejeição não criam nonce, assinatura, M2, `seen` ou pendências. O relatório não afirma inclusão irrestrita através de expiração, limpeza e readmissão. O recorte também não demonstra admissão, recuperação de vaga, disponibilidade, fairness, isolamento contra M1 não autenticada que declara uma identidade registrada, nem comportamento sob saturação.

### 12.1 Correções de modelo

1. Os três modelos usam a mesma assinatura ideal aleatorizada `sign(m,sk,r)`. Há randomness fresca em cada assinatura honesta. Isso preserva a possibilidade simbólica de assinaturas distintas sobre um mesmo corpo, mas não é prova de SUF-CMA, de ausência computacional de maleabilidade ou de ML-DSA-65.
2. `Eq` não é mais uma premissa sem produtor. Cada verificação honesta emite `Eq(verify(m,sig,pk),ok)` e a restriction `equality` limita o evento à igualdade. O Controle B preserva Eq para M2 e remove somente Eq de M3. O Controle A preserva ambas as verificações.
3. Os três modelos têm `setup_occurs_once`, que limita `Setup('A','B','C')` a um único evento por traço.
4. As 19 projeções de M1/M2/M3 continuam explicitamente públicas. Elas representam mensagens de rede decomponíveis, não extração de conteúdo de assinatura ou de chave pública. Chaves em `PeerKey` permanecem opacas; não há casamento `pk(sk)` para extrair chave privada.

### 12.2 Execuções M2-F-R

| Execução | Resultado | Classe |
|---|---|---|
| `r-main-02-wellformed.*` | wellformedness sem warnings; setup alcançável | OBSERVED |
| `r-nonatomic-02-wellformed.*` | wellformedness sem warnings; setup alcançável | OBSERVED |
| `r-noverify-02-wellformed.*` | wellformedness sem warnings; setup alcançável | OBSERVED |
| `r-main-03-a-b.*` | handshake honesto A→B encontrado em 25 s | OBSERVED |
| `r-main-04-b-a.*` | handshake honesto B→A encontrado em 26 s | OBSERVED |
| `r-main-05-c.*` | timeout após 90 s | OBSERVED impedimento |
| `r-main-06-m1-variants.*` | timeout após 91 s; a fórmula não liga `d1`/`d2` aos valores `n`, `t1`, `t2` do evento de variantes | OBSERVED impedimento; NÃO caracteriza R-01 de forma suficiente |
| `r-nonatomic-03-duplicate.*` | encerrada com exit 137 após 117 s | OBSERVED impedimento; controle inconclusivo |
| `r-noverify-03-p2-attack.*` | encerrada com exit 137 após 173 s | OBSERVED impedimento; controle inconclusivo |
| `r-noverify-04-p2-attack-serial.*` | timeout após 122 s | OBSERVED impedimento; controle inconclusivo |

`exit 137` é um fato observado de encerramento por sinal; não foi diagnosticado como OOM. Os dois controles negativos permanecem inconclusivos: não há contraexemplo OBSERVED, mas tampouco qualquer inferência de ausência de ataque. A consulta `variants_same_nonce_have_distinct_m1_digests` não é uma caracterização suficiente de R-01 porque seus `d1` e `d2` não estão ligados explicitamente ao nonce e aos timestamps gerados por `M1VariantsSameNonce`.

### 12.3 Revisões requeridas

São necessárias duas revisões independentes: uma de semântica/modelagem Tamarin, com foco em `equality`, projections públicas e controle de atomicidade; e uma de evidências/reprodução, que refaça as execuções a partir dos hashes registrados. Nenhuma classificação TRL ou alegação sobre a implementação Python deve ser atualizada a partir desta missão.

### 12.4 P1–P4 após saneamento

| Propriedade | Resultado M2-F-R | Classificação |
|---|---|---|
| P1, A aceita B | `r-main-07-p1.*`: exit 137 após 76 s | OBSERVED impedimento; inconclusiva |
| P2, B aceita A | `r-main-08-p2.*`: timeout após 90 s | OBSERVED impedimento; inconclusiva |
| P3, M2 não aceita como M3 | `r-main-09-p3.*`: `p3_response_signature_cannot_be_accepted_as_verify` verified em 1 s, sem warnings | OBSERVED execução; interpretação DERIVED da separação estrutural `l_resp`/`l_ver` e `ct`. As demais consultas P3 não concluíram. |
| P4, unicidade de `ReplayInsert` | `r-main-10-p4.*`: `p4_replay_registration_unique` verified em 2 s, sem warnings | OBSERVED execução; interpretação DERIVED da restriction de ausência e do `ReplayLock` atômico. Não cobre `p4_initiator_pending_consumed_once` nem `p4_responder_pending_consumed_once`, ambas inconclusivas. |

A verificação P4 não é uma prova independente de atomicidade da implementação nem da janela temporal. Ela se aplica à instância lógica sem expiração e à abstração declarada. As consultas de consumo de pendências permanecem inconclusivas. O controle não atômico não concluiu o traço de duplicação dentro do orçamento; por isso não há demonstração OBSERVED complementar da necessidade da atomicidade nesta execução, nem inferência de que não exista um ataque.

### 12.5 ProVerif após M4

A disponibilidade local de ProVerif foi verificada após o merge M4-R: o binário não estava instalado. Os modelos `formal/proverif/hsl_auth_v1.pv` e `formal/proverif/hsl_auth_v2.pv` foram apenas identificados pelos hashes SHA-256 `306dc940a4a0eba57c0a64b7cf1af5c8e89c64ee904a5bd7243394ef8d428972` e `3bf70285198b8583f1b2de00c3ad1daea3a5694f35cd1f8c5ce33019c2ec83b1`; nenhuma execução ProVerif **local** é alegada nesta missão de saneamento, portanto ela é **NOT TESTED** localmente.

Separadamente, o CI remoto do GitHub Actions, run `47416875815`, concluído com `success` para o head `6b4595d27f6db15833eec3da7746807ff4d9f669`, aprovou os jobs `proverif (HSL Auth v2)` e `proverif (HSL Auth v1)`. Isso é **OBSERVED** como resultado remoto de CI e não deve ser confundido com uma reprodução local neste sandbox.

**Orçamento M2-F-R:** as execuções novas registraram 824 s (13 min 44 s) de tempo de verificador somado nos metadata, abaixo do teto adicional de 30 min. Nenhuma terceira tentativa foi iniciada para consultas que já receberam exit 137 ou timeout nesta correção focalizada.
