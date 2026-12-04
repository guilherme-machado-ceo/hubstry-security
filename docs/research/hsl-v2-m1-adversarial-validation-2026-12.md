# HSL Auth v2 — validação adversarial M1

## 1. Objetivo

Medir, em um ambiente de laboratório, a correspondência entre propriedades do HSL Auth v2 e o comportamento das APIs Python com ML-DSA-65. A M1 examina a vinculação de assinaturas, a concorrência, a associação de sessões e as fronteiras de expiração. O [modelo ProVerif](hsl-v2-proverif-2026-12.md) permanece a referência para os resultados simbólicos.

## 2. Revisão examinada

A base é a `main` em `6e642b0e94ea56f9bcb8e276342a96b51e00f81f`. O SHA-256 de `hsl/hsl_auth_v2.py` é `c4face57d5b9995ad809e301d649d768c57ebed6bec37555a89cb9cd7ade00f2`, o mesmo registrado na seção 13 da [especificação](../specs/hsl-auth-v2-spec.md). A base contém R-01, R-02 e o modelo formal. A nova suíte está em [`test_hsl_auth_v2_m1.py`](../../tests/pqc/test_hsl_auth_v2_m1.py).

## 3. Ambiente experimental

- Debian GNU/Linux 13, Linux 6.18.64, x86-64, KVM. Processador AMD EPYC 9V74, três CPUs lógicas visíveis e cota de duas CPUs no cgroup.
- Python 3.12.14. liboqs compilada em modo Release como biblioteca compartilhada a partir da tag 0.16.0, commit `5a1a854b0dc9f2141bdc771c555ee60c37950183`, com GCC 14.2.0 e CMake 4.5.1. Pacote liboqs-python 0.16.0.
- O CI usa Python 3.12 e executa três jobs independentes para sintaxe, suíte geral e suíte PQC com `HUBSTRY_REQUIRE_PQC=1`, liboqs 0.16.0 no commit acima e liboqs-python 0.16.0. A carga do host compartilhado e a frequência instantânea da CPU não foram controladas. [Workflow de CI](../../.github/workflows/ci.yml)

## 4. Metodologia

Os testes instanciam motores reais com chaves de teste, passam as mensagens pelo codec binário e verificam resultados e motivos específicos de rejeição. A chave privada de cada nó fica acessível ao ensaio para produzir assinaturas controladas. A suíte injeta relógios, barreiras de threads e mutações locais às instâncias. Os controles aplicam a assinatura e a verificação reais ao corpo mutado. O escopo de `monkeypatch.context()` restaura os métodos em cada instância. Ambos os controles verificam o comportamento após sair desse escopo.

## 5. Cobertura preexistente e testes adicionados

A suíte da base já exercitava o handshake válido com concordância de identificadores, a vinculação no nível do provedor, H-1, R-01/R-02, repetição e fora de ordem em sessões isoladas, expiração com estado já vencido e concorrência em `finish()`. O teste de vinculação existente verifica o corpo assinado diretamente pelo provedor e admite uma alteração de byte como alternativa quando as assinaturas coincidem.

Os 112 casos PQC da base passaram localmente, incluindo 92 específicos da v2. A M1 acrescenta 18 casos coletáveis: três para E1, incluindo dois controles; um para E2; um para E3; e 13 para E4. A suíte anterior foi preservada. Os casos de fronteira usam o representável imediatamente adjacente de cada lado. A repetição de uma chamada já aceita confirma o consumo observável da entrada pendente. Com pytest 9.2.0, a sintaxe passou, a suíte geral aprovou 354 casos, e a suíte PQC com backend obrigatório aprovou 130 casos. Os 18 novos casos passaram isoladamente e em ordem inversa de coleta. Os dois controles também passaram em seleção isolada. Os números desta seção vêm da execução local.

## 6. Matriz de propriedades e resultados

| Entrega | Propriedade ou objetivo | Experimento | Evidência |
|---|---|---|---|
| E1 | Vinculação a σB exata, associada a P2 | Duas assinaturas válidas e distintas de B sobre o mesmo T, exercitando `finish()` e `complete()` | OBSERVED. A aceitou a segunda assinatura. B rejeitou M3 e preservou a pendência. |
| E1.1 | Capacidade de detectar regressão de vinculação | Mutação A em `finish()`; mutação B em `finish()` e `complete()` | OBSERVED. Os dois controles detectaram os efeitos esperados. |
| E2 | Aceitação única de M3, associada a P4 | Oito chamadas de `complete()` liberadas pela mesma barreira | OBSERVED. Uma aceitação e sete rejeições por falta de pendência. |
| E3 | Associação por sessão e preservação de pendências após entradas inválidas | Três sessões simultâneas e uma anterior, com mensagens trocadas, fora de ordem e repetidas | OBSERVED. Entradas incompatíveis foram rejeitadas e as três sessões legítimas completaram. |
| E4 | Janela inclusiva, expiração e repetição após M1 | Seis casos de janela, seis de pendência e um de registro `seen` | OBSERVED. Limites inclusivos, expiração confirmada e uma divergência documental sobre a duração de `seen`. |
| E5 | Baseline de custo local | Benchmark existente com motores novos por rodada | OBSERVED. 1.000 rodadas medidas por versão, com mediana v2 de 0,3437 ms e p95 de 0,5318 ms. |
| E6 | Registro de evidências e reprodução | Este relatório e os comandos abaixo | OBSERVED. Evidências registradas para revisão independente. |

## 7. Vinculação e controles de mutação

**OBSERVED.** O handshake legítimo completou com o mesmo identificador nos dois nós. No ensaio de vinculação, o provedor verificou duas assinaturas de B distintas sobre o mesmo corpo canônico. `finish()` aceitou a segunda. A assinatura de A verificou com a segunda assinatura de B no corpo e falhou com a primeira. `complete()` rejeitou a mensagem final e conservou a pendência. Uma assinatura de A sobre o corpo original permitiu consumir essa mesma pendência uma vez.

| Controle | O que mudou em memória | Consequência observada |
|---|---|---|
| A | Apenas o corpo assinado no iniciador, sob o rótulo de M3 | O handshake legítimo falhou em `complete()` com `verify authentication failed`. Após a restauração, um handshake legítimo voltou a produzir identificadores iguais. |
| B | Corpos de assinatura em A e de verificação em B, sob o rótulo de M3 | O handshake legítimo manteve identificadores iguais. Com a segunda assinatura válida, ambos os papéis aceitaram, com identificadores diferentes. Após a restauração, B voltou a rejeitar a assinatura final associada à resposta alternativa. |

Os ensaios usaram a chave privada de B para produzir a assinatura alternativa. O resultado verifica a vinculação a P2 na implementação. A resistência forte à falsificação (SUF-CMA) discutida na seção 9 da especificação permanece uma hipótese do protocolo neste relatório. Maleabilidade e falsificação sem chave privada permanecem NOT TESTED.

## 8. Concorrência em `complete()`

**OBSERVED.** Das oito chamadas sobre a mesma M3, uma retornou a sessão esperada, com o mesmo identificador do iniciador. Sete retornaram `no pending session for this verify message`. A repetição após a disputa teve a mesma rejeição. A barreira abre quando os oito trabalhadores estão prontos e as esperas são limitadas.

## 9. Sessões intercaladas

**OBSERVED.** A→B, A→C e C→B estavam pendentes no mesmo roteiro. O teste rejeitou uma M2 entregue ao iniciador de outra sessão, uma M2 de C associada ao nonce da sessão com B, uma M3 entregue antes de existir a pendência do destinatário e uma M3 que usava a assinatura de outra sessão. Rejeitou também M1, M2 e M3 de um handshake anterior. Todos os três handshakes pendentes completaram com o par esperado e com identificadores iguais nos dois lados e distintos entre sessões. Repetições das três respostas e das três mensagens finais foram rejeitadas.

## 10. Fronteiras temporais

**OBSERVED.** Com o timestamp de M1 inteiro fixado em 1024 s, o relógio `float` percorreu cada fronteira por valores adjacentes representáveis obtidos com `math.nextafter`. A aceitação ocorreu no interior e exatamente em ambos os limites de `|agora − tA| ≤ W`. Logo fora de cada limite, `respond()` retornou `challenge timestamp outside window`. A pendência do iniciador e a do respondente permaneceram utilizáveis imediatamente antes de `W` e em `W`, com rejeição de uma segunda chamada. Imediatamente depois de `W`, cada método rejeitou por falta de pendência.

O desafio idêntico foi rejeitado como repetição no limite inferior, imediatamente antes do limite superior e no limite superior. No próximo valor representável após o limite superior, a entrada tinha sido removida e a rejeição passou a ser por timestamp. Esses resultados concordam com a janela da seção 8 e com a expiração do registro na seção 7.1.

## 11. Benchmark e condições experimentais

**OBSERVED.** Medição em 4 de dezembro de 2026 às 14h26min54s em São Paulo (UTC−03). O script existente executou 20 rodadas de aquecimento descartadas e 1.000 rodadas medidas por versão, em sequência no mesmo processo e sem testes em paralelo. Cada rodada usou motores novos. Os identificadores foram `alice-node-01` (13 bytes) e `bob-node-02` (11 bytes), com a configuração padrão. O p95 usa a amostra ordenada na posição `ceil(0,95 × n)`.

| Protocolo | M1 (B) | M2 (B) | M3 (B) | Total (B) | Mediana (ms) | p95 (ms) |
|---|---:|---:|---:|---:|---:|---:|
| v2 / ML-DSA-65 | 59 | 3.390 | 3.343 | 6.792 | 0,3437 | 0,5318 |
| v1 / PSK-HMAC | 58 | 112 | 66 | 236 | 0,0355 | 0,0401 |

O relógio de parede monotônico `perf_counter_ns` mede as quatro chamadas do motor, as verificações, assinaturas, nonces, manutenção de estado, derivação de identificadores, serialização e desserialização, incluindo a instrumentação do script. Ficam fora da cronometragem a geração de chaves, a criação dos motores, a comparação dos identificadores de sessão e o transporte em rede. As chaves públicas ficam fora da contagem de bytes transmitidos. Os motores novos também excluem o custo de um registro acumulado entre rodadas.

O baseline anterior a R-01/R-02 mediu 0,4400 ms de mediana e 0,6371 ms de p95 em uma VM Azure com Intel Xeon Platinum 8573C e Python 3.12.16. O tamanho no fio foi idêntico. Como CPU, runtime e ambiente diferem, as medições não isolam o efeito das duas correções. [Baseline F-01b](hsl-v2-f01b-report-2026-12.md)

## 12. Achados e limitações

**Duração de `seen` — OBSERVED e DERIVED.** O caso de fronteira registra o desafio quando o relógio do respondente marca `tA − W`. A entrada ainda está presente em `tA + W` e é removida na operação seguinte após esse instante. Logo, o intervalo máximo de validade lógica da entrada é `(tA + W) − (tA − W) = 2W`, ou 120 s com a configuração padrão. A remoção física é feita na próxima operação do motor. A seção 9.3 descreve ocupação de até `W` para `pend_R` e `seen`. A seção 7.1 e o pseudocódigo da seção 8 especificam `tA + W` para `seen`, em concordância com o código. A diferença é documental e afeta a estimativa de retenção de memória e de custo de expiração, com severidade baixa no escopo observado. O ensaio observou rejeição do replay. O impacto identificado é de disponibilidade. O efeito agregado sobre disponibilidade sob carga permanece NOT TESTED.

**Alcance.** As evidências são específicas à implementação, às entradas e ao backend executado. A matriz cobre três pares sob um roteiro controlado e uma disputa entre oito threads. Segurança computacional do protocolo, correção da liboqs, teste de carga, latência de rede e resistência a canais laterais permanecem NOT TESTED.

## 13. Contribuição para o futuro gate TRL 4

Os experimentos fornecem uma matriz executável de integração positiva e negativa do subsistema e uma baseline após R-01/R-02 com backend real. Para o [ledger TRL](../TRL.md), são evidências de comportamento e reprodutibilidade do subsistema em ambiente controlado. O gate do sistema permanece sujeito às etapas do ledger e à decisão humana.

## 14. Lacunas remanescentes

- Reprodução independente do conjunto M1 e de suas condições de medição.
- Validação com transporte real, consumo de recursos sob carga e cenários de reinício, relógios e divergência de configuração mais amplos.
- Exploração sistemática de escalonamentos e de participantes registrados maliciosos. Os três nós de E3 são honestos.
- A consulta simbólica de unicidade do registro contra M1 idêntica permanece inconclusiva. Os testes de fronteira são evidências para os casos exercitados.

## 15. Reprodução

Em um ambiente Python 3.12, instale `liboqs-python==0.16.0`, pytest e as dependências de `requirements-quantum.txt`. Compile liboqs 0.16.0 no commit da seção 3 com as opções abaixo. Execute os testes e o benchmark a partir da raiz do repositório.

```bash
export OQS_INSTALL_PATH=/caminho/para/liboqs-0.16.0
cmake -S /caminho/para/liboqs-fonte -B /tmp/hsl-m1-liboqs-build \
  -DBUILD_SHARED_LIBS=ON -DOQS_BUILD_ONLY_LIB=ON \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$OQS_INSTALL_PATH"
cmake --build /tmp/hsl-m1-liboqs-build --target install
export LD_LIBRARY_PATH="$OQS_INSTALL_PATH/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
python -m compileall -q quantum hsl post-quantum tests
python -m pytest tests/ --ignore=tests/pqc -q
HUBSTRY_REQUIRE_PQC=1 python -m pytest tests/pqc -q
HUBSTRY_REQUIRE_PQC=1 python -m pytest tests/pqc/test_hsl_auth_v2_m1.py -q
HUBSTRY_REQUIRE_PQC=1 python -m pytest tests/pqc/test_hsl_auth_v2_m1.py -q -k mutation
python post-quantum/bench_hsl_v2.py --rounds 1000 --json /tmp/hsl-v2-m1-bench.json
```
