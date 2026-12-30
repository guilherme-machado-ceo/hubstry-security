# Technical Status and Limitations

This file is the canonical technical status ledger for the public project overview. The material below preserves the historical status, limitation and research-positioning content moved from the README.

## Current state

| Component | State |
|---|---|
| HSL v0 | Registro histórico |
| HSL Auth v1 (PSK-HMAC) | Experimental, implementado e testado |
| ML-KEM-768, ML-DSA-65, SLH-DSA-SHA2-128s | Provedor experimental na `main`; 19 testes reproduzidos |
| ML-DSA no handshake HSL | HSL Auth v2 (ML-DSA-65): experimental, implementado e testado (F-01b); análise simbólica com ProVerif, com alcance e consultas inconclusivas na [seção 13 da especificação](specs/hsl-auth-v2-spec.md); sem revisão criptográfica externa |
| Estabelecimento de chave no handshake HSL | HSL Auth v3 (ML-KEM-768 + X25519, ML-DSA-65): experimental, implementado e testado (176 testes na suíte PQC); sem verificação formal e sem revisão externa |
| Canal cifrado | HSL Channel v1 (AES-256-GCM sobre TCP, a partir de uma sessão v3): experimental, implementado e testado (818 testes, dos quais 750 vetores do NIST e um de integração real com a v3); sem rotação de chave (limite de 2^20 registros por direção), sem verificação formal e sem revisão externa |
| CI (integração contínua) | GitHub Actions com três gates obrigatórios: sintaxe, testes gerais e PQC com backend obrigatório (liboqs 0.16.0, liboqs-python 0.16.0.2); o workflow `hsl-channel-v1.yml` roda a suíte do canal e a integração com a v3 |
| `post-quantum/rho3_bound.py` | Erro de sintaxe corrigido (F-11); módulo continua bloqueado e seus resultados não devem ser citados |
| Digital Laboratory Twin | Laboratório implementado em `lab/hsl_v2_dlt` para o HSL Auth v2; R01 e R03 do Gate A implementados (veredito INCONCLUSIVE ou NOT TESTED quando falta evidência); executores NEG-01, NEG-02 e GA-05 ainda em esqueleto; campanhas qualification-07 e 08 não executadas; Gate A pendente, não declarado ([relatório](research/hsl-v2-dlt-gate-a-2026-12.md)) |
| Validação adversarial integrada | Pendente |
| TRL 4 | Não estabelecido |
| QPU / CUDA-Q / cuPQC | Trilha de pesquisa separada do gate de segurança |

## Não reivindicado — trilha quântica

**Não reivindicado:** segurança quântica, vantagem quântica, nível criptográfico. `post-quantum/rho3_bound.py`: auditado (Fases 1–2, 2026-10-03) — experimentalmente inválido e cientificamente bloqueado até definição formal de f_ρ₃; não citar resultados do módulo. O bloqueio é da implementação e da quantidade f_ρ₃; o conceito ρ₃ permanece objeto de pesquisa. Registro experimental completo:
[`docs/research/pr1-quantum-encoding.md`](research/pr1-quantum-encoding.md).

## Não reivindicado — HSL

**Não reivindicado:** tamanho de handshake validado, equivalência de segurança com TLS 1.3, resistência quântica, autenticação mútua, adequação validada a qualquer ambiente de aplicação. Auditoria documental completa e achados de implementação:
[`docs/research/hsl-documentation-audit-2026-10.md`](research/hsl-documentation-audit-2026-10.md).

## Escopo atual do provedor PQC e do HSL Auth v1

- O provedor PQC confere tipo e tamanho exatos das chaves, assinaturas e textos cifrados antes de chamar o binding (GHSA-w696-4vrr-x6x3). É usado pelo HSL Auth v2 (F-01b), descrito abaixo, e pelo HSL Auth v3, ambos experimentais, e pelos demonstradores e pelo laboratório que executam a v2; nenhum outro fluxo da plataforma o utiliza. Não é uma implementação criptograficamente validada. Ver [`post-quantum/README.md`](../post-quantum/README.md).
- O HSL Auth v1 corrige, nesta implementação experimental, os achados F-02 a F-09 da auditoria, com 32 testes; os achados H-1, H-5 e H-6 da especificação formal foram corrigidos depois, com 30 testes adicionais (62 no total); não há revisão criptográfica externa. A v1 não usa assinatura pós-quântica e permanece inalterada, como registro. Relatório: [`research/hsl-v1-execution-report-2026-10.md`](research/hsl-v1-execution-report-2026-10.md). O HSL Auth v2 (F-01b) é um protocolo experimental distinto, em que as duas partes se autenticam com assinaturas ML-DSA-65 por meio do provedor PQC, no lugar da PSK, com chaves públicas distribuídas fora de banda. Tem 165 testes com backend obrigatório: 92 na suíte principal, 18 na M1 e 55 na M4. Os tamanhos e tempos foram medidos numa única máquina: 6792 bytes no fio, contra 236 da v1. Há análise simbólica com ProVerif, com alcance e consultas inconclusivas na seção 13 da especificação; não há revisão criptográfica externa. Especificação: [`specs/hsl-auth-v2-spec.md`](specs/hsl-auth-v2-spec.md); relatório: [`research/hsl-v2-f01b-report-2026-12.md`](research/hsl-v2-f01b-report-2026-12.md).

## Registros históricos preservados

As seguintes linhas e descrições fazem parte do histórico do projeto e permanecem aqui como registro:

- **HSL Auth v0:** simulação histórica H-Challenge/Response (meta histórica ~200 B, não validada).
- **π-Radical Operator:** operador π-radical — 6 relações ρ₁-ρ₆. Não presente neste repositório.
- **W Matrix Fixed-Point:** Matriz W — ponto fixo espectral. Não presente neste repositório.
- **Bound ρ₃ Quântico:** limite quântico ρ₃. Bloqueado (auditoria 2026-10-03).

## Meta histórica de aproximadamente 200 bytes

O projeto explorou uma meta de aproximadamente 200 bytes por handshake. A simulação v0 utilizava uma assinatura simulada como placeholder. Com assinaturas ML-DSA-65 reais (HSL Auth v2, F-01b), o handshake medido tem 6792 bytes, dos quais 6618 são as duas assinaturas; a meta não é atingível com esse algoritmo. A v1 (PSK-HMAC) mede 236 bytes. As medições foram feitas numa única máquina virtual, sem rede; desempenho em hardware restrito e propriedades de segurança ainda precisam ser analisados ([relatório](research/hsl-v2-f01b-report-2026-12.md)). Aplicações-alvo em investigação: IoT, telecomunicações e ambientes com recursos computacionais restritos.

## Nota sobre prazos

As fases do roadmap original não foram concluídas nos prazos originais e serão replanejadas; as datas originais aparecem apenas como registro histórico; novas datas ainda não foram definidas.

## Exemplo ilustrativo — derivação HALE

> **Ilustrativo e não funcional.** Este trecho não usa ML-KEM: a função calcula `fk` e o descarta, devolvendo o mesmo hash de `f0` para qualquer nível. Mantido como registro histórico; ver auditoria C05.

```python
from hashlib import sha256
import math

def hale_key_derivation(f0, level, b):
    phi = sum(1 for k in range(1, b) if math.gcd(k, b) == 1)
    fk = f0 * (phi ** level)
    return sha256(str(f0).encode()).digest()
```
