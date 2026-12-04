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
