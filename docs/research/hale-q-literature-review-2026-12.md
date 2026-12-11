# LIT-01 — HALE-Q: revisão bibliográfica exploratória e mapa de anterioridade

**Data:** 11/12/2026 (BRT). **Estado:** DRAFT — procedência, cobertura e coerência a revisar pelo Manus; confirmação humana/externa pendente.  
**Direção científica:** Guilherme Gonçalves Machado. Trabalho documental assistido por ChatGPT.  
**Base do repositório:** `01635a29e8ac3313748c2cc2c8b7a583aaa33d5d` (main após PR #42).
**LIT-01-R1:** localizadores Rybotycki/Jorgenson conferidos na revisão documental
da CLAIMS-01 (PR #49), assistida por IA; essa conferência não substitui revisão
humana ou externa. A revisão continua exploratória e DRAFT.

## 1. Escopo e limites

Esta revisão exploratória, não sistemática nem meta-análise, expande a lista inicial de nove leads para 15 referências selecionadas por pertinência. A nota inicial serviu apenas à descoberta: as fontes externas abaixo, e não essa nota, fundamentam as decisões. Não se certifica originalidade, prioridade jurídica, patenteabilidade, vantagem computacional, segurança ou TRL. Nenhuma prova ou execução dos projetos foi reexecutada nesta sprint; não se consultaram os trabalhos ainda em execução nas branches MATH-01 ou Q3-R1.

O protocolo, consultas, rastreamento, acessos e limitações constam em [log de busca](hale-q-search-log-2026-12.md). A [bibliografia BibTeX](hale-q-references.bib) representa as edições identificadas; quando a situação editorial de uma versão publicada não foi confirmada, cita-se o preprint oficial, sem atribuir DOI editorial. A leitura dirigida de trechos e resumos não equivale à leitura integral nem à verificação independente das provas.

Corpus interno: [Q1b](hale-q-optimal-discrimination-2026-12.md), [Q2b](hale-q-minimax-discrimination-2026-12.md) e [capacidade](hale-q-capacity-2026-10.md); estados no módulo `quantum/minimax_discrimination.py`. A Q3-R1 é tratada como missão em curso, sem presumir seus resultados.

## 2. Síntese dos três eixos

### A. Discriminação de estados e prior menos favorável

Eldar et al. (2003) mostram que a otimização de detecção de erro mínimo admite uma formulação SDP; as condições de otimalidade e a geometria de qubits também têm antecedentes em Samsonov (2009) e Bae/Bae–Hwang (2013). A técnica primal-dual, a redução geométrica e a discriminação de erro médio em qubits não são novidades por si.

D'Ariano et al. (2005), §§ II–III, tratam discriminação minimax sem prior conhecida, inclusive N estados. Łuczak (2025), Teorema 9, estabelece a relação minimax–Bayes e prior menos favorável sob condições gerais. Esses resultados não demonstram, sem especialização adicional, a fórmula da Q2b, sua unicidade ou seus valores. Distinga Q1 (prior uniforme/erro médio) de Q2b (pior acerto individual).

**Antecedente direto da geometria.** Rybotycki et al. (2025; DOI
10.1038/s41598-025-27248-7), na versão editorial de 05/12/2025, descrevem na
seção de representação de Bloch, no parágrafo anterior à Fig. 1, vetores de
medição da forma (sin φ cos φ, sin² φ, cos φ) e vetores de preparação com o
sinal oposto; a Fig. 2 oferece apoio visual. A eq. (3) é a matriz de
probabilidades F_kj = Tr(M_k P_j), não a parametrização. O arXiv:2404.06792 é
registrado sem fixar a versão do preprint. Esta é a mesma parametrização
geométrica que aparece na Q1b, §5.1. O objetivo, o conjunto finito de ângulos e
as medidas são distintos. A identificação é suficiente para afastar qualquer
alegação de exclusividade da parametrização na literatura publicada; não
estabelece a cronologia completa dos trabalhos do autor HALE-Q e não invalida
os teoremas de discriminação para a grade específica.

### B. Identidades finitas e convergência

Jorgenson et al. (2024) tratam o resolvente do círculo discreto com expressões racionais em polinômios de Chebyshev. Smajlović et al. (preprint 2024) desenvolvem relações com polinômios de Fibonacci e Lucas; sua §3.1 cita diretamente Jorgenson e sua §4 usa somas deslocadas. A versão pública fixada é arXiv:2305.00202v1, §4, eqs. (40)–(42), para a família de somas do resolvente e a extensão meromorfa. A eq. (36) é mantida somente como localizador da versão de autor de 30/10/2023; a numeração depende da versão. Tomando os pontos coincidentes e torção zero, temos o resolvente diagonal

G_m(s) = (1/m) Σ_{j=0}^{m-1} 1/(s + 2 sin²(πj/m)).

Para a família HALE-Q n=2m, v=(0,a,0), a∈(-1,1), a média da função reduzida vale (1−a²)/m Σ 1/(1−a sin²(πj/m)). Para a≠0, substituindo s=−2/a nessa soma:

F_n(0,a,0)/n = (1−a²)(−2/a) G_m(−2/a).

Para a=0, F_n(0)/n=1. A igualdade de somas é algébrica; s não coincide com os polos. Quando a>0, s<−2: para usar a expressão racional do artigo, é necessário respeitar a extensão meromorfa para fora do semiplano original (justificada pela identidade de funções racionais). Portanto a avaliação da soma univariada é uma especialização de um resolvente conhecido, não uma lacuna bibliográfica em si. Não se atribui a otimização específica do HALE-Q ao artigo.

Trefethen e Weideman (2014), §2, fundamentam a convergência geométrica de quadratura periódica analítica. A passagem ao máximo requer uniformidade numa região que contenha os maximizadores ou uma cota específica via gradiente/concavidade; a taxa em um ponto fixo isolado não prova taxa do ótimo. O limite Q2b e a taxa do maximizador continuam questões específicas de comparação.

### C. QRAC e vantagem de comunicação

Ambainis et al. (2008), Tavakoli et al. (2018) e Carmeli et al. (2020) dão o contexto de RAC clássico/quântico, controle ideal e incompatibilidade das medidas. O valor clássico de referência 3/4 e a estratégia ideal de um qubit com sucesso (1+1/√2)/2 não são novos. Gallego et al. (2010) formalizam testemunhas de dimensão. Rybotycki et al. (2025) dão um antecedente experimental diretamente ligado à geometria de Viviani, mas não ao QRAC restrito desta missão.

Pereira Alves et al. (2023) mostram como distribuições não uniformes modificam a otimização clássica/quântica e documentam RAC-tools (Apêndice B). Essa abordagem pode servir como referência de metodologia ou controle independente; não é uma prova sobre a enumeração de rótulos HALE-Q. Preservar quatro rótulos de igual frequência, escolha uniforme do bit, ausência de canal lateral/emaranhamento e condições iguais de aleatoriedade compartilhada. Separar a estratégia com preparação fixa da otimização global de preparações. Incompatibilidade é necessária para a vantagem no cenário estudado por Carmeli, não garantia de vantagem para uma família de estados fixa. Não interpretar evidência de simulação como execução física.

## 3. Matriz de anterioridade por alegação

Legenda: **G** = método/resultado geral conhecido; **E** = equivalência específica identificada; **P** = parcialmente relacionado/diferente; **NL** = nenhuma correspondência localizada nas consultas declaradas, não originalidade; **NT** = contribuição em curso ou não testada. Confiança refere-se à classificação bibliográfica, não à validade da prova HALE-Q.

| Alegação / fonte interna | Hipótese e domínio | Fonte mais próxima | Status | Diferença ou pendência | Confiança |
|---|---|---|---|---|---|
| Estados de referência, curva de Viviani (Q1b §5.1) | Qubit puro, θ na grade uniforme | rybotycki2025, seção de Bloch, prosa anterior à Fig. 1 e Fig. 2; eq. (3) é matriz de probabilidades | E: parametrização geométrica | Grade de n endereços e objetivo de discriminação não são os da testemunha de dimensão. Cronologia autoral pendente. | Alta |
| Q1b, SDP primal-dual e certificados | Erro mínimo, prior uniforme | eldar2003, §IV; bae2013, §2.3 | G | Especializar na curva e grade; novidade não reside no SDP. | Alta |
| Q1b, valor ótimo par 2/n e ímpar (1+R_n)/n, R_n=(1+(1−cos(π/n))²)^(-1/2) | Uma cópia, n estados equiprováveis | baeHwang2013; samsonov2009 | P/NL | Método geométrico conhecido; fórmula dessa grade e certificados específicos não localizados. Comparação integral dos artigos pendente. | Média |
| Q2b, minimax/least favourable prior e condições de otimalidade | Pior acerto individual, POVM | dariano2005, §§II–III; luczak2025, Teorema 9 | G | Aplicação específica e certificados. | Alta |
| Q2b, P_minimax = 2/max F_n, F_n(v)=(1−||v||²) Σ1/(1−v·b_k) | Família HALE-Q, n≥3, máximo interior | dariano2005; luczak2025; samsonov2009 | P/NL | Não se encontrou a expressão específica; derivação pode ser consequência de condições gerais. | Média |
| Q2b, unicidade de maximizador, prior, POVM e dual | Hipóteses de concavidade estrita e máximo interior | luczak2025; bae2013 | P/NL | Não inferir unicidade do teorema minimax geral; verificar especialista. | Média |
| MATH-01, soma finita para n par | v=(0,a,0), n=2m, a∈(-1,1) | jorgenson2024, arXiv:2305.00202v1 §4, eqs. (40)–(42); eq. (36) somente na versão de autor de 30/10/2023; smajlovic2024, §3.1 | E: soma por reparametrização | Otimização e classificação do máximo continuam distintas da avaliação da soma. | Alta para reparametrização |
| Q2b, limite n·P_minimax=3√6/4 | n→∞ na família de referência | trefethen2014 | P/NL | Quadratura é técnica conhecida; constante específica não localizada. | Média |
| MATH-01, taxa/efeito do módulo 4 no ótimo | Subsequência par, ótimo univariado | jorgenson2024; trefethen2014 | P/NT | A própria soma tem precedentes; taxa e sinal para o máximo exigem prova, não inspecionada nesta sprint. | Média |
| Q3-R1, baselines clássico e quântico ideal e objetivo médio | RAC 2→1, recursos explicitados | ambainis2008; tavakoli2018 | G | Controle metodológico, não diferencial do HALE-Q. | Alta |
| Q3-R1, relação entre P e normas das somas de Bloch | Estados fixos, rótulos e bit balanceados, medida binária ótima | carmeli2020; alves2023 | P | A técnica de otimização é conhecida; confronto exato das fórmulas sob as mesmas hipóteses ainda pendente. | Média |
| Q3-R1, desempenho específico n=4,8,12, rotulações fixas/ótimas | Família congelada, enumeração balanceada | ambainis2008; alves2023; rybotycki2025 | P/NT | Não atribuir valor a n=8,12 sem evidência da missão; nenhum resultado geral inferido. | Baixa para novidade |

## 4. Referências validadas

As chaves correspondem ao arquivo BibTeX. Para cada registro, indicamos a edição confirmada, localizador e nível de leitura efetiva.

### R1 — dariano2005 (eixo A)
D'Ariano, Giacomo Mauro; Sacchi, Massimiliano Federico; Kahn, Jonas (2005). *Minimax quantum-state discrimination*. Physical Review A 72, 032310. [DOI](https://doi.org/10.1103/PhysRevA.72.032310) [arXiv](https://arxiv.org/abs/quant-ph/0504048)

- Pertinência/localizador: Seções II–III: minimax, relação Bayesiana e programação convexa.
- Acesso/estado: Integral consultado em trechos (arXiv/versão de autor); veículo confirmado.

### R2 — luczak2025 (eixo A)
Łuczak, Andrzej (2025). *Quantum decision theory—minimax approach*. Quantum Information Processing 24, 310. [DOI](https://doi.org/10.1007/s11128-025-04924-1) 

- Pertinência/localizador: Teorema 9: existência de prior menos favorável nas hipóteses de compacidade e continuidade; Teoremas 16 e 16′ tratam estratégias simples de estados puros.
- Acesso/estado: Integral aberto consultado nos teoremas e referências.

### R3 — baeHwang2013 (eixo A)
Bae, Joonwoo; Hwang, Won-Young (2013). *Minimum-error discrimination of qubit states: Methods, solutions, and properties*. Physical Review A 87, 012334. [DOI](https://doi.org/10.1103/PhysRevA.87.012334) 

- Pertinência/localizador: Geometria de qubits e solução com priors iguais; não equivale automaticamente ao minimax.
- Acesso/estado: Resumo do editor consultado; integral não verificado nesta rodada.

### R4 — bae2013 (eixo A)
Bae, Joonwoo (2013). *Structure of minimum-error quantum state discrimination*. New Journal of Physics 15, 073037. [DOI](https://doi.org/10.1088/1367-2630/15/7/073037) [arXiv](https://arxiv.org/abs/1210.2845)

- Pertinência/localizador: Seção 2.3 e Lema 4.1: formulação geométrica e relação entre distâncias.
- Acesso/estado: Trechos do texto do editor consultados; preprint disponível.

### R5 — jorgenson2024 (eixo B)
Jorgenson, Jay; Karlsson, Anders; Smajlović, Lejla (2024). *The resolvent kernel on the discrete circle and twisted cosecant sums*. Journal of Mathematical Analysis and Applications 538, 128454. [DOI](https://doi.org/10.1016/j.jmaa.2024.128454) [arXiv](https://arxiv.org/abs/2305.00202)

- Pertinência/localizador: arXiv:2305.00202v1, §4, eqs. (40)–(42): família de somas do resolvente e extensão meromorfa. A eq. (36) é da versão de autor de 30/10/2023; a numeração depende da versão.
- Acesso/estado: Versão pública v1 e versão de autor consultadas em trechos; publicação confirmada no editor.

### R6 — trefethen2014 (eixo B)
Trefethen, Lloyd N.; Weideman, J. A. C. (2014). *The Exponentially Convergent Trapezoidal Rule*. SIAM Review 56, 385--458. [DOI](https://doi.org/10.1137/130932132) 

- Pertinência/localizador: Seção 2, Fig. 2.1 e Teorema 2.1: raízes da unidade, aliasing e convergência geométrica sob analiticidade.
- Acesso/estado: PDF de autor aberto consultado em trechos; publicação confirmada.

### R7 — ambainis2008 (eixo C)
Ambainis, Andris; Leung, Debbie; Mančinska, Laura; Ozols, Maris (2008). *Quantum Random Access Codes with Shared Randomness*. Preprint arXiv.  [arXiv](https://arxiv.org/abs/0810.2937)

- Pertinência/localizador: QRAC de um qubit, comparação com RAC de um bit e aleatoriedade compartilhada.
- Acesso/estado: ArXiv oficial confirmado, citado como preprint de 2008 (não inferir estado editorial).

### R8 — tavakoli2018 (eixo C)
Tavakoli, Armin; Kaniewski, Jędrzej; Vértesi, Tamás; Rosset, Denis; Brunner, Nicolas (2018). *Self-testing quantum states and measurements in the prepare-and-measure scenario*. Physical Review A 98, 062307. [DOI](https://doi.org/10.1103/PhysRevA.98.062307) [arXiv](https://arxiv.org/abs/1801.08520)

- Pertinência/localizador: QRAC 2→1 com dimensão limitada e self-testing; serve de controle ideal, não valida hardware HALE-Q.
- Acesso/estado: Resumo e introdução consultados; publicação confirmada.

### R9 — carmeli2020 (eixo C)
Carmeli, Claudio; Heinosaari, Teiko; Toigo, Alessandro (2020). *Quantum random access codes and incompatibility of measurements*. EPL 130, 50001. [DOI](https://doi.org/10.1209/0295-5075/130/50001) [arXiv](https://arxiv.org/abs/1911.04360)

- Pertinência/localizador: Vantagem de QRAC e incompatibilidade das medidas no cenário estudado; otimização das preparações é relevante.
- Acesso/estado: Resumo e versão de autor consultados; publicação confirmada em portal institucional.

### R10 — eldar2003 (eixo A)
Eldar, Yonina C.; Megretski, Alexandre; Verghese, George C. (2003). *Designing optimal quantum detectors via semidefinite programming*. IEEE Transactions on Information Theory 49, 1007--1012. [DOI](https://doi.org/10.1109/TIT.2003.809510) [arXiv](https://arxiv.org/abs/quant-ph/0205178)

- Pertinência/localizador: Seção IV: estrutura de medidas ótimas para ensembles puros; formulação SDP para erro médio.
- Acesso/estado: PDF de autor consultado em trechos; DOI impresso no artigo.

### R11 — samsonov2009 (eixo A)
Samsonov, Boris F. (2009). *Minimum error discrimination problem for pure qubit states*. Physical Review A 80, 052305. [DOI](https://doi.org/10.1103/PhysRevA.80.052305) [arXiv](https://arxiv.org/abs/0906.0637)

- Pertinência/localizador: Condições necessárias e suficientes no problema de erro mínimo de N qubits puros, inclusive priors não uniformes.
- Acesso/estado: Resumo do editor e arXiv; integral não analisado em detalhe.

### R12 — smajlovic2024 (eixo B)
Smajlović, Lejla; Šabanac, Zenan; Šćeta, Lamija (2024). *Relations between Chebyshev, Fibonacci and Lucas polynomials via trigonometric sums*. Preprint arXiv.  [arXiv](https://arxiv.org/abs/2403.12516)

- Pertinência/localizador: Seções 3.1 e 4, eqs. (4.2)–(4.4): extensão e aplicações do resolvente de Jorgenson et al.
- Acesso/estado: Preprint arXiv oficial consultado em trechos; versão editorial/DOI não confirmados, não atribuídos.

### R13 — alves2023 (eixo C)
Pereira Alves, Gabriel; Gigena, Nicolas; Kaniewski, Jędrzej (2023). *Biased random access codes*. Physical Review A 108, 042608. [DOI](https://doi.org/10.1103/PhysRevA.108.042608) [arXiv](https://arxiv.org/abs/2302.08494)

- Pertinência/localizador: Seção IV.1 e Apêndice B: otimização com priors enviesadas e RAC-tools, controles metodológicos.
- Acesso/estado: Editor e HTML do arXiv consultados em trechos.

### R14 — gallego2010 (eixo C)
Gallego, Rodrigo; Brunner, Nicolas; Hadley, Christopher; Acín, Antonio (2010). *Device-Independent Tests of Classical and Quantum Dimensions*. Physical Review Letters 105, 230501. [DOI](https://doi.org/10.1103/PhysRevLett.105.230501) [arXiv](https://arxiv.org/abs/1010.5064)

- Pertinência/localizador: Testemunhas de dimensão e interpretação de estatísticas prepare-and-measure.
- Acesso/estado: Resumo do editor e introdução do preprint.

### R15 — rybotycki2025 (eixo A/C)
Rybotycki, Tomasz; Białecki, Tomasz; Batle, Josep; Tworzydło, Jakub; Bednorz, Adam (2025). *Cross-platform certification of the qubit space with a minimal number of parameters*. Scientific Reports 15, 43201. [DOI](https://doi.org/10.1038/s41598-025-27248-7) [arXiv](https://arxiv.org/abs/2404.06792)

- Pertinência/localizador: versão editorial de 05/12/2025, DOI 10.1038/s41598-025-27248-7, seção de Bloch, prosa anterior à Fig. 1 e Fig. 2: vetores de preparação e medição em curvas de Viviani opostas; eq. (3) é matriz de probabilidades, não a parametrização. Testemunha de dimensão, não discriminação minimax.
- Acesso/estado: Versão editorial identificada por DOI consultada nos localizadores; arXiv:2404.06792 registrado sem versão de preprint fixada.

## 5. Recomendações e critério de encerramento

1. Citar expressamente Rybotycki et al. na futura revisão Q1b e nos trabalhos de hardware; comparar cronologia das versões públicas HALE, sem afirmar prioridade.
2. Comparar a saída MATH-01, depois de encerrada independentemente, com o resolvente de Jorgenson e o trabalho de Smajlović; focalizar a otimização, não redescoberta da soma.
3. Ancorar o relatório Q3-R1 em Ambainis, Tavakoli, Carmeli e Alves; qualquer extensão deve citar as restrições específicas dos estados, rótulos e recursos.
4. Submeter as classificações NL à revisão humana/externa, incluindo textos completos de Bae–Hwang e Samsonov e pesquisa de citações com cobertura melhor. Não modificar os relatórios anteriores até revisão.
5. A revisão documental não valida a prova, não qualifica Gate A/B, não promove TRL e não implica aplicação criptográfica.

**Stop:** atingida a cobertura inicial dos três eixos, com antecedentes diretos para geometria, método minimax, soma e QRAC; 15 fontes selecionadas e lacunas registradas. Não se presume saturação bibliográfica. O Manus pode revisar procedência, cobertura e coerência; confirmação de novidade e validade matemática continua pendente de avaliação humana ou externa independente.
