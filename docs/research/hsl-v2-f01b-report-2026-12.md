# Relatório — F-01b: ML-DSA-65 no handshake HSL (HSL Auth v2)

**Data:** 2026-12-04
**Executor:** Claude (agente), execução autônoma, sem humano durante a execução.
**Branch:** `agente/pqc-f01b-4` (os commits ficam a cargo do workflow).
**Escopo:** achado F-01b da [auditoria documental](hsl-documentation-audit-2026-10.md): integração de ML-DSA-65 ao handshake HSL. Fora do escopo: ρ₃, HALE, Lean, quantização, CUDA-Q.

> **EN summary.** HSL Auth v2 authenticates both parties of the 3-message HSL handshake with ML-DSA-65 signatures through the existing `PQCProvider`, replacing the v1 PSK-HMAC. Measured on one Azure VM (Intel Xeon Platinum 8573C, 4 vCPUs, Python 3.12.16, liboqs 0.16.0): 6792 bytes on the wire (59 + 3390 + 3343) vs 236 bytes for v1 (28.8×); full in-process handshake median 0.44 ms vs 0.061 ms for v1 (7.3×). The historical ~200-byte target is not reachable with ML-DSA-65: a single signature is 3309 bytes. 89 new tests; full suite 463 passed. No formal verification, no external review, no security claim.

---

## 1. Entregáveis

| Entregável | Arquivo |
|---|---|
| Especificação | [`docs/specs/hsl-auth-v2-spec.md`](../specs/hsl-auth-v2-spec.md) |
| Implementação | [`hsl/hsl_auth_v2.py`](../../hsl/hsl_auth_v2.py) |
| Testes | [`tests/pqc/test_hsl_auth_v2.py`](../../tests/pqc/test_hsl_auth_v2.py) (89 testes da execução do agente, mais 3 de regressão da revisão; ver seção 9) |
| Medição | [`post-quantum/bench_hsl_v2.py`](../../post-quantum/bench_hsl_v2.py) |
| Status | [`docs/STATUS.md`](../STATUS.md): linha "ML-DSA no handshake HSL" e parágrafo do HSL Auth |

A v1 (`hsl/hsl_auth_v1.py`), o provedor (`post-quantum/pqc_provider.py`, `oqs_adapter.py`) e os testes existentes **não foram alterados**.

---

## 2. Decisões de projeto

| Decisão | Escolha | Justificativa (detalhes na especificação) |
|---|---|---|
| PSK-HMAC na v2 | **Substituído** pelas assinaturas | O objetivo do F-01b é autenticar por ML-DSA-65. Manter o HMAC misturaria os dois mecanismos nos testes e nas medições e manteria a exigência de distribuir um segredo por par (H-2 da v1). O que se perde é a defesa em profundidade; o modo híbrido fica como próximo passo (spec, seção 10). |
| Distribuição de chaves | `peer_keys` (`id → pk`) fora de banda, obrigatório | Análogo à PSK da v1, mas exige apenas autenticidade, não sigilo. As chaves públicas não trafegam. |
| Vinculação das chaves | `SHA-256(pkA)` e `SHA-256(pkB)` no transcript | Registros divergentes fazem a primeira verificação falhar. Essa vinculação foi verificada por mutação (seção 4.2). |
| Algoritmo no fio | Código `u8` nas mensagens 1 e 2; só `1` = ML-DSA-65 é aceito | Custa 1 byte por mensagem. Não há negociação, o que elimina a superfície de rebaixamento de algoritmo. |
| Uso do provedor | `sign_transcript`, `verify_transcript` e `canonical_transcript` | Sem chamadas diretas à liboqs. O corpo HSL vai no campo `nonce` do layout G3 congelado; o rótulo de direção vai em `hale_context_label`; KEM e KDF ficam vazios (spec, seção 6.4). |
| Assinatura do iniciador | Cobre `T ‖ lp(σB)` | A mensagem 3 fica ligada à resposta específica. |
| `session_id` | `SHA-256(CT(L_SESS, …))[0..16)`, público | Sem segredo compartilhado, não há como derivá-lo com chave. É identificador de correlação, como na v1 (H-3). |
| Proteções da v1 | Mantidas | Rótulos por direção, janela `W`, registro `seen`, estado pendente consumido só após as verificações (H-1), trava reentrante, rejeição de reflexão, verificação de `slot`. |

---

## 3. Ambiente de medição

| Item | Valor |
|---|---|
| Data (UTC) | 2026-12-04, cerca de 14:10 |
| CPU | INTEL(R) XEON(R) PLATINUM 8573C, 4 vCPUs (2 núcleos × 2 threads), VM Azure com hipervisor |
| Sistema | Linux 7.0.0-1020-azure, x86_64, glibc 2.39 |
| Python | 3.12.16 |
| liboqs / liboqs-python | 0.16.0 / 0.16.0 (pré-instaladas no executor; procedência do build não verificada nesta execução) |
| Comando | `python post-quantum/bench_hsl_v2.py --rounds 1000` |
| Método | 1000 handshakes completos por protocolo, após 20 de aquecimento, no mesmo processo e com os mesmos identificadores (`alice-node-01`, 13 B; `bob-node-02`, 11 B). Um par novo de motores por rodada, com a criação fora da cronometragem. Tempos com `time.perf_counter_ns`. Os dois nós rodam no mesmo processo, sem rede. |

---

## 4. Resultados medidos

### 4.1 Bytes no fio e tempos (mediana / p95, ms; 1000 rodadas)

**v1 (PSK-HMAC)**

| Mensagem | Bytes | Produzir (HMAC) | Conferir (HMAC) |
|---|---|---|---|
| 1 Challenge | 58 | — | — |
| 2 Response | 112 | 0,0027 / 0,0035 | 0,0026 / 0,0030 |
| 3 Verify | 66 | 0,0023 / 0,0025 | 0,0025 / 0,0028 |
| **Handshake** | **236** | | **0,0605 / 0,0768** (completo) |

**v2 (ML-DSA-65)**

| Mensagem | Bytes | Assinar (ML-DSA-65) | Verificar (ML-DSA-65) |
|---|---|---|---|
| 1 Challenge | 59 | — | — |
| 2 Response | 3390 | 0,1012 / 0,2414 | 0,0439 / 0,0518 |
| 3 Verify | 3343 | 0,1039 / 0,2594 | 0,0500 / 0,0593 |
| **Handshake** | **6792** | | **0,4400 / 0,6371** (completo) |

**Passos do motor** (incluem verificações de política, codificação interna, geração de nonces e a operação criptográfica):

| Passo | v1 | v2 |
|---|---|---|
| `initiate` (A) | 0,0052 / 0,0064 | 0,0069 / 0,0078 |
| `respond` (B) | 0,0178 / 0,0215 | 0,1336 / 0,2743 |
| `finish` (A) | 0,0203 / 0,0246 | 0,1964 / 0,3505 |
| `complete` (B) | 0,0111 / 0,0125 | 0,0746 / 0,0862 |

**Razão v2/v1:** bytes no fio 6792 / 236 = **28,8×**; mediana do handshake 0,4400 / 0,0605 ms = **7,3×**.

**Repetibilidade.** Três execuções consecutivas com 1000 rodadas deram medianas do handshake de 0,4400, 0,4462 e 0,4498 ms (v2) e 0,0605, 0,0609 e 0,0613 ms (v1). Os tamanhos são determinísticos para identificadores fixos.

**Observações:**
- O p95 da assinatura é cerca de 2,4 vezes a mediana, enquanto o da verificação fica perto da mediana. Isso é compatível com a amostragem por rejeição do ML-DSA, mas a causa não foi isolada. A assinatura da liboqs nesta instalação é aleatorizada: duas assinaturas da mesma mensagem diferiram.
- Os tempos de ML-DSA-65 incluem a sobrecarga do adaptador, que cria um objeto `oqs.Signature` a cada chamada.
- A primeira versão do script reutilizava os mesmos motores em todas as rodadas. Com isso, o registro `seen` crescia (todas as rodadas caem na janela de 60 s), e a expiração, que é O(n), elevava `respond` e `complete` nas duas versões (v1: handshake 0,168 ms em vez de 0,061 ms). O script final usa motores novos por rodada. **O custo da expiração O(n) sob carga é real e fica registrado como limitação** (seção 6).

### 4.2 Testes

| Suíte | Resultado |
|---|---|
| `tests/pqc/test_hsl_auth_v2.py` | 89 passed |
| `tests/pqc/` (provedor + v2), com `HUBSTRY_REQUIRE_PQC=1` | 109 passed |
| `python -m pytest tests/ -q` (suíte completa) | **463 passed**, 0 failed, 0 skipped (antes: 374) |

Cobertura mínima pedida na missão: handshake válido; assinatura adulterada; chave pública trocada; transcript alterado em cada campo (14 campos × 2 rótulos, mais alteração em trânsito de cada campo das três mensagens); repetição; mensagem fora de ordem; troca de direção; algoritmo diferente de ML-DSA-65 recusado. A correspondência completa está na seção 11 da especificação.

**Mutação.** Seis defeitos foram introduzidos em memória, por *monkeypatch* e sem alterar arquivos, um de cada vez:

| Defeito | Testes que falharam (de 89) |
|---|---|
| Iniciador aceita qualquer assinatura de resposta | 11 |
| Respondente aceita qualquer assinatura de *verify* | 10 |
| Rótulos de direção iguais | 2 |
| Registro contra repetição desativado | 1 |
| Impressões digitais das chaves fora do transcript | 6 |
| Código de algoritmo não conferido | 4 |

Todos os defeitos foram detectados.

---

## 5. Meta histórica de ~200 bytes

**Não é atingível com ML-DSA-65.** Uma única assinatura ML-DSA-65 tem 3309 bytes (FIPS 204, conferido pelo provedor em `_assert_sizes`), ou seja, 16,5 vezes a meta. A autenticação mútua exige duas assinaturas, 6618 bytes no mínimo, antes de qualquer cabeçalho, identificador ou nonce. O total medido é 6792 bytes, 34 vezes a meta.

Para referência, calculado a partir dos tamanhos padronizados e **não medido** neste trabalho:
- se as chaves públicas viajassem no protocolo em vez de fora de banda, o total subiria cerca de 2 × 1952 = 3904 bytes, para aproximadamente 10 696 bytes;
- nenhum parâmetro de ML-DSA (44, 65 ou 87; assinaturas de 2420, 3309 e 4627 bytes) nem SLH-DSA (7856 bytes ou mais) cabe em 200 bytes. Só ML-DSA-65 está no escopo do provedor.

A v1 (236 bytes) chega perto da meta porque usa HMAC com segredo compartilhado, que é uma categoria de mecanismo diferente.

---

## 6. Limites

- **Sem verificação formal.** A v1 tem modelo ProVerif (spec v1, seção 12); a v2 não tem.
- **Sem revisão criptográfica externa.**
- **Medição em uma única máquina virtual**, com os dois nós no mesmo processo, sem rede, sem latência nem fragmentação. Não houve medição em hardware restrito (IoT). Uma mensagem de cerca de 3,4 KB excede MTUs típicos de redes restritas e de quadros Ethernet sem fragmentação; o efeito disso não foi medido.
- **Memória** não medida (pico de memória não medido; o estado pendente do respondente guarda `T` e `σB`, 238 + 3309 = 3547 bytes de conteúdo por sessão com estes identificadores, sem contar a sobrecarga dos objetos Python).
- **Negação de serviço:** B assina antes de autenticar A (spec, seção 9.3). O custo por desafio forjado é uma assinatura (mediana de 0,10 ms aqui).
- **Expiração O(n)** do estado (herdada da v1): sob muitas sessões por janela, o custo por mensagem cresce com o número de entradas (seção 4.1).
- **Distribuição, revogação e rotação de chaves** fora do escopo.
- **Canais laterais** e tempo constante da liboqs não analisados.

## 7. Lacunas

- **Modelo formal da v2** (por exemplo, adaptar o modelo ProVerif da v1 com assinaturas no lugar do MAC): não feito nesta execução.
- **Procedência da liboqs:** a versão 0.16.0 foi lida da biblioteca instalada; o build (fonte, commit, opções) não foi verificado nesta execução, ao contrário do relatório de 2026-10.
- **Custo de geração de chaves** e de criação do motor: não incluídos na medição do handshake (as chaves são de longa duração).
- **Comparação com TLS 1.3:** deliberadamente não feita.
- **Modo híbrido (ML-DSA + HMAC):** não especificado nem medido.

## 8. Próximos passos sugeridos

1. Modelo simbólico (ProVerif) da v2, com as propriedades P1–P4 da especificação.
2. Decidir sobre o modo híbrido (defesa em profundidade contra o custo de distribuir PSKs).
3. Medir em hardware representativo dos ambientes-alvo em investigação, com rede real e fragmentação.
4. Mitigar o custo assimétrico: por exemplo, um *cookie* sem estado antes da assinatura, ou limitação de taxa por identificador.
5. Estrutura de expiração O(log n) ou por fila temporal.
6. Se houver estabelecimento de chave numa versão futura (ML-KEM-768), aplicar `derive_session_key()` apenas sobre o transcript canônico (item 3 da revisão do PR #5).

---

## 9. Correções após a revisão independente (2026-12-04)

Uma revisão independente da PR #30 apontou um problema na máquina de estados. As correções abaixo foram feitas depois da execução do agente. As medições da seção 4 são anteriores a elas e não foram refeitas: a mudança acrescenta um SHA-256 sobre a mensagem 1 (59 bytes) em `respond`, e o tamanho das mensagens não muda.

| Achado | Correção | Teste de regressão |
|---|---|---|
| R-01: uma cópia adulterada da mensagem 1 com o mesmo `nA` (por exemplo, com outro timestamp) ocupava `seen[(idA, nA)]` e fazia o desafio legítimo ser rejeitado como repetição | `seen` passa a ser indexado por `(idA, SHA-256(M1))` | `test_r01_tampered_challenge_does_not_block_legitimate_one` |
| R-02: se a assinatura falhasse, o desafio ficava marcado em `seen` | A entrada em `seen` é gravada só depois da assinatura | `test_r02_signing_failure_does_not_record_challenge` |
| Vinculação de `σA` à `σB` exata não era testada isoladamente | Teste novo sobre `T ‖ lp(σB)` | `test_verify_signature_is_bound_to_the_exact_response_signature` |
| Documentação | Especificação: escopo da H-1, momento de aceitação de cada parte, dependência de SUF-CMA, nova redação de P4. STATUS: frase contraditória sobre o uso do provedor e parágrafo da meta de 200 bytes | — |

Ficam como próximos passos, segundo a mesma revisão: testes de concorrência em `complete()`, intercalação adversarial de sessões simultâneas, fronteiras exatas da janela de tempo e retransmissão idempotente.
