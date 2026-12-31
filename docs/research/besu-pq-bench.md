# Besu: custo de substituir a assinatura de transações

Execução em nuvem Linux em 30/12/2026, base `699a22a2b02081413271ed4b93d2e700140e7064`.
Nos 100 blocos observados, o modelo ML-DSA-44 acrescenta 76.332.272 bytes.
Sua verificação teve mediana menor que a de ECDSA com chave conhecida.
Isso não mede a vazão do Besu nem implica que o bloco inteiro cresça nessa proporção.

## OBSERVED: tempo por operação

Um processo, uma chave efêmera por algoritmo, um aquecimento descartado e
1.000 pares assinatura/verificação por algoritmo. Tempos em microssegundos,
arredondados a três casas; IQR = Q3 − Q1, quartis inclusivos. Nenhum corte de extremos.

| Esquema | Assinar: mediana | IQR | Verificar: mediana | IQR |
|---|---:|---:|---:|---:|
| ECDSA secp256k1 | 30,892 | 0,221 | 37,239 | 1,085 |
| ML-DSA-44 | 49,283 | 38,210 | 20,348 | 0,138 |
| ML-DSA-65 | 75,659 | 60,931 | 30,841 | 0,164 |
| SLH-DSA-SHA2-128s | 535.020,777 | 10.908,451 | 559,378 | 29,764 |

Intel Xeon 2,90 GHz virtualizado, duas CPUs lógicas, Linux 6.1.155 x86_64,
CPython 3.12.15. C nativo dos dois lados, via [coincurve 21.0.0](https://pypi.org/project/coincurve/21.0.0/)
e [liboqs-python 0.16.0.2](https://pypi.org/project/liboqs-python/0.16.0.2/).
[liboqs 0.16.0](https://github.com/open-quantum-safe/liboqs/tree/5a1a854b0dc9f2141bdc771c555ee60c37950183)
Release compartilhada, sem OpenSSL. SLH usa a variante pura
`SLH_DSA_PURE_SHA2_128S`. O SHA-256 da biblioteca carregada está em `runner.json`.
Segundo o registro do executor, o compilador foi GCC 15.2.0 e uma reconstrução
deu o mesmo SHA-256; o log dessa compilação não está no anexo, então essas duas
informações não são verificáveis por este material. Na execução pelo workflow,
`build.log` passa a registrar a compilação.

O relógio `perf_counter_ns` inclui chamadas Python, travessia do binding, cópias
e alocações internas. Não é tempo isolado do núcleo C. Ordem fixa da tabela,
sem afinidade ou isolamento de carga; uma execução não caracteriza outros hosts.
As entradas são os mesmos primeiros 1.001 hashes reais de transação na ordem dos
blocos, o primeiro para aquecimento. São mensagens de 32 bytes, não os digests
originais pré-assinatura. Não há reconstrução, envio ou validação histórica das transações.

ECDSA usa `sign_recoverable` e `verify` com `hasher=None`. A conversão de r,s
para DER fica fora do relógio; a leitura DER pelo verificador fica dentro.
Não se cronometra recuperação de remetente. As alternativas usam `sign` e
`verify` com chave conhecida. Toda assinatura deve verificar, ter o comprimento
esperado e, no aquecimento, falhar para outra mensagem. Geração de chave e rede
ficam fora do relógio.

## OBSERVED: segunda execução, pelo workflow

Execução 52950653774 de `besu-pq-bench.yml`, na main em `aced48e`, em 31/12/2026,
num runner `ubuntu-24.04` do GitHub (AMD EPYC 7763), com o mesmo método e os mesmos
100 blocos (20.816 transações). As evidências, com os 100 corpos RPC brutos, estão em
`docs/research/evidence/besu-pq-run-52950653774/`; o teste completo passa sobre elas.

| Esquema | Assinar: mediana | IQR | Verificar: mediana | IQR |
|---|---:|---:|---:|---:|
| ECDSA secp256k1 | 33,488 | 4,291 | 45,019 | 5,530 |
| ML-DSA-44 | 84,072 | 63,449 | 37,360 | 5,216 |
| ML-DSA-65 | 131,461 | 99,803 | 66,615 | 1,302 |
| SLH-DSA-SHA2-128s | 545.752,560 | 31.662,734 | 588,512 | 57,894 |

Os valores absolutos mudam de uma máquina para outra. Nas duas execuções, a verificação
de ML-DSA-44 teve mediana menor que a de ECDSA com chave conhecida. A de ML-DSA-65 ficou
abaixo da de ECDSA na primeira execução e acima na segunda, de modo que essa comparação
não se sustenta para ML-DSA-65. Os bytes por transação não dependem da máquina e
coincidem nas duas execuções. O quórum de 14 selos (teto(2n/3)) aparece só na segunda
execução: a primeira, anterior a essa correção, registrou apenas o cálculo teórico de 13.

## OBSERVED: amostra de mainnet

Em 2026-12-30 às 20:14:37 UTC, a coleta no [RPC público Ethereum da PublicNode](https://ethereum-rpc.publicnode.com)
concluiu 100 blocos de execução consecutivos, 21.000.000 a 21.000.099 inclusive:
20.816 transações, de 92 a 460 por bloco. Faixa histórica fixa, sem pretensão
de representar a carga atual. [JSON-RPC](https://ethereum.org/developers/docs/apis/json-rpc/):
`eth_chainId` = 0x1, `eth_getBlockByNumber(hex(altura), false)` com hashes,
não corpos completos. Verificam-se alturas, 99 elos pai-filho e unicidade das
transações. É uma fonte única, sem validação independente de consenso.

[Evidência da nuvem](evidence/besu-pq-cloud.json): `blocks.json.rows` contém
altura, hash de bloco, pai, arquivo, SHA-256 da resposta bruta, contagem e
bytes calculados por bloco. O hash do arquivo não é o hash Ethereum; id RPC,
ordem dos campos e espaços podem mudar entre coletas. O anexo preserva o
manifesto, não os 100 corpos RPC. Inclui a resposta de identificação da rede,
`cpuinfo` integral, metadados e as 8.000 amostras em ns com Q1, Q3 e IQR.

## CALCULATED: transações de usuário, não blocos completos

Para cada bloco b: bytes(b) = número de transações(b) × (assinatura + chave enviada).
O referencial de 65 bytes é uma convenção compacta, não uma medição dos
campos RLP. Sem recuperação da chave nas alternativas, conta-se uma chave
pública por transação, sem cadastro prévio ou amortização.

| Esquema | Assinatura + chave (B) | B/tx | Total (B) | Acréscimo (B) | Fator |
|---|---:|---:|---:|---:|---:|
| ECDSA secp256k1 | 65 + 0 | 65 | 1.353.040 | 0 | 1,00 |
| ML-DSA-44 | 2.420 + 1.312 | 3.732 | 77.685.312 | 76.332.272 | 57,42 |
| ML-DSA-65 | 3.309 + 1.952 | 5.261 | 109.512.976 | 108.159.936 | 80,94 |
| SLH-DSA-SHA2-128s | 7.856 + 32 | 7.888 | 164.196.608 | 162.843.568 | 121,35 |

Só uma assinatura externa por transação. Excluem-se autorizações internas,
calldata, blobs, envelopes, gás, cabeçalhos e assinaturas de consenso.
O cálculo mantém o número de transações constante, sem testar se caberiam.

## CALCULATED: assinaturas no cabeçalho QBFT

Cenário separado da mainnet. Para n validadores, o Besu exige q = teto(2n/3)
selos de commit (`BftHelpers.calculateRequiredValidatorQuorum` no commit
`fd5c6b0`; [documentação do QBFT](https://docs.besu-eth.org/private-networks/how-to/configure/consensus/qbft)),
e bytes = q × comprimento da assinatura. Somente selos de commit, com chaves
conhecidas, sem listas, RLP, identificadores ou outros campos.

| n | q (Besu) | ECDSA (B) | ML-DSA-44 (B) | ML-DSA-65 (B) | SLH (B) |
|---:|---:|---:|---:|---:|---:|
| 4 | 3 | 195 | 7.260 | 9.927 | 23.568 |
| 7 | 5 | 325 | 12.100 | 16.545 | 39.280 |
| 21 | 14 | 910 | 33.880 | 46.326 | 109.984 |

Cenário teórico à parte: a fórmula clássica 2f + 1, com f = piso((n − 1)/3),
coincide com o Besu para 4 e 7 validadores, mas dá 13 para 21 (845, 31.460,
43.017 e 102.128 bytes). O anexo da primeira execução registra só esse cálculo
clássico, porque foi gerado antes desta correção; execuções novas registram os
dois em `calculated_qbft_commit_seals`.

## Reprodução e limites

Os 100 corpos RPC brutos da primeira execução não estão no anexo, que guarda o manifesto com o SHA-256 de cada resposta. Sem eles, o teste padrão confere estatísticas e totais, mas não a unicidade das 20.816 transações. A execução pelo workflow guarda os 100 arquivos brutos no artefato, que deve ser versionado como evidência; com eles, `python3.12 -m bench.besu_pq.test_measure /caminho/extraido` confere também cada resposta. Os blocos 21.000.000, 21.000.050 e 21.000.099 foram conferidos num explorador público independente.


Em Actions, selecionar **Besu transaction signature costs**, **Run workflow**,
branch `main`. Apenas `workflow_dispatch`, job condicionado à main, leitura de
conteúdo, sem credenciais persistidas. O build confere o commit e o pip exige
hashes dos wheels CPython 3.12 Linux x64. O artefato `besu-pq-<run_id>-<attempt>`
retém por 14 dias os JSONs brutos, manifesto, CPU, tempos e logs. Em execução
completa, conferir `sha256sum -c SHA256SUMS` na raiz extraída. Um artefato
parcial de job com falha não é uma execução válida.

Na raiz do repositório, `python3.12 -m unittest bench.besu_pq.test_measure`
recalcula estatísticas e totais do anexo sem rede. Com o artefato extraído,
`python3.12 -m bench.besu_pq.test_measure /caminho/extraido` confere também
as respostas brutas. O teste com os 100 arquivos passou na nuvem.

O disparo manual e o upload no GitHub Actions foram testados na execução 52950653774
(seção acima).

**NOT TESTED:** integração no cliente
Besu, rede QBFT real, recuperação de remetente, TPS, latência de consenso,
gás e serialização integral. A primeira execução, em nuvem, foi direta, não um run da CI.
