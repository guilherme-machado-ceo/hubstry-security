# M5b — execução parcial da qualificação do Digital Laboratory Twin

**Gate A pendente.** O laboratório executou handshakes legítimos com ML-DSA-65 em TCP loopback real e produziu evidência verificável. A matriz integral e Gate B pertencem à M5c.

## Escopo, documentos e procedência

A base `30bec922c104ed71251240ed200e79a5a77d37dd` contém o motor M4 com SHA-256 `80c41a7b477a8ca293917e8aa42991525218d535cd5cd2911c4edc4c137d51aa`. A especificação preservada tem SHA-256 `6ebab8a027e8575762baaecc22416d0f9197640eb4f3ec213d1833347b081031`, igual ao declarado nos metadados. Os metadados têm SHA-256 `746f77ee0f080ad5890ee448160c0541531e0c1ad9a44a3fcc2b2b63c25c004b`. Os anexos mantiveram CRLF e seus bytes coincidem com o índice Git e os blobs commitados. A precedência é v1.1, v1 e especificação original. [Originais e metadados](evidence/hsl-v2-m5a/original/) · [v1](m5a-adendo-normativo-v1.md) · [v1.1](m5a-adendo-normativo-v1.1.md)

Os critérios foram registrados em `803b1a443ba82423c327d45a55d573d345a3d914`, antes das execuções registradas. O SHA-256 de `criteria.json` é `d17cc0eb8fe3407b0dc50440cf04767165a76fa6a1992517d9bc0f91c3f80cf7`. As duas execuções reduzidas usaram os blobs de `d5fabef59429c697e29de8a27f983361f1eb4604`. O motor e o provedor não foram modificados. O manifesto registra Linux, CPU, carga observada, versões, parâmetros de janela e quotas. O backend local reutilizou liboqs 0.16.0 compilada do commit `5a1a854b0dc9f2141bdc771c555ee60c37950183` (biblioteca carregada com SHA-256 `2cc5bf5c92ed2c83edf8b756af74fac5c64aa49b03a3f3fc158ed95a2433d825`) e liboqs-python 0.16.0.

## Resultados observados e limites

| Controle | Estado | Evidência |
|---|---|---|
| GA-01 | OBSERVED | Hashes dos blobs do laboratório, motor, adendos e critérios verificados em ambas as campanhas e registrados no manifesto. |
| GA-02 | OBSERVED | Processos A, B, C e relay com quatro PIDs distintos em cada cenário. `ss` registra o listener TCP em loopback. C executou um handshake legítimo no cenário de transporte. Processos compartilham o UID do host. |
| GA-03 | OBSERVED | Execuções positivas usaram liboqs real. Uma execução em venv sem os bindings terminou INVALID com `BackendUnavailable`, antes de gerar chaves ou iniciar nós. |
| GA-04 | PARCIAL | Relay passivo e cabeçalho em duas escritas no TCP real. Testes de envelope com bytes inertes cobrem truncamento, comprimento inválido, limite e timeout intencional. Demais ações do proxy adversarial NOT TESTED. |
| GA-05 | NOT TESTED no motor | O analisador marcou FAIL crítico para um evento sintético de aceitação inesperada. A verificação de M3 permaneceu intacta nas execuções reais. |
| GA-06 | OBSERVED | POS-01 reduzido deu PASS com três handshakes, IDs de sessão iguais entre papéis e distintos entre sessões. |
| GA-07 | OBSERVED | Varredura de chaves privadas em bytes e em hexadecimal, sem ocorrências. Material privado foi criado em diretório temporário 0700, arquivos 0600 e removido após cada campanha. |
| GA-08 | OBSERVED | A reanálise preservou cada `verdicts.json` byte a byte. O SHA-256 comum é `341c08d55ef23a4397944570cd0239d0c4a4f5ca7214129a73da1eb6e786aeae`. |
| GA-09 | PARCIAL | Duas campanhas passaram em POS-01, CAP-02a e TRANSPORT-SPLIT, com veredictos idênticos. NEG-01 real NOT TESTED. |
| GA-10 | OBSERVED, reduzido | O evento de ajuste +11 s alterou o timestamp de `initiate()`. Os cenários temporais integrais CLK-01…06 ficaram fora da campanha. |
| GA-11 | OBSERVED | `occupancy()` foi registrado sob controle do executor. As contagens de admissões e o estado antes/depois foram correlacionados em CAP-02a. |
| GA-12 | OBSERVED, escopo reduzido | Um comando reproduz a campanha positiva. NEG-01 e a mutação de GA-05 permanecem pendentes. |

Cada campanha registrou oito sessões legítimas. CAP-02a liberou quatro handshakes na barreira, observou quatro admissões por papel, quatro aceitações únicas por papel e `seen=4` com `pend_R=0` ao fim. Isso exercita o envelope interno das quotas. Saturação real e indisponibilidade por identidade não foram medidas. O transporte separou o cabeçalho em escritas da aplicação. O tamanho dos segmentos de rede não foi inferido.

A1 é **DERIVED** com as condições da v1.1. Com estado inicial vazio, relógio monotônico, parâmetros padrão e sem conclusões em nome da identidade avaliada, cada admissão ocupa `pend_R` durante W. Em um intervalo de até W, duas admissões separadas por no máximo W mantêm as pendências sobrepostas. Isso limita a 16 as admissões por identidade em cada uma das duas janelas que cobrem a retenção máxima de `seen`. O limite derivado de 32 entradas vale para essas condições. Quota de pendências, quota do registro e indisponibilidade para identidade declarada permanecem resultados distintos. A confirmação experimental dessa derivação é **NOT TESTED**.

**NOT TESTED na forma integral:** POS-01…04, NEG-01…10, cenários de repetição, janela e expiração da seção 8.4, APP-01…06, KNET-01…03, CAP-01…12 incluindo CAP-02b e CAP-07a/b/c, CLK-01…06, RST-01…03 e BK-02…03. A execução local de BK-01 e as variantes positivas reduzidas estão delimitadas acima.

## Reprodução

A partir do checkout Linux do laboratório, com liboqs/liboqs-python 0.16.0 já instaladas para a campanha:

```bash
python -m compileall -q lab quantum hsl post-quantum tests
python -m pytest tests/lab -q
python -m pytest tests/ --ignore=tests/pqc -q
HUBSTRY_REQUIRE_PQC=1 python -m pytest tests/pqc -q
python -m lab.hsl_v2_dlt.campaign --manifest lab/hsl_v2_dlt/criteria.json --output /tmp/hsl-dlt-record
python -m lab.hsl_v2_dlt.analyze --evidence /tmp/hsl-dlt-record
(cd /tmp/hsl-dlt-record && sha256sum -c SHA256SUMS)
```

O script de campanha inicia somente os cenários legítimos declarados no commit. Os testes de envelope e do analisador não importam o backend. As amostras individuais em `metrics.csv` são latências observadas no host do laboratório, sem critério de desempenho. O manifesto de cada execução documenta o comando com ambiente e datas. [Campanha 01](evidence/hsl-v2-dlt/qualification-01/) · [Campanha 02](evidence/hsl-v2-dlt/qualification-02/) · [Backend ausente](evidence/hsl-v2-dlt/backend-absent/)

A análise é limitada à instrumentação descrita. A avaliação do Gate A permanece pendente até os controles reais restantes e a revisão independente. Nenhuma classificação TRL decorre destes ensaios.

## Reexecução após revisão de código

O primeiro CodeScene sinalizou a complexidade da classificação de veredictos e o número de argumentos do relay. A revisão separou o tratamento de timeout, a ordenação por processo e a decisão por sessão, e reduziu os argumentos do relay. O CodeScene aprovou os três gates no commit `cd67fc6982db612f2db4ecff09657928148fd2e0`. O ambiente não disponibilizou MCP ou CLI local para o CodeScene. [Primeiro check](https://codescene.io/projects/88632/delta/results/8745339) · [Check após revisão](https://codescene.io/projects/88632/delta/results/8745369)

As reexecuções 05 e 06 usaram o código desse commit e o mesmo `criteria.json` pré-registrado. Ambas repetiram os três PASS e a reanálise reproduziu o mesmo SHA-256 de veredictos. Os arquivos brutos de 01 e 02 permanecem como evidência da revisão inicial. [Reexecução 05](evidence/hsl-v2-dlt/qualification-05/) · [Reexecução 06](evidence/hsl-v2-dlt/qualification-06/)

## Continuação da M5b em 05/12/2026

**Gate A pendente.** Base da continuação `464ac6a683e6bd40154055e950b8d62a317ec8b7`. Código validado em `5261859d0b321781537bb1484ac5462b3fd71f63`. A tabela abaixo atualiza a avaliação de cada controle com o trabalho desta continuação.

| Controle | Estado após a continuação | Evidência |
|---|---|---|
| GA-01 | OBSERVED | A reanálise confere os checksums dos pacotes e os hashes registrados contra os blobs Git. A coleta registra os hashes dos arquivos carregados do provedor, do adaptador, dos fontes instalados do binding e da biblioteca nativa mapeada no processo. A versão declarada e os hashes dos arquivos são registros distintos. |
| GA-02 | OBSERVED, reduzido | O smoke positivo voltou a passar com quatro processos por cenário e TCP em loopback. |
| GA-03 | OBSERVED, reduzido | O smoke positivo passou com `HUBSTRY_REQUIRE_PQC=1` e liboqs 0.16.0. |
| GA-04 | PARCIAL | Permanece a evidência histórica do relay passivo e da divisão do cabeçalho em escritas da aplicação. |
| GA-05 | NOT TESTED no motor | O controle histórico em dados sintéticos continua coberto pelos testes. O controle real permanece pendente. |
| GA-06 | OBSERVED, reduzido | POS-01, CAP-02a e TRANSPORT-SPLIT passaram no smoke positivo. |
| GA-07 | OBSERVED, reduzido | O smoke verificou a conclusão da varredura de segredos. |
| GA-08 | OBSERVED | A reanálise dos quatro pacotes históricos positivos e do pacote de backend ausente reproduziu os cinco `verdicts.json` byte a byte. |
| GA-09 | PENDENTE | A execução desta rodada foi um smoke positivo de regressão. NEG-01, NEG-02 e timeout intencional no laboratório real permanecem pendentes nas duas campanhas exigidas. |
| GA-10 | PARCIAL | O coletor aplica e registra os parâmetros efetivos do manifesto. A configuração não padrão foi exercitada em teste de configuração e o clock probe positivo foi reexecutado no smoke. |
| GA-11 | PARCIAL | CAP-02a exige vínculo entre admissão e aceitação da mesma operação, dentro dos limites dos snapshots e após a barreira do iniciador. A saturação das quotas continua NOT TESTED. O limite condicionado da A1 continua DERIVED. |
| GA-12 | PARCIAL | Reprodução positiva e reanálise verificadas. Cobertura integral e revisão independente pendentes. |

As regressões do analisador cobrem critérios alterados mesmo após regeneração do arquivo de checksums, timeout com etapa ou participante incorreto, falta de aceitação exigida, rejeição ausente ou com motivo incorreto e falta de vínculo causal das admissões. Um registro `no pending` exige admissão anterior na mesma operação para satisfazer a evidência de rejeição do classificador. A prova temporal de expiração depende dos registros de uma campanha real. A recuperação de sessão em controles negativos e a correlação entre tentativa, conexão e digest da M1 permanecem pendentes.

`compileall` passou, a suíte geral registrou 679 testes aprovados e a execução direcionada com o backend PQC obrigatório registrou 20 testes aprovados. A primeira tentativa de carregar a nova configuração em teste de laboratório não localizou a biblioteca nativa. O teste de configuração foi movido para a suíte PQC e a execução direcionada usou a instalação local já disponível. A suíte PQC integral não foi reexecutada nesta continuação. O registro do smoke ficou no diretório temporário de testes e não foi promovido a campanha de qualificação.

Não foram localizados artefatos de `qualification-03` e `qualification-04` no checkout ou no histórico Git consultado. A execução desses IDs e a causa da indisponibilidade não puderam ser confirmadas. Os pacotes históricos, os critérios pré-registrados, o motor e o provedor foram preservados. Esta rodada não qualifica o Gate A.

## Encerramento da M5b em 05/12/2026 — qualificação parcial

**Gate A não qualificado.** A última rodada prevista em `lab/hsl_v2_dlt/M5B-MISSION.md` (head `b5d327c`) não foi executada no escopo experimental: o executor reportou restrição da ferramenta quanto à R01, sem falha criptográfica observada. Não houve código novo nem execução das campanhas `qualification-07` e `qualification-08`. A reanálise dos cinco pacotes históricos reproduziu seus veredictos byte a byte, conforme relato do executor; não representa uma nova campanha ou reprodução independente. Os checks remotos de sintaxe, testes gerais, PQC e CodeScene passaram no head `b5d327c` ([CI](https://github.com/guilherme-machado-ceo/hubstry-security/actions/runs/47531556138) · [CodeScene](https://codescene.io/projects/88632/delta/results/8752437)).

**Pendências obrigatórias do Gate A, transferidas para o início da M5c antes de qualquer atividade de Gate B:**

- R01: cobertura das oito ações de instrumentação do GA-04 e registros de procedência dos quadros conforme a missão normativa.
- R03: correlação entre `attempt_id`, `connection_id` e digest da M1.
- R06: vínculo causal de cada aceitação com a mensagem processada; o cenário de aceitação indevida com contagem coincidente e rejeição esperada ausente pode resultar em INCONCLUSIVE em vez de FAIL crítico. R02 permanece parcial, incluindo a migração do fixture legado de timeout.
- NEG-01 e NEG-02 reais e GA-05 conforme RL-04, ainda NOT TESTED.
- GA-09: duas campanhas reduzidas completas, incluindo o timeout declarado; demais requisitos obrigatórios de Gate A e revisão independente ainda pendentes.

A transferência não constitui aprovação do Gate A. O merge desta PR, se aprovado pelo pesquisador principal, integra apenas a infraestrutura experimental parcial e as evidências positivas reduzidas, preservando os demais registros históricos. Os resultados experimentais ainda não foram reproduzidos independentemente e não constituem evidência de linha de base. Nenhuma evidência é promovida e o ledger TRL não é alterado.
