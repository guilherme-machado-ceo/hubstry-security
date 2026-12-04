# HSL Auth v2 — capacidade do estado e disponibilidade (M4)

## 1. Resumo executivo

A M4 introduz quotas locais para as três estruturas de estado. Sob saturação, novas admissões são rejeitadas e as pendências válidas ainda podem ser concluídas. Nos quatro casos de limite do respondente, o backend não assinou a M1 rejeitada. As regressões da M1 passaram com liboqs real.

## 2. Problema tecnológico

A referência admitia estado até a expiração, sem teto de entradas. Cada M1 admitida exige uma assinatura antes de o respondente autenticar o iniciador. Além do custo de assinatura, o crescimento de estado aumenta o trabalho de expiração e pode prolongar a ocupação da trava.

## 3. Revisão examinada

- SHA-base de `main` — `787631f05420d1a587b9e9be90c332c2fdc59cd6`.
- SHA-256 anterior do motor — `c4face57d5b9995ad809e301d649d768c57ebed6bec37555a89cb9cd7ade00f2`.
- SHA-256 M4 do motor — `80c41a7b477a8ca293917e8aa42991525218d535cd5cd2911c4edc4c137d51aa`.

## 4. Diagnóstico anterior

`initiate()` cria `pend_I`. `respond()` cria `pend_R` e `seen` após assinar. `finish()` e `complete()` removem a respectiva pendência após os controles originais, e todos os caminhos executam a expiração na ordem definida no código. A base tinha 354 testes gerais e 130 PQC, incluindo 18 da M1. O benchmark da v2 cria motores a cada rodada, portanto mede um regime sem crescimento acumulado. O modelo simbólico da base provou dez consultas e manteve inconclusiva a de unicidade do registro de M1. [Resultados ProVerif](hsl-v2-proverif-2026-12.md)

## 5. Modelo de ameaças

M1 pode declarar uma identidade registrada sem assinatura do iniciador. As quotas do respondente agrupam essa identidade declarada, enquanto a quota do iniciador agrupa o par esperado. B só autentica o iniciador após verificar M3. Um rótulo declarado pode consumir a quota de um par legítimo. O teste T9 usa uma mensagem de fixture com apenas campos públicos e observa a admissão de C quando ainda há vaga global.

## 6. Política de capacidade

| Estrutura | Global | Por identidade | Critério de identidade |
|---|---:|---:|---|
| `pend_I` | 128 | 16 | Par esperado |
| `pend_R` | 128 | 16 | Declaração em M1 |
| `seen` | 512 | 64 | Declaração em M1 |

Cada limite é um inteiro positivo. O limite por identidade é subordinado ao global. Cada limite de `seen` é pelo menos o limite análogo de `pend_R`, com validação na configuração.

## 7. Justificativa dos padrões

Os padrões experimentais permitem até 16 operações em voo de cada identidade em cada papel e 128 por motor por papel. Reservar quatro registros por vaga de pendência dá margem para conclusões que liberam a pendência e mantêm a entrada no registro. Esses valores são escolhas iniciais de engenharia para manter pequenos os estados de teste e a contenção de memória. O laboratório ainda não mediu dimensionamento para hardware ou tráfego de produção.

## 8. Dimensionamento de concorrência

Sob fluxo estável, a ocupação aproximada de pendências é taxa de admissão vezes duração média da pendência. Sessões lentas ou abandonadas podem fazer `pend_R` saturar antes de `seen`. Em uma carga concentrada em uma identidade, a quota local de 16/64 pode saturar enquanto o motor ainda dispõe de capacidade global. Concluir uma sessão libera uma pendência e deixa o respectivo registro até sua expiração.

## 9. Estimativas de admissão sustentada

**DERIVED.** Com `W = 60 s`, dividindo a capacidade de `seen` pelo tempo de retenção:

| Retenção | Motor (512 registros) | Identidade (64 registros) |
|---|---:|---:|
| Máxima, `2W = 120 s` | 4,27 admissões/s | 0,53 admissões/s |
| Próxima de `W = 60 s` | 8,53 admissões/s | 1,07 admissões/s |

Os cálculos supõem carga sustentada e espaço para pendências. A aceitação de M1, a conclusão do handshake e a taxa de processamento instantânea são métricas distintas. Rajadas podem ocupar o saldo disponível até ocorrer expiração.

## 10. Semântica dos limites

O motor expira o estado na ordem anterior, mantém as verificações de M1 e dá precedência à identificação de replay sobre capacidade. A capacidade é verificada antes de gerar novo nonce ou assinar. `HSLCapacityError` preserva a captura por `HSLAuthError` e identifica a estrutura e o escopo esgotado. Erros de entrada, timestamp, replay e ausência de pendência mantêm os motivos existentes. Os motivos ficam no motor local.

## 11. R-01, R-02 e H-1

**OBSERVED.** O hash da M1 completa distingue variantes. Assinatura malsucedida deixa a capacidade disponível e permite tentativa posterior. Entradas inválidas nas operações de conclusão preservam a pendência legítima, inclusive sob saturação. Uma variante pode ocupar uma vaga e impedir uma admissão posterior sem colidir com a chave antirreplay do desafio legítimo.

## 12. Sincronização e contabilidade

A mesma `RLock` protege verificação da quota, assinatura e publicação de estado. As contagens por identidade são calculadas sobre as estruturas existentes sob a trava. O motor mantém três coleções; a M4 não mantém contadores ou índices auxiliares. A fotografia `occupancy()` usa a trava, retorna apenas contagens físicas e limites e não chama o relógio. A contagem por identidade e a expiração ainda percorrem o estado relevante.

## 13. Expiração e retenção

**OBSERVED.** As fronteiras da M1 passaram sem mudança de asserções. Os casos M4 liberam pendências por consumo e por expiração e preservam `seen` na conclusão. No limite máximo, uma entrada criada em `tA − W` ainda estava válida em `tA + W`; o próximo valor representável liberou a vaga. Entradas logicamente vencidas podem aparecer na fotografia até a primeira operação que execute a expiração.

## 14. Testes adicionados e validação

**OBSERVED.** São 55 novos casos. Passaram os 354 gerais, 185 PQC, 55 M4 e 18 M1. A seleção de controles, concorrência, saturação, capacidade e fronteiras aprovou 61 casos. A compilação Python passou. Sem liboqs, M1 e M4 registraram 73 casos pulados com a política opcional, e a coleta falhou com `HUBSTRY_REQUIRE_PQC=1`. A M1 apenas passou a importar o marcador da suíte original.

## 15. Matriz de evidências

| Testes | Resultado observado |
|---|---|
| T1–T2 | Tipos e relações inválidas recusados. Configuração anterior compatível, quotas esperada e global aplicadas, liberação por consumo e expiração. |
| T3–T4 | Quatro limites do respondente exercitados separadamente. Estado intacto e zero novas chamadas que assinam ao rejeitar por capacidade. |
| T5–T6 | Falha injetada sem estado residual. Replays detectados na saturação e registros válidos preservados até expiração. |
| T7–T8 | Uma admissão por vaga disputada. M2/M3 válidas ainda concluem sob saturação e mensagens inválidas preservam pendências. |
| T9–T10 | Uma declaração em M1 basta para atribuir ocupação à quota local. Outro par consegue vaga global disponível. Retenção de `2W` reproduzida. |
| T11–T12 | Regressões prévias aprovadas. Fotografia física consistente e composta de contagens e limites. |

## 16. Concorrência

As duas disputas locais soltaram oito chamadas por barreira com uma única vaga. Em cada papel houve uma admissão e sete rejeições por limite global. A fotografia final mostrou uma pendência. No respondente também mostrou uma entrada em `seen`. Isso é evidência para os escalonamentos executados.

## 17. Saturação e caracterização local

**OBSERVED.** Dois motores em processo único com ML-DSA-65 real (liboqs e liboqs-python 0.16.0, Python 3.12.14, Linux 6.18.64 x86-64, AMD EPYC 9V74). O relógio injetado controlou ocupação e expiração. Foram 50 amostras por perfil após cinco de aquecimento. Os números de assinatura abaixo contam a tentativa medida de M1, deixando a preparação de estado fora da contagem. Os três primeiros perfis admitem uma M1 legítima. O quarto exercita rejeição por saturação de `pend_R`, com `seen` ainda abaixo da capacidade experimental de 64.

| Perfil | `pend_R` / `seen` antes | Admitidas / rejeitadas | Assinaturas M2 | Mediana respond (µs) | Mediana complete (µs) | Mediana da admissão após expirar (µs) | Python atual / pico (bytes) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Baixo | 0 / 0 | 50 / 0 | 50 | 122,45 | 54,16 | 101,02 | 0 / 48 |
| Intermediário | 16 / 16 | 50 / 0 | 50 | 133,89 | 64,13 | 133,64 | 61.632 / 71.600 |
| Próximo | 31 / 31 | 50 / 0 | 50 | 114,04 | 61,79 | 110,06 | 119.389 / 129.357 |
| Saturado | 32 / 32 | 0 / 50 | 0 | 13,23 | 62,74 | 108,36 | 123.168 / 133.136 |

A conclusão usa M3 legítima e mede apenas `complete()`. Para medir a recuperação, a próxima M1 foi oferecida ao motor após avançar o relógio em `W + 1`, incluindo o custo de expiração em `respond()`. A memória foi medida separadamente com `tracemalloc`, após criar o motor e preparar as mensagens. São bytes rastreados pelo alocador Python durante o ensaio, sem contabilizar memória nativa de liboqs, RSS ou custo de criar os motores.

O ensaio sustentado ofereceu quatro M1 legítimas por segundo virtual, com uma identidade e quota de `seen = 64`. Foram descartados 120 s virtuais iniciais e observados os 240 s seguintes. Com offset zero, foram admitidas e concluídas 256 das 960 tentativas (1,07/s virtual), contra estimativa de 64/60 ≈ 1,07/s. Com offset de `W`, foram admitidas e concluídas 128 de 960 (0,53/s virtual), contra 64/120 ≈ 0,53/s. Cada admissão produziu uma M2 assinada. O relógio virtual foi avançado pelo ensaio, portanto essas taxas expressam a política sob o roteiro definido. As latências de parede são locais ao processo.

O manifesto registra a configuração, versões, parâmetros e comando de reprodução. Seu SHA-256 é `6e4e5f877e79019f2eca0c0e42906b525d01ddb3d66223b1fb540b387840ceaa`. O SHA-256 das observações brutas é `77876bd9eb593894b12516f7e9f9255b81acc564dab293472a6651a1e8267742`. [Manifesto](evidence/hsl-v2-m4/manifest.json) · [Observações](evidence/hsl-v2-m4/observations.json)

## 18. Limitações da política

Limites de coleções, latência em processo e bytes Python são evidências de naturezas diferentes. Saturação pode negar novas sessões legítimas. A quota declarada não fornece isolamento entre pares autenticados. Trabalho antes da admissão, contenção, transporte e recursos externos ao motor permanecem relevantes. Disponibilidade sob tráfego real e resistência geral a DoS estão **NOT TESTED**.

## 19. Inclusão de traços e correspondência

**DERIVED.** A revisão integral do diff e a comparação sintática das funções confirmaram que os codecs, transcrito, criptografia, expiração, finalização e verificações anteriores permanecem iguais. Cada mudança de transição é explicitada abaixo.

| Operação | Efeito da M4 na projeção |
|---|---|
| `initiate()` | Após validação do par e expiração, pode rejeitar antes de gerar nonce e inserir pendência. O ramo admitido mantém a construção e a inserção anteriores. |
| `respond()` | Após validação, janela e replay, pode rejeitar antes de nonce, assinatura e inserções. O ramo admitido conserva a ordem dos efeitos, inclusive gravar `seen` após assinar. |
| `finish()` e `complete()` | Verificações, ordem e consumo são idênticos. Encerram pendências mesmo sob saturação. |
| `occupancy()` e configuração | A leitura usa a trava sem alterar o protocolo. A configuração validada é tratada como fixa durante a execução. |

Fixadas as entradas e as leituras de relógio dos passos preservados, projete os traços sobre assinaturas, mensagens, aceitações e estado válido. Retire fotografias e rejeições locais novas. Uma rejeição nova só pode ter removido entradas já vencidas via `_expire()`. Sob relógio monotônico, essas mesmas entradas seriam removidas pela próxima expiração de um passo preservado, sem afetar o estado válido. O argumento supõe o relógio e provedor confiáveis, sem chamadas reentrantes da aplicação ao motor durante callbacks. A trava única preserva a ordem serializável das operações de threads. Por indução sobre os passos preservados, cada aceitação nova tem uma execução anterior com os mesmos dados e efeitos de segurança. A projeção pode perder transições alcançáveis da base e pode recusar handshakes antes possíveis.

Isso justifica o uso do modelo existente como abstração para as propriedades universais já analisadas sob suas hipóteses. É uma justificativa de refinamento por inspeção, sem prova mecanizada do Python ou da política de capacidade. Alcançabilidade, progresso e disponibilidade ficam fora do argumento. A consulta de unicidade do registro de M1 continua inconclusiva. Os resultados Tamarin permanecem associados à revisão que sua missão efetivamente analisou.

## 20. CodeScene

O ambiente não expõe MCP ou CLI do CodeScene. O GitHub fornece o check `CodeScene Code Health Review (main)`. A API não apresentou uma pontuação de arquivo na `main` para o motor. Como referência histórica, na PR da M1 o check sinalizou `test_concurrent_complete_consumes_pending_entry_once` como método complexo e atribuiu 9,69 ao arquivo então novo. A alteração M4 nesse arquivo importa apenas o marcador PQC e preserva o corpo do teste. [Check histórico da M1](https://codescene.io/projects/88632/delta/results/8743986)

Na primeira revisão M4 (commit `99d25d9`), o CodeScene reprovou o gate de arquivo novo. O arquivo `test_hsl_auth_v2_m4.py` recebeu 9,69 por excesso de argumentos em `test_responder_limits_reject_before_signing`. O teste tinha cinco argumentos. A revisão seguinte usa três, agrupando o caso parametrizado e delegando a instrumentação a uma fixture. Os quatro cenários e as asserções permanecem. [Primeiro check M4](https://codescene.io/projects/88632/delta/results/8744328) · [Checks do SHA atual](https://github.com/guilherme-machado-ceo/hubstry-security/pull/36/checks)

Na segunda revisão (commit `969edd5`), o gate ainda reprovou com 9,69, desta vez por cinco argumentos em `_fill_responder`. A revisão seguinte reduziu o helper a três entradas, delegando ao teste a escolha dos iniciadores e mantendo o cenário que libera `pend_R` antes de testar `seen`. [Segundo check M4](https://codescene.io/projects/88632/delta/results/8744352)

A terceira revisão (commit `34e9617`) aprovou os três gates do CodeScene na comparação com `main`. O check não publicou pontuações absolutas por arquivo. A revisão registrou a aprovação depois de simplificar o teste e sua preparação, com as garantias e as asserções preservadas. [CodeScene aprovado](https://codescene.io/projects/88632/delta/results/8744363)

Os dois jobs formais da primeira execução foram interrompidos antes das consultas pelo HTTP 503 no download oficial do ProVerif. A trava da v2 passou e a execução local com ProVerif 2.05 reproduziu os cinco gabaritos. [Primeira execução formal remota](https://github.com/guilherme-machado-ceo/hubstry-security/actions/runs/47393030184)

## 21. Reprodução

Após instalar as dependências e configurar liboqs 0.16.0 com o commit fixado no CI:

```bash
python -m compileall -q quantum hsl post-quantum tests
python -m pytest tests/ --ignore=tests/pqc -q
HUBSTRY_REQUIRE_PQC=1 python -m pytest tests/pqc -q
HUBSTRY_REQUIRE_PQC=1 python -m pytest tests/pqc/test_hsl_auth_v2_m4.py -q
HUBSTRY_REQUIRE_PQC=1 python -m pytest tests/pqc/test_hsl_auth_v2_m1.py -q
HUBSTRY_REQUIRE_PQC=1 python -m pytest tests/pqc/test_hsl_auth_v2_m1.py tests/pqc/test_hsl_auth_v2_m4.py -q -k 'mutation or concurrent or capacity or boundary or clock or saturated or releases'
python post-quantum/bench_hsl_v2_m4.py --rounds 50 --output docs/research/evidence/hsl-v2-m4
sha256sum docs/research/evidence/hsl-v2-m4/*.json hsl/hsl_auth_v2.py
```

## 22. Contribuição para o futuro gate TRL 4

A política de admissão, as regressões com backend real e as observações reproduzíveis de capacidade acrescentam evidências controladas de comportamento do subsistema. A classificação do sistema segue o ledger e a revisão humana. [Ledger TRL](../TRL.md)

## 23. Lacunas remanescentes

Reprodução independente, medição com transporte real e determinação de parâmetros em ambiente representativo continuam pendentes. Também seguem fora da evidência o custo total de memória nativa e a validação de disponibilidade sob carga externa.
