# Notas de revisão do código

Pontos do Besu `26.12.1` (commit `fd5c6b0`) em que duas partes do código, ou o código e a sua documentação, dizem coisas diferentes. São observações de leitura, sem execução. Nenhuma é afirmação de vulnerabilidade.

Prefixos: `crypto/` = `crypto/algorithms/src/main/java/org/hyperledger/besu/crypto/`; `p2p/` = `ethereum/p2p/src/main/java/org/hyperledger/besu/ethereum/p2p/`; `api/` = `ethereum/api/src/main/java/org/hyperledger/besu/ethereum/api/`; `cli/` = `app/src/main/java/org/hyperledger/besu/cli/`.

1. **Base citada para o KDF do ECIES.** Em `p2p/rlpx/handshake/ecies/ECIESEncryptionEngine.java`, o Javadoc (linhas 309-310) descreve o KDF como o do NIST SP 800-56A com a ordem trocada. O comentário interno (linhas 367-369) descreve a mesma troca em relação ao `BaseKDFBytesGenerator` do BouncyCastle.

2. **Documentação e tipo do parâmetro.** `crypto/AbstractSECP256.java:395` e `crypto/SECP256K1.java:135` documentam o parâmetro como "ASN.1 encoded signature", mas o tipo recebido é `SECPSignature` (r, s, recId). O Javadoc de `KeyPairSecurityModule.java:35-36` cita SECP256K1, e o código usa a instância da fábrica, que pode ser outra curva. `cli/options/JsonRpcHttpOptions.java:130` chama de "Encryption algorithm" o algoritmo de assinatura do JWT.

3. **Momento em que a curva é resolvida.** Parte das classes guarda o algoritmo de assinatura em campo `static final`, fixado na carga da classe (busca `S-A5`: `KeyPairUtil.java:36`, `CodeDelegation.java:41`, os cinco decodificadores de transação, `MainnetProtocolSpecs.java:137`, `InitiatorHandshakeMessageV4.java:34`, `EncryptedMessage.java:35`, `NodeRecordManager.java:64`). `SignedData.java:39` fixa do mesmo modo a metade da ordem da curva. Outras classes chamam `SignatureAlgorithmFactory.getInstance()` a cada uso. Com `ecCurve` diferente do padrão, o valor guardado depende de a classe ter sido carregada antes ou depois de `switchInstance` (`cli/BesuCommand.java:3101`). A ordem efetiva de inicialização e suas consequências numa implantação não foram avaliadas neste inventário.

4. **Chave do ENR e esquema v4.** `p2p/discovery/NodeRecordManager.java:493` grava o campo da chave com o nome da curva configurada, sob o esquema de identidade v4 (linha 490). `p2p/discovery/dns/EthereumNodeRecord.java:51-52` afirma que o esquema v4 usa sempre secp256k1 e fixa `new SECP256K1()`. Os dois só divergem com `ecCurve=secp256r1`.

5. **Duas implementações de secp256k1.** A descoberta por DNS verifica a assinatura com `org.apache.tuweni.crypto.SECP256K1` (`p2p/discovery/dns/DNSResolver.java:49` e `:708`), e não com o `SignatureAlgorithm` do Besu usado no restante do código.

6. **Três caminhos de TLS com opções diferentes.** JSON-RPC HTTP: keystore PKCS#12, opções de versão e de suíte, clientes conhecidos ou truststore (`api/jsonrpc/JsonRpcHttpService.java:431-447`). WebSocket: JKS ou PEM, sem opção de versão nem de suíte (`api/jsonrpc/websocket/WebSocketService.java:131-162`; busca `S-D7` sem ocorrências). A descrição de `--rpc-ws-ssl-keystore-type` lista "JKS, PKCS12, PEM" (`cli/options/RpcWebsocketOptions.java:150`), e o código só distingue PEM do caso padrão, que usa `JksOptions` (`WebSocketService.java:147-155`). GraphQL: `JksOptions` (`api/graphql/GraphQLHttpService.java:163-180`).

7. **Algoritmos do JWT.** A opção aceita RS256, RS384, RS512, ES256, ES384 e ES512 para chave pública externa, e o enum inclui HS256 (`api/jsonrpc/authentication/JwtAlgorithm.java:18-24`), recusado nesse caminho (`JWTAuthOptionsFactory.java:46`). Os tokens de login emitidos pelo nó usam sempre RS256 com par RSA de 2048 bits (`DefaultAuthenticationService.java:212`, `JWTAuthOptionsFactory.java:107-108`).

8. **Geração do nonce da assinatura.** Três comportamentos conforme o caminho: RFC 6979 com HMAC-SHA-256 no BouncyCastle (`crypto/SECP256K1.java:116`); função padrão da biblioteca nativa, chamada com argumento nulo (`crypto/SECP256K1.java:216-217`; código nativo não lido); nonce aleatório para secp256r1 (`crypto/SECP256R1.java:101`).

9. **TLS e Engine API.** A configuração da Engine API é criada pelo mesmo método das opções do JSON-RPC HTTP (`cli/BesuCommand.java:2319`), que inclui a configuração de TLS (`cli/options/JsonRpcHttpOptions.java:297`), e o serviço tem caminho próprio para aplicá-la (`api/jsonrpc/EngineJsonRpcService.java:833-855`). Não há opção de TLS com nome próprio da Engine API. O efeito em execução não foi observado.
