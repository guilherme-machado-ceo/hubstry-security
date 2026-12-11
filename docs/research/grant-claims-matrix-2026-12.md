# CLAIMS-01 — Matriz de alegações para editais e prospecção

**Data de corte:** 2026-12-11 (BRT). **Estado:** proposta documental para revisão do Manus e decisão do pesquisador principal.  
**Base congelada da main:** `1282148b083f5fd0bbcd99681bab123010fa5346` (merge #47).  
**Projeto:** Hubstry Security — Guilherme Gonçalves Machado.  
**Escopo:** comunicação técnica baseada em evidência; não é auditoria de segurança, parecer jurídico, certificação, confirmação independente de resultados ou decisão de TRL.

## 1. Como usar

Cada linha delimita a redação admissível **no estado documentado**. A elegibilidade e o TRL exigidos por cada edital devem ser avaliados separadamente. Uma alegação condicional deve trazer sua condição junto ao texto, inclusive em slides e formulários. Não se use um resultado de branch Draft como entrega integrada. Os exemplos de redação não constituem garantia contratual de desempenho.

Classificações:

- **INTEGRADO / OBSERVADO-CI:** artefato na main e execução remota registrada, limitada ao cenário e ambiente.
- **HISTÓRICO:** observação ou evidência arquivada; não significa reexecução atual ou reprodução independente.
- **DERIVED / OBSERVED:** resultado matemático derivado no corpus ou verificação numérica relatada; não valida hardware, segurança ou novidade.
- **DRAFT / PENDENTE:** pesquisa ainda não integrada ou sem revisão final; não usar como resultado comercial estabelecido.
- **NÃO TESTADO / NÃO ESTABELECIDO:** lacuna, não prova negativa universal.
- **CONTEXTO EXTERNO:** fato sustentado por fonte primária externa; não evidencia capacidade da Hubstry.

Esta missão consultou documentos, metadados das PRs e o estado dos respectivos runs. Não reexecutou testes, campanhas, hashes, demonstrações nem provas. Não alterou qualquer fonte de evidência. O status dos runs não substitui a leitura dos logs nem a revisão técnica original.

## 2. Proveniência congelada

| ID | Entrega e estado em 11/12 | Head revisado | Commit de merge na main | CI do head |
|---|---|---|---|---|
| E01 | [#42 MVP-00](https://github.com/guilherme-machado-ceo/hubstry-security/pull/42) — integrada | `1306a37d69675d08e58a52eeeefa0ab76e6029f7` | `01635a29e8ac3313748c2cc2c8b7a583aaa33d5d` | [48781312675](https://github.com/guilherme-machado-ceo/hubstry-security/actions/runs/48781312675), success |
| E02 | [#43 M5c-00](https://github.com/guilherme-machado-ceo/hubstry-security/pull/43) — integrada | `b859ec1b1d7685ad1da1e5dc16170657859e8e56` | `db7f8337ab1f6d4e1faad9ca99b800d84e79a9a5` | [48784069392](https://github.com/guilherme-machado-ceo/hubstry-security/actions/runs/48784069392), success |
| E03 | [#46 MVP-01](https://github.com/guilherme-machado-ceo/hubstry-security/pull/46) — integrada | `c776f82092b6c74249e9e24afb19d4471678dc8b` | `a6a5afc06d47e2cf6472f761900bc180e172f795` | [48798136646](https://github.com/guilherme-machado-ceo/hubstry-security/actions/runs/48798136646), success |
| E04 | [#47 M5d-00](https://github.com/guilherme-machado-ceo/hubstry-security/pull/47) — integrada | `01828d8facb1a62e28a0f806179c084810462557` | `1282148b083f5fd0bbcd99681bab123010fa5346` | [48803643011](https://github.com/guilherme-machado-ceo/hubstry-security/actions/runs/48803643011), success |
| E05 | [#44 LIT-01](https://github.com/guilherme-machado-ceo/hubstry-security/pull/44) — aberta/Draft | `0638d66df16223ddbba52725f220fc269be4c020` | — | [48784998703](https://github.com/guilherme-machado-ceo/hubstry-security/actions/runs/48784998703), success |
| E06 | [#45 HALE-Q3-R1](https://github.com/guilherme-machado-ceo/hubstry-security/pull/45) — aberta/Draft | `67699cffda0dfff5a8eb1ea89959b00fe5b515bd` | — | [48788576340](https://github.com/guilherme-machado-ceo/hubstry-security/actions/runs/48788576340), success |

Fontes internas no checkout congelado (links relativos, interpretados na base acima): [STATUS](../STATUS.md), [MVP-00](../mvp/MVP-00.md), [MVP-01](../mvp/MVP-01.md), [M5b](hsl-v2-dlt-gate-a-2026-12.md), [M5c-00](hsl-v2-dlt-m5c-00.md), [M5d-00](gate-a-trl4-readiness-2026-12.md), [Q1b](hale-q-optimal-discrimination-2026-12.md), [Q2b](hale-q-minimax-discrimination-2026-12.md), [capacidade HALE-Q](hale-q-capacity-2026-10.md).

**Cuidado com diferenças de atualização:** STATUS conserva descrições históricas (inclusive DLT planejado e não reivindicação de autenticação mútua). Não convertê-las em reivindicações gerais nem apagar o histórico; para a demonstração específica usar os documentos MVP-00/01 e a matriz M5d-00. Para comunicação externa, preferir “execução bilateral observada do fluxo de autenticação” em vez de “autenticação mútua formalmente provada”. M5d-00 contém ainda uma frase residual sobre integração futura do MVP-01, contradita por seu próprio registro de merge; prevalecem os metadados E03/E04, sem alterar o documento.

## 3. Matriz de alegações — segurança e prontidão tecnológica

| ID / classificação | Afirmação e evidência | Redação permitida | Redação proibida ou excessiva | Limitação / validação pendente |
|---|---|---|---|---|
| C01 — CONTEXTO EXTERNO + INTEGRADO | FIPS 204 especifica ML-DSA; E01/E03 usam ML-DSA-65 real por liboqs. | “Pesquisa de autenticação experimental baseada em assinaturas ML-DSA-65, algoritmo da família padronizada pelo NIST.” | “Produto certificado pelo NIST/FIPS”, “PQC garante segurança”, “protocolo aprovado pelo NIST”. | Padronização do algoritmo não valida a implementação, o protocolo nem o módulo criptográfico. Revisão externa e avaliação de implantação pendentes. |
| C02 — INTEGRADO / OBSERVADO-CI | E01, CLI `python -m demo.hsl_auth_v2`; handshake de três mensagens com backend real e JSON opcional. | “Demonstrador experimental local, reproduzível sob dependências documentadas, com execução atual distinguida de consulta histórica.” | “Produto em produção”, “benchmark”, “qualificação independente”. | Uma execução por invocação; sem backend, falha explícita e sem fallback; não há inferência para ambiente representativo. |
| C03 — INTEGRADO / OBSERVADO-CI | E03, CLI `python -m demo.hsl_auth_v2_two_node --json`; dois processos independentes, TCP 127.0.0.1, porta efêmera, chaves efêmeras, confirmação bilateral. | “Demonstrador local de dois nós executa o fluxo existente com ML-DSA-65 real e verifica concordância do identificador público da sessão.” | “Rede distribuída de produção”, “interoperabilidade ampla”, “prova de autenticação mútua”, “canal confidencial”. | Mesmo host, mesma implementação, chaves públicas coordenadas fora do socket do protocolo; session_id não é chave, o fluxo não estabelece por si confidencialidade. Revisão criptográfica e ambiente externo pendentes. |
| C04 — INTEGRADO / OBSERVADO-CI | E03, testes positivos e dez cenários negativos de falhas controladas no job PQC. | “Cobertura de falhas do demonstrador em condições controladas, incluindo rejeição de assinaturas inválidas e encerramento de processos.” | “Resistente a todos os ataques”, “pen test certificado”, “Gate A completo”. | Não é campanha DLT, cobertura exaustiva nem teste em rede pública. Atribuição de timeout, relógios e exemplo documental tiveram ressalvas menores na reauditoria; portabilidade Windows não estabelecida. |
| C05 — INTEGRADO / OBSERVADO-CI | E01–E04, runs bem-sucedidos no GitHub Actions; job PQC com backend obrigatório. E03 possui registros de 201 testes PQC aprovados e 880 gerais aprovados, 7 skips. | “Validação automatizada remota registrada por commit, com suíte PQC exigindo backend real.” | “Todos os testes imagináveis passaram”, “CI prova segurança”, somar contagens de runs como amostras independentes. | Contagens correspondem ao run E03 e ao seu escopo, não a um benchmark nem a uma certificação. Os checks comprovam somente as verificações executadas. |
| C06 — HISTÓRICO | M5b; critérios positivos reduzidos POS-01, CAP-02a e TRANSPORT-SPLIT; quatro campanhas positivas arquivadas e uma execução com backend ausente. | “O laboratório experimental conserva registros de ensaios positivos reduzidos em condições controladas.” | “Campanha integral de qualificação”, “rede representativa”, “saturação de identidade comprovada”. | Não extrapolar os veredictos. Algumas escritas de aplicação foram divididas, sem inferir segmentação física TCP. Controles negativos, saturação e demais critérios pendentes. |
| C07 — INTEGRADO / HISTÓRICO | E02, contrato estruturado de timeout e reanálise somente leitura de cinco pacotes com comparação de bytes/veredictos. | “Correção do contrato de evidências e regressão de reanálise de registros arquivados.” | “Validação de toda a procedência histórica”, “novo ensaio de timeout real”, “R02 integral fechado”. | Emissores reais não produzem todos os campos; limitação de procedência de `.gitattributes` histórica permanece; reanálise não é reprodução independente. |
| C08 — INTEGRADO / PLANEJAMENTO | E04, matriz das lacunas R01, R02 real, R03, R06 e GA-05. | “Plano auditável de preparação para futura qualificação laboratorial, com critérios objetivos e lacunas identificadas.” | “Gate A concluído”, “Gate B iniciado”, “TRL 4 confirmado”. | R01, R03, R06 pendentes; R02 parcial; GA-05 não testado no motor. Campanhas inéditas, critérios pré-registrados e revisão independente ainda necessários. |
| C09 — NÃO ESTABELECIDO | STATUS identifica v2 experimental, sem revisão criptográfica externa; M5d-00 exclui produção e interoperabilidade ampla. | “Protótipo de pesquisa para colaboração técnica e avaliação de viabilidade em IoT/telecom/identidade de dispositivos.” | “Substitui TLS”, “compatibilidade com qualquer equipamento”, “produto pronto para clientes”, “segurança de produção”. | Gestão de confiança/identidades, integração com implementadores externos, análise de ameaças e desempenho representativo pendentes. Não prometer métricas em dispositivos restritos. |
| C10 — HISTÓRICO | STATUS e relatório F-01b registram 6792 bytes no fio para v2, medição em uma VM; v1 PSK-HMAC 236 bytes. | “Medição experimental registrada de tamanho do handshake nas condições do F-01b.” | “Handshake PQC de ~200 B”, “mais leve/rápido que TLS”, “redução de energia ou custo comprovada”. | A meta histórica de ~200 B não foi atingida com ML-DSA-65. Não comparar v1/v2 como equivalentes em segurança. Benchmark em hardware-alvo pendente. |
| C11 — NÃO ESTABELECIDO | STATUS, formalização e trilha quântica separada; `post-quantum/rho3_bound.py` bloqueado. | “Propriedades de segurança e maturidade seguem em investigação.” | Citar resultados do módulo bloqueado, “prova de resistência a adversário quântico”, “implementação criptográfica validada”. | Revisões e provas específicas com hipóteses explícitas, além do desbloqueio formal do módulo, quando aplicável. |

## 4. Matriz de alegações — investigação quântica e anterioridade

| ID / classificação | Afirmação e evidência | Redação permitida | Redação proibida ou excessiva | Limitação / validação pendente |
|---|---|---|---|---|
| C12 — DERIVED / OBSERVED | Q1b e capacidade, na base: ensemble de qubits da família de referência, prior uniforme, uma cópia; ótimo médio 2/n para n par. | “Pesquisa matemática documenta limites de discriminação de um conjunto específico de estados de qubit.” | “Todos os rótulos são recuperados perfeitamente”, “codificação supera limites quânticos de informação”. | Acerto médio não equivale ao pior acerto individual; Holevo é limite superior, não informação necessariamente acessível. Revisão matemática externa pendente. |
| C13 — DERIVED / OBSERVED | Q2b na base: minimax 3/5 (n=3), 4/9 (n=4), limite nP = 3√6/4 na família de referência. | “Resultados analíticos e verificações numéricas documentados para uma família específica, sob hipóteses explícitas.” | “Teorema novo confirmado pela comunidade”, “vantagem quântica geral”. | Não extrapolar para outras codificações, modelos de ruído, hardware ou aplicações criptográficas. LIT-01 é Draft e originalidade não estabelecida. |
| C14 — DRAFT / PENDENTE | E06: Q3-R1 enumeração balanceada, n=4,8,12; o relatório da PR registra P máximo de referência igual a 3/4 em n=4 e inferior nos demais, controle equatorial acima de 3/4. | “Investigação determinística em revisão compara uma codificação fixa com controles clássicos e quânticos.” Se necessário, informar resultados somente como preliminares e limitados à PR. | “HALE-Q demonstrou vantagem quântica”, “nenhuma vantagem é possível para qualquer n”, “resultado já integrado”. | PR aberta; auditoria matemática e decisão humana pendentes. Modelo balanceado 2→1 com recursos fixados, não discriminação global nem hardware. Q3 original não produziu relatório científico. |
| C15 — DRAFT / PENDENTE | E05: 15 referências exploratórias e mapa de anterioridade; correspondências específicas Viviani e resolvente, com diferenças de problema. | “Revisão exploratória de anterioridade em elaboração ajuda a delimitar contribuições e hipóteses.” | “Originalidade/patenteabilidade confirmada”, “primeiro método”, “revisão sistemática”, “validação independente pelo GPT”. | Autoverificação interna abaixo; revisão do Manus e externa/humana pendentes. Ausência de correspondência localizada não prova novidade. |
| C16 — NÃO TESTADO nesta base | MATH-01/Q4, hipóteses autorais ainda em investigação. | “Investiga-se a robustez de codificações e propriedades matemáticas derivadas do endereçamento harmônico.” | “Robustez comprovada”, “correção de erros quânticos”, “execução em QPU”, “produto quântico”. | Nenhuma conclusão dessas frentes incorporada à base congelada. Separar completamente da trilha PQC: assinatura pós-quântica em CPU não é execução quântica. |

## 5. Autoverificação documental limitada da LIT-01

E05 contém exatamente três documentos na PR: relatório, BibTeX e log de busca. O SHA e o estado Draft foram reconferidos. Na leitura dos três arquivos desse SHA, foram identificadas 15 chaves BibTeX (13 DOIs, dois registros apenas arXiv); todas as chaves e os 13 identificadores DOI constam no relatório. Essa checagem é de consistência de registro, não nova validação independente da totalidade da bibliografia. A verificação de fontes primárias registrada na LIT-01 continua sendo a base dos demais registros; não foi repetida uma busca extensa nem prometida cobertura exaustiva.

Duas conferências dirigidas nesta missão:

1. **Rybotycki et al.** — [Scientific Reports 15, 43201 (2025), DOI 10.1038/s41598-025-27248-7](https://doi.org/10.1038/s41598-025-27248-7); [arXiv:2404.06792, PDF](https://arxiv.org/pdf/2404.06792), p. 2, parágrafo imediatamente anterior à Fig. 1: confirma vetores opostos na curva de Viviani, um deles da forma (sin θ cos θ, sin² θ, cos θ). Na versão consultada, eq. (3) é a matriz de probabilidades, não a própria parametrização; preferir o localizador em prosa + Fig. 2. O antecedente geométrico não demonstra equivalência dos problemas minimax. A cronologia completa das versões autorais HALE-Q não foi estabelecida.
2. **Jorgenson, Karlsson e Smajlović** — [J. Math. Anal. Appl. 538, 128454 (2024), DOI 10.1016/j.jmaa.2024.128454](https://doi.org/10.1016/j.jmaa.2024.128454); [arXiv:2305.00202v1, PDF](https://arxiv.org/pdf/2305.00202), §4, eqs. (40)–(42) da versão v1 de maio de 2023: confirma a família de somas do resolvente e extensão meromorfa. A LIT-01 cita eq. (36) de outra versão (30/10/2023); os números dependem da versão. A redução com s = −2/a é algébrica sob hipóteses da subsequência par; não é demonstração do maximizador nem de sua taxa de convergência. Registrar os localizadores precisos em eventual revisão da PR #44; não alterada nesta missão.

Acesso inicial às páginas HTML arXiv falhou; a leitura dos PDFs e páginas editoriais permitiu as verificações acima. Permanecem as limitações de cobertura, leitura integral e validação de originalidade já registradas na LIT-01. Não citar a própria revisão como fonte primária científica.

## 6. Contexto externo: justificativa técnica de oportunidade

- [NIST FIPS 204, 13/08/2024](https://csrc.nist.gov/pubs/fips/204/final) ([DOI](https://doi.org/10.6028/NIST.FIPS.204)): especificação de ML-DSA para assinaturas digitais. Não é certificação do projeto.
- [NIST IR 8547, versão final de outubro de 2026](https://csrc.nist.gov/pubs/ir/8547/final) ([DOI](https://doi.org/10.6028/NIST.IR.8547)): orientação de transição para padrões criptográficos pós-quânticos.
- [NIST Crypto Agility](https://csrc.nist.gov/Projects/crypto-agility) e [CSWP 39](https://csrc.nist.gov/News/2025/considerations-for-achieving-crypto-agility): migração e capacidade de adaptação criptográfica com manutenção de serviços e segurança; dependem do ambiente de implementação.

A oportunidade proposta é pesquisa e integração experimental para reduzir incertezas de migração, não alegação de que o protótipo realiza inventário criptográfico ou negociação/agilidade completa. Evitar prazos universais, predições de quebra iminente, alegações de obrigação legal em uma jurisdição específica ou promessa de proteção absoluta. Não há nesta matriz comprovação de demanda, receita ou interesse confirmado de cliente.

## 7. Texto reutilizável para edital (aproximadamente 190 palavras)

> A Hubstry Security desenvolve pesquisa aplicada em autenticação experimental de dispositivos e comunicação orientada à transição para criptografia pós-quântica. O NIST publicou o padrão FIPS 204 para assinaturas ML-DSA e orientações de transição e criptoagilidade, indicando a necessidade de testar integrações, compreender seus custos e planejar a substituição de mecanismos criptográficos nos sistemas existentes.
>
> O projeto possui dois demonstradores integrados e documentados do HSL Auth v2: uma execução local em processo único e uma execução entre dois processos independentes por TCP loopback, usando ML-DSA-65 real via liboqs. O GitHub Actions registra validações automatizadas com backend obrigatório, incluindo cenários controlados de falha. Um laboratório digital experimental mantém evidências históricas de ensaios positivos reduzidos e um contrato estruturado para análise de eventos. Uma matriz de prontidão identifica lacunas e critérios verificáveis para futura qualificação laboratorial.
>
> Buscamos colaboração com laboratórios, pesquisadores e parceiros de IoT, telecomunicações e integração de identidade de dispositivos para executar validações controladas, revisar a segurança e medir desempenho em ambientes representativos. A investigação paralela em endereçamento harmônico de estados quânticos é uma frente científica independente da autenticação pós-quântica.
>
> O projeto não reivindica segurança de produção, certificação, vantagem quântica ou TRL 4 atingido. O objetivo da colaboração é produzir evidências auditáveis que sustentem decisões futuras de maturidade e integração.

## 8. Três evidências prioritárias para a reunião técnica

1. **Demonstração bilateral real (E03):** abrir PR #46, documentação MVP-01 e run 48798136646. Demonstrar via ambiente remoto preparado e sem segredos; apresentar saída JSON identificada como observação de uma execução, jamais como certificação. Ausência de backend é falha explícita.
2. **Rastreabilidade de evidência (E02 + M5b):** abrir PR #43, contrato estruturado de timeout e reanálise histórica. Explicar que a campanha foi reduzida e que a procedência não foi completamente revalidada.
3. **Próximo marco verificável (E04):** mostrar a matriz M5d-00, suas dependências e lacunas R01/R03/R06/R02 real/GA-05. Propor colaboração de laboratório para fechar requisitos específicos, sem atribuir TRL antecipadamente.

Para atividades estritamente científicas, apresentar Q1b/Q2b como resultados internos documentados e o status Draft de E05/E06; não confundir essa apresentação com prova de viabilidade comercial.

## 9. Critério de fechamento da CLAIMS-01

O pesquisador principal e o Manus devem validar o conteúdo e o SHA antes do merge manual. Antes de cada submissão, conferir o estado da main, PRs e runs, regras do edital, titularidade/licenças para eventual exploração comercial, ambiente de demonstração, e a data dos fatos externos. Atualizar a matriz apenas diante de evidência nova revisada. Não usar a aprovação desta documentação como promoção de Gate A, Gate B, TRL, segurança, originalidade ou validação independente.
