# Missão F-01b — assinatura pós-quântica (ML-DSA-65) no handshake HSL

Você é um agente de engenharia trabalhando sozinho, sem humano disponível durante a execução.
Leia esta missão inteira antes de começar. O trabalho será revisado por duas IAs e pelo
mantenedor antes de qualquer merge; nada do que você fizer vai direto para a `main`.

## Objetivo (escopo fechado)

Fechar o achado **F-01b** de `docs/STATUS.md` ("ML-DSA no handshake HSL: pendente"):
um handshake HSL experimental que autentica as duas partes com **ML-DSA-65** (FIPS 204),
usando o provedor que já existe em `post-quantum/pqc_provider.py`, e **medir** de verdade
o tamanho das mensagens e o custo de tempo.

Nada além disso. Não trabalhe em ρ₃, HALE, Lean, quantização, CUDA-Q nem em qualquer
"vantagem quântica".

## Leitura obrigatória antes de escrever código

1. `docs/STATUS.md` (o que é e o que não é reivindicado)
2. `hsl/hsl_auth_v1.py` e `docs/specs/hsl-auth-v1-spec.md`
3. `post-quantum/pqc_provider.py`, `post-quantum/oqs_adapter.py`, `post-quantum/README.md`
4. `tests/test_hsl_auth_v1.py` e a pasta `tests/pqc/`
5. `docs/research/hsl-documentation-audit-2026-10.md` (achado F-01) e
   `docs/research/hsl-v1-execution-report-2026-10.md`

## Entregáveis

1. **Especificação** `docs/specs/hsl-auth-v2-spec.md` (em português, mesmo estilo da v1):
   mensagens, transcrito canônico, o que cada assinatura cobre, modelo de ameaça,
   distribuição das chaves públicas (fora de banda, como o PSK da v1), e uma seção
   "Não reivindicado". Decida e justifique se a v2 mantém o HMAC com PSK junto das
   assinaturas ou o substitui.
2. **Implementação** `hsl/hsl_auth_v2.py`. A v1 (`hsl/hsl_auth_v1.py`) fica **intacta**,
   como registro; não altere seu comportamento. Reaproveite `PQCProvider`
   (`sign_transcript`, `verify_transcript`, `canonical_transcript`) em vez de chamar a
   liboqs diretamente. Preserve as proteções da v1 que continuarem fazendo sentido
   (rótulos distintos por direção, janela de tempo, anti-replay, estado pendente só
   consumido após todas as verificações, lock).
3. **Testes** em `tests/pqc/test_hsl_auth_v2.py`, que rodam com o backend obrigatório.
   No mínimo: handshake válido; assinatura adulterada; chave pública trocada; transcrito
   alterado em cada campo; replay; mensagem fora de ordem; troca de direção; algoritmo
   diferente de ML-DSA-65 recusado.
4. **Medição** com um script `post-quantum/bench_hsl_v2.py` que imprime, para cada
   mensagem e para o handshake inteiro: bytes no fio, e tempo de assinatura e verificação
   (mediana e p95 de pelo menos 200 rodadas). Compare com a v1 nas mesmas condições.
5. **Relatório** `docs/research/hsl-v2-f01b-report-2026-12.md` (em português): decisões de
   projeto, resultados medidos com o ambiente (CPU, Python, liboqs), comparação com a meta
   histórica de ~200 bytes (dizendo claramente se é atingível ou não com ML-DSA-65), limites
   e próximos passos.
6. **Status**: atualize em `docs/STATUS.md` somente a linha "ML-DSA no handshake HSL" e o
   parágrafo do HSL Auth, para refletir o que foi implementado e testado. Não acrescente
   nenhuma reivindicação de segurança, de resistência quântica ou de equivalência com TLS.

## Regras

- Escreva **apenas** nestes caminhos: `hsl/`, `post-quantum/`, `tests/`, `docs/specs/`,
  `docs/research/`, `docs/STATUS.md`. Qualquer alteração fora deles faz a execução ser
  descartada. Nunca toque em `.github/`, `formal/`, `LICENSE`, `README.md`.
- **Não use git** (nem commit, nem push, nem branch). O workflow faz isso depois de validar.
- Não instale pacotes além dos já disponíveis; a liboqs 0.16.0 e o `liboqs-python` já estão
  instalados, e `HUBSTRY_REQUIRE_PQC=1` está definido.
- Não mexa em testes existentes para fazê-los passar. Se um teste antigo quebrar, o erro
  está no seu código.
- Rode sempre `python -m pytest tests/ -q` antes de terminar. A execução só é considerada
  concluída se **todos** os testes passarem.
- Docstrings e comentários de código em inglês, como no resto de `hsl/` e `post-quantum/`;
  documentos em `docs/` em português.
- Honestidade científica: meça antes de afirmar. Se algo não puder ser feito ou medido,
  registre na seção "Lacunas" do relatório em vez de contornar.
- Ao terminar, escreva um resumo curto (o que foi feito, resultado dos testes, números
  principais, lacunas) como sua última mensagem.
