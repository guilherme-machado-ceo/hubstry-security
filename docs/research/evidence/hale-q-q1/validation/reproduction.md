# HALE-Q Q1b — reprodução e registro experimental

**Autoria:** Guilherme Gonçalves Machado (ORCID 0009-0008-1083-0784), autor único, responsável pela concepção do framework HALE, pela formulação do problema, pela direção da investigação e pela validação dos resultados.

**Ferramentas utilizadas:** modelos de linguagem empregados como instrumentos de cálculo simbólico, geração de código e revisão — ChatGPT (OpenAI), Claude (Anthropic, via Messages API e chat) e Codex (OpenAI) — sob direção do autor. As ferramentas não são coautoras.

Registro de uso das ferramentas: o cabeçalho original atribui a fórmula candidata à derivação preliminar do ChatGPT. Claude produziu o relatório predecessor via Anthropic Messages API. Codex implementou os certificados abaixo, executou os testes e as otimizações e incorporou as correções à edição científica. A ratificação científica final cabe ao autor e é registrada pela aprovação e merge desta entrega. A originalidade bibliográfica permanece pendente. O SHA-256 do relatório original coincide com `sha256_resultado` nos metadados. Ambos os arquivos foram preservados com CRLF e sem BOM. [Edição revisada](../../../hale-q-optimal-discrimination-2026-12.md) · [Originais](../original/)

## Base e método

A base Q1b é `4cae5c7b0ce6abf4b4359587ab0ecc7c4fba626e`. A comparação por Git com o corpus `787631f05420d1a587b9e9be90c332c2fdc59cd6` confirmou a igualdade dos módulos científicos, dos testes correspondentes e dos documentos obrigatórios inspecionados. A [especificação de governança](../../../../IP.md) separa rastreabilidade documental e declarações de titularidade ou prioridade.

**DERIVED · certificados.** Escreva `b(θ)=(sin θ cos θ,sin² θ,cos θ)`. Para `n≥3` ímpar, defina `a=cos(π/n)`, `d=1−a`, `c=(0,d,d²)/(1+d²)` e `R=1/√(1+d²)`. Como `R²=1−||c||²` e `||b||=1`, resulta `R²−||b−c||²=2c_y(1−z)(z+a)`, com `z=cos θ`. A identidade vale para qualquer ângulo real. Na grade ímpar, `z≥−a`, e a igualdade ocorre exatamente nos índices `0,(n−1)/2,(n+1)/2`. Por exemplo, em `θ=π−π/(2n)` ocorre `−1<z<−a` e o ponto fica fora da bola.

Para os três pontos de contato, tome `u_k=(b_k−c)/R` e `M_k=α_k(I+u_k·σ)/2`, com `α_+=α_−=1/((1+a)(1+d²))` e `α_0=2−2α_+`. Os demais `M_k` são nulos. As relações `Σα=2` e `Σαb=2c` dão `ΣM=I`. O operador dual `Y=((1+R)I+c·σ)/(2n)` é viável pela inclusão discreta na bola. A diferença `Y−ρ_k/n=(RI−(b_k−c)·σ)/(2n)` aniquila os elementos da POVM de suporte. Assim os valores coincidem. Para qualquer outra POVM ótima a soma das parcelas positivas `tr((Y−ρ_k/n)M_k)` também é zero. Segue que cada elemento tem suporte no núcleo correspondente. Fora dos contatos a folga é definida positiva. Nos três contatos, a normalização determina os pesos de forma única porque os pontos são afim-independentes. Isso usa os certificados explícitos e dualidade fraca. Para o caso singleton, `Y=ρ_0` e `M_0=I` são ótimos. `Y=I` tem uma direção de folga nula nesse caso, ao passo que `Y=2I` é estritamente viável. Para `n` par, o par de estados antipodais nos polos e `Y=I/n` dão `2/n`.

**DERIVED · SRM.** Para `n≥3`, a média das densidades é `I/2+σ_y/4`. A probabilidade individual da SRM é `(A+B y_k)²/n`, com `A=1+1/√3` e `B=1/√3−1`. A média de `y_k` é `1/2`. A de `y_k²` é `3/8`, exceto em `n=4`, quando vale `1/2`. Isso dá a expressão geral e a exceção implementadas. Como `y_k∈[0,1]`, o mínimo da SRM é pelo menos `4/(3n)`. Esse é um limite inferior para a recuperabilidade minimax, cujo ótimo ficou fora do ensaio. [Registro histórico e comparação de critérios](../../../hale-q-capacity-2026-10.md)

## Controles e correções Q1b

| Revisão | Evidência nesta entrega parcial |
|---|---|
| R01 | Unicidade pela folga positiva analítica. As menores folgas duais fora do suporte, em unidades do dual com prior, são 3,34e−6, 9,77e−8, 2,95e−9, 9,58e−10 e 8,69e−11 para `n=31,63,127,159,257`. |
| R02 | Intervalos corrigidos para o déficit abaixo. A tolerância declarada pelo solver e seu status foram registrados separadamente. |
| R03 | Folga complementar pela soma de termos positivos e certificados explícitos. `2I` estritamente viável também em `n=1`. |
| R04 | O registro de outubro mantém os valores históricos da SRM e inclui uma tabela com o ótimo. |
| R05 | A identidade vale em ângulos reais. O teste distingue a grade ímpar de pontos da curva contínua fora da bola. |
| R06 | Colisão na referência, injetividade equatorial e ortogonalidade da base do lattice verificadas separadamente. |
| R07 | Acerto médio ótimo, acerto SRM, Holevo, informação acessível, fidelidade, recuperabilidade individual e minimax ficam distintos no registro. |
| R08 | O certificado de três endereços usa `(14/15,8/15,8/15)`, `c=(0,2/5,1/5)` e `R=2/√5`. A edição revisada registra três referências com metadados conferidos. A originalidade bibliográfica permanece pendente. |

## Tolerâncias e resultados numéricos

**OBSERVED.** Os 257 casos dos certificados foram comparados com tolerância de `10⁻¹²` para norma espectral de completude e autovalores do primal, na escala onde `||I||₂=1`. A viabilidade dual usa `nY−ρ_k` para comparar com estados de norma 1, e o gap é escalado por `n` nas asserções. A norma de Frobenius é usada na verificação de hermiticidade de cada efeito e no resíduo de folga complementar. Os três controles de regressão detectam peso errado, teto ímpar incorreto e fórmula errada da SRM em quatro endereços.

**OBSERVED.** CVXPY formula separadamente o primal e o dual hermitianos complexos sem ponto inicial analítico nem imposição de suporte. As variáveis usam objetivos multiplicados por `n` para melhorar a escala. A SOCP minimiza a maior distância no espaço de Bloch e depende dessa redução geométrica. Clarabel foi executado para `n=1…31,63,64,65`. Os parâmetros de cada tentativa, avisos e `optimal_inaccurate` constam do JSON. Esse status ocorreu em 1 primal, 23 duais e 16 SOCPs.

| Diagnóstico | Certificados analíticos | Soluções SDP brutas |
|---|---:|---:|
| Máximo de `||ΣM−I||₂` | 3,33e−16 | 1,10e−11 |
| Menor autovalor primal | −1,03e−16 | −6,63e−12 |
| Menor folga dual na escala `nY−ρ` | −4,45e−16 | −1,83e−10 |
| Máximo gap primal-dual absoluto em probabilidade | 1,11e−16 | 1,01e−11 |

Os desvios absolutos máximos da fórmula em SDP foram 3,43e−12 (primal) e 1,23e−11 (dual). Na SOCP, o máximo erro absoluto do raio foi 8,82e−12 e a maior violação bruta das distâncias foi 6,16e−9. A proximidade de uma função objetivo, por si só, não caracteriza a resolução.

**DERIVED · reparo.** No primal, distribui-se `I−ΣM` uniformemente. Depois soma-se `sI` a cada elemento e divide-se o conjunto por `1+ns`, com `s` cobrindo o autovalor mais negativo e uma margem de máquina. No dual escalado, soma-se um múltiplo de `I` que cobre o menor autovalor das folgas. Esses reparos dão viabilidade em aritmética exata quando o deslocamento é um limite para o erro pertinente. Os valores aqui são aproximações de limites viáveis com margem em ponto flutuante, acompanhadas dos resíduos após o reparo. A SOCP usa como limite superior a maior distância ao centro encontrado e, como limite inferior, a raiz da variância ponderada dos pontos com pesos não negativos normalizados a partir dos multiplicadores. A soma ponderada das distâncias quadradas a qualquer centro é ao menos essa variância.

O critério operacional de resolução exige um intervalo corrigido para `2/n−P_opt` estritamente positivo, contendo o déficit analítico estável e com largura de até 25% desse déficit. Com esse critério, os 17 casos ímpares medidos (`3,5,…,31,63,65`) resolveram o déficit tanto no SDP quanto na SOCP. Por exemplo, em `n=65` o déficit analítico é 1,0489944434e−8 e o intervalo SDP foi aproximadamente [1,0489929439e−8, 1,0490665187e−8]. Casos ímpares fora dessa amostragem ficaram **NOT TESTED** pelo solver. Os limites usam ponto flutuante, sem certificação intervalar rigorosa. Execução em hardware quântico e prova mecanizada ficaram fora da campanha.

## Comandos

A partir da raiz do checkout. Os pacotes de validação ficam em ambiente temporário.

```bash
python -m venv /tmp/q1b-venv
. /tmp/q1b-venv/bin/activate
python -m pip install numpy==2.5.5 cvxpy==1.9.4 clarabel==0.11.1 pytest==9.2.0
python -m compileall -q quantum hsl post-quantum tests
python -m pytest tests/test_optimal_discrimination.py -v
python -m pytest tests/test_optimal_discrimination.py -q -k test_control
python -m pytest tests/ --ignore=tests/pqc -q
python -m quantum.validate_optimal_discrimination --output docs/research/evidence/hale-q-q1/validation
```

A suíte padrão importa apenas NumPy. A execução numérica usa CPU e ponto flutuante. [Manifesto](manifest.json) · [Certificados](certificates.json) · [SDP e SOCP](sdp-results.json) · [Log de execução](run.log)
