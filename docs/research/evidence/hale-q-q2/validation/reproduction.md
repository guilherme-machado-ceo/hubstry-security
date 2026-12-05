# Reprodução e cadeia de custódia — HALE-Q Q2b

Escopo: validação numérica independente de `P_minimax(n)` (ver
`docs/research/hale-q-minimax-discrimination-2026-12.md`). Nenhuma chamada a
APIs de modelos foi feita; apenas CPU local.

## Cadeia de custódia

1. Os documentos originais recebidos da Q2 estão em `../original/` (subpastas `attempt-01`,
   `attempt-02`, mais `Q2B-MISSION.md`), copiados byte a byte, com `.gitattributes` `* -text`.
   Os blobs do Git e os SHA-256 conferem com os arquivos recebidos e, onde declarados,
   com `sha256_resultado` e `sha256_resumo_raciocinio` dos metadados (campo
   `attempt_02_declared_matches_received` do `manifest.json`).
2. Antes da versionação, todos os artefatos foram inspecionados: sem chaves, credenciais,
   caminhos locais nem dados pessoais. Os logs do pytest (derivados) tiveram o caminho do
   diretório do usuário substituído por `<HOME>`; nenhum original foi alterado.
   Nenhuma retenção privada foi necessária.
3. A tentativa 1 é incompleta (`stop_reason=max_tokens`) e **não é promovida**. O documento
   parcial correspondente não foi recebido e não é reconstruído.
4. Base científica `30bec922c104ed71251240ed200e79a5a77d37dd` (ancestral da base de
   implementação). Base de implementação: `4a88fa291a07442f14ab307a198bbc4c099b603d` (`main`).
5. `SHA256SUMS` cobre todos os arquivos desta pasta, exceto ele próprio. `manifest.json`
   cobre também os originais e o código, a requisição de dependências e o documento.

## Ambiente

Python 3.12 em ambiente virtual isolado, dependências em `requirements-research-q2b.txt`
(numpy 2.5.5, scipy 1.18.1, cvxpy 1.9.4, clarabel 0.11.1, scs 3.3.2, sympy 1.14.0, pytest 9.2.0).
Plataforma, versões completas: `environment.json`, `environment-pip-freeze.txt`.

## Comandos (na raiz do repositório)

```
python -m venv .venv-q2b
.venv-q2b/Scripts/python -m pip install -r requirements-research-q2b.txt
.venv-q2b/Scripts/python -m quantum.validate_minimax_discrimination --output docs/research/evidence/hale-q-q2/validation
.venv-q2b/Scripts/python -m pytest tests/test_minimax_discrimination.py -v
.venv-q2b/Scripts/python -m compileall -q quantum hsl post-quantum tests
.venv-q2b/Scripts/python -m pytest tests --ignore=tests/pqc -q
python -I docs/research/evidence/hale-q-q2/validation/build_manifest.py
```

`--skip-sdp` gera apenas as camadas analíticas. A execução SDP completa levou cerca de
44 s em CPU (início e fim em `run.log`).

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `sdp-results.json` | 70 casos SDP (referência e equatorial, n = 1..32, 63, 64, 65): status e tentativas por solver, valores, matrizes POVM primais, `Y` e prior duais, resíduos, reparo de viabilidade, intervalo, SOCP de Bloch, segundo solver (SCS) |
| `reduced-results.json` | camada **reduzida** (Newton sobre `F_n`), `n = 1..32, 63, 64, 65, 128, 257, 512, 1024`: valor, `n·P`, diferença a `3√6/4`, resíduos. **Não é SDP.** |
| `certificates.json` | certificados analíticos (POVM, prior, `Y`, acertos) e resíduos na mesma grade |
| `run.log` | log bruto da execução SDP (com horários UTC) |
| `pytest-q2b.log`, `pytest-general.log`, `compileall.log` | saídas das verificações locais |
| `environment*.{json,txt}` | plataforma e versões |
| `manifest.json`, `SHA256SUMS`, `build_manifest.py` | custódia |

## Critérios pré-registrados

Certificados analíticos `1e-12` (norma espectral para completude; Frobenius para
complementaridade; menor autovalor para folgas). Soluções reparadas `1e-9`. Resolução
numérica: `largura([primal reparado, dual reparado]) ≤ 1e-7` e valor analítico contido no
intervalo. Reparo primal: projeção PSD e `S^{-1/2}E_kS^{-1/2}`; reparo dual: prior
normalizada e deslocamento `Y + (δ + 64·eps)I`. A folga de `64·eps` não torna os
intervalos rigorosos em aritmética exata.

## Resultado resumido (OBSERVED)

70 casos, todos resolvidos (largura máxima `2,78e−8`, intervalos contêm o valor analítico);
Clarabel devolveu `optimal_inaccurate` em 58 casos (preservados; a primeira tentativa,
tolerância 1e-11, é aceita sem repetição a 1e-9, como no protocolo Q1b); SOCP e SCS `optimal`
em todos os casos. Diferenças máximas ao analítico: primal `4,1e−8`, dual `1,1e−9`, SOCP `2,1e−12`.
Complementaridade bruta do solver até `1,0e−6`, por isso nenhuma igualdade de máquina é afirmada
a partir da solução bruta; as afirmações exatas vêm dos certificados analíticos e da verificação
racional/algébrica (`tests/test_minimax_discrimination.py`).

## Limitações

- Comparação com a solução analítica é feita **depois** da otimização; nenhum solver recebe o ótimo.
- A grade SDP é finita; a prova para todo `n` é analítica e depende de revisão independente.
- A suíte PQC real (liboqs) não roda no ambiente local Windows; é executada no CI remoto.
- Originalidade bibliográfica e ratificação humana pendentes.
