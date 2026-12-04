# hsl-v2-digital-laboratory-twin-spec-2026-12.md

# Especificação científica do Digital Laboratory Twin para o HSL Auth v2 (M5a)

| Item | Valor |
|---|---|
| Documento | Especificação técnica e científica do laboratório virtual (Digital Laboratory Twin, DLT) para o subsistema HSL Auth v2 |
| Missão | M5a, exclusivamente documental. Esta versão revisa e conclui a execução anterior, interrompida por limite de tokens. |
| SHA do corpus | `4cae5c7b0ce6abf4b4359587ab0ecc7c4fba626e` (`origin/main`). Os arquivos foram lidos dos blobs Git, com os bytes originais. |
| Base da execução interrompida | `787631f05420d1a587b9e9be90c332c2fdc59cd6`, anterior à M4. Foi substituída como base. |
| Data | 2026-12 |
| Executor | Modelo de linguagem via Anthropic Messages API, em chamada única, sem ferramentas, sem acesso à rede e sem execução |
| Estado | Proposta para revisão técnica independente. O laboratório não foi implementado nem executado, e esta especificação não aprova nenhum gate. |
| Classificação das afirmações | Todas as propostas deste documento são **HYPOTHESIS** ou **NOT TESTED**. Os resultados atribuídos à M1, à M4 e ao ProVerif reproduzem o que os relatórios do corpus registram e não foram observados nesta missão. Os relatórios ausentes do corpus são citados apenas pelo que outros documentos do corpus dizem deles. |
| Convenção | Os requisitos do laboratório usam o prefixo **RL-** para não colidir com os achados de revisão R-01 e R-02. |

---

## 1. Resumo executivo

O HSL Auth v2 é um protocolo experimental de **autenticação mútua de entidades** em três mensagens. Cada parte assina o transcript com ML-DSA-65 por meio do `PQCProvider`, sobre a liboqs 0.16.0. O protocolo não estabelece chave, não cifra e não protege mensagens de aplicação. Por isso, não substitui o TLS nem qualquer outro protocolo de canal seguro.

**Evidências no SHA do corpus**, conforme os relatórios de origem:

| Frente | O que o corpus registra |
|---|---|
| Testes em processo | O relatório M4 §14 registra 354 testes gerais e 185 PQC aprovados localmente, incluindo 18 da M1 e 55 da M4, com backend obrigatório. |
| Política de capacidade (M4) | Integrada à `main`. Há quotas globais e por identidade para `pend_I`, `pend_R` e `seen`, a exceção `HSLCapacityError` e a fotografia `occupancy()`. |
| Verificação simbólica | ProVerif 2.05, com 10 consultas provadas e 1 inconclusiva (unicidade do registro de uma M1 idêntica). O modelo abstrai as quotas. A correspondência com a M4 foi argumentada por inspeção, sem mecanização (spec §13.3). |
| Desempenho | M1: mediana de 0,3437 ms por handshake, sem rede. M4: caracterização de saturação em processo único com relógio virtual. |

**Lacuna.** Nenhuma dessas evidências envolve processos separados, transporte real, perturbação de rede, reinício, saltos do relógio de parede, adversário ativo entre processos ou saturação sob tráfego concorrente real.

**Proposta**:

- processos Linux independentes no mesmo host, comunicando por TCP real em loopback;
- um proxy adversarial na camada de aplicação;
- um participante malicioso C registrado;
- emulação de rede no kernel como camada complementar;
- evidências em JSONL e CSV, com manifesto e hashes calculados sobre os blobs Git;
- critérios fixados antes da campanha.

Não há containers, VMs, orquestradores nem painéis.

**Gates**:

- **Gate A:** o laboratório está operacional.
- **Gate B:** o subsistema foi validado experimentalmente no laboratório.

O Gate B **não** equivale a TRL 4. A declaração de TRL 4 exige reprodução independente, revisão humana e decisão do pesquisador principal ([ledger TRL](../TRL.md)).

---

## 2. Diagnóstico tecnológico

### 2.1 Corpus utilizado

Os hashes são os informados com o corpus e foram calculados sobre os bytes dos blobs Git. Esta missão não os recalculou.

| Arquivo | SHA-256 |
|---|---|
| hsl/hsl_auth_v2.py | `80c41a7b477a8ca293917e8aa42991525218d535cd5cd2911c4edc4c137d51aa` |
| docs/specs/hsl-auth-v2-spec.md | `e54bcf237e4db6ca4dd16b12a1be168825abcac41b55b44aace1783b223e38b1` |
| docs/research/hsl-v2-m4-state-exhaustion-hardening-2026-12.md | `b26ce79c518ba910a6b33d229731c0354d908c51e8241eb7613aab8f322ca8cc` |
| docs/research/evidence/hsl-v2-m4/manifest.json | `6e4e5f877e79019f2eca0c0e42906b525d01ddb3d66223b1fb540b387840ceaa` |
| tests/pqc/test_hsl_auth_v2_m4.py | `c9527b01b519877f5b06a5fb010be572d5b3fe01204140d1a93087765842bf9e` |
| post-quantum/bench_hsl_v2_m4.py | `a1d205292c1958dc5936a1a75983ba4114946a8eb2eb7c58e0de5444232e1de2` |
| docs/research/hsl-v2-m1-adversarial-validation-2026-12.md | `985d55007287554a720cb93432463d933bc1c42c0c255f2225ac1614a7e28796` |
| docs/TRL.md | `b38aff5717fbfa2bfe7a62827d7ebda396365320d82aeaadaac37ee343307d16` |

**Consistência textual.** O hash do motor coincide com o registrado na spec §13.1 e com o "SHA-256 M4 do motor" do relatório M4 §3. O hash do manifesto coincide com o citado no relatório M4 §17. A coincidência foi observada nos documentos, não por cálculo.

**Hashes da execução anterior.** A tabela de hashes da execução interrompida (base `787631f0`) fica **substituída**. Vários valores divergiam pela conversão de fim de linha (ver §2.3, INC-01).

### 2.2 Estado da M4: o que está e o que não está integrado

| Item | Situação em `4cae5c7b` |
|---|---|
| Quotas no motor (`HSLAuthV2Capacity`, `HSLCapacityError`, `occupancy()`) | **Integrado.** O código está presente e o hash coincide com o da spec §13.1. |
| Spec §7.4 (política) e §13.3 (correspondência) | **Integrado.** |
| Testes M4, benchmark M4, relatório e manifesto | **Integrados** (presentes no corpus). |
| Commit de integração da M4 | Não identificado no corpus. O relatório cita a PR #36. |
| `observations.json` da M4 | **Ausente do corpus.** Nesta missão não houve inspeção independente das amostras brutas. Os números citados são atribuídos ao relatório M4. |
| Modelo ProVerif atualizado para quotas | **Não existe, por decisão registrada.** O modelo abstrai as quotas (spec §13.3). |
| Ledger TRL atualizado para a v2 e a M4 | **Não integrado** (INC-05). |
| DLT, harness multiprocesso e transporte | **Não existem.** |

### 2.3 Documentos referenciados e ausentes do corpus

Não se infere o conteúdo destes documentos:

- `post-quantum/pqc_provider.py`, `post-quantum/oqs_adapter.py`, `post-quantum/bench_hsl_v2.py`;
- `tests/pqc/test_hsl_auth_v2.py`, `tests/pqc/test_hsl_auth_v2_m1.py`;
- `formal/proverif/*` e os gabaritos;
- `.github/workflows/ci.yml` e `formal.yml`;
- relatórios F-01b e ProVerif;
- `README.md`, `docs/STATUS.md`, `CONTRIBUTING.md`, `requirements-quantum.txt`;
- artefatos Tamarin, citados no relatório M4 §19;
- `observations.json`;
- configuração do CodeScene e do ruleset.

A M5b deve registrar o hash desses arquivos no manifesto, pelo método de RL-14.

### 2.4 Inconsistências

| ID | Inconsistência | Situação no SHA do corpus | Tratamento |
|---|---|---|---|
| INC-01 | Na execução anterior, os hashes informados divergiam dos registrados no repositório. A causa foi a conversão LF→CRLF do checkout no Windows. O solicitante verificou que o mesmo blob com CRLF reproduz o hash divergente. | **Resolvida.** Vira requisito. | RL-14: hashes calculados sobre `git show <sha>:<arquivo>` ou sobre checkout com `core.autocrlf=false`, com o método registrado no manifesto. |
| INC-02 | A spec afirmava ausência de verificação formal (cabeçalho, §9.2, §12). | **Resolvida na spec atual.** O cabeçalho e a §12 remetem à §13. | Nenhum. |
| INC-03 | A spec §9.3 dizia que `seen` é ocupado "por até W". | **Resolvida na spec atual.** A §9.3 registra duração lógica de até 2W. O relatório M1 §12 descreve o texto antigo e é histórico. | O dimensionamento usa 2W. |
| INC-05 | O TRL.md marca "HSL + ML-DSA: Pending" e descreve o provedor como "not used by any platform flow". | **Persiste.** | O ledger deve ser atualizado pelo pesquisador principal antes do Gate B. Não bloqueia a M5b. |
| INC-11 | O benchmark M4 usa capacidade reduzida (`pend_R` 32/32, `seen` 64/64, `pend_I` 64/64), diferente do padrão (128/16, 128/16, 512/64). | É escolha experimental, não erro. | Os números da M4 não se transpõem para a configuração padrão. O DLT declara a configuração de cada cenário. |
| INC-12 | Os relatórios trazem contagens de testes diferentes (M1: 130 PQC; M4: 185 PQC). | São momentos distintos. | O DLT registra a contagem no SHA da campanha. |

INC-04, INC-06 e INC-07 da execução anterior referem-se a arquivos ausentes deste corpus. Ficam **não verificáveis** e não são reafirmadas.

### 2.5 Estado de evidência do subsistema

| Evidência | Classe na origem | Fonte |
|---|---|---|
| Handshake, rejeições, H-1, R-01/R-02, rótulos, só ML-DSA-65, enquadramento, em processo | OBSERVED (testes) | spec §11 |
| Vinculação de σA à σB exata, com 2 controles de mutação | OBSERVED | M1 §7 |
| 8 threads em `complete()`: 1 aceitação | OBSERVED | M1 §8 |
| Fronteiras de janela e pendências (`nextafter`) | OBSERVED | M1 §10 |
| Retenção lógica de `seen` de até 2W | OBSERVED e DERIVED | M1 §12; M4 §13 |
| Quotas: limites recusados ou aplicados; 4 limites do respondente rejeitam sem assinar | OBSERVED | M4 §15 (T1–T4) |
| Disputa de 8 chamadas por uma vaga: 1 admissão por papel | OBSERVED | M4 §16 |
| Pendências válidas concluem sob saturação; variantes de M1 ocupam vaga sem colidir com R-01 | OBSERVED | M4 §11, §15 |
| Mediana de `respond` de 114–134 µs com admissão e de 13,23 µs com rejeição por `pend_R` cheio | OBSERVED na origem: processo único, relógio virtual, capacidade reduzida | M4 §17 |
| Admissão sustentada de 1,07/s (offset 0) e 0,53/s (offset W) por identidade | OBSERVED na origem: relógio virtual e roteiro definido | M4 §17 |
| Pico de memória Python de até 133 136 B com 32 `pend_R` (somente `tracemalloc`) | OBSERVED na origem | M4 §17 |
| P1, P2, P3 e P4 (M2/M3) provados; P4 com M1 idêntica inconclusiva | Resultado de ferramenta sobre modelo abstrato | spec §13.2 |
| Inclusão de traços após a M4 | DERIVED por inspeção, sem mecanização. Supõe relógio monotônico. | spec §13.3; M4 §19 |
| Tamanho no fio: 59 + 3390 + 3343 = 6792 B | OBSERVED | spec §6.1; M1 §11 |
| Mediana de 0,3437 ms e p95 de 0,5318 ms em processo | OBSERVED, não reproduzido independentemente | M1 §11 |
| Processos independentes, TCP, perturbação, reinício, salto de relógio, saturação sob tráfego real, disponibilidade | **NOT TESTED** | — |

---

## 3. Delimitação do objeto avaliado

### 3.1 Objeto

O objeto é `hsl/hsl_auth_v2.py` (com a política M4), mais `post-quantum/pqc_provider.py` e `post-quantum/oqs_adapter.py`, sobre a liboqs 0.16.0 (commit `5a1a854b0dc9f2141bdc771c555ee60c37950183`) e a liboqs-python 0.16.0. Ele é avaliado como protocolo experimental de autenticação mútua entre nós com chaves ML-DSA-65 pré-registradas.

O envelope de transporte, os executores de nó, o proxy e o analisador são **instrumentação** do laboratório. Não fazem parte do objeto.

### 3.2 O que o objeto não é

| Conceito | Situação |
|---|---|
| Autenticação de entidades | É o objetivo (P1, P2). |
| Estabelecimento de chave, confidencialidade, integridade de aplicação, segurança de canal ou de transporte | Não existem. O `session_id` é público. |

**Consequência normativa:** nenhum resultado do DLT pode ser apresentado como equivalência, substituição ou superioridade em relação ao TLS.

### 3.3 Capacidades

| Capacidade | Situação |
|---|---|
| Autenticação mútua e vinculação do transcript | Demonstrada em processo e provada no modelo simbólico |
| Separação de direção e papel (P3) | Idem |
| Aceitação única de M2 e M3; rejeição de M1 idêntica na janela | Demonstrada em processo; consulta simbólica de M1 inconclusiva |
| **Limites de estado (M4)** | **Existem.** São 3 estruturas com limite global e por identidade, rejeição antes de assinar e fotografia física. Demonstrados em processo (M4). |
| Resistência a DoS e disponibilidade | **NOT TESTED.** A spec §9.3 e o relatório M4 §18 admitem saturação global, esgotamento da quota declarada e custo de processamento. |
| Operação entre processos, sobre TCP, com perturbação, reinício e salto de relógio | NOT TESTED |

### 3.4 Fronteiras de confiança

| Fronteira | Premissa | No laboratório |
|---|---|---|
| F1. Registro de chaves | A1: `peer_keys` autêntico e fixo | Gerado por campanha e distribuído por arquivo local. Não é validado. |
| F2. Chave privada | A2: `sk` não sai do nó | Fica em arquivo efêmero `0600`. **Não há isolamento de segurança** (ver §3.5). |
| F3. Backend | A6: liboqs correta | Não é validado. |
| F4. Relógio | A4: erro inferior a W e monotonicidade | Os cenários CLK violam a premissa deliberadamente (§8.8). |
| F5. Rede | Dolev-Yao | Materializada pelo proxy e pelo C. |

### 3.5 Isolamento: memória versus segurança

- **Isolamento de memória por processo (reivindicado).** Cada nó tem PID, espaço de endereçamento e estado do motor próprios. Isso basta para testar correção sem compartilhamento acidental de estado.
- **Isolamento de segurança das chaves (não reivindicado).** Todos os processos rodam sob o mesmo usuário. Qualquer um deles pode ler os arquivos de chave e, conforme a configuração do `ptrace` (Yama `ptrace_scope`), a memória dos outros. O proxy e o C **poderiam** ler `sk_A` e `sk_B`.
- **Tratamento.** O adversário é um participante **controlado pelo laboratório**. A propriedade sustentada é: "o código do adversário recebe apenas o registro público e suas próprias chaves e não lê as chaves dos nós honestos". Ela é verificável por revisão de código e pelos argumentos de linha de comando registrados no manifesto. Não é imposta pelo sistema operacional.
- Executar o adversário sob outro UID é opcional (classe C) e também não gera reivindicação de isolamento.

### 3.6 Hipóteses criptográficas

- EUF-CMA (P1, P2) e SUF-CMA (não maleabilidade de σB).
- SHA-256 sem colisões.
- `secrets` imprevisível.

O laboratório **não testa** essas hipóteses. Testa a implementação condicionada a elas.

### 3.7 Limitações operacionais conhecidas

- Custo assimétrico: B assina antes de autenticar A.
- Estado volátil.
- Retenção de `seen` de até 2W.
- Expiração e contagem por identidade O(n): a M4 não mantém contadores auxiliares (M4 §12).
- A quota declarada não isola pares: uma M1 sem assinatura consome a quota da identidade que declara.
- Saturação pode negar sessões legítimas.
- Sem revogação.
- Aceitação assimétrica.
- Canais laterais não analisados.

### 3.8 Fronteira defensável para o futuro gate

A fronteira é o **"subsistema HSL Auth v2 entre dois a três nós honestos ou controlados, em processos Linux independentes, sobre TCP real em um host, sob adversário de aplicação emulado e participante malicioso registrado, com backend fixado e configuração de capacidade declarada"**.

Ficam fora:

- hardware restrito e redes reais multi-host;
- a plataforma Hubstry como sistema;
- integração com aplicações;
- PKI, revogação e rotação;
- estabelecimento de chave;
- isolamento de segurança entre processos.

---

## 4. Requisitos do laboratório

| ID | Requisito | Tipo |
|---|---|---|
| RL-01 | Cada participante roda em processo próprio, com PID distinto e estado isolado em memória. Isso não constitui isolamento de segurança (§3.5). | Obrigatório |
| RL-02 | As mensagens HSL trafegam por sockets TCP do kernel. É proibida a troca por memória compartilhada ou por chamada de função. | Obrigatório |
| RL-03 | O backend é obrigatório. Sem liboqs, o nó aborta e a campanha é INVALID. Não há fallback. | Obrigatório |
| RL-04 | O motor e o provedor são usados sem modificação. Wrappers de instrumentação (contagem, injeção de falha) são subclasses ou chamáveis externos, permitidos apenas nos cenários que os declaram. | Obrigatório |
| RL-05 | O proxy adversarial repassa, descarta, duplica, atrasa, reordena, adultera, repete e injeta **mensagens HSL completas**, na camada de aplicação. | Obrigatório |
| RL-06 | O C malicioso tem chave própria registrada e forja mensagens com as classes públicas e o provedor. O laboratório pode registrar identidades adicionais controladas pelo adversário (D1..Dn) nos cenários de quota global. | Obrigatório |
| RL-07 | A configuração é declarativa, versionada e semeada para toda escolha pseudoaleatória do laboratório. A aleatoriedade do protocolo não é semeada. | Obrigatório |
| RL-08 | Eventos em JSONL por processo, com relógio monotônico, relógio de parede e valor do `clock` injetado, sem material secreto. | Obrigatório |
| RL-09 | Métricas com as amostras individuais. | Obrigatório |
| RL-10 | Veredictos derivados só de interfaces públicas: mensagens no fio, retorno ou exceção com motivo, `Session` e `occupancy()`. Inspeção de atributos privados é apenas diagnóstico. | Obrigatório |
| RL-11 | Sem interface gráfica, sem nuvem permanente e sem root no nível base. | Obrigatório |
| RL-12 | Um comando reproduz uma campanha a partir do manifesto. | Obrigatório |
| RL-13 | Emulação de rede no kernel (namespaces e `tc netem`), que exige privilégio. | Complementar |
| RL-14 | Hashes de objeto, laboratório e documentos calculados sobre `git show <sha>:<arquivo>` ou sobre checkout com `core.autocrlf=false`. O manifesto registra o método e o SHA do commit. Divergência torna a campanha INVALID. | Obrigatório |
| RL-15 | O relógio de cada nó é `time.time()` mais um deslocamento controlável em tempo de execução pelo canal de controle, para emular saltos do relógio de parede sem privilégio. Cada alteração é registrada como evento. | Obrigatório |
| RL-16 | Critérios de aceitação (§10, §11, §8) fixados em arquivo versionado **antes** da campanha. O hash do arquivo entra no manifesto. Alterar critérios exige nova campanha. | Obrigatório |
| RL-17 | A configuração de capacidade de cada cenário é declarada e registrada. Por padrão, usa `HSLAuthV2Capacity()`. | Obrigatório |

**Laboratório virtual versus simulação.** O DLT executa o código real com backend real e transporte TCP real. ProVerif e estimativas analíticas raciocinam sobre abstrações. O dossiê rotula separadamente os resultados de cada natureza.

---

## 5. Comparação de alternativas arquiteturais

| Critério | 1. Processos locais | 2. Containers | 3. VMs |
|---|---|---|---|
| Complexidade | Baixa: Python e liboqs do CI | Média | Alta |
| Custo | Nulo | Baixo | Médio a alto |
| Isolamento de estado | Por processo | Processo, sistema de arquivos e rede | Kernel |
| Isolamento de segurança das chaves | **Nenhum** (mesmo usuário) | Parcial, se configurado | Forte |
| Fidelidade de transporte | TCP em loopback (MTU 65 536, sem perda física) | veth e `netem` | Rede virtual |
| Reprodutibilidade | Manifesto do host mais liboqs fixada | Alta, com digest | Alta, com manutenção pesada |
| Manutenção para founder solo | Mínima | Moderada | Elevada |

**Seleção:** a alternativa 1 é a base.

- **Namespaces com `netem`:** camada complementar (RL-13).
- **Containers:** usados só se houver necessidade demonstrada, como reprodução por terceiros.
- **VMs:** reservadas para reprodução externa.

Os resultados de desempenho valem para "TCP em host único" e **não** se extrapolam para redes restritas.

---

## 6. Arquitetura selecionada

### 6.1 Componentes

| Componente | Responsabilidade |
|---|---|
| Gerador de chaves | Gera, via `PQCProvider`, os pares de A, B, C e, quando necessário, D1..Dn. Grava o registro público (id → pk e impressão digital) e as chaves privadas em diretório efêmero `0600`, fora do repositório. |
| Executor de nó | Um `HSLAuthV2Engine` por processo. Escuta TCP, trata o envelope, despacha pelo byte de tipo, aceita comandos e emite eventos. Usa o relógio de RL-15. Responde `occupancy()` por comando. |
| Proxy adversarial | Intermedia as conexões, aplica as ações do cenário, grava as mensagens para repetição e emite eventos de injeção. |
| Adversário C | Executor de nó em modo malicioso. Também atua como forjador de M1 em nome de D1..Dn. |
| Executor de campanha | Script de linha de comando: verifica hashes e critérios, inicia processos, aguarda prontidão, dispara cenários, encerra e coleta. |
| Analisador | Trabalha offline e de forma determinística sobre a evidência bruta. Produz métricas e veredictos. |

### 6.2 Envelope de transporte (instrumentação)

- Formato do quadro: `u32_be(len) ‖ bytes_HSL`. O máximo padrão é 16 384 B; o maior quadro legítimo tem 3390 B.
- Quadro acima do limite, truncado ou interrompido por fechamento da conexão gera o evento `frame_error`, sem chamada ao motor. A leitura tem tempo limite configurável (padrão 5 s).
- Correlação: uma conexão TCP por handshake (A → proxy → B), e a M3 segue na mesma conexão. No modo adversarial, o proxy pode entregar uma mensagem em outra conexão.
- O protocolo não define transporte (spec §6). Essas escolhas são do laboratório.

### 6.3 Fluxo base

1. A campanha ordena que A inicie com B.
2. A envia M1 ao proxy, que a repassa a B.
3. B executa `respond` e devolve M2.
4. A executa `finish`, aceita e envia M3.
5. B executa `complete` e aceita.

Cada passo emite eventos `tx` e `rx` (hash da mensagem) e `accept` ou `reject` (motivo e classe da exceção).

### 6.4 Camadas de perturbação

| Camada | Meio | O que exercita | O que não exercita |
|---|---|---|---|
| Aplicação (base) | Proxy | Perda, duplicação, atraso, reordenação, adulteração e injeção de **mensagens HSL inteiras**; segmentação do fluxo em escritas parciais | Perda e reordenação de pacotes IP, retransmissão TCP, fragmentação IP |
| Rede, kernel (complementar) | Namespaces, veth e `tc netem` | Perda, atraso, jitter e reordenação de **pacotes**, além de MTU reduzida | Perda de mensagem HSL: o TCP retransmite e reordena, então o efeito observável é latência ou queda de conexão |

A fragmentação IP real fica fora de escopo: o TCP segmenta pelo MSS e o protocolo não define transporte por datagramas.

### 6.5 Relógios

- O relógio do nó é `time.time()` mais o deslocamento δ (RL-15). As alterações de δ emulam saltos do relógio de parede.
- Ajuste real do relógio do sistema exige `CAP_SYS_TIME`. Namespaces de tempo do Linux não virtualizam `CLOCK_REALTIME`.
- Fronteiras subsegundo continuam cobertas pela M1. O DLT usa margem mínima de 1 s.

---

## 7. Modelo de ameaças

### 7.1 Adversário

O adversário corresponde ao da spec §9.1:

- **Proxy:** atua na rede, conhece todas as chaves públicas e identificadores.
- **C e D1..Dn:** identidades registradas com chaves próprias.

Ele não conhece `sk_A` nem `sk_B` por construção do laboratório (§3.5) e não altera `peer_keys` honestos.

### 7.2 Escopo

| Em escopo | Fora do escopo do DLT base |
|---|---|
| Personificação, adulteração, repetição, reflexão, substituição entre sessões, troca de papel | Comprometimento de `sk` honesta |
| Saturação de quotas e exaustão da quota declarada | Canais laterais |
| Perturbação de aplicação; perturbação de rede (complementar) | Ataques à liboqs ou ao Python |
| Reinício, falha do backend, saltos de relógio emulados | Falsificação de ML-DSA-65 |
| — | Acesso entre processos do mesmo usuário (não reivindicado) |
| — | Ajuste real do relógio do sistema |

### 7.3 Hipóteses DERIVED a testar (nada aqui foi observado)

| ID | Hipótese |
|---|---|
| H-DOS-1 | Uma M1 forjada que declare a identidade X com `tA ≈ agora_B + W − ε` ocupa `seen` por cerca de 2W e `pend_R` por W. Com 64 M1 (`seen_per_peer`), X fica bloqueado em B por até cerca de 2W. Com 16 M1, a quota de `pend_R` de X fica ocupada por W. A forja não exige chave, porque a M1 só tem campos públicos. |
| H-DOS-2 | Escolhendo `tA ≈ agora − W + δ`, o adversário encurta a retenção de `seen` para cerca de δ. As M1 forjadas não podem ser completadas, então `pend_R` dura W e passa a ser o limite. A taxa sustentada de assinaturas forçadas fica limitada a cerca de `pending_responder / W` (≈ 2,13/s com o padrão), além de uma rajada inicial de até 128. |
| H-DOS-3 | Um par registrado (C) que complete as próprias sessões libera `pend_R` em `complete()`. Com retenção curta de `seen`, as quotas deixam de limitar sua taxa, que fica limitada pelo processamento e pela trava. O custo é simétrico, porque C também assina. |
| H-CONC-1 | A vazão por nó não escala além de cerca de 1/t(passo), por causa da trava do motor e do GIL. |
| H-CLK-1 | Um salto à frente seguido de retorno permite que a expiração remova uma entrada de `seen` ainda logicamente válida, levando à readmissão de uma M1 idêntica. Isso viola uma premissa do argumento M4 §19. |
| H-EXP-1 | O custo de `respond` e `initiate` cresce com a ocupação, por causa da expiração e da contagem O(n) com n ≤ 768 no padrão. |

---

## 8. Matriz experimental

### 8.1 Legenda e regras comuns

**Classes de cenário**

| Classe | Significado |
|---|---|
| **O** | Obrigatório na primeira campanha |
| **C** | Complementar |
| **F** | Fora do escopo do TRL 4 inicial |

**Tipos de critério**

| Tipo | Significado |
|---|---|
| **[Corr]** | Correção, com aprovação ou reprovação |
| **[Des]** | Desempenho. Só tem limite onde houver requisito ou baseline, e hoje não há nenhum. |
| **[Car]** | Caracterização. Apenas medição, com veredicto CHARACTERIZED. |

**Propriedades**

| Código | Origem |
|---|---|
| P1 a P4 | Spec §9.2 |
| I-H1 | Pendência preservada após entrada inválida |
| I-R01, I-R02 | Correções da revisão independente |
| I-W | Janela de tempo |
| I-EXP | Expiração das pendências |
| I-SEEN | Retenção de até 2W |
| I-ALG | Apenas ML-DSA-65 |
| I-FRM | Decodificação estrita |
| I-ONCE | Aceitação única sob concorrência |
| I-CAP | Quotas M4 |
| O-BK | Backend obrigatório |
| O-RST | Estado volátil |
| O-DOS | Custo assimétrico e disponibilidade |
| O-CLK | Relógio |
| O-NET | Transporte |

**Veredictos:** PASS, FAIL, INCONCLUSIVE, INVALID, CHARACTERIZED.

**Regras comuns**

- **Campanha válida.** O manifesto confirma backend real, hashes (RL-14), critérios pré-registrados (RL-16) e ausência de segredos nos logs.
- **FAIL crítico.** Qualquer aceitação não prevista em cenário negativo é FAIL crítico e interrompe a campanha (§11.3).
- **Motivo.** O motivo de rejeição é a mensagem de `HSLAuthError` registrada em `reason`.
- **Evidência padrão.** JSONL de todos os processos, hashes das mensagens, `occupancy()` antes e depois, e tabela de sessões.

**Envelope de capacidade (CDC).** Um cenário está "dentro da capacidade" se, a cada instante, valerem:

- por par esperado em A: `pend_I ≤ 16`;
- por identidade declarada em B: `pend_R ≤ 16` e entradas de `seen` válidas ≤ 64. Com `tA ≈ agora`, a retenção é de cerca de W, o que dá no máximo 64 admissões por janela de 60 s;
- globalmente: 128, 128 e 512.

O analisador reconstrói a CDC pelos logs. Se ela for violada num cenário que exige CDC, o veredicto é **INVALID**, não FAIL.

### 8.2 Positivos, dentro da capacidade (CDC)

| ID | Prop. | Procedimento | Resultado esperado | Critério | Cl. |
|---|---|---|---|---|---|
| POS-01 | P1, P2 | Proxy em repasse. N = 50 handshakes A→B sequenciais em uma janela, com B recém-iniciado. | Aceitação bilateral, `session_id` igual nos dois lados e único entre handshakes | 100% de conclusão e unicidade [Corr]; latência [Car] | O |
| POS-02 | P1, P2 | B→A, A→C e C→B, com C em modo honesto | Aceitação bilateral por par | Idem [Corr] | O |
| POS-03 | P1, P2, I-ONCE | k handshakes A→B paralelos, k ∈ {2, 8, 16}. 16 é exatamente a quota por identidade de `pend_I` e `pend_R`. Cada k começa sem pendências e com no máximo 48 entradas de `seen` de A. | k aceitações por lado, sem duplicação | 100% de conclusão [Corr]; vazão em função de k [Car] (H-CONC-1) | O |
| POS-04 | P1, P2, I-CAP | Carga sustentada de 1 handshake a cada 1,5 s por par (A→B e C→B), durante 3W | Todos admitidos e concluídos; `seen` por identidade ≤ cerca de 41 | 100% [Corr]; latência e ocupação [Car] | O |

O antigo k = 32 de POS-03 excedia a quota padrão e passa a ser coberto por CAP-02.

### 8.3 Negativos de autenticação e integridade

| ID | Prop. | Procedimento | Resultado esperado | Critério | Cl. |
|---|---|---|---|---|---|
| NEG-01 | P1, I-H1 | O proxy inverte 1 bit de σB (início, meio, fim) e depois entrega a M2 íntegra gravada | `response authentication failed`, depois conclusão | Rejeição e conclusão posterior [Corr] | O |
| NEG-02 | P2, I-H1 | Idem com σA | `verify authentication failed`, depois aceitação em B | Idem [Corr] | O |
| NEG-03 | P1, P2 | `peer_keys` de A mapeia B → `pk_C`; em outra execução, `peer_keys` de B mapeia A → `pk_C` | Nenhuma aceitação, pelas impressões digitais no T | 0 aceitações [Corr] | O |
| NEG-04 | P1, P2 | (a) O proxy reetiqueta M1 como de C, com slot coerente. (b) C responde como "B" com a própria chave. (c) C envia M1 como "A". | (a) B assina e A rejeita. (b) A rejeita. (c) B não recebe σA válida e não aceita. | 0 aceitações indevidas [Corr] | O |
| NEG-05 | I-ALG, I-H1 | Byte de algoritmo de M1 e de M2 alterado para 0, 2, 3 e 255. Depois, M2 íntegra. | `unsupported signature algorithm (only ML-DSA-65)` sem M2 emitida. A conclui com a M2 íntegra. | [Corr] | O |
| NEG-06 | I-FRM, I-ALG | Mensagens truncadas; com bytes sobrando; com assinatura de 7856 B; com versão 1 (mensagens v1); com tipo errado; com id vazio; com UTF-8 inválido. No envelope: quadro acima do limite e fechamento no meio do quadro. | Rejeição na decodificação; `frame_error` sem chamada ao motor | 0 aceitações; pendências legítimas preservadas [Corr] | O |
| NEG-07 | P1, P2 | M3 antes de M2; M2 sem M1 | `no pending …` | [Corr] | O |
| NEG-08 | P3 | O proxy reflete a M1 de A para A. C entrega σB observada como σA. | `peer identifier equals own identifier`; `verify authentication failed` | [Corr] | O |
| NEG-09 | P1, P2 | Sessões A→B, C→B e A→C simultâneas. O proxy troca M2 e M3 entre conexões e depois entrega as corretas. | Trocas rejeitadas; as 3 sessões concluem | [Corr] | O |
| NEG-10 | P1 | B com `f0 = 441`; em outra execução, `base` divergente | A rejeita (transcript) ou o slot é inconsistente | 0 aceitações [Corr] | C |

### 8.4 Repetição, janela e expiração

| ID | Prop. | Procedimento | Resultado esperado | Critério | Cl. |
|---|---|---|---|---|---|
| RPL-01 | P4 | M1 idêntica repetida em `t + 1 s` e `t + W − 2 s` | `replayed challenge` (precede a verificação de capacidade) | [Corr] | O |
| RPL-02 | P4 | M2 repetida depois de `finish` | `no pending challenge for this response` | [Corr] | O |
| RPL-03 | P4 | M3 repetida depois de `complete` | `no pending session for this verify message` | [Corr] | O |
| RPL-04 | I-R01 | O proxy entrega primeiro uma variante da M1 (`tA + 1`, mesmo `nA`) e depois a legítima. A M2 da variante chega a A antes. | Ambas admitidas; A rejeita a M2 da variante e aceita a legítima | [Corr] | O |
| RPL-05 | I-W | M1 atrasada em W + 2 s | `challenge timestamp outside window` | [Corr] | O |
| RPL-06 | I-EXP | M2 atrasada em W + 2 s; M3 atrasada em W + 2 s | `no pending …`; nenhuma aceitação em B | [Corr] | O |

### 8.5 Perturbação na camada de aplicação (proxy)

| ID | Prop. | Procedimento | Resultado esperado | Critério | Cl. |
|---|---|---|---|---|---|
| APP-01 | O-NET, P2 | Descartar M1, M2 ou M3 | Sem aceitação em B. Se só M3 for descartada, A aceita e B não (assimetria). | B nunca aceita sem M3 [Corr]; expiração das pendências [Car] | O |
| APP-02 | P4, I-ONCE | Duplicar cada mensagem | Exatamente 1 aceitação por lado | [Corr] | O |
| APP-03 | I-W, I-EXP | Atraso d ∈ {0,1; 1; W − 2; W + 2} s por mensagem | Aceitação se e só se d está dentro dos limites | [Corr]; latência [Car] | O |
| APP-04 | P1, P2 | Permutar a ordem de entrega entre k = 8 sessões, cada mensagem na sua conexão | Todas concluem | [Corr] | O |
| APP-05 | I-FRM | Quadros escritos em pedaços de 1..n bytes, com pausas. Variante: parada no meio do quadro. | Remontagem e conclusão. Na variante, `frame_error` por tempo limite. | [Corr]; tempo até liberar a conexão [Car] | O |
| APP-06 | O-NET | Reset da conexão depois de M2 | Nenhuma aceitação em B; pendência expira | [Corr] | O |

### 8.6 Perturbação na camada de rede (kernel; privilégio)

| ID | Prop. | Procedimento | Resultado esperado | Critério | Cl. |
|---|---|---|---|---|---|
| KNET-01 | O-NET | `netem` com perda de 1% e 5%, atraso, jitter e reordenação entre namespaces | O TCP mascara perdas; a correção é igual à de POS | [Corr]; inflação de latência [Car] | C |
| KNET-02 | O-NET | MTU de veth em 1280 e 576 | Segmentação TCP de quadros de 3390 B, com conclusão | [Corr]; latência [Car] | C |
| KNET-03 | — | Fragmentação IP real ou transporte por datagrama | — | — | F |

### 8.7 Capacidade (M4): acima da quota configurada

Estes cenários **não exigem 100% de admissão**. Os critérios [Corr] tratam do motivo da rejeição, da ausência de efeito e da preservação do estado válido. A taxa de admissão é [Car]. A configuração é a padrão, salvo indicação. Os cenários de quota global registram D1..D8 em B.

| ID | Prop. | Procedimento | Resultado esperado | Critério | Cl. |
|---|---|---|---|---|---|
| CAP-01 | I-CAP | A emite 17 `initiate(B)` sem entrega. Depois, com capacidade reduzida, atinge o limite global. | O 17.º falha com `pending_initiator capacity exhausted (per identity)`; o limite global gera `(global)`; `occupancy` não muda após a rejeição | [Corr] | O |
| CAP-02 | I-CAP | 17 M1 de A sem M3, e k = 32 handshakes paralelos A→B | 17.º: `pending_responder … (per identity)`; nenhuma M2 emitida para os rejeitados; as admitidas concluem | Motivo, ausência de M2 e conclusão das admitidas [Corr]; fração admitida [Car] | O |
| CAP-03 | I-CAP | D1..D8 com 16 M1 cada, mais 1 | 129.ª: `pending_responder … (global)` | [Corr] | O |
| CAP-04 | I-CAP | 64 handshakes A→B concluídos dentro de W, com no máximo 16 em voo; depois o 65.º | `seen … (per identity)`; `pend_R = 0` | [Corr] | O |
| CAP-05 | I-CAP | 8 identidades × 64 concluídas, mais 1 | `seen … (global)` | [Corr] | C |
| CAP-06 | I-H1, I-CAP | Com B e A saturados: M2 e M3 inválidas, depois as válidas | Inválidas rejeitadas; válidas concluem e liberam a pendência | [Corr] | O |
| CAP-07 | O-DOS | Proxy sem chave forja 64 M1 declarando A, com `tA ≈ agora_B + W − 1`; depois A tenta legitimamente; C tenta | A recebe `seen … (per identity)` até a expiração; C é admitido enquanto há vaga global; nenhuma aceitação em nome de A | 0 aceitações indevidas e admissão de C [Corr]; duração do bloqueio de A (H-DOS-1) e assinaturas forçadas, contadas por M2 no fio [Car] | O |
| CAP-08 | O-DOS | Proxy forja M1 por D1..D8 com `tA ≈ agora − W + 1`, em taxa crescente, por 3W | Taxa de M2 limitada pela capacidade de `pend_R` | [Car] (H-DOS-2) | O |
| CAP-09 | O-DOS | C completa sessões próprias com retenção curta, em taxa máxima, enquanto A faz handshakes legítimos a 1/1,5 s | Taxa de assinaturas de B e latência de A sob carga | [Car] (H-DOS-3). Achado de taxa não limitada vira registro, não FAIL. | O |
| CAP-10 | I-EXP, I-SEEN | Depois de CAP-07, parar e aguardar | A volta a ser admitido até `max(tA) + W` mais a próxima operação | [Corr] (limite derivado do código); tempo de recuperação [Car] | O |
| CAP-11 | I-CAP | `occupancy()` lida antes e depois de cada operação, comparada com a contagem reconstruída dos logs no instante da última expiração | Igualdade após operações que expiram; leituras sem operação podem incluir entradas vencidas | [Corr] | O |
| CAP-12 | I-ONCE, I-CAP | 8 conexões disputam a última vaga de `pend_R` | 1 admissão e 7 `(global)` ou `(per identity)` conforme a configuração | [Corr] | O |

### 8.8 Relógio (O-CLK)

CLK-03 a CLK-05 violam deliberadamente A4 e a monotonicidade suposta pela M4 §19. Os resultados de segurança desses cenários são [Car] e não contradizem nem estendem o ProVerif.

| ID | Prop. | Procedimento | Resultado esperado | Critério | Cl. |
|---|---|---|---|---|---|
| CLK-01 | I-W | Deslocamento estático \|δ_A − δ_B\| ∈ {1; W − 2} s | Aceitação | [Corr] | O |
| CLK-02 | I-W | \|δ_A − δ_B\| = W + 2 s, nos dois sinais | `challenge timestamp outside window` | [Corr] | O |
| CLK-03 | I-EXP | Salto de +(W + 2) s em B entre M2 e M3; em A entre M1 e M2 | `no pending …`; nenhuma aceitação | [Corr] | O |
| CLK-04 | I-SEEN, I-CAP | Salto de −Δ s em B (Δ ∈ {10, W}) com pendências e `seen` ocupados | Ocupação prolongada em tempo de parede real | 0 aceitações indevidas [Corr]; duração da ocupação [Car] | O |
| CLK-05 | P4, I-SEEN | B registra uma M1 (`seen`); salto de +(W + 2) s; uma operação expira o estado; retorno ao δ original; M1 idêntica repetida | HYPOTHESIS H-CLK-1: readmissão com nova M2. Sem aceitação em A (pendência já consumida) e sem aceitação em B sem M3. | 0 aceitações indevidas [Corr]; perda da detecção de repetição [Car] | O |
| CLK-06 | O-CLK | Ajuste real do relógio do sistema (NTP, `settimeofday`) | — | — | F |

### 8.9 Reinício e backend

| ID | Prop. | Procedimento | Resultado esperado | Critério | Cl. |
|---|---|---|---|---|---|
| RST-01 | O-RST | Reiniciar B entre M2 e M3 | `no pending session …` | [Corr] | O |
| RST-02 | O-RST | Reiniciar A entre M1 e M2 | `no pending challenge …` | [Corr] | O |
| RST-03 | O-RST, P4 | Reiniciar B e repetir uma M1 idêntica dentro da janela | Readmissão (limitação documentada); nenhuma aceitação nova | [Corr]; readmissão [Car] | O |
| BK-01 | O-BK | liboqs ausente | Nó aborta; campanha INVALID | [Corr] do laboratório | O |
| BK-02 | I-R02 | Wrapper de instrumentação faz `sign_transcript` falhar uma vez em B | Erro em `respond`; `occupancy` inalterada; a tentativa seguinte é admitida | [Corr] | C |
| BK-03 | O-BK | Wrapper faz `verify_transcript` lançar exceção | Tratado como falha de verificação; pendência preservada | [Corr] | C |

### 8.10 Fora de escopo (F)

Canais laterais, comprometimento de `sk`, execução multi-host, hardware restrito, PKI e revogação, e isolamento de segurança entre processos.

### 8.11 Rastreabilidade

| Propriedade | Cenários DLT | Evidência DLT | Evidência prévia (origem) |
|---|---|---|---|
| P1 | POS-01..04, NEG-01, 03, 04, 09, 10 | `accept` e `reject` com motivo; tabela de sessões | spec §11; ProVerif (spec §13.2) |
| P2 | POS-*, NEG-02..04, APP-01 | Idem; assimetria A/B | M1 §7; ProVerif |
| P3 | NEG-08 | `reject` com motivo | spec §11; ProVerif (reflexão) |
| P4 | RPL-01..03, APP-02, RST-03, CLK-05 | Contagem de aceitações por nonce | M1 §8, §10; ProVerif (M1 inconclusiva) |
| I-H1 | NEG-01, 02, 05, 06, CAP-06 | Conclusão após rejeição | spec §11; M4 §11 |
| I-R01 / I-R02 | RPL-04 / BK-02 | Admissões e `occupancy` | spec §11; M4 §11, T5 |
| I-W, I-EXP | RPL-05, 06, APP-03, CLK-01..03, CAP-10 | Motivo e tempo | M1 §10 |
| I-SEEN | CAP-07, 10, CLK-04, 05 | Duração do bloqueio | M1 §12; M4 §13 |
| I-ALG, I-FRM | NEG-05, 06, APP-05 | `reject` e `frame_error` | spec §11 |
| I-ONCE | POS-03, APP-02, CAP-12 | Contagens | M1 §8; M4 §16 |
| I-CAP | POS-04, CAP-01..12 | Motivo `HSLCapacityError`, `occupancy`, ausência de M2 | M4 §15–§17 |
| O-DOS | CAP-07..09 | Taxa de M2, latência de A | M4 §17 (processo único) |
| O-CLK | CLK-* | Eventos de δ | — |
| O-RST, O-BK, O-NET | RST-*, BK-*, APP-*, KNET-* | Eventos | — |

---

## 9. Protocolo de desempenho

Não há requisito de desempenho nem baseline comparável entre processos. Toda métrica de desempenho é **[Car]** nesta campanha. A única exceção é o tamanho no fio, que é [Corr] por ser determinístico.

| Métrica | Medição | Tipo |
|---|---|---|
| Tamanho das mensagens | Bytes do quadro HSL; deve igualar a fórmula da spec §6.1 para os identificadores usados | [Corr] |
| Latência por passo | `perf_counter_ns` em torno de `respond`, `finish` e `complete` no nó | [Car] |
| Latência ponta a ponta | Em A, do `tx` de M1 ao `tx` de M3. Em B, do `rx` de M1 ao `accept`. Inclui transporte e proxy. | [Car] |
| Custo do proxy | Atraso de repasse sem perturbação | [Car] |
| Vazão | Handshakes por segundo por perfil | [Car] |
| Custo de rejeição | `respond` com `HSLCapacityError` | [Car] |
| Custo em função da ocupação | `respond` e `initiate` contra `occupancy()` (H-EXP-1) | [Car] |
| CPU | Tempo de CPU por processo | [Car] |
| Memória | RSS amostrado (inclui memória nativa) e, em execuções separadas, `tracemalloc` | [Car] |

**Perfis**

| Perfil | Descrição |
|---|---|
| L0 | Sequencial, um par, dentro da CDC. n ≥ 1000 com cadência ≤ 1 handshake por segundo (cerca de 17 min). Alternativa: configuração de capacidade "perf" declarada. |
| L1 | Concorrente, k ∈ {2, 8, 16} (POS-03). |
| L2 | Sustentado dentro da CDC (POS-04). |
| L3 | Acima da capacidade (CAP-07..09). |
| L4 | Misto: carga legítima L2 mais L3 simultâneas. |

**Procedimento**

- 20 handshakes de aquecimento descartados.
- Sem outros jobs no host. O manifesto registra governor, carga média e afinidade de CPU.
- R = 3 repetições do perfil em horários distintos, com variação entre repetições registrada.
- Sem remoção de outliers.

**Estatística**

- Percentis p50, p95 e p99 pelo rank mais próximo `ceil(q·n)`. O p99 só é reportado com n ≥ 1000.
- IC 95% bootstrap por percentil para p50 e p95, com 10 000 reamostras e semente registrada.
- n sempre reportado.

**Comparação**

- O `bench_hsl_v2.py` em processo roda no mesmo host e na mesma campanha, como referência pareada.
- Os números da M1 e da M4 são **históricos**, de outras condições e outra configuração (INC-11), e não servem como limite.

**Não concluível:** desempenho em rede real, em hardware restrito ou fora do host medido.

---

## 10. Critérios de aceitação do laboratório (Gate A)

Os critérios são fixados em `criteria.json` antes da campanha (RL-16).

| ID | Critério | Verificação |
|---|---|---|
| GA-01 | Hashes do objeto, do laboratório e dos critérios conferem pelo método RL-14 | Manifesto |
| GA-02 | A, B, C e proxy com PIDs distintos e tráfego TCP observável | Eventos com PID e porta; `ss` registrado |
| GA-03 | Backend real confirmado; BK-01 produz INVALID | Execução de controle |
| GA-04 | Cada ação do proxy (descarte, duplicação, atraso, reordenação, adulteração, repetição, injeção, segmentação) demonstrada por autoteste com efeito no fio | Relatório de autoteste |
| GA-05 | **Controle negativo do laboratório:** campanha de controle com o nó B instrumentado para aceitar M3 sem verificação (wrapper local, só no controle, análogo ao controle ProVerif e aos da M1). O analisador deve dar FAIL crítico em NEG-02. | Veredicto do controle |
| GA-06 | Controle positivo: POS-01 dá PASS | Veredicto |
| GA-07 | Nenhum segredo nos logs: varredura dos artefatos por `sk` (bytes e hex) de todas as chaves geradas | Saída da varredura |
| GA-08 | O analisador é determinístico: duas execuções sobre a mesma evidência produzem `verdicts.json` idênticos byte a byte | Hashes |
| GA-09 | Repetibilidade: duas campanhas O consecutivas produzem os mesmos veredictos [Corr] | Comparação |
| GA-10 | RL-15 operacional: o evento de alteração de δ aparece e afeta `initiate` | CLK-01, CLK-02 |
| GA-11 | `occupancy()` acessível pelo canal de controle | CAP-11 |
| GA-12 | Reprodução por comando único (RL-12) | Comando registrado |

O Gate A atesta apenas que o laboratório funciona. Não atesta nada sobre o objeto.

---

## 11. Gate de validação tecnológica (Gate B)

### 11.1 Critérios

| ID | Critério |
|---|---|
| GB-01 | Gate A aprovado no mesmo SHA do laboratório |
| GB-02 | Todos os cenários O com critério [Corr] em PASS. Zero FAIL crítico. |
| GB-03 | INCONCLUSIVE e INVALID justificados individualmente. Um INVALID em cenário O exige reexecução. |
| GB-04 | Cenários [Car] executados, com amostras brutas e estatísticas publicadas, sem veredicto de aprovação |
| GB-05 | Achados de caracterização (por exemplo, H-DOS-3, H-CLK-1) registrados como achados, com severidade e encaminhamento |
| GB-06 | Relatório com classificação OBSERVED, DERIVED ou NOT TESTED por afirmação |
| GB-07 | Revisão humana do relatório |

### 11.2 Relação com o ledger TRL

O Gate B fornece evidência para os itens do TRL.md:

- "Digital Laboratory Twin";
- "Integrated adversarial scenario matrix";
- "Controlled laboratory validation";
- "Reproducible environment manifest";
- "Performance and resource measurements";
- "Machine-readable evidence artifacts".

Ele **não** cobre "Independent or external laboratory challenge/review". Por isso, **o Gate B não declara TRL 4**. A reavaliação do ledger depende de:

1. reprodução independente do conjunto O, por outra pessoa e em outro host;
2. atualização de INC-05;
3. decisão do pesquisador principal.

### 11.3 Critério de interrupção

Um FAIL crítico (aceitação indevida) interrompe a campanha. A evidência é preservada e o achado é aberto antes de qualquer nova execução. Corrigir o objeto exige nova missão e novo SHA.

---

## 12. Contrato técnico de implementação (M5b)

### 12.1 Escopo

A M5b implementa o laboratório e executa a campanha do Gate A. A execução e o relatório do Gate B podem ficar na mesma missão ou em missão posterior, por decisão do pesquisador principal.

### 12.2 Cerca de arquivos

| Permitido criar | Proibido alterar |
|---|---|
| `lab/hsl_v2_dlt/` com `__init__.py`, `envelope.py`, `node.py`, `proxy.py`, `keys.py`, `campaign.py`, `analyze.py`, `scenarios/*.json`, `criteria.json` | `hsl/`, `post-quantum/`, `formal/` |
| `tests/lab/test_dlt_*.py` (Python puro, suíte geral) | `docs/specs/` |
| `tests/pqc/test_dlt_smoke.py` (com backend) | Testes existentes |
| `docs/research/hsl-v2-dlt-gate-a-<data>.md` | Workflows (salvo adição justificada de execução de testes já cobertos pelos jobs existentes) |
| `docs/research/evidence/hsl-v2-dlt/<campaign-id>/` | `docs/TRL.md` (é atribuição do pesquisador principal) |

### 12.3 Interfaces

| Interface | Especificação |
|---|---|
| Envelope | §6.2 |
| Executor de nó | Argumentos: `--node-id`, `--key-file`, `--registry`, `--listen`, `--config` (inclui capacidade), `--events`, `--mode {honest,malicious}`. Canal de controle em linhas JSON pela entrada padrão, com os comandos `initiate`, `set_clock_offset`, `occupancy` e `shutdown`. |
| Proxy | Argumentos: `--listen`, `--upstream`, `--scenario`, `--seed`, `--events`, `--record-dir`. |
| Campanha | `python -m lab.hsl_v2_dlt.campaign --manifest <arq> --output <dir>` |
| Analisador | `python -m lab.hsl_v2_dlt.analyze --evidence <dir>`. Gera `metrics.csv`, `verdicts.json` e `summary.md`. |
| Esquema de evento | Ver §13.3 |

### 12.4 Entradas e saídas

| Entradas | Saídas |
|---|---|
| Manifesto de campanha | Árvore da §13 |
| `criteria.json` com hash pré-registrado | Relatório Gate A |
| Arquivos de cenário | — |
| SHA do commit | — |

### 12.5 Testes exigidos

- Envelope: limites, truncamento e remontagem.
- Ações do proxy, com bytes determinísticos e semente.
- Lógica de veredicto do analisador, com logs sintéticos para PASS, FAIL, INVALID e CHARACTERIZED.
- Reconstrução da CDC.
- Varredura de segredos.
- Smoke com backend: POS-01 com N = 3 e NEG-01, em processos reais.

### 12.6 Dependências

- Biblioteca padrão do Python 3.12, pytest, liboqs 0.16.0 (commit fixado) e liboqs-python 0.16.0.
- **Nenhuma** dependência nova de terceiros.
- `netem` e namespaces apenas para KNET, classe C.

### 12.7 Qualidade e revisão

- Os três gates do CI aprovados. O job `proverif (HSL Auth v2)` permanece aprovado, porque o motor não muda.
- **CodeScene:**
  - revisão pelo CodeScene dos arquivos alterados;
  - ausência de regressão injustificada de Code Health nesses arquivos, com qualquer regressão aceita justificada por escrito na PR;
  - **aprovação efetiva do check do CodeScene no GitHub** antes do merge. O relatório M4 §20 registra reprovações por excesso de argumentos, que a M5b deve evitar.
- Revisão humana da PR.

### 12.8 Critérios de encerramento da M5b

1. Arquivos dentro da cerca.
2. Testes de §12.5 aprovados.
3. GA-01..GA-12 cumpridos e documentados.
4. Evidência publicada com `SHA256SUMS`.
5. Check do CodeScene aprovado.
6. Relatório Gate A sem reivindicação de TRL.

### 12.9 Exclusões explícitas

- Containers, VMs, Kubernetes, orquestradores de serviço, painéis e bancos de dados.
- Serviços em nuvem e daemons permanentes.
- Alterar o motor, o provedor ou o modelo formal.
- Implementar mitigações de DoS.
- Novo transporte de protocolo ou extensão do fio.
- Execução multi-host.
- Ajuste real do relógio do sistema.
- Reivindicar isolamento de segurança entre processos.
- Reivindicar TRL 4.

---

## 13. Estrutura de evidências

### 13.1 Árvore

```
docs/research/evidence/hsl-v2-dlt/<campaign-id>/
  manifest.json      criteria.json       SHA256SUMS
  registry.json      (somente chaves públicas e impressões digitais)
  scenarios/<id>.json
  events/<scenario>/<processo>.jsonl
  recordings/<scenario>/   (mensagens do fio; sem segredos por construção)
  metrics.csv        samples/<perfil>.csv
  verdicts.json      summary.md     secret-scan.txt
```

Chaves privadas: diretório efêmero fora da árvore, apagado ao fim da campanha, nunca versionado.

### 13.2 Manifesto (campos mínimos)

- SHA do commit do laboratório e do objeto; método de hash (RL-14); hashes de objeto, laboratório, critérios e analisador.
- Versões e commit da liboqs e da liboqs-python; Python; SO e kernel; CPU; governor; carga.
- Configuração do protocolo e da capacidade por cenário.
- Sementes; lista de cenários e classes; comando; início e fim em UTC.
- Executor humano.

### 13.3 Evento JSONL

| Campo | Conteúdo |
|---|---|
| `ts_mono_ns`, `ts_wall` | Relógios do host |
| `clock_value` | Valor do relógio injetado |
| `pid`, `node_id`, `scenario`, `seq` | Identificação |
| `kind` | `tx`, `rx`, `accept`, `reject`, `frame_error`, `inject`, `clock_offset`, `occupancy`, `restart` |
| `msg_type`, `msg_sha256`, `len`, `conn_id` | Mensagem |
| `reason`, `exc_class` | Rejeição |
| `session_id_hex`, `peer_id` | Aceitação (o `session_id` é público) |
| `step_ns` | Latência do passo |

### 13.4 Rotulagem

Cada afirmação do `summary.md` leva OBSERVED, DERIVED, LITERATURE-SUPPORTED, HYPOTHESIS ou NOT TESTED, com a fonte. Números da M1 e da M4 aparecem como citação.

---

## 14. Dependências das missões

| Missão | Situação | Relação com o DLT |
|---|---|---|
| F-01b (v2) | Concluída (spec, relatório) | Objeto |
| ProVerif | Concluído, com 1 consulta inconclusiva | Base simbólica. O DLT não substitui a consulta de M1. |
| M1 | Concluída | Fronteiras subsegundo e controles de mutação. O DLT não as repete. |
| M4 | Integrada à `main` | Define as quotas usadas nos cenários CAP. Seus números são históricos. |
| **M5a** | Este documento | Precisa de revisão independente antes da M5b |
| **M5b** | Proposta | Implementa o laboratório e o Gate A (§12) |
| M5c (ou M5b, por decisão) | Proposta | Campanha completa e relatório do Gate B |
| Reprodução independente | Proposta | Pré-requisito de reavaliação do TRL |
| Atualização do ledger | Pesquisador principal | INC-05 |
| Mitigações futuras | Condicionais | Somente se CAP-08, CAP-09 ou CLK-05 produzirem achados |

---

## 15. Riscos e limitações

| ID | Risco ou limitação | Efeito | Mitigação |
|---|---|---|---|
| RK-01 | Loopback não representa a rede física | Desempenho não extrapolável | Rotulagem; KNET como complemento |
| RK-02 | Sem isolamento de segurança entre processos | O adversário poderia ler chaves | Adversário controlado; sem reivindicação (§3.5) |
| RK-03 | Relógio emulado por δ, não pelo sistema | Não captura efeitos de NTP real | CLK-06 é F; limitação declarada |
| RK-04 | Ruído de host compartilhado | Variância de latência | R = 3, IC bootstrap, condições registradas |
| RK-05 | Bugs da instrumentação mascaram ou forjam resultados | Veredicto errado | Controles GA-05 e GA-06; testes do analisador |
| RK-06 | A CDC é violada inadvertidamente nos positivos | Falso FAIL | INVALID automático pela reconstrução da CDC |
| RK-07 | Viés de confirmação nos critérios | Critérios ajustados ao resultado | Pré-registro (RL-16) |
| RK-08 | Crescimento de escopo na M5b | Projeto de infraestrutura | Cerca e exclusões (§12) |
| RK-09 | Números da M4 sem amostras brutas no corpus | Não verificáveis aqui | Atribuídos ao relatório M4 |
| RK-10 | Contagem O(n) e quotas produzem efeitos não lineares | Interpretação difícil | Medição em função da ocupação (H-EXP-1) |
| RK-11 | Founder solo como executor e revisor | Independência limitada | Reprodução independente exigida para o TRL |

---

## 16. Critérios objetivos de encerramento

### 16.1 M5a (este documento)

- Os 17 capítulos estão presentes.
- Matriz com classe, propriedade e tipo de critério por cenário, e tabela de rastreabilidade (§8.11).
- Correções 1 a 13 da revisão incorporadas:

| Correção | Onde |
|---|---|
| Estado da M4 | §2.2 |
| Limites de capacidade | §3.3, §8.7 |
| Cenários sob quota | §8.1, §8.2, §8.7 |
| Isolamento | §3.5 |
| Relógio | §6.5, §8.8 |
| Requisito de hash | RL-14 |
| Camadas de perturbação | §6.4 |
| Evidências da M4 | §2.5 |
| CodeScene | §12.7 |
| Critérios pré-registrados | RL-16, §10 |
| Contrato fechado | §12 |
| Adversário sem isolamento | §3.5, §7.1 |
| Dados brutos da M4 | §2.2, RK-09 |

- Nenhuma reivindicação de TRL 4, de resultado não observado ou de fonte ausente.
- O encerramento efetivo depende de revisão técnica independente.

### 16.2 Programa DLT

| Marco | Encerra quando |
|---|---|
| Gate A | GA-01..GA-12 cumpridos e §12.8 satisfeito |
| Gate B | GB-01..GB-07 cumpridos |
| Reavaliação TRL | Reprodução independente e decisão do pesquisador principal (§11.2) |

---

## 17. Conclusão

O corpus em `4cae5c7b` reúne três tipos de evidência sobre o HSL Auth v2:

- correção em processo;
- análise simbólica, com uma consulta inconclusiva;
- uma política de capacidade integrada e caracterizada em processo único.

Falta evidência de operação entre processos independentes, sobre transporte real, sob adversário ativo, reinício, saltos de relógio e saturação concorrente.

Esta especificação define um laboratório mínimo para cobrir essa lacuna. Ela separa:

- isolamento de memória de isolamento de segurança;
- perturbação de aplicação de perturbação de rede;
- carga dentro da capacidade de carga acima dela;
- critérios de correção de critérios de caracterização.

A especificação também fixa um contrato fechado para a M5b. Os cenários CAP-08, CAP-09 e CLK-05 testam hipóteses derivadas que podem expor limites de disponibilidade e a dependência da monotonicidade do relógio. Esses resultados devem ser registrados como achados.

O laboratório e seus gates produzem evidência controlada para o ledger, mas **não estabelecem TRL 4**. Essa decisão continua dependendo de reprodução independente, revisão humana e do pesquisador principal.

M5A_DOCUMENT_COMPLETE