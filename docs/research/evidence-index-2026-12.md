# Hubstry Security — Inventário factual de evidências

## 1. Finalidade e escopo

Este inventário cataloga evidências técnicas e científicas já versionadas ou
publicamente registradas para apoiar editais, grants, prospecção de parceiros,
reuniões técnicas, avaliação interna de prontidão e due diligence técnica
preliminar.

O documento descreve o que cada registro demonstra no seu escopo e o que não
demonstra. Não cria alegações científicas, não inicia investigação, não executa
campanhas e não decide qualificação, Gate A, Gate B, segurança de produção ou
TRL 4.

## 2. Base da análise e método

| Campo | Registro |
| --- | --- |
| Repositório | `guilherme-machado-ceo/hubstry-security` |
| Branch | `research/evidence-index-01` |
| Base SHA | `45b867bef8f3c2b5c2e0921d9821733fe50f85e6` (`origin/main`) |
| Contexto da base | Merge da PR #48 em `main`, após a PR #49 |
| Data da análise | 2026-12-11 |
| Método | Leitura de arquivos versionados, histórico Git e metadados públicos de PR/CI |
| Testes, builds, instalações, campanhas ou reanálises executados nesta missão | Não |
| Artefatos históricos modificados nesta missão | Não |

Fontes consultadas em leitura incluem documentação MVP, relatórios M5b/M5c-00,
matriz Gate A/TRL, artefatos históricos DLT, documentação técnica/científica
versionada, PRs #39, #42, #43, #44, #45, #46, #47, #48 e #49 e seus
registros públicos de checks/CI quando disponíveis.

A análise não acessou documentos privados, não buscou novos papers e não
recalculou hashes, resultados ou provas. Um resultado de CI citado é um registro
público daquele run, não uma nova execução desta missão.

**Atualização de 2026-12-31:** acrescenta a seção 5.10 e altera a linha
“Interoperabilidade” da tabela 5.9, com base em
`74452f185076692f88808df8c139b9eedcbb5ed0`. O restante continua sendo a leitura
de 2026-12-11 e não foi reavaliado.

## 3. Convenções de classificação

### Status permitidos

| Status | Uso neste inventário |
| --- | --- |
| `INTEGRADO` | Registro incorporado em `main` no commit/PR identificados. |
| `PR ABERTA` | Registro público aberto, sem merge confirmado. |
| `DRAFT` | PR aberta marcada como draft. |
| `HISTÓRICO` | Artefato ou resultado registrado de execução passada. |
| `PENDENTE` | Lacuna ou critério reconhecido, ainda sem evidência suficiente de encerramento. |
| `INCONCLUSIVO` | Não há base auditável suficiente para a conclusão solicitada. |
| `NÃO VERIFICADO` | Campo, link, hash ou resultado não pôde ser confirmado nesta leitura. |
| `NÃO APLICÁVEL` | Item não se aplica ao escopo factual desta missão. |

### Categorias permitidas

`CÓDIGO`, `TESTE`, `CI`, `DOCUMENTAÇÃO`, `EXPERIMENTO`, `HISTÓRICO`,
`LITERATURA` e `PLANEJAMENTO`.

### Tipos de afirmação

- **Observação direta no repositório:** arquivo ou histórico presente na base.
- **Resultado de CI:** check/run público concluído para SHA identificado.
- **Resultado experimental:** resultado registrado em artefato histórico; não é
  reexecutado por esta leitura.
- **Resultado derivado:** leitura ou comparação documentada, com limites claros.
- **Interpretação ou hipótese:** não é resultado validado.
- **Não testado/inconclusivo:** sem evidência suficiente ou explicitamente fora
  do escopo observado.

Quando fontes divergem, o inventário registra a divergência sem resolvê-la por
inferência. Para estado de merge e CI, metadados públicos GitHub prevalecem
sobre descrições antigas; para escopo e limitações técnicas, prevalece a
documentação versionada que as declara.

## 4. Resumo executivo

- O repositório contém demonstradores experimentais MVP-00 e MVP-01 integrados
  em `main`, ambos delimitados como demonstração local, não qualificação.
- O DLT possui evidência histórica reduzida e reanalisável, mas Gate A continua
  pendente/não qualificado; Gate B não foi localizado como campanha executada.
- M5c-00 integrou uma correção limitada do contrato de timeout e reanálise
  somente leitura. Não fechou R01, R03, R06, GA-05 ou o restante de R02.
- M5d-00/PR #47 foi integrada como matriz documental de prontidão: mantém Gate
  A `PENDENTE` e TRL 4 não estabelecido.
- CLAIMS-01/PR #49 foi integrada como matriz de precedência para alegações
  externas; suas formulações prevalecem sobre as deste inventário.
- HALE-Q4-00/PR #48 foi integrada como investigação delimitada de robustez
  binária; não é evidência de robustez física geral ou vantagem quântica.
- PR #44/LIT-01 e PR #45/HALE-Q3-R1 estão `DRAFT`, abertas e atrás de `main`;
  seus registros não são parte integrada da base atual.
- MATH-01 não possui branch, PR, relatório, commit, teste ou resultado final
  auditável localizado nesta base; seu estado é `INCONCLUSIVO`.
- Nenhum item catalogado sustenta Gate A concluído, Gate B iniciado, TRL 4,
  certificação, interoperabilidade ampla, segurança de produção, originalidade
  confirmada ou vantagem quântica geral.

## 5. Inventário de evidências

### 5.1 MVP-00

| Campo | Registro factual |
| --- | --- |
| Nome | MVP-00 — demonstrador local HSL Auth v2 |
| Categoria | `CÓDIGO`, `TESTE`, `CI`, `DOCUMENTAÇÃO` |
| Status | `INTEGRADO` |
| PR/branch/head | [PR #42](https://github.com/guilherme-machado-ceo/hubstry-security/pull/42), `feat/mvp-00-demonstrator`, `1306a37d69675d08e58a52eeeefa0ab76e6029f7` |
| Merge | `01635a29e8ac3313748c2cc2c8b7a583aaa33d5d` |
| Arquivos principais | `demo/hsl_auth_v2.py`, `docs/mvp/MVP-00.md`, testes demo/PQC |
| CI/check confirmado | [run 48781312675](https://github.com/guilherme-machado-ceo/hubstry-security/actions/runs/48781312675): syntax, general tests, PQC required-backend e CodeScene concluídos com sucesso no head da PR |
| Método registrado | Um handshake local de três mensagens, codecs estritos e `PQCProvider` existente |

**Demonstra no escopo:** o código cria chaves efêmeras, executa o fluxo HSL Auth
v2 existente com ML-DSA-65/liboqs quando o backend está disponível, exibe
`OBSERVED_CURRENT_RUN`, retorna `session_id` público de correlação e falha
explicitamente sem backend real, sem fallback simulado.

**Histórico separado:** `--historical` não executa criptografia nem handshake.
Ele rotula os dados como `HISTORICAL_OBSERVATION` e lê registros versionados de
`qualification-01` e `backend-absent`.

**Não demonstra:** serviço de produção, segurança comprovada, certificação,
benchmark, qualificação formal, Gate A, Gate B, TRL 4, ambiente representativo
ou interoperabilidade externa.

**Limitações/dependências/pendências:** depende de liboqs/liboqs-python e do
backend ML-DSA-65 real. A documentação limita a execução a um handshake e não
atribui valor de benchmark. O demonstrador não substitui DLT ou revisão
independente.

### 5.2 MVP-01

| Campo | Registro factual |
| --- | --- |
| Nome | MVP-01 — demonstrador HSL Auth v2 de dois nós |
| Categoria | `CÓDIGO`, `TESTE`, `CI`, `DOCUMENTAÇÃO` |
| Status | `INTEGRADO` |
| PR/branch/head | [PR #46](https://github.com/guilherme-machado-ceo/hubstry-security/pull/46), `feat/mvp-01-two-node-demo`, `c776f82092b6c74249e9e24afb19d4471678dc8b` |
| Merge | `a6a5afc06d47e2cf6472f761900bc180e172f795` |
| Arquivos principais | `demo/hsl_auth_v2_two_node.py`, `docs/mvp/MVP-01.md`, testes demo/PQC |
| CI/check confirmado | [run 48798136646](https://github.com/guilherme-machado-ceo/hubstry-security/actions/runs/48798136646): syntax, general tests, PQC required-backend e CodeScene concluídos com sucesso no head da PR |
| Método registrado | Dois processos `spawn`, TCP exclusivamente em `127.0.0.1`, porta efêmera, ML-DSA-65 real no job PQC |

**Demonstra no escopo:** a documentação e os testes registram autenticação HSL
Auth v2 entre dois processos locais independentes, framing limitado do
demonstrador, limpeza de processos/sockets/porta e matriz controlada de falhas
com backend real no job PQC.

**Não demonstra:** ambiente operacional representativo, rede pública,
interoperabilidade com outro implementador, gestão persistente de identidade,
benchmark de throughput/latência, segurança de produção, certificação, Gate A,
Gate B ou TRL 4. TCP loopback é ambiente local de demonstração.

**Limitações/dependências/pendências:** exige backend liboqs ML-DSA-65; o CI
registra execução de checks de código, não uma campanha DLT. Próximas validações
representativas exigiriam escopo próprio e não podem ser inferidas deste MVP.

### 5.3 M5c-00

| Campo | Registro factual |
| --- | --- |
| Nome | M5c-00 — saneamento do contrato de evidências |
| Categoria | `CÓDIGO`, `TESTE`, `CI`, `DOCUMENTAÇÃO`, `HISTÓRICO` |
| Status | `INTEGRADO` |
| PR/branch/head | [PR #43](https://github.com/guilherme-machado-ceo/hubstry-security/pull/43), `validation/hsl-v2-dlt-m5c-00`, `b859ec1b1d7685ad1da1e5dc16170657859e8e56` |
| Merge | `db7f8337ab1f6d4e1faad9ca99b800d84e79a9a5` |
| Documento | `docs/research/hsl-v2-dlt-m5c-00.md` |
| CI/check confirmado | [run 48784069392](https://github.com/guilherme-machado-ceo/hubstry-security/actions/runs/48784069392) e [CodeScene](https://codescene.io/projects/88632/delta/results/8846891) concluídos com sucesso no head da PR |

**Demonstra no escopo:** `legacy_timeout()` foi removido. O contrato de timeout
passa a exigir exatamente um `frame_error`, `TimeoutError` e igualdade de
`node_id`, `role` e `step`. Há regressões para declaração incompleta,
divergência, timeout inesperado, múltiplos erros, ausência de evidência e
instrumentação inválida.

**Registro histórico/reanálise:** a documentação registra reanálise somente
leitura de `qualification-01`, `qualification-02`, `qualification-05`,
`qualification-06` e `backend-absent`; ela verifica `SHA256SUMS`, reavalia
critérios/eventos arquivados e compara veredictos serializados e bytes. Os
SHA-256 registrados de `verdicts.json` são
`341c08d55ef23a4397944570cd0239d0c4a4f5ca7214129a73da1eb6e786aeae` para as
quatro qualificações e
`074b32f8b1cc3d8e27326d15817f5cecb02e68fa441a31eb172ab3ca5c204913` para
`backend-absent`.

**Não demonstra:** timeout real declarado, nova campanha, reprodução
independente, nova validação de procedência de fontes, Gate A qualificado, Gate
B ou TRL 4.

**Limitação de procedência:** a entrada histórica
`docs/research/evidence/hsl-v2-m5a/original/.gitattributes` não pôde ser
extraída dos commits históricos no checkout CI documentado. M5c-00 não a
reconstruiu nem a declarou validada; por isso a reanálise é evidência de
integridade/compatibilidade arquivada, não revalidação completa de procedência.

**Pendências:** emissores reais de `frame_error` ainda não produzem todos os
campos estruturados exigidos; R01, R03, R06, GA-05 e o restante de R02 seguem
abertos.

### 5.4 M5d-00

| Campo | Registro factual |
| --- | --- |
| Nome | M5d-00 — matriz Gate A / TRL 4 de prontidão e lacunas |
| Categoria | `DOCUMENTAÇÃO`, `PLANEJAMENTO`, `CI` |
| Status | `INTEGRADO` |
| PR/branch/head | [PR #47](https://github.com/guilherme-machado-ceo/hubstry-security/pull/47), `research/gate-a-trl4-readiness`, `01828d8facb1a62e28a0f806179c084810462557` |
| Merge | `1282148b083f5fd0bbcd99681bab123010fa5346` |
| Documento | `docs/research/gate-a-trl4-readiness-2026-12.md` |
| CI/check confirmado | [run 48803643011](https://github.com/guilherme-machado-ceo/hubstry-security/actions/runs/48803643011): checks públicos concluídos com sucesso no head da PR |

**Demonstra no escopo:** matriz documental que separa evidência técnica,
experimental e histórica de qualificação formal, segurança, ambiente
representativo, interoperabilidade e prontidão tecnológica. Registra critérios
objetivos e lacunas para R01, R02 real, R03, R06 e GA-05.

**Não demonstra:** uma missão experimental M5d concluída, Gate A qualificado,
Gate B iniciado ou TRL 4. A matriz é planejamento factual, não decisão de
qualificação.

**Inconsistência editorial registrada:** a linha 301 do próprio documento M5d
contém a expressão “MVP-01, se integrado no futuro”, contraditória com as
linhas 38 e 286, que registram o merge da PR #46. O inventário registra a
divergência; não altera o M5d-00. Para estado de integração, prevalecem os
metadados de merge da PR #46 e os registros explícitos das linhas 38/286.

**Pendências:** Gate A permanece `PENDENTE / NÃO QUALIFICADO`, com R01, R02
real, R03, R06 e GA-05 abertas, além dos controles negativos e campanhas
pré-registradas descritos na matriz.

### 5.5 LIT-01 / PR #44

| Campo | Registro factual |
| --- | --- |
| Categoria | `LITERATURA`, `DOCUMENTAÇÃO`, `CI`, `PLANEJAMENTO` |
| Status | `DRAFT` e `PR ABERTA` |
| PR/branch/head | [PR #44](https://github.com/guilherme-machado-ceo/hubstry-security/pull/44), `research/hale-q-literature-01`, `0638d66df16223ddbba52725f220fc269be4c020` |
| Merge | Não confirmado; PR aberta, draft e `behind` |
| Arquivos na PR | relatório de revisão, `hale-q-references.bib` e log de buscas; ausentes da base `45b867b…` |
| CI/check confirmado | [run 48784998703](https://github.com/guilherme-machado-ceo/hubstry-security/actions/runs/48784998703): checks públicos concluídos com sucesso no head/base histórico da PR |

**Descrição factual:** o relatório LIT-01 se identifica como revisão
exploratória, não sistemática, pendente de confirmação humana/externa. Registra
15 referências selecionadas, protocolo de busca, queries, critérios de
inclusão/exclusão, rastreamento de citações, limitações de acesso e condição de
parada. Não registrou saturação; resultados vazios de Crossref/OpenAlex não
foram contabilizados como bases pesquisadas.

**Correspondências registradas:**

- **anterioridade direta:** Rybotycki et al. (2025) para a parametrização
  Viviani/Bloch de Q1b, e Jorgenson, Karlsson e Smajlović (2024) para a
  reparametrização de soma finita par de MATH-01;
- **fortemente relacionada:** formulações SDP/minimum-error, discriminação
  minimax, geometria de qubits, quadratura periódica, QRAC e dimension witness;
- **indiretamente relacionada:** extensões de somas trigonométricas e contexto
  QRAC de rótulos/estados fixos;
- **hipótese/não testado:** taxa do otimizador MATH-01, efeito módulo 4 e
  desempenho de Q3-R1;
- **não localizado:** somente resultado limitado da busca, nunca prova de
  novidade.

**Localizadores corrigidos pela §5 da CLAIMS-01:** para Rybotycki et al., usar
a versão editorial de 05/12/2025 identificada pelo DOI
`10.1038/s41598-025-27248-7`, na prosa da seção de Bloch imediatamente anterior
à Fig. 1, com a Fig. 2 como apoio visual. A eq. (3) do PDF consultado é matriz
de probabilidades, não a parametrização. Para Jorgenson, Karlsson e Smajlović,
usar arXiv `2305.00202v1`, §4, eqs. (40)–(42) da versão v1 de maio de 2023; a
eq. (36) citada pela LIT-01 pertence a uma versão de autor de 30/10/2023. Esses
localizadores sustentam relação geométrica/redução algébrica limitada, não
equivalência de problemas minimax, maximizador, taxa, originalidade ou
cronologia completa das versões HALE-Q.

**Não demonstra:** originalidade confirmada, prioridade jurídica, patenteabilidade,
cobertura exaustiva, segurança, vantagem quântica ou resultado científico
definitivo. **Pendências:** leitura integral onde ausente, checagem humana de
citações, revisão externa e comparação detalhada antes de qualquer alegação de
originalidade.

### 5.6 HALE-Q3-R1 / PR #45

| Campo | Registro factual |
| --- | --- |
| Categoria | `CÓDIGO`, `TESTE`, `CI`, `DOCUMENTAÇÃO`, `EXPERIMENTO` |
| Status | `DRAFT` e `PR ABERTA` |
| PR/branch/head | [PR #45](https://github.com/guilherme-machado-ceo/hubstry-security/pull/45), `research/hale-q-q3-r1`, `67699cffda0dfff5a8eb1ea89959b00fe5b515bd` |
| Merge | Não confirmado; PR aberta, draft e `behind` |
| CI/check confirmado | [run 48788576340](https://github.com/guilherme-machado-ceo/hubstry-security/actions/runs/48788576340): checks públicos concluídos com sucesso no head/base histórico da PR |
| Documento | `docs/research/hale-q-q3-r1-2026-12.md` na PR, ausente da base atual |

**Escopo registrado:** cenário QRAC 2→1, um qubit, comunicação apenas, sem
emaranhamento/side channel/aleatoriedade compartilhada quântica, entradas e
escolha de bit uniformes, rótulos balanceados e decodificação Helstrom binária.
O relatório limita referência e controle equatorial a `n = 4, 8, 12`.

**Resultados informados no documento draft:** a referência atinge máximo
`P = 3/4` em `n=4` e fica abaixo de `3/4` para rotulações balanceadas em `n=8`
e `n=12`; o controle equatorial excede `3/4` nos três `n` testados. O relatório
limita explicitamente esta observação à família e aos valores de `n` avaliados.

**Testes/hashes registrados:** duas execuções CI anteriores são registradas no
relatório com 945 testes aprovados e 7 skipped, além de 85 testes específicos
Q3. O documento registra digest de relatório
`2fb9702187f1a625e0110d94a9e7835aeaa9251736a051b6b4860d208f0d8926`, hash
de resultados `69067899b217b2eac95639ad7ce131eba532ac32c66b4b16cc0fef5c1bf4fe3c`
e hashes de enumeração. Estes valores são registros do draft; não foram
recalculados por este inventário.

**Limitações:** não há revisão humana independente, auditoria de originalidade,
prova para outros `n`, pesos não uniformes, rótulos não balanceados, subconjuntos
de estados, outros codings HALE-Q, hardware ou vantagem quântica geral. As
rotas de cross-check compartilham partes do modelo físico e/ou formulação,
portanto não excluem erro de modelo de cenário.

### 5.7 HALE-Q4-00 / PR #48

| Campo | Registro factual |
| --- | --- |
| Nome | HALE-Q4-00 — robustez binária sob despolarização e desfasamento |
| Categoria | `CÓDIGO`, `TESTE`, `CI`, `DOCUMENTAÇÃO`, `EXPERIMENTO` |
| Status | `INTEGRADO` |
| PR/branch/head | [PR #48](https://github.com/guilherme-machado-ceo/hubstry-security/pull/48), `research/hale-q-q4-robustness`, `f86e8440c09ef1232c939f3d10460b81f71ea05e` |
| Merge | `45b867bef8f3c2b5c2e0921d9821733fe50f85e6` |
| Documento | `docs/research/hale-q-q4-robustness-2026-12.md` |
| CI/check confirmado | [run 48808709811](https://github.com/guilherme-machado-ceo/hubstry-security/actions/runs/48808709811): syntax, general tests, PQC required-backend e CodeScene concluídos com sucesso no head da PR |

**Demonstra no escopo:** investigação de métricas binárias por pares para as
famílias E-lit, E-ratio, E-repo e controle equatorial, em `n = 4, 8, 12`, sob
canais ideais de um qubit e grade de ruído declarada como escolha metodológica.
O relatório registra os runs `48805497787` e `48805881888`, digest
`71339fbbfe729b4796aaf257cbbf82d1cd4b86f9d8191d8d72a025de9fbdb0cd` e 1199
testes aprovados com 7 skipped como resultados documentados, não recalculados
por este inventário.

**Não demonstra:** QRAC 2→1, discriminação global de `n` rótulos sob ruído,
modelo de hardware, robustez física geral, correção de erros, vantagem quântica,
originalidade ou promoção de TRL. A preservação de E-lit sob desfasamento em Z
depende da orientação do canal e não é superioridade geral.

**Limitações/dependências/pendências:** a interpretação de `r` e `D = {1..n}`
é documentalmente ambígua; varredura de orientações, canal X, amortecimento de
amplitude e média sobre rotações não pertencem ao CI original. O avaliador
QRAC da PR #45 não está integrado.

### 5.8 MATH-01

| Campo | Registro factual |
| --- | --- |
| Categoria | `PLANEJAMENTO`, `LITERATURA` |
| Status | `INCONCLUSIVO` |
| Branch, PR, commit, CI, relatório final | `NÃO VERIFICADO` |
| Corpus consultado/documentado | Referências LIT-01 e documentação Q1b/Q2b disponível na base |

Não foi localizado ref/branch, PR, commit, relatório autônomo, teste, hash ou
resultado final auditável identificado como MATH-01. LIT-01 registra precedente
para a soma finita, mas mantém otimizador, taxa e efeito módulo 4 como hipótese
ou parcial/não testado. HALE-Q4-00 integrada é investigação distinta de
robustez binária e não fornece resultado final para MATH-01.

**Próximo passo permitido como planejamento:** definir corpus, prova/objetivo,
critério de aceitação, revisão independente e artefato versionado. Não há
resultado matemático a alegar a partir de sessão incompleta ou de ausência de
entrega final.

### 5.9 Gate A, Gate B e TRL

| Tema | Categoria | Status | Registro factual |
| --- | --- | --- | --- |
| Evidência técnica | `CÓDIGO`, `TESTE` | `INTEGRADO` | MVPs, classificador M5c-00 e testes versionados existem no escopo descrito. |
| Evidência experimental | `EXPERIMENTO` | `HISTÓRICO` | DLT reduzido registra positivos limitados, não matriz integral. |
| Evidência histórica | `HISTÓRICO` | `HISTÓRICO` | Pacotes DLT e manifestos preservam registros passados. |
| Qualificação formal | `PLANEJAMENTO` | `INCONCLUSIVO` | Não foi localizada decisão de qualificação formal. |
| Segurança | `PLANEJAMENTO` | `INCONCLUSIVO` | Testes e CI não são prova, auditoria ou certificação. |
| Ambiente representativo | `EXPERIMENTO` | `NÃO VERIFICADO` | MVPs usam ambiente local; loopback não é ambiente operacional. |
| Interoperabilidade | `TESTE`, `CI` | `INTEGRADO` | Atualizado em 2026-12-31: interoperabilidade funcional de três algoritmos entre liboqs e OpenSSL, no escopo da seção 5.10. Interoperabilidade do protocolo HSL e com outro implementador do HSL segue sem evidência. Em 2026-12-11 constava `NÃO VERIFICADO`. |
| Prontidão tecnológica / TRL | `PLANEJAMENTO` | `INCONCLUSIVO` | `docs/TRL.md` registra TRL 4 como alvo, não estabelecido. |
| Gate A | `PLANEJAMENTO` | `PENDENTE` | M5d-00 registra Gate A pendente; resultados positivos reduzidos, reanálise histórica e CI não constituem qualificação. |
| Gate B | `PLANEJAMENTO` | `NÃO APLICÁVEL` | Futuro; nenhuma campanha localizada. |

Declarações obrigatórias de separação:

```text
MVP-00 não equivale à qualificação do Gate A.
MVP-01 não equivale à qualificação do Gate A.
MVP-01 não equivale a TRL 4.
CI verde não equivale a segurança de produção.
TCP loopback não equivale a ambiente representativo.
Evidência histórica não equivale a nova validação.
Ausência de falha não equivale a prova de segurança.
Teste positivo não equivale a certificação.
```

### 5.10 Interoperabilidade liboqs × OpenSSL da Red Hat / PR #63

Seção acrescentada em 2026-12-31.

| Campo | Registro factual |
| --- | --- |
| Categoria | `CÓDIGO`, `TESTE`, `CI` |
| Status | `INTEGRADO` |
| PR/head | [PR #63](https://github.com/guilherme-machado-ceo/hubstry-security/pull/63), `d5f0b4627085e7dca16c5a31f1b2f4232cd5da1e` |
| Merge | `f2709a3727b877e6c4f13c8e4747c8fae20c569f` |
| CI/check confirmado | [run 53048597085](https://github.com/guilherme-machado-ceo/hubstry-security/actions/runs/53048597085) no head; [run 53050093935](https://github.com/guilherme-machado-ceo/hubstry-security/actions/runs/53050093935) na `main` |
| Evidência automatizada | [`evidence/interop-ubi10-run-53048597085/`](evidence/interop-ubi10-run-53048597085/PROVENANCE.md) |
| Evidência manual | [`evidence/interop-rhel-10.2-manual-2026-12-31/`](evidence/interop-rhel-10.2-manual-2026-12-31/PROVENANCE.md) |

**Automatizada, UBI 10 (release 10.3, OpenSSL 3.5.10):** 305 casos aprovados,
nenhum reprovado e nenhum ignorado, entre a liboqs 0.16.0, compilada sem
`libcrypto`, e o OpenSSL do sistema. ML-KEM-768, ML-DSA-65 e SLH-DSA-SHA2-128s,
nos dois sentidos, com casos válidos e adulterados.

**Manual, RHEL 10.2 no WSL 2 (OpenSSL 3.5.8):** 92 verificações aprovadas, só de
assinaturas ML-DSA-65 e SLH-DSA-SHA2-128s feitas pela liboqs. Execução do
proprietário, não reproduzida por CI.

**Não demonstra:** conformidade integral com FIPS 203, 204 ou 205, certificação,
homologação pela Red Hat, interoperabilidade do protocolo HSL, segurança de
produção, ambiente representativo ou TRL 4. Na rejeição implícita do ML-KEM só
foi observado o comportamento externo.

**Pendências:** CLAIMS-01 ainda não tem formulação externa para este resultado.

## 6. Precedência para alegações externas

Para redação de edital, prospecção, apresentação técnica e classificação de
alegações, `docs/research/grant-claims-matrix-2026-12.md` (CLAIMS-01) é a fonte
normativa deste inventário. Suas seções 3 e 4 definem evidência, redação
permitida, redação excessiva e limitações; a seção 5 define os localizadores
documentais de LIT-01; as seções 6, 7 e 8 definem contexto externo, texto
reutilizável e evidências prioritárias de reunião.

Este inventário cataloga evidências e seus limites. Em caso de divergência sobre
formulação externa, prevalece CLAIMS-01. Em caso de divergência sobre escopo ou
limitações técnicas de um artefato, prevalece o documento técnico versionado
que as declara.

## 7. Lacunas e validações pendentes

1. **Gate A:** R01, R02 real, R03, R06, GA-05, NEG-01, NEG-02, timeout real
   declarado, saturação/indisponibilidade e campanhas 07/08 pré-registradas.
2. **Proveniência histórica:** entrada `.gitattributes` histórica não extraída;
   não há revalidação completa de fontes.
3. **MVPs:** ambiente representativo, interoperabilidade externa, gestão de
   identidades, ciclo de vida de chaves e avaliação independente.
4. **LIT-01:** merge/rebase contra `main`, leitura humana, validação externa de
   citações e cobertura antes de qualquer alegação de originalidade.
5. **HALE-Q3-R1:** auditoria independente, status de revisão e avaliação além
   da família/n/hipóteses de modelo documentadas.
6. **MATH-01:** objetivo formal, corpus auditável, relatório, prova, testes e
   revisão independente.

## 8. Prioridades para editais e prospecção

Em edital ou conversa técnica, usar este inventário para:

1. citar somente capacidade demonstrada e seu PR/commit/CI;
2. declarar o ambiente de execução, incluindo o limite de loopback;
3. separar protótipo experimental de produto e qualificação;
4. declarar limitações e próximos marcos verificáveis;
5. não inflar TRL, segurança, originalidade ou desempenho.

A urgência de PQC deve ser apresentada de forma técnica e moderada: inventário
criptográfico, criptoagilidade, planejamento de migração, ciclos longos de
atualização de sistemas, validação antecipada e evolução de padrões/requisitos
de resiliência. Evitar linguagem alarmista, promessas absolutas ou medo como
substituto de evidência.

## 9. Limitações do inventário

- É uma leitura factual de fontes versionadas e públicas, não auditoria.
- Não reexecuta CI, campanhas, cálculos, buscas bibliográficas ou testes.
- Green checks registram somente o resultado do job identificado.
- PRs #44 e #45 estão abertas/draft e atrás de `main`; seus resultados não são
  integrados nem compatibilidade atual de `main`.
- A API pública de status legado pode indicar `pending` sem contextos enquanto
  os check runs específicos indicam sucesso; o inventário usa os check runs
  nomeados e registra a divergência.
- Ausência de registro nesta base não prova inexistência em fontes privadas,
  externas ou futuras.

## 10. Conclusão

O repositório contém evidência factual de código, testes e CI para
demonstradores locais; uma correção limitada do contrato de timeout; registros
históricos DLT reduzidos; matriz M5d-00 de lacunas; CLAIMS-01 como precedência
de comunicação externa; HALE-Q4-00 integrada como estudo delimitado de robustez
binária; e investigações LIT-01/HALE-Q3-R1 ainda em drafts separados. A
evidência é suficiente para descrever capacidades delimitadas e lacunas de
validação, não para decidir qualificação formal, Gate A, Gate B, segurança de
produção ou TRL 4.

A próxima ação recomendada para uso externo é vincular cada afirmação ao PR,
commit e CI listados, declarar ambiente e limitações, e usar lacunas como
marcos de validação futuros, sem promover resultados históricos, exploratórios
ou de demonstrador a alegações mais fortes.
