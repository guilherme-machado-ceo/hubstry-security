# Inventário criptográfico do Hyperledger Besu

Inventário estático da criptografia de um nó Besu em rede permissionada, feito para um estudo público de prontidão pós-quântica. O documento mapeia escolhas públicas do código. Não aponta vulnerabilidades e não avalia a segurança de nenhuma implantação.

- Versão analisada: Besu `26.12.1`, a release mais recente em 2026-12-30 (publicada em 2026-12-21), commit `fd5c6b04693880e79d4331ec2adc9e338b3d41fb`.
- Data da leitura e da conferência das fontes: 2026-12-30.

## Método

1. Clone raso da tag de release. O Besu não foi compilado nem executado.
2. Busca estática com ripgrep, só em código de produção (`scan.sh` lista os padrões e as exclusões de testes, fixtures, benchmarks e `evmtool`).
3. Leitura integral dos arquivos de cada caminho relevante, a partir das ocorrências.
4. Uma linha por uso, com arquivo, linha e o trecho exato (`anchor`) que precisa estar naquela linha.

**Alcance da reprodução automática.** O `scan.sh` confere o commit, refaz as contagens dos padrões de busca e confere se cada âncora dos CSVs está no arquivo e na linha indicados. Ele não gera os CSVs nem o `cbom.json`: a seleção das linhas, a classificação e os textos de interpretação vêm de leitura humana do código e podem ser revisados linha a linha a partir das âncoras.

## Comandos

```sh
./scan.sh clone    # clone raso da tag 26.12.1 e conferência do SHA
./scan.sh search   # roda os padrões e compara com search-summary.tsv
./scan.sh verify   # confere arquivo:linha de cada CSV contra o código
./scan.sh all      # as três etapas
```

Requisitos: `git`, `rg` e `python3`. O diretório de trabalho é `/tmp/besu-pq-inventory`, ou o valor de `BESU_PQ_WORK`.

## Arquivos

| Arquivo | Conteúdo |
| --- | --- |
| `inventory.csv` | 66 linhas, uma por uso: transações (13), consenso QBFT/IBFT 2.0 (12), P2P (20), TLS e autenticação das interfaces (13), chave do nó (6), registro sem análise (2) |
| `cbom.json` | CycloneDX 1.6: 23 ativos criptográficos e 18 bibliotecas, com as ocorrências ligadas às linhas do inventário |
| `annex-evm-precompiles.csv` | 18 precompiles da EVM, registrados sem análise |
| `libraries.csv` | 18 bibliotecas com versão, lidas de `platform/build.gradle` |
| `review-notes.md` | pontos do código que parecem inconsistentes entre si |
| `search-summary.tsv` | contagem de ocorrências por padrão de busca, saída real do `scan.sh search` |
| `scan.sh` | script de busca e de conferência |

Coluna `evidence`: `OBSERVED` é valor escrito no código do Besu; `DEFAULT` é valor herdado de biblioteca ou do JDK, não fixado pelo Besu. Quando a classificação depende de algo fora do código lido, a coluna `nist_ir8547_class` traz `não avaliado`.

## Classificação

A referência é o [NIST IR 8547 final](https://doi.org/10.6028/NIST.IR.8547), de 2026-10-27.

- Chave pública: ECDSA e RSA (Tabela 2) e ECDH (Tabela 4), com 112 bits ou mais de segurança clássica, ficam obsoletos (deprecated) após 2030 e proibidos (disallowed) após 2035. O [NIST SP 800-186](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-186.pdf), Apêndice H.2, atribui 128 bits à curva secp256k1.
- O calendário geral (obsoleto após 2030, proibido após 2035) das Tabelas 2 e 4 vale para os algoritmos de chave pública ali relacionados. As primitivas simétricas e as funções de hash deste inventário (AES-128, AES-256, SHA-2, SHA-3) são tratadas à parte pela seção 4.1.3 (Tabelas 6 e 8) e não recebem esse calendário. A mesma seção prevê a retirada, em 2030, de padrões simétricos com segurança de 112 bits, categoria em que nenhuma primitiva deste inventário se enquadra. Keccak-256 não está na Tabela 8, que lista SHA3-256.
- Nas linhas do grupo E, as datas são as dos algoritmos associados ao material de chave, não do arquivo em si. Na linha D11, o enquadramento depende do algoritmo e do tamanho da chave externa escolhidos pelo operador.
- O ECIES do RLPx não é um esquema NIST. A linha foi mapeada pela família do algoritmo (ECDH).
- As datas são as do documento do NIST. Aqui servem como referência de classificação, não como obrigação da rede analisada.

## Exigência de protocolo

O uso de secp256k1 e de Keccak-256 é exigência do protocolo Ethereum, e não escolha do projeto Besu. O mesmo vale para as cifras do RLPx e para as assinaturas do discv4 e do ENR, definidas na especificação [devp2p (hoje no repositório ethereum/network-specs)](https://github.com/ethereum/network-specs/tree/42ceb27d730e562009d3a18dd0737e334623f356), conferida no commit `42ceb27`. A coluna `origin` separa o que é exigência de protocolo, escolha do projeto, padrão de biblioteca e escolha do operador.

## Cifras do RLPx

- Handshake ECIES: AES-128-CTR, com HMAC-SHA-256 e KDF de concatenação SHA-256 sobre ECDH secp256k1 (`ECIESEncryptionEngine.java:61-75`).
- Quadros de dados: AES-256-CTR, com chave de 32 bytes, e MAC de Keccak-256 combinado com um bloco AES-256, truncado em 16 bytes (`Framer.java:119`, `HandshakeSecrets.java:59`).

## Limites

- Nada foi executado: nenhum handshake, suíte negociada ou grupo de troca de chaves foi observado.
- Suítes, grupos e algoritmos de assinatura do TLS dependem do JDK em execução e do certificado do operador.
- Não foram lidos: o código nativo do besu-native, a biblioteca de descoberta discv5, o Tuweni, o Vert.x (exceto os padrões de TLS da versão 5.2.2) e o JDK.
- Fora das cinco superfícies e sem linha no inventário: TLS do GraphQL, cliente EthStats, validação de blobs. Aparecem nas buscas `S-D1` e `S-C2`.
- Engine API, Web3Signer/HSM e precompiles estão registrados sem análise.
