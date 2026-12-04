# Especificação — HSL Auth v2 (ML-DSA-65)

| Item | Valor |
|---|---|
| Documento | Especificação técnica do protocolo de autenticação HSL Auth v2 |
| Versão do documento | 0.1 (rascunho para revisão) |
| Achado tratado | F-01b — ML-DSA no handshake HSL ([auditoria](../research/hsl-documentation-audit-2026-10.md)) |
| Implementação de referência | [`hsl/hsl_auth_v2.py`](../../hsl/hsl_auth_v2.py) |
| Testes | [`tests/pqc/test_hsl_auth_v2.py`](../../tests/pqc/test_hsl_auth_v2.py) (backend liboqs obrigatório com `HUBSTRY_REQUIRE_PQC=1`) |
| Medição | [`post-quantum/bench_hsl_v2.py`](../../post-quantum/bench_hsl_v2.py); relatório em [`hsl-v2-f01b-report-2026-12.md`](../research/hsl-v2-f01b-report-2026-12.md) |
| Estado | Protocolo experimental. Sem revisão criptográfica externa. Análise simbólica com ProVerif (seção 13). |
| Relação com a v1 | A [v1](hsl-auth-v1-spec.md) (PSK-HMAC) permanece inalterada, como registro. A v2 é um protocolo distinto, com outro identificador e outra versão no fio. |

As palavras **DEVE**, **NÃO DEVE** e **PODE** têm sentido normativo, no estilo da RFC 2119.

---

## 1. Objetivo e escopo

O HSL Auth v2 é um protocolo de **autenticação mútua** em três mensagens entre dois nós, em que cada nó prova sua identidade com uma assinatura **ML-DSA-65** (FIPS 204) sobre o transcript da execução. Cada nó possui o próprio par de chaves; as chaves públicas dos pares são obtidas fora de banda.

O protocolo mantém o formato geral e as proteções da v1: rótulos distintos por direção, janela de tempo, registro contra repetição, estado pendente consumido só depois de todas as verificações e trava interna.

**O protocolo não estabelece chave de sessão.** Não há KEM nem troca de chaves. O valor `session_id` é um identificador público de correlação: qualquer observador das três mensagens consegue calculá-lo. NÃO DEVE ser usado como chave.

**Papel do contexto harmônico.** `f0`, `base` e a fase harmônica (`slot`) continuam sendo parâmetros públicos de contexto e identificação. Entram no transcript assinado, mas não são segredos e não contribuem para a segurança. **A autenticação da v2 deriva exclusivamente das assinaturas ML-DSA-65 e da autenticidade das chaves públicas registradas.**

**Uso do provedor PQC.** Assinatura e verificação passam por `PQCProvider.sign_transcript` e `PQCProvider.verify_transcript`, e a mensagem assinada é construída com `canonical_transcript` (seção 6.4). A implementação não chama a liboqs diretamente.

---

## 2. Notação e primitivas

| Símbolo | Significado |
|---|---|
| `‖` | Concatenação de sequências de bytes |
| `lp(x)` | `u32_be(len(x)) ‖ x` (mesma função `lp` do provedor) |
| `u8`, `u16_be`, `u64_be` | Inteiros sem sinal de 1, 2 e 8 bytes; `_be` = big-endian |
| `f64_be(x)` | IEEE 754 de 64 bits, big-endian |
| `H(x)` | SHA-256 |
| `Sign(sk, m)`, `Verify(pk, m, σ)` | ML-DSA-65 (FIPS 204) via `PQCProvider`, backend liboqs |
| `CT(...)` | `pqc_provider.canonical_transcript` (layout congelado G3, seção 6.4) |
| `Rand(n)` | `n` bytes de gerador criptograficamente seguro (`secrets`) |
| `slot(id)` | `int_be(H(utf8(id))) mod base` |
| `pk_X`, `sk_X` | Chave pública e privada ML-DSA-65 do nó `X` |
| `fp(pk)` | `H(pk)`, impressão digital de 32 bytes |
| `W` | Janela temporal em segundos (padrão: 60) |

**Constantes**

| Nome | Valor |
|---|---|
| `PROTOCOL_ID` | `"HSL-v2"` |
| `VERSION` | `2` |
| `MSG_CHALLENGE`, `MSG_RESPONSE`, `MSG_VERIFY` | `1`, `2`, `3` |
| `ALG_ML_DSA_65` | `1` (único código aceito) |
| `PV` | `"hsl-auth-v2"` (campo `protocol_version` de `CT`) |
| `L_RESP`, `L_VER`, `L_SESS` | `"HSL-v2/response"`, `"HSL-v2/verify"`, `"HSL-v2/session"` |
| `NONCE_LEN` | 32 bytes |
| `PK_LEN`, `SIG_LEN` | 1952 e 3309 bytes (tamanhos FIPS 204 do registro do provedor) |
| `SESSION_ID_LEN` | 16 bytes |
| Identificador de nó | 1 a 255 bytes em UTF-8 |

---

## 3. Participantes e papéis

- **Iniciador (A):** envia as mensagens 1 e 3; assina a mensagem 3.
- **Respondente (B):** envia a mensagem 2; assina a mensagem 2.

Um nó PODE atuar nos dois papéis em execuções distintas, com o mesmo par de chaves: a separação entre os papéis é feita pelos rótulos (seção 6.4).

---

## 4. Premissas de implantação (normativas)

| ID | Premissa |
|---|---|
| A1 | **Distribuição fora de banda.** Cada nó recebe, por canal autêntico e fora do protocolo, o mapeamento `id → pk` dos pares com que pode se comunicar (`peer_keys`). É o análogo da distribuição da PSK na v1, agora para dados públicos: exige autenticidade, não sigilo. Revogação e rotação estão fora do escopo. |
| A2 | `sk_X` é gerada pelo backend (RNG da liboqs/SO) e nunca sai do nó `X`. |
| A3 | Identificadores de nó são únicos no domínio de implantação. |
| A4 | Relógios sincronizados com erro inferior a `W` e monotônicos durante a vida da instância (como na v1). |
| A5 | `Rand` produz valores imprevisíveis e não repetidos. |
| A6 | A implementação ML-DSA-65 da liboqs 0.16.0 é correta. Esta especificação não valida a biblioteca. |

Diferente da v1, o registro de pares é **obrigatório**: um nó sem chave registrada é rejeitado, pois sem `pk` não há verificação.

---

## 5. Diagrama de sequência

```mermaid
sequenceDiagram
    participant A as Iniciador A
    participant B as Respondente B
    Note over A: nA ← Rand(32), tA ← agora<br/>pendente[nA] = (desafio, B)
    A->>B: 1. Challenge(algA, idA, slotA, nA, tA)
    Note over B: verifica algA, par registrado, slotA,<br/>|agora − tA| ≤ W, (idA, H(M1)) não visto<br/>nB ← Rand(32), T ← transcript(...)<br/>σB ← Sign(skB, CT(L_RESP, T))
    B->>A: 2. Response(algB, idB, slotB, nA, nB, σB)
    Note over A: localiza pendente[nA], confere idB esperado,<br/>algB, slotB e |σB|<br/>Verify(pkB, CT(L_RESP, T), σB)<br/>σA ← Sign(skA, CT(L_VER, T ‖ lp(σB)))<br/>A aceita
    A->>B: 3. Verify(nB, σA)
    Note over B: localiza pendente[nB]<br/>Verify(pkA, CT(L_VER, T ‖ lp(σB)), σA)<br/>B aceita
```

---

## 6. Sintaxe

### 6.1 Formato das mensagens

Todas as mensagens começam com `u8(VERSION=2) ‖ u8(tipo)`.

**Mensagem 1 — Challenge (A → B)**

| Campo | Codificação | Bytes |
|---|---|---|
| versão, tipo | `u8` = 2, `u8` = 1 | 2 |
| `algA` | `u8` = 1 | 1 |
| `len(idA)`, `idA` | `u8`, UTF-8 | 2–256 |
| `slotA` | `u16_be` | 2 |
| `nA` | bytes | 32 |
| `tA` | `u64_be`, segundos Unix | 8 |

**Mensagem 2 — Response (B → A)**

| Campo | Codificação | Bytes |
|---|---|---|
| versão, tipo | `u8` = 2, `u8` = 2 | 2 |
| `algB` | `u8` = 1 | 1 |
| `len(idB)`, `idB` | `u8`, UTF-8 | 2–256 |
| `slotB` | `u16_be` | 2 |
| `nA`, `nB` | bytes | 32 + 32 |
| `σB` | bytes | 3309 |

**Mensagem 3 — Verify (A → B)**

| Campo | Codificação | Bytes |
|---|---|---|
| versão, tipo | `u8` = 2, `u8` = 3 | 2 |
| `nB` | bytes | 32 |
| `σA` | bytes | 3309 |

Tamanho medido na implementação de referência, com identificadores de 13 e 11 bytes: **59 + 3390 + 3343 = 6792 bytes**. As chaves públicas (1952 bytes cada) não trafegam no protocolo (A1).

O código de algoritmo ocupa 1 byte e fica nas mensagens 1 e 2, porque cada uma anuncia o algoritmo de quem vai assinar (A assina a mensagem 3, B assina a mensagem 2). Os dois códigos entram no transcript. Não há negociação: qualquer código diferente de `1` é rejeitado.

### 6.2 Regras de decodificação

Um receptor DEVE rejeitar a mensagem quando:
- a versão for diferente de 2 (mensagens da v1 são rejeitadas) ou o tipo não for o esperado;
- o código de algoritmo for diferente de `ALG_ML_DSA_65`;
- faltarem ou sobrarem bytes; em particular, uma assinatura de tamanho diferente de 3309 bytes (por exemplo, SLH-DSA-SHA2-128s, com 7856 bytes) não é decodificável;
- o identificador tiver comprimento 0 ou não for UTF-8 válido.

Nenhuma mensagem contém indicador de "autenticado".

### 6.3 Transcript

```
T = lp("HSL-v2") ‖ lp(f64_be(f0)) ‖ lp(u16_be(base))
  ‖ lp(utf8(idA)) ‖ lp(u8(algA)) ‖ lp(fp(pkA)) ‖ lp(u16_be(slotA)) ‖ lp(nA) ‖ lp(u64_be(tA))
  ‖ lp(utf8(idB)) ‖ lp(u8(algB)) ‖ lp(fp(pkB)) ‖ lp(u16_be(slotB)) ‖ lp(nB)
```

Cada nó calcula `fp(pkA)` e `fp(pkB)` localmente: a própria chave e a chave do par registrada (A1). Incluir as impressões digitais vincula a assinatura ao par de chaves que cada lado acredita estar em uso. Se os registros divergirem (chave trocada ou substituída), os transcripts divergem e a primeira verificação já falha. Isso foi observado nos testes `test_*_wrong_key_*`.

Todos os campos são prefixados pelo comprimento, então a codificação é injetiva.

### 6.4 Mensagens assinadas e valores derivados

A mensagem efetivamente assinada é o transcript canônico do provedor (`canonical_transcript`, layout G3 congelado no PR #5), preenchido assim:

| Campo G3 | Valor na v2 |
|---|---|
| `domain_separator` | `"hubstry-hsl/v1"` (constante do provedor, inalterada) |
| `protocol_version` | `"hsl-auth-v2"` |
| `kem_algorithm_id` | `""` (a v2 não usa KEM) |
| `sig_algorithm_id` | `"ML-DSA-65"` |
| `kdf_algorithm_id` | `""` (a v2 não usa KDF) |
| `hale_context_label` | rótulo de direção (`L_RESP`, `L_VER` ou `L_SESS`) |
| `kem_public_key`, `kem_ciphertext` | `""` |
| `nonce` | corpo HSL (`T`, ou `T ‖ lp(σB)`) |

Indicado por `CT(rótulo, corpo)`:

```
σB  = Sign(skB, CT(L_RESP, T))
U   = T ‖ lp(σB)
σA  = Sign(skA, CT(L_VER, U))
sid = H(CT(L_SESS, lp(T) ‖ lp(σB) ‖ lp(σA)))[0 .. 16)
```

O campo `nonce` do layout G3 carrega o corpo HSL inteiro, que contém os dois nonces e todo o contexto. É um uso do layout congelado sem alterá-lo. O rótulo entra como campo prefixado pelo comprimento e precede o corpo, de modo que uma assinatura feita sob um rótulo não verifica sob outro (teste `test_signature_under_one_label_fails_under_the_other`). O valor `"hsl-auth-v2"` em `protocol_version` separa essas assinaturas de qualquer outro uso do mesmo tipo de chave com o provedor.

A assinatura do iniciador cobre `σB`. Assim, a mensagem 3 só é válida para aquela resposta específica, e B obtém confirmação de que A viu exatamente a assinatura que ele produziu.

**Item 3 da revisão do PR #5.** A v2 não chama `derive_session_key()`. A recomendação de aplicá-la só a um transcript canônico e versionado continua valendo para uma futura versão com KEM.

---

## 7. Semântica

### 7.1 Estado de cada nó

| Estrutura | Conteúdo | Validade |
|---|---|---|
| `peer_keys[id]` | `pk` ML-DSA-65 (1952 bytes) | Fixado na criação do motor |
| `pend_I[nA]` | `(desafio, par esperado, criação)` | `W` segundos |
| `pend_R[nB]` | `(T, σB, criação, idA)` | `W` segundos |
| `seen[(idA, H(M1))]` | expiração `tA + W` | Chave sobre a mensagem 1 inteira (`H` = SHA-256 da codificação), não só sobre `nA` (revisão R-01) |

As operações públicas (`initiate`, `respond`, `finish`, `complete`) são serializadas por uma trava reentrante. O estado pendente só é removido depois que a mensagem passa por todas as verificações (H-1): uma resposta ou um *verify* inválido não cancela a execução legítima. A H-1 vale para as mensagens autenticadas (2 e 3). A mensagem 1 não é autenticada; para ela, a proteção equivalente vem de duas regras: o registro `seen` é indexado pela mensagem 1 inteira, de modo que uma cópia adulterada que reaproveite `nA` não faz o desafio legítimo ser classificado como replay (R-01), e a entrada só é gravada depois que a resposta foi assinada com sucesso (R-02). A distinção de chaves do registro preserva R-01, mesmo quando a variante ocupa uma quota que impede nova admissão.

### 7.2 Máquina de estados por execução

Igual à v1: iniciador `INICIAL → AGUARDA_RESPOSTA → ACEITO | REJEITADO`; respondente `INICIAL → AGUARDA_VERIFY → ACEITO | REJEITADO`.

### 7.3 Verificação de par

Ao processar uma mensagem com identificador `id`, fase `s` e código `alg`, o nó DEVE rejeitar quando:
1. `id` for o próprio identificador (reflexão);
2. `alg ≠ ALG_ML_DSA_65`;
3. `id` não tiver chave em `peer_keys`;
4. `s ≠ slot(id)`.

Na criação do motor, DEVE rejeitar: provedor cujo algoritmo de assinatura não seja ML-DSA-65 (por exemplo, `PQCProvider(sig="SLH-DSA-SHA2-128s")`), chaves com tamanho diferente de 1952 bytes (pública) ou 4032 bytes (privada), e o próprio identificador em `peer_keys`.

### 7.4 Política de capacidade

Cada instância aplica os limites abaixo depois de expirar o estado aplicável. Os valores são configuráveis por `HSLAuthV2Config(capacity=HSLAuthV2Capacity(...))`. Os argumentos preexistentes de configuração mantêm sua ordem e significado.

| Estrutura | Global | Por identidade | Identidade usada |
|---|---:|---:|---|
| `pend_I` | 128 | 16 | Par esperado pelo iniciador |
| `pend_R` | 128 | 16 | Identidade declarada em M1 |
| `seen` | 512 | 64 | Identidade declarada em M1 |

Os limites devem ser inteiros positivos, com exclusão de booleanos. Cada limite por identidade deve ser menor ou igual ao global correspondente. Os limites de `seen` devem ser pelo menos os respectivos limites de `pend_R`. Essa relação é uma escolha de dimensionamento. A validade de cada estrutura segue sua própria regra temporal.

Os padrões são parâmetros experimentais. Permitem 16 pendências por identidade ativa e 128 por motor, e reservam quatro registros antirreplay por vaga de pendência para acomodar conclusões que mantêm `seen`. Com `W = 60 s`, a retenção máxima de `2W` dá aproximadamente **4,27 admissões de M1/s** globais (512/120) e **0,53/s** por identidade (64/120). Com retenção próxima de `W`, as estimativas são **8,53/s** globais e **1,07/s** por identidade. As estimativas supõem carga sustentada. Poucas identidades ativas podem atingir seus limites com o motor ainda abaixo do limite global. Pendências longas também reduzem a capacidade disponível. Em regime estável, seu número cresce aproximadamente com a taxa de admissões vezes a duração média de uma pendência. As estimativas tratam de admissões de M1. Conclusões de handshake dependem da entrega e validação de M2/M3, e a taxa instantânea depende do processamento e da ocupação naquele momento.

A admissão rejeitada por capacidade levanta `HSLCapacityError`, subclasse de `HSLAuthError`, com a estrutura e o escopo (`global` ou `per identity`). Em `respond()`, a prioridade é validação de M1, janela temporal, replay, capacidade de `pend_R` e capacidade de `seen`. Em cada estrutura, o limite global tem prioridade. Uma M1 fora da janela é rejeitada por timestamp. M2 e M3 com pendência expirada são rejeitadas por ausência de pendência. Mensagens inválidas e replays mantêm seus motivos locais. A mensagem de rede permanece no formato da seção 6.

`finish()` e `complete()` podem consumir pendências legítimas ainda válidas sob saturação. Rejeições por capacidade não removem entradas válidas, não inserem estado parcial e, em `respond()`, ocorrem antes de assinar. A verificação, assinatura e inserção permanecem serializadas pela mesma trava. A identidade declarada passa a ser autenticada pelo respondente somente em `complete()`.

`occupancy()` retorna uma fotografia imutável das três contagens físicas e dos limites, sob a trava. A leitura não chama o relógio nem expira entradas. Por isso pode incluir entradas logicamente expiradas que ainda aguardam a próxima operação do motor. A fotografia contém somente contagens e configuração de capacidade.

---

## 8. Pseudocódigo

```
INITIATE(idB):
  exige idB ≠ me e idB ∈ peer_keys
  expira estado
  exige capacidade global e por idB em pend_I
  nA ← Rand(32); tA ← agora
  pend_I[nA] ← (desafio, idB, agora)
  devolve Challenge(1, me, slot(me), nA, tA)

RESPOND(c):
  expira estado
  check_peer(c.idA, c.slotA, c.algA); pkA ← peer_keys[c.idA]
  exige |agora − c.tA| ≤ W e (c.idA, H(c)) ∉ seen
  exige capacidade global e por c.idA em pend_R e seen
  nB ← Rand(32); T ← transcript(c, me, 1, slot(me), nB, pkA, pk_me)
  σB ← Sign(sk_me, CT(L_RESP, T))
  seen[(c.idA, H(c))] ← c.tA + W          # só depois da assinatura (R-02)
  pend_R[nB] ← (T, σB, agora, c.idA)
  devolve Response(1, me, slot(me), c.nA, nB, σB)

FINISH(r):
  expira estado
  (c, esperado, _) ← pend_I[r.nA]            # sem remover
  exige r.idB = esperado; check_peer(r.idB, r.slotB, r.algB); pkB ← peer_keys[r.idB]
  exige |r.σB| = 3309
  T ← transcript(c, r.idB, r.algB, r.slotB, r.nB, pk_me, pkB)
  exige Verify(pkB, CT(L_RESP, T), r.σB)
  σA ← Sign(sk_me, CT(L_VER, T ‖ lp(r.σB)))
  remove pend_I[r.nA]
  devolve Verify(r.nB, σA), sessão(idB, sid)

COMPLETE(v):
  expira estado
  (T, σB, _, idA) ← pend_R[v.nB]             # sem remover
  exige Verify(peer_keys[idA], CT(L_VER, T ‖ lp(σB)), v.σA)
  remove pend_R[v.nB]
  devolve sessão(idA, sid)
```

Falhas do backend durante a verificação (exceções da liboqs) são tratadas como verificação negativa.

---

## 9. Modelo de ameaça

### 9.1 Atacante

Controla a rede (modelo Dolev-Yao): lê, bloqueia, reordena, repete, altera e injeta mensagens. PODE possuir pares de chaves ML-DSA-65 próprios e operar nós com identificadores próprios, inclusive registrados por nós honestos. Não conhece `sk` de nós honestos e não consegue alterar o `peer_keys` de um nó honesto (A1).

### 9.2 Propriedades pretendidas

Sob A1–A6 e supondo ML-DSA-65 resistente a falsificação (EUF-CMA):

| ID | Propriedade |
|---|---|
| P1 | Se A aceita com par B, então B produziu `σB` sobre o mesmo `T`, com as mesmas identidades, nonces, contexto e chaves. |
| P2 | Se B aceita com par A, então A produziu `σA` sobre `T ‖ lp(σB)`, com o mesmo `T` e a mesma `σB`. |
| P3 | Uma assinatura produzida numa direção (ou num papel) não é aceita na outra. |
| P4 | Uma mensagem 2 ou 3 repetida não leva a uma segunda aceitação; um desafio idêntico repetido dentro da janela é rejeitado. Uma variante bem formada da mensagem 1 tem chave antirreplay distinta do desafio legítimo. Se for admitida, a resposta da variante é assinada sobre outro transcrito e A a rejeita. Tanto a variante quanto um desafio legítimo subsequente podem ser rejeitados por saturação. |

As propriedades são exercitadas nas regressões da seção 11. A seção 13 registra o alcance dos resultados simbólicos e as consultas inconclusivas.

**Momento de aceitação.** A aceita B ao concluir `finish`, antes de B receber a mensagem 3; A não recebe confirmação de que B concluiu. B aceita A apenas em `complete`. Essa assimetria é própria do handshake de três mensagens e deve constar de qualquer modelo formal.

**Hipótese sobre a assinatura.** P2 exige que B aceite apenas a assinatura `σA` que cobre a `σB` exata que B enviou. Isso é garantido pela construção, porque `σB` faz parte da mensagem assinada por A. Já a afirmação de que um atacante não consegue produzir outra `σB'` válida para o mesmo `T` (não maleabilidade) exige resistência forte a falsificação (SUF-CMA), e não só EUF-CMA. O ML-DSA é projetado para SUF-CMA; esta especificação registra essa dependência sem demonstrá-la.

### 9.3 Ameaças conhecidas e limites

- **Comprometimento de `sk`:** quem obtém `sk_X` personifica `X` diante de todos os pares até a troca do registro. Não há revogação.
- **Sem sigilo futuro e sem chave de sessão:** nada é cifrado e nenhum segredo é estabelecido.
- **Custo assimétrico e disponibilidade.** B assina cada M1 admitida antes de autenticar A. As pendências valem até criação mais `W`. Cada registro `seen` vale até `tA + W` e pode ter duração lógica de até `2W`: o primeiro instante permitido de admissão é `tA − W`. A próxima operação que executar a expiração remove as entradas vencidas. As quotas também limitam sessões legítimas. Uma identidade declarada pode consumir a quota atribuída a um par registrado sem autenticar-se como esse par. Permanecem possíveis saturação global, esgotamento da quota declarada, sobrecarga de processamento, contenção da trava e consumo no transporte ou em recursos externos ao motor.
- **`session_id` público:** derivado de dados que trafegam em claro.
- **Estado volátil:** como na v1, o registro contra repetição não sobrevive a reinício.
- **Canais laterais:** a variação de tempo da assinatura ML-DSA-65 (amostragem por rejeição) e o comportamento da liboqs em tempo constante não foram analisados.

---

## 10. Decisão: a v2 substitui o HMAC com PSK

A v2 **não** mantém o HMAC com PSK. A autenticação é feita só pelas assinaturas.

**Motivos:**

1. **Objetivo do F-01b.** O achado pede autenticação por ML-DSA-65. Se a v2 combinasse PSK e assinatura, a v1 continuaria em operação dentro dela e o efeito das assinaturas ficaria misturado ao do HMAC, tanto nos testes quanto na medição.
2. **Eliminar o segredo compartilhado.** A principal limitação operacional da v1 é a PSK por par (premissas A1–A2 e achado H-2 da v1): cada par precisa de um segredo distribuído por canal sigiloso, e quem conhece a PSK pode se passar por qualquer um dos dois lados. Com assinaturas, cada nó guarda só a própria `sk` e precisa apenas de canais **autênticos** para as chaves públicas. Manter a PSK manteria também a necessidade de distribuição sigilosa.
3. **Separação de papéis.** Com PSK, os dois lados usam a mesma chave e só os rótulos separam as direções. Com assinaturas, cada direção usa uma chave diferente, além do rótulo.

**O que se perde:** a defesa em profundidade, ou seja, a exigência de quebrar os dois mecanismos ao mesmo tempo para personificar alguém. Um modo híbrido (assinatura **e** HMAC, ambos obrigatórios) é um próximo passo possível. Pela medição da v1, ele acrescentaria 32 bytes por mensagem autenticada e poucos microssegundos, mas voltaria a exigir distribuição sigilosa da PSK. Não foi especificado nem medido aqui.

---

## 11. Correspondência entre especificação e testes

| Requisito | Testes |
|---|---|
| Handshake válido, `sid` igual e único | `test_valid_handshake_succeeds_and_sessions_match`, `test_sessions_are_unique_per_handshake`, `test_signatures_verify_through_provider` |
| Tamanhos (6.1) | `test_message_sizes` |
| Assinatura adulterada | `test_tampered_response_signature_is_rejected`, `test_tampered_verify_signature_is_rejected` |
| Chave pública trocada ou personificação | `test_initiator_with_wrong_key_for_responder_rejects`, `test_responder_with_wrong_key_for_initiator_rejects`, `test_impersonated_responder_with_own_key_is_rejected`, `test_impersonated_initiator_with_own_key_is_rejected`, `test_unregistered_peer_is_rejected` |
| Transcript alterado em cada campo (6.3) | `test_signature_breaks_when_any_transcript_field_changes` (14 campos × 2 rótulos), `test_tampered_challenge_in_transit_is_rejected`, `test_tampered_response_in_transit_is_rejected`, `test_tampered_verify_in_transit_is_rejected`, `test_timestamp_tampering_is_caught_by_signature`, `test_initiator_id_substitution_is_caught_by_signature`, `test_wrong_context_f0_is_rejected` |
| Repetição (P4) | `test_r01_tampered_challenge_does_not_block_legitimate_one`, `test_r02_signing_failure_does_not_record_challenge`, `test_replayed_challenge_is_rejected`, `test_replayed_response_is_rejected`, `test_replayed_verify_is_rejected`, `test_old_verify_cannot_complete_a_new_session`, `test_stale_challenge_is_rejected`, `test_expired_pending_states_are_rejected` |
| Fora de ordem | `test_verify_before_response_is_rejected`, `test_response_without_challenge_is_rejected`, `test_wrong_message_type_is_rejected`, `test_v1_messages_are_rejected_by_v2` |
| Troca de direção (P3) | `test_directional_labels_are_distinct`, `test_response_signature_cannot_be_used_as_verify`, `test_signature_under_one_label_fails_under_the_other`, `test_role_swap_signature_is_rejected`, `test_reflection_of_own_challenge_is_rejected`, `test_response_from_unexpected_peer_is_rejected` |
| Só ML-DSA-65 | `test_engine_refuses_provider_with_other_signature_algorithm`, `test_other_algorithm_codes_are_refused_on_the_wire`, `test_non_ml_dsa_65_keys_are_refused`, `test_signature_of_other_length_is_refused` |
| Quotas, admissão antes da assinatura, retenção e fotografia de estado | `test_hsl_auth_v2_m4.py`: validação dos seis limites, rejeição antes de assinar, recuperação após falha e expiração, concorrência e sessões pendentes sob saturação |
| H-1, trava, enquadramento, higiene | `test_h1_invalid_response_does_not_cancel_pending_challenge`, `test_h1_invalid_verify_does_not_cancel_pending_session`, `test_concurrent_finish_completes_exactly_once`, `test_truncated_and_trailing_bytes_are_rejected`, `test_no_secret_material_in_repr`, `test_engine_rejects_self_in_peer_keys` |

---

## 12. Não reivindicado

- Segurança da v2 em sentido geral, resistência quântica do protocolo, nível de segurança NIST do protocolo (a categoria 3 é do algoritmo ML-DSA-65, não do handshake) ou equivalência com TLS 1.3.
- Prova computacional do protocolo ou verificação mecanizada do código Python. O alcance do modelo simbólico está na seção 13.
- Validação da liboqs ou do `liboqs-python`.
- Adequação a IoT, telecomunicações ou qualquer ambiente-alvo; em particular, **a meta histórica de ~200 bytes não é atingível com ML-DSA-65** (uma única assinatura tem 3309 bytes; ver relatório).
- Desempenho fora da máquina em que foi medido.
- Estabelecimento de chave, sigilo futuro, revogação ou rotação de chaves.

---

## 13. Verificação formal

Esta seção registra a análise simbólica posterior ao estado inicial descrito nesta especificação.

### 13.1 Modelo e correspondência

SHA-256 de `hsl/hsl_auth_v2.py` = `80c41a7b477a8ca293917e8aa42991525218d535cd5cd2911c4edc4c137d51aa`

O [modelo ProVerif](../../formal/proverif/hsl_auth_v2.pv) usa um atacante Dolev-Yao, dois nós honestos que podem executar ambos os papéis em sessões concorrentes sem limite e um nó registrado sob controle do atacante com chave própria. O registro local de chaves públicas é inicializado fora de banda e permanece fixo. Cada nó honesto conserva sua chave privada.

As tuplas representam as codificações injetivas das mensagens, de `T` e do layout G3. O modelo inclui os rótulos distintos e as impressões digitais das duas chaves públicas. A assinatura de A vincula `T` à assinatura exata de B. A aceita depois de verificar a mensagem 2 e produzir sua assinatura. B aceita só depois de verificar a mensagem 3.

| Mecanismo | Representação e hipótese |
|---|---|
| ML-DSA-65 | Construtor simbólico com aleatoriedade nova em cada assinatura. A verificação só reconhece uma assinatura do corpo exato sob a chave correspondente. O atacante pode assinar com suas próprias chaves e reutilizar assinaturas observadas. A abstração exclui falsificação e maleabilidade de assinaturas honestas. |
| SHA-256 e contexto | Impressões digitais e hash da mensagem 1 são termos sem colisões, com domínios de entrada distintos. `f0` e `base` são constantes públicas comuns. O modelo verifica a fase por identidade por meio de uma função simbólica. |
| Estado pendente | Cada sessão aceita uma vez com seu próprio nonce fresco. Uma entrada inválida pode encerrar o processo daquela sessão no modelo. Para as consultas de aceitação, o atacante pode omitir essa entrada e entregar diretamente a mensagem que passaria nas verificações. A sobrevivência do estado a entradas inválidas (H-1) e a disponibilidade ficam fora da análise. |
| Registro de repetição | Uma tabela por nó usa a chave `(idA, H(M1))`, com `M1` inteira, incluindo versão, tipo, algoritmo e timestamp. Um token privado serializa a consulta e a inserção, que ocorre depois da assinatura. Cada execução representa uma instância sem expiração, com mensagens consideradas dentro da janela. |
| Relógio e tempo de vida | O timestamp é um campo público assinado, com valor fresco para cada desafio honesto. A janela temporal, sua aritmética, expiração, reinícios e falhas do backend ficam fora do modelo. |

Também ficam fora do escopo o parser de bytes, o `session_id`, configurações divergentes, rotação, revogação, comprometimento de chaves honestas, canais laterais, negação de serviço e a correção do Python e da liboqs. A análise simbólica independe de uma prova computacional de segurança de ML-DSA-65 ou do protocolo.

### 13.2 Consultas e execução

O [relatório](../research/hsl-v2-proverif-2026-12.md) registra os resultados, a extensão de P4 coberta e os traços encontrados. O [controle negativo](../../formal/proverif/control_v2_no_verify.pv) omite a verificação da mensagem 3 para testar a detecção de falhas de P2.

O job [`proverif (HSL Auth v2)`](../../.github/workflows/formal.yml) confere o SHA-256 da implementação registrado acima, instala o ProVerif 2.05 com a mesma verificação do pacote-fonte da v1 e compara as linhas `RESULT` com os [gabaritos versionados](../../formal/proverif/expected/). A saída integral fica no artefato `proverif-v2-results`.

No modelo principal, o ProVerif provou P1 e P2 nos dois sentidos, os testes de reflexão de P3 e a aceitação única de M2 e M3 em P4. A consulta de P4 sobre o registro de um desafio idêntico ficou inconclusiva. O controle produziu traços para P2 e para a aceitação de uma assinatura de M2 como M3.

### 13.3 Correspondência após a política de capacidade (M4)

Na projeção sobre mensagens, assinaturas, aceitações e estado válido, os novos ramos de capacidade rejeitam antes de gerar novo nonce, assinar ou inserir estado. As verificações criptográficas, o formato binário, o transcrito, os limiares de expiração e os pontos de consumo foram preservados. A rejeição pode executar a expiração preexistente, que remove apenas entradas vencidas. Sob relógio monotônico e configuração fixa, omitir esse passo de uma execução anterior preserva o estado válido no próximo passo relevante. A mesma trava serializa cada operação. A fotografia de ocupação é uma leitura sem efeitos de protocolo.

O modelo existente abstrai as quotas e permanece adequado para as propriedades de segurança analisadas, com as abstrações da seção 13.1. O argumento é de inclusão de traços por inspeção, sem verificação mecanizada do Python. Ele não estabelece progresso, disponibilidade ou preservação de alcançabilidade, e a consulta de unicidade de registro de M1 permanece inconclusiva. A análise e os hashes das revisões estão no [relatório M4](../research/hsl-v2-m4-state-exhaustion-hardening-2026-12.md).
