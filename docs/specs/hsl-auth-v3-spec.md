# Especificação — HSL Auth v3 (ML-KEM-768 + X25519, ML-DSA-65)

| Item | Valor |
|---|---|
| Documento | Especificação técnica do protocolo HSL Auth v3: autenticação mútua com estabelecimento de chave |
| Versão do documento | 0.1 (rascunho para revisão) |
| Implementação de referência | [`hsl/hsl_auth_v3.py`](../../hsl/hsl_auth_v3.py) |
| Testes | [`tests/pqc/test_hsl_auth_v3.py`](../../tests/pqc/test_hsl_auth_v3.py) (backend liboqs e pacote `cryptography` obrigatórios com `HUBSTRY_REQUIRE_PQC=1`) |
| Estado | Protocolo experimental. Sem verificação formal e sem revisão criptográfica externa. |
| Relação com a v1 e a v2 | A [v1](hsl-auth-v1-spec.md) e a [v2](hsl-auth-v2-spec.md) permanecem inalteradas, como registro. A v2 autentica e não cria chave; a v3 faz os dois. A v3 é um protocolo distinto, com outro identificador, outra versão no fio e outros rótulos. |

As palavras **DEVE**, **NÃO DEVE** e **PODE** têm sentido normativo, no estilo da RFC 2119.

---

## 1. Objetivo e escopo

O HSL Auth v3 é um protocolo em três mensagens entre dois nós. Cada nó prova sua identidade com uma assinatura **ML-DSA-65** (FIPS 204) sobre o transcript da execução, e os dois derivam duas chaves de sessão de 32 bytes, uma por direção: `k_i2r` (iniciador para respondente) e `k_r2i` (respondente para iniciador).

O segredo vem da combinação de **ML-KEM-768** (FIPS 203) com **X25519** (RFC 7748). Os dois pares de chaves de estabelecimento são gerados de novo a cada sessão. As chaves ML-DSA-65 são de longa duração e servem só para assinar; suas chaves públicas são obtidas fora de banda, como na v2.

**Papel do contexto harmônico.** `f0`, `base` e a fase harmônica (`slot`) são parâmetros públicos de contexto. Entram no transcript assinado e, como rótulo, no campo `info` do KDF. Não são segredos, não entram no material de chave e não contribuem para a segurança.

**Uso do provedor PQC.** Geração do par ML-KEM, encapsulamento e decapsulamento passam por `PQCProvider.generate_kem_keypair`, `encapsulate` e `decapsulate`. Assinatura e verificação passam por `sign_transcript` e `verify_transcript`. A derivação passa por `derive_session_key`. A implementação não chama o adaptador da liboqs. A X25519 não existe no provedor e vem do pacote `cryptography` (seção 12).

---

## 2. Notação e primitivas

| Símbolo | Significado |
|---|---|
| `‖` | Concatenação de sequências de bytes |
| `lp(x)` | `u32_be(len(x)) ‖ x` (mesma função `lp` do provedor) |
| `u8`, `u16_be`, `u64_be` | Inteiros sem sinal de 1, 2 e 8 bytes; `_be` = big-endian |
| `f64_be(x)` | IEEE 754 de 64 bits, big-endian |
| `H(x)` | SHA-256 |
| `Sign(sk, m)`, `Verify(pk, m, σ)` | ML-DSA-65 via `PQCProvider` |
| `KeyGen()`, `Encaps(ek)`, `Decaps(dk, ct)` | ML-KEM-768 via `PQCProvider` |
| `X25519(k, u)` | RFC 7748, via pacote `cryptography` |
| `KDF(ikm, t, rótulo, hale)` | `PQCProvider.derive_session_key`: HKDF-SHA-256 com `salt = H(t)`, 32 bytes de saída |
| `CT(...)` | `pqc_provider.canonical_transcript` (layout congelado G3, seção 6.4) |
| `Rand(n)` | `n` bytes de gerador criptograficamente seguro (`secrets`) |
| `slot(id)` | `int_be(H(utf8(id))) mod base` |
| `pk_X`, `sk_X` | Chave pública e privada ML-DSA-65 do nó `X` |
| `fp(pk)` | `H(pk)`, impressão digital de 32 bytes |
| `W` | Janela temporal em segundos (padrão: 60) |

**Constantes**

| Nome | Valor |
|---|---|
| `PROTOCOL_ID` | `"HSL-v3"` |
| `VERSION` | `3` |
| `MSG_CHALLENGE`, `MSG_RESPONSE`, `MSG_VERIFY` | `1`, `2`, `3` |
| `ALG_ML_DSA_65` | `1` (único código de assinatura aceito) |
| `KEX_ML_KEM_768_X25519` | `1` (único código de estabelecimento de chave aceito) |
| `PV` | `"hsl-auth-v3"` (campo `protocol_version` de `CT`) |
| `L_RESP`, `L_VER`, `L_KEY` | `"HSL-v3/response"`, `"HSL-v3/verify"`, `"HSL-v3/key"` |
| `P_I2R`, `P_R2I` | `"HSL-v3/k_i2r"`, `"HSL-v3/k_r2i"` (rótulos de finalidade do KDF) |
| `KDF_ID` | `"HKDF-SHA-256"` (único KDF aceito) |
| Papéis (`role`) | `"initiator"`, `"responder"` |
| `NONCE_LEN` | 32 bytes |
| `PK_LEN`, `SIG_LEN` | 1952 e 3309 bytes (ML-DSA-65) |
| `EK_LEN`, `CT_LEN` | 1184 e 1088 bytes (ML-KEM-768) |
| `X_LEN` | 32 bytes (X25519) |
| Chaves de sessão, hash do transcript | 32 bytes cada |
| Identificador de nó | 1 a 255 bytes em UTF-8 |

---

## 3. Participantes e papéis

- **Iniciador (A):** envia as mensagens 1 e 3; gera o par ML-KEM-768 e um par X25519; assina a mensagem 3.
- **Respondente (B):** envia a mensagem 2; encapsula para a chave de A; gera um par X25519; assina a mensagem 2.

Um nó PODE atuar nos dois papéis em execuções distintas, com o mesmo par ML-DSA-65. O mesmo par PODE ser usado também na v2: os rótulos e o valor `PV` separam as assinaturas das duas versões (seção 6.4).

---

## 4. Premissas de implantação (normativas)

| ID | Premissa |
|---|---|
| A1 | **Distribuição fora de banda.** Cada nó recebe, por canal autêntico e fora do protocolo, o mapeamento `id → pk` dos pares (`peer_keys`). Revogação e rotação estão fora do escopo. |
| A2 | `sk_X` é gerada pelo backend e nunca sai do nó `X`. |
| A3 | Identificadores de nó são únicos no domínio de implantação. |
| A4 | Relógios sincronizados com erro inferior a `W` e monotônicos durante a vida da instância. |
| A5 | `Rand`, o RNG da liboqs e o RNG usado pelo pacote `cryptography` produzem valores imprevisíveis e não repetidos. |
| A6 | As implementações de ML-KEM-768 e ML-DSA-65 da liboqs 0.16.0 e a de X25519 do pacote `cryptography` 51.0.1 são corretas. Esta especificação não valida essas bibliotecas. |
| A7 | Os dois nós usam provedores com a mesma configuração. O motor recusa, na criação, um provedor cujo KDF não seja `KDF_ID` (seção 7.4). Se as configurações divergirem depois disso, ou no `protocol_version`, o handshake falha na verificação de assinatura (seção 6.3). |
| A8 | O ML-DSA-65 é fortemente infalsificável (SUF-CMA): sem a chave privada, não se obtém uma segunda assinatura válida para uma mensagem já assinada. A seção 10.1 explica por que a igualdade das chaves depende disso. Esta especificação registra a hipótese sem demonstrá-la. |

---

## 5. Diagrama de sequência

```mermaid
sequenceDiagram
    participant A as Iniciador A
    participant B as Respondente B
    Note over A: (ekA, dkA) ← KeyGen(), (xA, XA) ← X25519<br/>nA ← Rand(32), tA ← agora<br/>pendente[nA] = (desafio, B, dkA, xA)
    A->>B: 1. Challenge(algA, kexA, idA, slotA, nA, tA, ekA, XA)
    Note over B: valida M1, ekA e XA; janela; replay; capacidade<br/>(xB, XB) ← X25519, sX ← X25519(xB, XA)<br/>(ct, sK) ← Encaps(ekA)<br/>nB ← Rand(32), T ← transcript(...)<br/>σB ← Sign(skB, CT(L_RESP, T))<br/>pendente[nB] = (T, σB, sK ‖ sX, ...)
    B->>A: 2. Response(algB, kexB, idB, slotB, nA, nB, ct, XB, σB)
    Note over A: localiza pendente[nA], valida M2 e XB<br/>Verify(pkB, CT(L_RESP, T), σB)<br/>sK ← Decaps(dkA, ct), sX ← X25519(xA, XB)<br/>σA ← Sign(skA, CT(L_VER, T ‖ lp(σB)))<br/>deriva k_i2r, k_r2i — A libera as chaves
    A->>B: 3. Verify(nB, σA)
    Note over B: localiza pendente[nB]<br/>Verify(pkA, CT(L_VER, T ‖ lp(σB)), σA)<br/>deriva k_i2r, k_r2i — B libera as chaves
```

---

## 6. Sintaxe

### 6.1 Formato das mensagens

Todas as mensagens começam com `u8(VERSION=3) ‖ u8(tipo)`.

**Mensagem 1 — Challenge (A → B)**

| Campo | Codificação | Bytes |
|---|---|---|
| versão, tipo | `u8` = 3, `u8` = 1 | 2 |
| `algA`, `kexA` | `u8` = 1, `u8` = 1 | 2 |
| `len(idA)`, `idA` | `u8`, UTF-8 | 2–256 |
| `slotA` | `u16_be` | 2 |
| `nA` | bytes | 32 |
| `tA` | `u64_be`, segundos Unix | 8 |
| `ekA` | chave pública ML-KEM-768 | 1184 |
| `XA` | chave pública X25519 | 32 |

**Mensagem 2 — Response (B → A)**

| Campo | Codificação | Bytes |
|---|---|---|
| versão, tipo | `u8` = 3, `u8` = 2 | 2 |
| `algB`, `kexB` | `u8` = 1, `u8` = 1 | 2 |
| `len(idB)`, `idB` | `u8`, UTF-8 | 2–256 |
| `slotB` | `u16_be` | 2 |
| `nA`, `nB` | bytes | 32 + 32 |
| `ct` | ciphertext ML-KEM-768 | 1088 |
| `XB` | chave pública X25519 | 32 |
| `σB` | bytes | 3309 |

**Mensagem 3 — Verify (A → B)**

| Campo | Codificação | Bytes |
|---|---|---|
| versão, tipo | `u8` = 3, `u8` = 3 | 2 |
| `nB` | bytes | 32 |
| `σA` | bytes | 3309 |

Tamanho **medido** na implementação de referência, com identificadores de 13 e 11 bytes: **1276 + 4511 + 3343 = 9130 bytes** (teste `test_message_sizes_are_measured`). Na v2, com os mesmos identificadores, o total medido é 6792 bytes. As chaves públicas ML-DSA-65 não trafegam no protocolo (A1).

Não há negociação: qualquer código de algoritmo diferente de `1` é rejeitado.

### 6.2 Regras de decodificação

Um receptor DEVE rejeitar a mensagem quando:
- a versão for diferente de 3 (mensagens da v1 e da v2 são rejeitadas) ou o tipo não for o esperado;
- o código de assinatura ou o de estabelecimento de chave for diferente de `1`;
- faltarem ou sobrarem bytes;
- o identificador tiver comprimento 0 ou não for UTF-8 válido.

Nenhuma mensagem contém indicador de "autenticado".

### 6.3 Transcript

```
T = lp("HSL-v3") ‖ lp(utf8(pv_provedor)) ‖ lp(utf8(kdf_id))
  ‖ lp(f64_be(f0)) ‖ lp(u16_be(base))
  ‖ lp(utf8(idA)) ‖ lp(u8(algA)) ‖ lp(u8(kexA)) ‖ lp(fp(pkA)) ‖ lp(u16_be(slotA))
  ‖ lp(nA) ‖ lp(u64_be(tA)) ‖ lp(ekA) ‖ lp(XA)
  ‖ lp(utf8(idB)) ‖ lp(u8(algB)) ‖ lp(u8(kexB)) ‖ lp(fp(pkB)) ‖ lp(u16_be(slotB))
  ‖ lp(nB) ‖ lp(ct) ‖ lp(XB)
```

`T` contém todos os valores públicos da execução: os campos das mensagens 1 e 2, as duas chaves públicas de estabelecimento, o ciphertext, o contexto harmônico e as impressões digitais das duas chaves ML-DSA-65. Todos os campos são prefixados pelo comprimento, então a codificação é injetiva.

`pv_provedor` e `kdf_id` são os atributos `protocol_version` e `kdf` do `PQCProvider` de cada nó. São os valores que `derive_session_key` coloca no `info` do HKDF. Como estão assinados, dois nós com provedores configurados de forma diferente falham na verificação de assinatura e não derivam chaves. Sem isso, concluiriam o handshake com chaves diferentes, sem erro.

### 6.4 Mensagens assinadas

A mensagem assinada é o transcript canônico do provedor (`canonical_transcript`, layout G3), preenchido assim:

| Campo G3 | Valor na v3 |
|---|---|
| `domain_separator` | `"hubstry-hsl/v1"` (constante do provedor, inalterada) |
| `protocol_version` | `"hsl-auth-v3"` |
| `kem_algorithm_id` | `"ML-KEM-768"` |
| `sig_algorithm_id` | `"ML-DSA-65"` |
| `kdf_algorithm_id` | `kdf_id` do provedor (`"HKDF-SHA-256"`) |
| `hale_context_label` | rótulo (`L_RESP`, `L_VER` ou `L_KEY`) |
| `kem_public_key`, `kem_ciphertext` | `ekA` e `ct` da sessão (também presentes em `T`) |
| `nonce` | corpo HSL |

Indicado por `CT(rótulo, corpo)`:

```
σB = Sign(skB, CT(L_RESP, T))
σA = Sign(skA, CT(L_VER, T ‖ lp(σB)))
```

O valor `"hsl-auth-v3"` e os rótulos separam essas assinaturas das assinaturas da v2 feitas com a mesma chave (teste `test_v2_and_v3_signed_messages_are_domain_separated`).

### 6.5 Derivação das chaves

```
K     = CT(L_KEY, lp(T) ‖ lp(σB) ‖ lp(σA))
ikm   = sK ‖ sX                      # ML-KEM-768 primeiro, X25519 depois; 32 + 32 bytes
hale  = "HSL-v3/hale:" ‖ hex(f64_be(f0) ‖ u16_be(base) ‖ u16_be(slotA) ‖ u16_be(slotB))
k_i2r = KDF(ikm, K, P_I2R, hale)     # 32 bytes
k_r2i = KDF(ikm, K, P_R2I, hale)     # 32 bytes
th    = H(K)                         # 32 bytes, público
```

`K` é o transcript canônico da derivação final. `derive_session_key` usa `H(K)` como salt do HKDF, de modo que as chaves ficam vinculadas a todos os valores públicos e às duas assinaturas. `derive_session_key` só é chamada sobre `K`, nunca sobre bytes fornecidos por quem chama (item 3 da revisão do PR #5).

`hale` é um rótulo público.

**Resultado local (`Session`).** Cada lado recebe um objeto `Session`, que nunca é serializado e informa:

| Campo | Conteúdo |
|---|---|
| `role` | Papel deste lado na execução: `"initiator"` ou `"responder"` |
| `peer_id` | Identificador autenticado do outro lado (`idB` para o iniciador, `idA` para o respondente) |
| `k_i2r`, `k_r2i` | As duas chaves de 32 bytes, iguais nos dois lados |
| `transcript_hash` | `th`: valor público, igual nos dois lados. NÃO DEVE ser usado como chave |
| `tx_key`, `rx_key` | Propriedades somente leitura, derivadas de `role` |

`tx_key` é a chave com que este lado envia e `rx_key` a chave com que recebe:

| `role` | `tx_key` | `rx_key` |
|---|---|---|
| `"initiator"` | `k_i2r` | `k_r2i` |
| `"responder"` | `k_r2i` | `k_i2r` |

Assim, o `tx_key` de um lado é o `rx_key` do outro. As duas propriedades são visões das chaves já derivadas: não acrescentam chave, não alteram a derivação e não aparecem no fio. Um `role` diferente dos dois valores acima DEVE resultar em erro, nunca na escolha de uma chave por omissão.

---

## 7. Semântica

### 7.1 Estado de cada nó

| Estrutura | Conteúdo | Validade |
|---|---|---|
| `peer_keys[id]` | `pk` ML-DSA-65 | Fixado na criação do motor |
| `pend_I[nA]` | desafio, par esperado, criação, `dkA`, chave privada X25519 | `W` segundos |
| `pend_R[nB]` | `T`, `σB`, criação, `idA`, `ekA`, `ct`, `hale`, `sK ‖ sX` | `W` segundos |
| `seen[(idA, H(M1))]` | expiração `tA + W` | Chave sobre a mensagem 1 inteira |

As operações públicas (`initiate`, `respond`, `finish`, `complete`) são serializadas por uma trava reentrante. O estado pendente só é removido depois que a mensagem passa por todas as verificações. A política de capacidade é a da v2 (seção 7.4 da especificação da v2), com os mesmos padrões e a mesma ordem.

### 7.2 Regra de liberação das chaves

Um nó DEVE derivar e liberar `k_i2r` e `k_r2i` apenas depois de verificar a assinatura do outro:

- **A** verifica `σB` e só então usa `dkA` e a chave privada X25519, assina e deriva. Uma resposta com assinatura inválida não provoca decapsulamento nem derivação.
- **B** calcula `sK` e `sX` ao responder, mas só deriva as chaves em `complete`, depois de verificar `σA`.

### 7.3 Ordem das verificações em `respond`

1. validação da mensagem 1: par registrado, códigos, fase, e as duas chaves públicas (seção 8);
2. janela temporal;
3. repetição;
4. capacidade;
5. X25519, encapsulamento ML-KEM e assinatura;
6. gravação de `seen` e de `pend_R`.

Uma rejeição nos passos 1 a 4 ocorre antes de qualquer operação criptográfica. Uma falha no passo 5 não grava estado.

### 7.4 Verificação do provedor na criação do motor

Na criação, o motor DEVE rejeitar um provedor que não seja um `PQCProvider`, cujo algoritmo de assinatura não seja ML-DSA-65, cujo KEM não seja ML-KEM-768 ou cujo atributo `kdf` não seja exatamente `"HKDF-SHA-256"`. O valor aceito é fixado pela v3 e não lido do padrão do provedor.

A conferência é feita uma vez, na criação. O provedor é um objeto mutável; se o `kdf` declarado mudar depois, o valor diferente entra no transcript assinado e o handshake falha na verificação de assinatura, sem derivar chaves (seção 6.3).

---

## 8. Validação das chaves públicas recebidas

**ML-KEM-768.** O receptor DEVE rejeitar uma chave que não tenha 1184 bytes ou que não passe na checagem de módulo da FIPS 203, seção 7.2: cada coeficiente de 12 bits da parte codificada deve ser menor que `q = 3329`. A implementação faz essa checagem antes de chamar o provedor. Uma recusa do backend durante o encapsulamento também é tratada como rejeição. Medido com a liboqs 0.16.0: o backend recusa chaves com coeficiente fora do módulo.

**X25519.** O receptor DEVE rejeitar a chave nula e todo ponto de ordem baixa. A comparação é feita depois de zerar o bit 255 e reduzir módulo `p = 2²⁵⁵ − 19`, contra os cinco resíduos `0`, `1`, `p − 1` e os dois de ordem 8. Isso cobre também as codificações não canônicas `p` e `p + 1` e as variantes com o bit 255 ligado. Além disso, um resultado de X25519 igual a zero, ou uma recusa da biblioteca, é tratado como rejeição (RFC 7748, seção 6.1).

---

## 9. Pseudocódigo

```
CRIA_MOTOR(provedor):
  exige provedor PQCProvider com ML-DSA-65, ML-KEM-768 e kdf = "HKDF-SHA-256"

INITIATE(idB):
  exige idB ≠ me e idB ∈ peer_keys; expira estado; exige capacidade
  (ekA, dkA) ← KeyGen(); (xA, XA) ← X25519
  nA ← Rand(32); tA ← agora
  pend_I[nA] ← (desafio, idB, agora, dkA, xA)
  devolve Challenge(1, 1, me, slot(me), nA, tA, ekA, XA)

RESPOND(c):
  expira estado
  check_peer(c.idA, c.slotA, c.algA, c.kexA); pkA ← peer_keys[c.idA]
  exige ekA bem formada e XA fora da lista de ordem baixa
  exige |agora − c.tA| ≤ W e (c.idA, H(c)) ∉ seen; exige capacidade
  (xB, XB) ← X25519; sX ← X25519(xB, c.XA); exige sX ≠ 0
  (ct, sK) ← Encaps(c.ekA)
  nB ← Rand(32); T ← transcript(...)
  σB ← Sign(sk_me, CT(L_RESP, T))
  seen[(c.idA, H(c))] ← c.tA + W
  pend_R[nB] ← (T, σB, agora, c.idA, c.ekA, ct, hale, sK ‖ sX)
  devolve Response(1, 1, me, slot(me), c.nA, nB, ct, XB, σB)

FINISH(r):
  expira estado
  p ← pend_I[r.nA]                                 # sem remover
  exige r.idB = p.esperado; check_peer(r.idB, r.slotB, r.algB, r.kexB)
  exige tamanhos de nB, ct e σB; exige XB fora da lista de ordem baixa
  T ← transcript(...)
  exige Verify(pkB, CT(L_RESP, T), r.σB)           # antes de usar dkA e xA
  sK ← Decaps(p.dkA, r.ct); sX ← X25519(p.xA, r.XB); exige sX ≠ 0
  σA ← Sign(sk_me, CT(L_VER, T ‖ lp(r.σB)))
  (k_i2r, k_r2i, th) ← deriva(sK ‖ sX, T, r.σB, σA)
  remove pend_I[r.nA]
  devolve Verify(r.nB, σA),
          sessão(role = "initiator", peer_id = r.idB, k_i2r, k_r2i, th)
          # tx_key = k_i2r, rx_key = k_r2i

COMPLETE(v):
  expira estado
  p ← pend_R[v.nB]                                 # sem remover
  exige Verify(peer_keys[p.idA], CT(L_VER, p.T ‖ lp(p.σB)), v.σA)
  (k_i2r, k_r2i, th) ← deriva(p.ikm, p.T, p.σB, v.σA)
  remove pend_R[v.nB]
  devolve sessão(role = "responder", peer_id = p.idA, k_i2r, k_r2i, th)
          # tx_key = k_r2i, rx_key = k_i2r
```

`role` e `peer_id` identificam, em cada resultado, o papel deste lado e o par autenticado. `tx_key` e `rx_key` são derivadas de `role` (seção 6.5).

Falhas do backend durante a verificação de assinatura são tratadas como verificação negativa.

---

## 10. Modelo de ameaça e propriedades pretendidas

O atacante controla a rede (modelo Dolev-Yao), PODE operar nós registrados com chaves próprias, não conhece `sk` de nós honestos e não altera o `peer_keys` de um nó honesto (A1).

As propriedades abaixo são **objetivos de desenho**, exercitados pelos testes da seção 11. Nenhuma foi demonstrada (seção 13).

| ID | Propriedade pretendida |
|---|---|
| Q1 | Se A libera chaves com par B, então B assinou o mesmo `T`: mesmas identidades, nonces, contexto, chaves públicas de estabelecimento e ciphertext. |
| Q2 | Se B libera chaves com par A, então A assinou `T ‖ lp(σB)` com o mesmo `T` e a mesma `σB`. |
| Q3 | Quando os dois lados liberam chaves na mesma execução, obtêm os mesmos `k_i2r`, `k_r2i` e `th`. |
| Q4 | As chaves e os valores efêmeros de uma sessão não se repetem em outra. |
| Q5 | Uma mensagem repetida não leva a uma segunda liberação de chaves. |
| Q6 | Uma assinatura feita numa direção, num papel ou na v2 não é aceita em outro uso. |

### 10.1 Hipótese sobre a assinatura (SUF-CMA)

As propriedades Q1 e Q2 supõem que o ML-DSA-65 resiste a falsificação (EUF-CMA). **Q3 exige mais: que o ML-DSA-65 não admita uma segunda assinatura válida para a mesma mensagem** (resistência forte a falsificação, SUF-CMA; premissa A8).

O motivo está na derivação. `σA` faz parte de `K`, e `H(K)` é o salt do HKDF (seção 6.5). B aceita qualquer `σA` que verifique sobre `CT(L_VER, T ‖ lp(σB))`. Se um atacante na rede conseguisse trocar a `σA` enviada por A por outra assinatura `σA'`, também válida para a mesma mensagem, B aceitaria `σA'` e derivaria as chaves a partir de um `K` diferente do usado por A. Os dois lados concluiriam o handshake com chaves e `th` diferentes.

**O protocolo não tem confirmação de chave** (seção 12, limite 1): nenhuma mensagem é autenticada sob as chaves derivadas. Por isso nada no handshake detectaria essa divergência, e a hipótese SUF-CMA é **necessária** para que os dois lados tenham chaves iguais. EUF-CMA sozinha não basta.

O caso de `σB` é diferente: `σA` cobre a `σB` exata que A recebeu. Se `σB` fosse trocada por outra assinatura válida, a `σA` produzida por A não verificaria em B, que rejeitaria sem derivar chaves.

O ML-DSA é projetado para SUF-CMA. Esta especificação registra a dependência sem demonstrá-la e sem testá-la: os testes não produzem uma segunda assinatura válida sem a chave privada. O teste `test_transcript_hash_changes_with_either_signature` mostra apenas a parte mecânica, isto é, que outra `σA` ou outra `σB` no transcript de derivação muda `th`.

---

## 11. Correspondência entre especificação e testes

| Requisito | Testes |
|---|---|
| Chaves iguais nos dois lados e novas a cada sessão (Q3, Q4) | `test_valid_handshake_gives_equal_keys_on_both_sides`, `test_keys_and_ephemeral_values_are_new_in_every_session`, `test_ephemeral_secrets_are_dropped_after_completion`, `test_same_provider_configuration_on_separate_instances_agrees` |
| Tamanhos medidos (6.1) | `test_message_sizes_are_measured` |
| Hash do transcript, rótulo `HSL-v3/key` (6.5) | `test_transcript_hash_is_sha256_of_the_canonical_key_transcript`, `test_transcript_hash_is_the_salt_of_the_final_key_derivation`, `test_transcript_hash_changes_with_either_signature` |
| Ordem do segredo e contexto HALE público (6.5) | `test_ikm_is_mlkem_secret_followed_by_x25519_secret`, `test_hale_context_is_a_public_label_and_not_keying_material`, `test_wrong_context_f0_is_rejected_without_keys` |
| Liberação só após a assinatura do outro (7.2) | `test_keys_are_derived_only_after_the_peer_signature_verifies`, `test_invalid_response_signature_releases_no_key_and_uses_no_secret`, `test_invalid_verify_signature_releases_no_key` |
| Papel, par e chaves por direção em `Session` (6.5) | `test_tx_and_rx_keys_follow_the_role`, `test_tx_and_rx_keys_follow_the_role_when_roles_are_swapped`, `test_tx_and_rx_keys_are_read_only_views_without_new_key_material`, `test_tx_and_rx_keys_refuse_an_unknown_role` |
| KEM só pelo provedor (1) | `test_kem_operations_go_through_the_provider_only` |
| Provedor recusado na criação (7.4) | `test_engine_refuses_provider_with_other_kdf`, `test_engine_refuses_provider_with_other_signature_algorithm` |
| Provedores configurados de forma diferente (6.3) | `test_provider_with_other_protocol_version_fails_signature_without_keys`, `test_kdf_identifier_changed_after_construction_fails_signature_without_keys` |
| Campo alterado (Q1, Q2) | `test_transcript_covers_every_public_value`, `test_signature_breaks_when_any_transcript_field_changes` (22 campos × 2 rótulos), `test_altered_challenge_field_is_rejected_without_keys`, `test_altered_response_field_is_rejected_without_keys`, `test_altered_verify_field_gives_the_responder_no_keys`, `test_altered_challenge_is_answered_but_caught_by_the_signature`, `test_altered_ciphertext_validly_resigned_by_another_key_is_rejected` |
| Mensagem repetida (Q5) | `test_repeated_challenge_is_rejected`, `test_repeated_challenge_is_rejected_after_the_session_completed`, `test_repeated_response_is_rejected`, `test_repeated_verify_is_rejected`, `test_old_verify_cannot_complete_a_new_session`, `test_old_response_cannot_answer_a_new_challenge`, `test_r01_altered_challenge_does_not_block_the_legitimate_one`, `test_stale_challenge_and_expired_pending_states_are_rejected` |
| Mensagem da v2 e da v1 (6.2, Q6) | `test_v2_messages_are_rejected_by_v3`, `test_v2_messages_relabelled_as_v3_are_rejected`, `test_v2_and_v3_signed_messages_are_domain_separated`, `test_v1_messages_are_rejected_by_v3` |
| Chave ML-KEM inválida (8) | `test_malformed_mlkem_public_key_is_rejected`, `test_backend_also_rejects_malformed_mlkem_public_key`, `test_mlkem_public_key_of_wrong_length_is_rejected`, `test_mlkem_ciphertext_of_wrong_length_is_rejected`, `test_input_check_accepts_real_keys_and_does_not_detect_degenerate_ones` |
| X25519 nula ou de ordem baixa (8) | `test_low_order_x25519_key_in_challenge_is_rejected`, `test_low_order_x25519_key_in_signed_response_is_rejected`, `test_x25519_itself_refuses_low_order_keys` (14 codificações cada), `test_x25519_public_key_of_wrong_length_is_rejected` |
| Chave trocada, personificação, ordem | `test_wrong_registered_key_is_rejected_without_keys`, `test_impersonated_responder_with_own_key_is_rejected`, `test_impersonated_initiator_with_own_key_gets_no_session`, `test_unregistered_and_unexpected_peers_are_rejected`, `test_response_signature_cannot_be_used_as_verify`, `test_out_of_order_and_wrong_type_messages_are_rejected`, `test_other_algorithm_codes_are_refused_on_the_wire` |
| Enquadramento, higiene, capacidade, trava | `test_truncated_and_trailing_bytes_are_rejected`, `test_no_secret_material_in_repr`, `test_responder_capacity_is_checked_before_any_cryptographic_operation`, `test_concurrent_finish_completes_exactly_once` |

Todas as operações criptográficas dos testes são reais. Quando um teste registra chamadas ao provedor, a operação real é executada.

---

## 12. Não reivindicado

**Limites conhecidos do desenho**

1. **Sem confirmação de chave.** Nenhuma mensagem é autenticada sob as chaves derivadas. A igualdade das chaves nos dois lados decorre das assinaturas sobre todos os valores públicos e da correção de ML-KEM e X25519. Uma divergência só apareceria no primeiro uso das chaves. Em consequência, a igualdade das chaves depende de o ML-DSA-65 não admitir uma segunda assinatura válida para a mesma mensagem (SUF-CMA; seção 10.1).
2. **Chave ML-KEM bem formada e degenerada.** A checagem da seção 8 valida apenas a codificação. Uma chave bem formada, mas mal escolhida por quem a gerou (por exemplo, 1184 bytes nulos), passa na checagem e é aceita pela liboqs 0.16.0. Essa chave vem do iniciador e está coberta pelas duas assinaturas; quem a escolhe enfraquece a própria sessão.
3. **Custo antes de autenticar.** A mensagem 1 não é autenticada e tem 1217 bytes a mais que na v2. Para cada mensagem 1 admitida, B executa X25519, encapsulamento ML-KEM e uma assinatura ML-DSA-65, e guarda material secreto, antes de autenticar A. As quotas limitam o estado, não o custo de processamento nem o consumo no transporte.
4. **Segredos em estado pendente.** `dkA`, a chave privada X25519 e `sK ‖ sX` ficam na memória do processo até a conclusão ou a expiração da sessão. Python não garante apagamento de memória. O sigilo futuro é um objetivo de desenho; não foi validado.
5. **Liberação assimétrica.** A libera as chaves em `finish`, antes de B verificar a mensagem 3, e não recebe confirmação de que B concluiu. A pode ter chaves de uma sessão que B nunca concluiu.

**Também não reivindicado**

- Segurança da v3 em sentido geral, resistência quântica do protocolo, nível de segurança NIST do protocolo (a categoria 3 é dos algoritmos ML-KEM-768 e ML-DSA-65, não do handshake) ou equivalência com TLS 1.3.
- Segurança do combinador `sK ‖ sX` além do que os testes exercitam. Não há prova de que a combinação preserva a segurança de cada componente.
- Verificação formal, prova computacional ou verificação mecanizada do código Python (seção 13).
- Validação da liboqs, do `liboqs-python` ou do pacote `cryptography`. A X25519 fica fora do registro de algoritmos e da proveniência do `PQCProvider`.
- Uso das chaves: a v3 não define cifra, MAC, numeração de mensagens nem renovação de chaves.
- Resistência a canais laterais, revogação ou rotação de chaves, persistência do registro contra repetição após reinício.
- Qualquer nível de maturidade tecnológica: a v3 não altera a avaliação registrada em [`docs/TRL.md`](../TRL.md).
- Adequação a IoT, telecomunicações ou qualquer ambiente-alvo, e desempenho. Só os tamanhos das mensagens foram medidos.

---

## 13. Verificação formal

Não há modelo formal da v3. A análise simbólica com ProVerif está prevista para um PR posterior. Até lá, as propriedades da seção 10 são objetivos de desenho exercitados por testes, e os resultados formais da v1 e da v2 não se aplicam à v3.
