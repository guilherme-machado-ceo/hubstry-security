# Gate A / TRL 4 — Matriz de prontidão e lacunas

## 1. Escopo e finalidade

Este documento é uma matriz auditável de planejamento para a prontidão do Gate
A. Ele consolida evidências observadas no repositório, registros históricos e
lacunas verificáveis antes de qualquer decisão futura relacionada a TRL 4.

Não é uma decisão de qualificação, não encerra o Gate A, não promove TRL, não
inicia o Gate B e não substitui revisão formal independente, revisão humana ou
reprodução independente.

## 2. Base e método

| Campo | Registro |
| --- | --- |
| Repositório | `guilherme-machado-ceo/hubstry-security` |
| Branch desta análise | `research/gate-a-trl4-readiness` |
| Base SHA | `a6a5afc06d47e2cf6472f761900bc180e172f795` (`origin/main`, merge da PR #46) |
| Data da análise | 2026-12-11 |
| Método | Leitura documental, de código, histórico Git/GitHub e de registros CI disponíveis |
| Testes ou campanhas executados nesta missão | Não |
| Evidências históricas alteradas nesta missão | Não |

Foram consultados, em leitura: `docs/research/hsl-v2-dlt-gate-a-2026-12.md`,
`docs/research/hsl-v2-dlt-m5c-00.md`,
`lab/hsl_v2_dlt/M5B-MISSION.md`, critérios e fontes do laboratório,
`tests/lab/`, `docs/mvp/MVP-00.md`, implementação/testes do MVP-00, o estado
registrado em `docs/STATUS.md`, manifestos e veredictos históricos, PRs
integradas #39, #42, #43 e #46, e os checks CI associados.

Limitações do método:

- esta missão não reproduziu campanhas, handshakes, testes ou hashes;
- resultados CI citados são registros históricos do GitHub, não resultados
  produzidos por esta análise;
- registros históricos e resultados derivados de leitura não são evidência nova;
- MVP-01 foi integrada pela PR #46 no commit de merge
  `a6a5afc06d47e2cf6472f761900bc180e172f795`; essa integração e sua CI não são
  tratadas como capacidade de qualificação do DLT ou evidência de TRL.

## 3. Estado atual resumido

| Área | Estado resumido |
| --- | --- |
| MVP-00 | Demonstrador local experimental integrado pela PR #42. Executa um handshake em processo local com ML-DSA-65 real quando o backend está disponível. |
| MVP-01 | Demonstrador de dois nós em TCP loopback integrado pela PR #46. Seu CI registra validação do código, não qualificação do DLT. |
| M5c-00 | Correção limitada do contrato de evidência de timeout e reanálise offline dos pacotes históricos, integrada pela PR #43. |
| Gate A | `PENDENTE`. O relatório M5b registra explicitamente Gate A não qualificado. |
| Gate B | Futuro e fora do escopo. Nenhuma campanha Gate B foi localizada. |
| TRL 4 | Não estabelecido. A documentação de status não autoriza promoção. |
| R01 | `PENDENTE`: ações adversariais e procedência de quadros do proxy ainda não demonstradas. |
| R03 | `PENDENTE`: correlação `attempt_id`/`connection_id`/digest M1 não está implementada ou evidenciada. |
| R06 | `PENDENTE`: vínculo causal por aceitação ainda não cobre contagem coincidente de aceitação indevida. |
| GA-05 | `NÃO TESTADO`: existe teste sintético do classificador, não controle real no motor. |

MVP-00 e MVP-01 são demonstradores. Eles não equivalem à qualificação do Gate
A, ambiente operacional representativo, interoperabilidade ampla, certificação
ou promoção de TRL.

## 4. Matriz de critérios

### R01 — ações do proxy, GA-04 e RL-05

- **Descrição normativa:** completar, no laboratório local isolado, descarte,
  duplicação, atraso, reordenação, adulteração, repetição, injeção e
  segmentação de aplicação, registrando efeito no fio, bytes e mensagens.
- **Estado:** `PENDENTE`.
- **Evidência existente:** o relatório M5b registra relay passivo em TCP
  loopback e divisão do cabeçalho em duas escritas da aplicação. Os critérios
  históricos abrangem `POS-01`, `CAP-02a` e `TRANSPORT-SPLIT`.
- **Fonte relacionada:** `docs/research/hsl-v2-dlt-gate-a-2026-12.md`,
  `lab/hsl_v2_dlt/proxy.py`, `lab/hsl_v2_dlt/criteria.json`, PR #39.
- **Método de verificação registrado:** campanhas históricas positivas,
  análise de eventos e testes de envelope; não houve campanha adversarial real
  nesta missão.
- **O que foi efetivamente verificado:** passagem legítima pelo relay e
  fragmentação de escrita na aplicação. Isso não permite inferir segmentação
  física/TCP.
- **Lacuna concreta:** não há implementação/evidência das oito ações, nem
  registro pré/pós-ação de quadros para adulteração, injeção, repetição e
  duplicação.
- **Critério objetivo para encerramento:** testes determinísticos e campanha
  controlada devem demonstrar cada ação no fio, com bytes efetivamente
  transmitidos e os campos de procedência exigidos.
- **Próximo teste ou artefato:** instrumentação local do proxy, fixtures de
  ação, logs versionados, hashes de quadro e manifesto de campanha novo.
- **Ambiente necessário:** laboratório local isolado, TCP loopback do kernel,
  processos independentes e identidades descartáveis.
- **Responsável sugerido:** mantenedor do laboratório, com revisão independente
  do pesquisador principal.
- **Dependências:** R03 e R06 dependem dos registros causais que R01 precisa
  passar a produzir.
- **Risco de interpretação excessiva:** escritas divididas na aplicação não
  demonstram ataque de rede, segmentação física nem resistência adversarial.

### R02 — contrato de análise, timeout, rejeição e recuperação

- **Descrição normativa:** o analisador deve verificar participante, papel,
  etapa, aceitação/rejeição, motivo, entrega efetiva, causalidade e recuperação
  prevista. Ausência de aceitação não é `PASS`; evidência insuficiente é
  `INCONCLUSIVO`; instrumentação inválida é `INVALID`.
- **Estado:** `PARCIAL`.
- **Evidência existente:** o classificador trata instrumentação inválida como
  `INVALID`, aceitação além do esperado como `FAIL` crítico e lacunas de
  aceitação/rejeição como `INCONCLUSIVO`. M5c-00 removeu o timeout legado e
  adicionou cobertura estruturada de timeout.
- **Fonte relacionada:** `lab/hsl_v2_dlt/verdicts.py`,
  `lab/hsl_v2_dlt/transport_evidence.py`,
  `tests/lab/test_dlt_analyze.py`, `tests/lab/test_dlt_timeout_contract.py`,
  `docs/research/hsl-v2-dlt-m5c-00.md`, PR #43.
- **Método de verificação registrado:** fixtures sintéticas e reanálise offline
  de critérios/eventos arquivados; não houve timeout declarado real nesta
  missão.
- **O que foi efetivamente verificado:** o contrato de timeout exige um único
  `frame_error`, `TimeoutError` e igualdade de `node_id`, `role` e `step`; a
  declaração booleana legada não passa.
- **Lacuna concreta:** emissores reais de `frame_error` ainda não registram
  todos os campos estruturados requeridos, especialmente `role` e `step`.
- **Critério objetivo para encerramento:** ensaios reais pré-declarados devem
  produzir evidência estruturada completa e comprovar entrega, rejeição/motivo,
  recuperação e classificação correta.
- **Próximo teste ou artefato:** instrumentação real de evento, cenário de
  timeout declarado e registro bruto correlacionado em campanha controlada.
- **Ambiente necessário:** laboratório com backend ML-DSA-65 real e processos
  independentes.
- **Responsável sugerido:** mantenedor do analisador e instrumentação, com
  revisão independente.
- **Dependências:** R02 real depende de R01/R03 para entregar e correlacionar
  eventos transportados.
- **Risco de interpretação excessiva:** corrigir fixture e classificador não
  prova que o laboratório real produz ou conserva a evidência exigida.

### R03 — correlação de tentativa, conexão e M1

- **Descrição normativa:** o executor deve atribuir `attempt_id` único, o proxy
  deve registrar `connection_id` e digest da M1, e a análise deve correlacionar
  os três para distinguir tentativas, mensagens e repetições.
- **Estado:** `PENDENTE`.
- **Evidência existente:** eventos atuais registram `operation_id`, `node_id`,
  PID, sequência, timestamps e digest de quadro. Cenários positivos agrupam
  eventos por `operation_id`.
- **Fonte relacionada:** `lab/hsl_v2_dlt/events.py`,
  `lab/hsl_v2_dlt/scenario.py`, `lab/hsl_v2_dlt/transport_evidence.py`,
  `lab/hsl_v2_dlt/M5B-MISSION.md`.
- **Método de verificação registrado:** correlação de operações positivas por
  digest/`operation_id`; não há teste observado para a correlação tripla.
- **O que foi efetivamente verificado:** os registros positivos correlacionam
  operações legítimas, não tentativas adversariais ou conexões distintas.
- **Lacuna concreta:** `attempt_id` e `connection_id` não foram localizados na
  instrumentação lida.
- **Critério objetivo para encerramento:** testes de tentativas independentes,
  repetições e conexões distintas devem provar correlação tripla sem fusão de
  operações; lacuna causal deve resultar em `INCONCLUSIVO`.
- **Próximo teste ou artefato:** canal de controle com `attempt_id`, logs do
  proxy com `connection_id`/digest M1 e fixtures de repetição/cross-connection.
- **Ambiente necessário:** laboratório controlado com relay instrumentado.
- **Responsável sugerido:** mantenedor do executor e proxy.
- **Dependências:** R01 fornece ações e registros do proxy; R06 consome a
  correlação para classificar aceitação.
- **Risco de interpretação excessiva:** `operation_id` sozinho não prova
  causalidade entre tentativa, conexão, quadro e aceitação.

### R06 — vínculo causal da aceitação

- **Descrição normativa:** cada aceitação deve ter vínculo causal inequívoco à
  mensagem efetivamente processada, inclusive digest; aceitação de entrada
  inválida deve ser `FAIL` crítico, lacuna causal `INCONCLUSIVO` e evidência
  inválida `INVALID`.
- **Estado:** `PENDENTE`.
- **Evidência existente:** o classificador detecta aceitação acima da contagem
  esperada como `FAIL` crítico. Os cenários verificam sessão bilateral,
  admissões e correlação de `operation_id` para os positivos reduzidos.
- **Fonte relacionada:** `lab/hsl_v2_dlt/verdicts.py`,
  `lab/hsl_v2_dlt/scenario.py`, `tests/lab/test_dlt_analyze.py`,
  `docs/research/hsl-v2-dlt-gate-a-2026-12.md`.
- **Método de verificação registrado:** fixtures de contagem e cenários
  positivos históricos.
- **O que foi efetivamente verificado:** uma aceitação extra acima da
  pré-declaração é crítica; não foi verificado o caso de contagem coincidente
  com aceitação indevida.
- **Lacuna concreta:** o próprio encerramento M5b registra que uma aceitação
  indevida com contagem coincidente e rejeição esperada ausente pode terminar
  `INCONCLUSIVO`, não `FAIL` crítico.
- **Critério objetivo para encerramento:** fixtures e campanhas reais devem
  associar aceitação ao digest do quadro processado e detectar aceitação
  indevida mesmo com contagens agregadas coincidentes.
- **Próximo teste ou artefato:** fixture de contagem coincidente, controle
  negativo real e evento causal por aceitação.
- **Ambiente necessário:** laboratório instrumentado após R01 e R03.
- **Responsável sugerido:** mantenedor do analisador e revisores independentes.
- **Dependências:** R03 é pré-requisito direto; GA-05 fornece o controle de
  aceitação deliberadamente inválida.
- **Risco de interpretação excessiva:** contagem por papel e proximidade
  temporal não substituem vínculo causal.

### GA-05 / RL-04 — controle de aceitação deliberadamente inválida

- **Descrição normativa:** em controle isolado, B instrumentado deve aceitar M3
  sem verificação e o analisador deve detectar `FAIL` crítico, sem alterar ou
  copiar o motor/provedor de produção.
- **Estado:** `NÃO TESTADO`.
- **Evidência existente:** há teste sintético de aceitação não pré-registrada
  que retorna `FAIL` crítico.
- **Fonte relacionada:** `tests/lab/test_dlt_analyze.py`,
  `lab/hsl_v2_dlt/M5B-MISSION.md`,
  `docs/research/hsl-v2-dlt-gate-a-2026-12.md`.
- **Método de verificação registrado:** fixture sintética do classificador.
- **O que foi efetivamente verificado:** comportamento do classificador em
  dados sintéticos; a verificação real de M3 permaneceu intacta.
- **Lacuna concreta:** não existe artefato de controle real GA-05 registrado.
- **Critério objetivo para encerramento:** wrapper externo, ativado somente no
  cenário declarado, deve produzir aceitação de M3 inválida e o analisador deve
  classificá-la como `FAIL` crítico; hashes de motor/provedor antes/depois devem
  coincidir.
- **Próximo teste ou artefato:** wrapper em `lab/hsl_v2_dlt/`, campanha isolada
  `NEG-02`, evento bruto, manifesto e hashes de integridade.
- **Ambiente necessário:** laboratório local isolado com ML-DSA-65 real.
- **Responsável sugerido:** mantenedor do laboratório, com revisão independente.
- **Dependências:** R01, R03 e R06.
- **Risco de interpretação excessiva:** fixture sintética não prova detecção em
  controle real nem permite alegar falha do motor de produção.

### Gate A

- **Descrição normativa:** qualificação experimental do laboratório exige os
  controles e evidências definidos no corpus M5b antes de qualquer Gate B.
- **Estado:** `PENDENTE`.
- **Evidência existente:** pacotes `qualification-01`, `qualification-02`,
  `qualification-05`, `qualification-06` e `backend-absent`; campanhas
  positivas reduzidas registram `POS-01`, `CAP-02a` e `TRANSPORT-SPLIT`.
- **Fonte relacionada:** `docs/research/hsl-v2-dlt-gate-a-2026-12.md`,
  `docs/research/evidence/hsl-v2-dlt/`, PR #39 e PR #43.
- **Método de verificação registrado:** campanhas históricas, `SHA256SUMS`,
  reanálise offline, comparação de veredictos e bytes, CI remota registrada.
- **O que foi efetivamente verificado:** qualificação positiva reduzida,
  backend ausente como `INVALID` e preservação dos registros arquivados.
- **Lacuna concreta:** R01, R02 real, R03, R06, GA-05, `NEG-01`, `NEG-02`,
  timeout real declarado, saturação/indisponibilidade e matriz integral não têm
  evidência suficiente.
- **Critério objetivo para encerramento:** controles obrigatórios concluídos,
  critérios complementares pré-registrados, campanhas inéditas 07/08 com
  eventos/manifests/hashes/veredictos/reanálise concordantes e revisão
  independente.
- **Próximo teste ou artefato:** plano de campanhas reduzidas completas após
  encerramento objetivo das dependências anteriores.
- **Ambiente necessário:** laboratório controlado, backend real, processos
  independentes, TCP loopback, chaves descartáveis e registros versionados.
- **Responsável sugerido:** pesquisador principal, mantenedor do laboratório e
  revisores independentes.
- **Dependências:** R01, R02, R03, R06 e GA-05; também controles reais NEG-01
  e NEG-02.
- **Risco de interpretação excessiva:** CI verde, reanálise histórica e
  resultados positivos reduzidos não são Gate A concluído ou reprodução
  independente.

### Gate B — item futuro

- **Descrição normativa:** validação experimental futura do subsistema após os
  requisitos obrigatórios do Gate A.
- **Estado:** `NÃO APLICÁVEL NESTA MISSÃO`.
- **Evidência existente:** nenhuma campanha Gate B foi localizada. Os critérios
  históricos o marcam como não testado real.
- **Fonte relacionada:** especificação preservada do DLT, M5B-MISSION e
  relatórios M5b/M5c-00.
- **Método de verificação registrado:** não aplicável.
- **O que foi efetivamente verificado:** somente que Gate B não foi iniciado
  pelos registros consultados.
- **Lacuna concreta:** Gate A ainda não possui base objetiva para progressão.
- **Critério objetivo para encerramento:** fora desta missão; requer primeiro o
  encerramento objetivo do Gate A e decisão humana de iniciar uma missão futura.
- **Próximo teste ou artefato:** não propor campanha nesta missão; preparar
  escopo somente após Gate A.
- **Ambiente necessário:** a definir após Gate A.
- **Responsável sugerido:** pesquisador principal e revisores independentes.
- **Dependências:** Gate A objetivamente concluído.
- **Risco de interpretação excessiva:** Gate B futuro não equivale, por si só,
  a TRL 4.

### Relação entre DLT, MVP-00 e MVP-01

- **Descrição normativa:** não há equivalência normativa entre demonstradores
  de MVP e qualificação do DLT/Gate A.
- **Estado:** `NÃO APLICÁVEL NESTA MISSÃO`.
- **Evidência existente:** MVP-00 é demonstrador local integrado pela PR #42;
  MVP-01 foi integrado pela PR #46 no merge `a6a5afc06d47e2cf6472f761900bc180e172f795`.
- **Fonte relacionada:** `docs/mvp/MVP-00.md`, PR #42, PR #46 e
  `docs/STATUS.md`.
- **Método de verificação registrado:** leitura de implementação/documentação e
  de registros de PR/CI.
- **O que foi efetivamente verificado:** MVP-00 distingue execução atual de
  observação histórica e exige backend ML-DSA-65 real; a PR #46 foi integrada
  com registros CI bem-sucedidos, sem que isso a transforme em qualificação DLT.
- **Lacuna concreta:** demonstradores não fornecem matriz adversarial,
  proveniência de laboratório, ambiente representativo, interoperabilidade
  ampla ou revisão independente.
- **Critério objetivo para encerramento:** não há fechamento por MVP isolado;
  as evidências DLT/Gate A exigem os critérios próprios desta matriz.
- **Próximo teste ou artefato:** manter demonstradores separados e usar apenas
  como apoio técnico, sem promovê-los a evidência de qualificação.
- **Ambiente necessário:** MVP-00 é local; MVP-01, se integrado no futuro,
  permanece TCP loopback e não representa ambiente de produção.
- **Responsável sugerido:** mantenedores de demonstradores e pesquisador
  principal para evitar interpretação indevida.
- **Dependências:** nenhuma para a existência dos MVPs; nenhuma das pendências
  do Gate A é encerrada por eles.
- **Risco de interpretação excessiva:** ML-DSA-65 real, CI verde ou dois nós em
  loopback não constituem certificação, segurança de produção ou TRL 4.

## 5. Tratamento específico de R02 e M5c-00

M5c-00, integrada pela PR #43, removeu `legacy_timeout()` e substituiu a
aceitação de timeout contextualmente vazio por declaração estruturada. O
contrato exige exatamente um `frame_error`, `TimeoutError` e igualdade de
`node_id`, `role` e `step`. Foram adicionadas regressões para declaração
incompleta, divergência, timeout inesperado, múltiplos erros, ausência de
prova e instrumentação inválida.

A entrega também reanalisou, em modo somente leitura, os cinco pacotes
históricos. O registro documenta verificação de `SHA256SUMS`, reavaliação de
critérios/eventos arquivados e comparação do resultado serializado com
`verdicts.json`, além da preservação dos bytes antes/depois.

Isso resolve somente a pendência específica do contrato de timeout do
classificador. Não encerra Gate A, não demonstra timeout declarado real, não
prova segurança, não valida todos os demais critérios e não promove TRL 4.

Limitação de procedência preservada: os manifestos históricos referenciam
`docs/research/evidence/hsl-v2-m5a/original/.gitattributes`, entrada que não
pôde ser extraída dos commits históricos indicados no checkout de CI. Logo, a
reanálise M5c-00 não declarou validação nova da procedência de fontes; ela não
reconstruiu nem alterou a entrada, e verificou somente o que seu método
registrado permite.

## 6. Tratamento específico dos MVPs

| Categoria | MVP-00 | MVP-01 |
| --- | --- | --- |
| Capacidade demonstrada | Um handshake local com dois papéis e codecs HSL Auth v2 existentes, quando ML-DSA-65 real está disponível. | Dois processos independentes em TCP loopback, integrados pela PR #46; permanece demonstrador local. |
| Integração local | Motor, codecs e `PQCProvider` do próprio repositório, com chaves efêmeras em memória. | Integração de dois nós em `127.0.0.1` agora presente em `main`; loopback não representa ambiente operacional. |
| Evidência operacional | Execução atual rotulada `OBSERVED_CURRENT_RUN` e observação histórica separada. | Registro CI pós-merge bem-sucedido e testes de dois nós; não é observação de ambiente operacional nem qualificação DLT. |
| Evidência de qualificação | Nenhuma além de referências históricas claramente limitadas. | Nenhuma. |
| Evidência de segurança | Regressões de protocolo e exigência de backend real; não é prova, auditoria ou certificação. | Nenhuma evidência adicional de qualificação de segurança pode ser inferida do demonstrador integrado. |
| Ambiente representativo | Não. Execução local não representa produção. | Não. TCP loopback não representa ambiente de produção. |
| Interoperabilidade | Interna ao mesmo repositório/implementação. | Nenhuma interoperabilidade ampla observada. |
| Requisito ainda não testado | Rede representativa, ciclo de vida de identidade, outro implementador, carga e revisão externa. | Ambiente não-loopback representativo, outro implementador, persistência/gestão de identidades e qualquer relação com qualificação DLT. |

CI verde não qualifica o DLT. ML-DSA-65 real em demonstrador não constitui
certificação, prova de segurança ou prontidão de produção. Nenhum MVP,
isoladamente, promove Gate A ou TRL 4.

## 7. Dependências e ordem de fechamento

```text
R01 ─┬─> R03 ─> R06 ─┬─> GA-05 / NEG-02 controlado
     │               └─> classificação causal dos controles negativos
     └─> R02 real ─────> timeout declarado, entrega e recuperação

R01 + R02 + R03 + R06 + GA-05 + NEG-01 + NEG-02
  └─> critérios pré-registrados e campanhas reduzidas completas
       └─> revisão independente do Gate A
            └─> eventual decisão humana sobre preparação futura de Gate B
```

R01, R03 e R06 devem ser planejados em sequência porque registros do proxy
alimentam a correlação e a classificação causal. Parte do contrato de R02 pode
ser evoluída em paralelo em fixtures, mas seu encerramento requer emissões e
campanhas reais após R01/R03. GA-05 pode preparar seu wrapper isolado em
paralelo, mas seu resultado útil depende da correlação/classificação de R06.

Nenhuma dessas dependências autoriza iniciar Gate B nesta missão.

## 8. Evidências necessárias

| Lacuna | Evidência necessária | Onde validar |
| --- | --- | --- |
| R01 | Testes reproduzíveis do proxy, logs de ações, bytes transmitidos, digests pré/pós-ação, `attempt_id` e `connection_id` quando aplicável | Laboratório controlado; parte da unidade pode rodar em CI |
| R02 real | Cenário pré-declarado, `frame_error` completo, rejeição/motivo, entrega e recuperação correlacionadas | Laboratório controlado; contrato/fixtures em CI |
| R03 | Manifesto/canal de controle, logs com correlação tripla e fixtures de tentativas/repetições | CI para fixtures; laboratório para registros reais |
| R06 | Evento causal por aceitação, fixture de contagem coincidente e controle negativo real | CI para classificador; laboratório para prova operacional |
| GA-05 | Wrapper externo isolado, hashes de motor/provedor, evento bruto e `FAIL` crítico esperado | Laboratório controlado |
| Gate A | Critérios pré-registrados, campanhas 07/08, manifestos, eventos, hashes, logs, resultados negativos, reanálise e revisão independente | Laboratório, CI e revisão humana |
| Futuro Gate B | Critério formal de entrada aprovado após Gate A, plano experimental separado | Fora do escopo atual |

## 9. Plano de próximos passos

1. **Mapear e instrumentar R01.**
   - Entrada: escopo de laboratório isolado e critérios de ação aprovados.
   - Saída: oito ações determinísticas observáveis com procedência de quadro.
   - Evidência esperada: testes, logs, hashes e manifesto.
   - Risco: confundir escrita de aplicação com comportamento da rede.
   - Fora do escopo: Gate B e promoção de TRL.

2. **Concluir correlação R03 antes de alegações causais.**
   - Entrada: eventos do proxy com campos mínimos definidos.
   - Saída: correlação de tentativa, conexão e digest M1 em testes negativos.
   - Evidência esperada: fixtures e registros controlados versionados.
   - Risco: fusão de tentativas/repetições em uma operação aparente.
   - Fora do escopo: mudança da chave de replay do motor.

3. **Levar R02 do contrato para a instrumentação real.**
   - Entrada: R01/R03 fornecendo evento e correlação suficientes.
   - Saída: timeout declarado real, rejeição e recuperação classificados sem
     `PASS` indevido.
   - Evidência esperada: critérios pré-registrados, eventos brutos e análise.
   - Risco: tratar ausência de prova como sucesso.
   - Fora do escopo: qualificação integral sem os demais controles.

4. **Executar o controle isolado GA-05 e fechar a lacuna R06.**
   - Entrada: wrapper externo, hashes de integridade e vínculo causal definido.
   - Saída: aceitação de M3 inválida detectada como `FAIL` crítico, inclusive
     quando contagens coincidem.
   - Evidência esperada: controle negativo, evento causal e revisão.
   - Risco: alterar indevidamente motor/provedor ou confundir fixture com
     campanha real.
   - Fora do escopo: uso do controle em campanhas honestas.

5. **Planejar, não executar nesta missão, campanhas reduzidas completas.**
   - Entrada: R01/R02/R03/R06/GA-05 objetivamente atendidos e critérios novos
     pré-registrados.
   - Saída: conjunto de evidências para revisão independente do Gate A.
   - Evidência esperada: `qualification-07` e `qualification-08` inéditas,
     reanálise byte a byte, checks remotos e decisão humana.
   - Risco: transformar resultados históricos ou CI em campanha nova.
   - Fora do escopo: Gate B e qualquer promoção de TRL.

## 10. Limitações e não alegações

Este relatório não é auditoria de segurança, certificação, prova de
originalidade, validação de interoperabilidade ampla, benchmark de desempenho
ou qualificação formal. Ele não encerra Gate A, não inicia Gate B, não promove
TRL 4 e não transforma resultados históricos em resultados novos.

Não há alegação de segurança comprovada, vantagem quântica, prontidão de
produção, ambiente representativo, reprodução independente ou integridade de
procedência além do que cada registro citado declara.

## 11. Conclusão

A prontidão atual é parcial e insuficiente para decisão sobre Gate A ou TRL 4.
Há demonstradores locais e evidência histórica positiva reduzida, além de uma
correção limitada do contrato de timeout e de reanálise arquivada. Permanecem
as lacunas concretas R01, R02 real, R03, R06, GA-05, controles negativos reais
e campanhas reduzidas completas pré-registradas.

A próxima ação recomendada é tratar R01/R03/R06 como base de instrumentação e
correlação, preservando a limitação de procedência histórica, antes de planejar
qualquer campanha controlada adicional. Nenhuma ação deste relatório autoriza
Gate B ou promoção de TRL.
