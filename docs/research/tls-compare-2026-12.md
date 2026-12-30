# TLS 1.3 híbrido e HSL: bytes no TCP e voos de autenticação

Dezembro de 2026. Base: `211157664aeb02915b089cb644732ff716fadde0`. Uma conexão nova por combinação, sem retomada. No perfil medido, os quatro handshakes usaram três voos. O HSL transmitiu menos bytes na abertura e mais bytes por mensagem de aplicação. Isso não mede segurança, latência ou capacidade de processamento.

## Como ler

OBSERVED: bytes efetivamente lidos pelo relay ou eventos e tamanhos verificados nos endpoints. DERIVED: cálculo sobre essas observações, não captura de pacotes. NOT TESTED: sem medição válida. Na direção I → R, I é cliente/iniciador e R servidor/respondente. A comparação é de **autenticação mútua**; só TLS usa mTLS. Uma mensagem de aplicação I → R; R inicia o encerramento após conferir todo o conteúdo. Não há eco. As contagens excluem cabeçalhos, ACK, abertura e FIN do TCP. O relay não conta duas vezes os dois trechos TCP.

### Abertura e encerramento

| Medida | 1 · TLS cadeia | 2 · TLS folha | 2b · TLS RPK | 3 · HSL |
|---|---:|---:|---:|---:|
| Handshake I → R, B | OBSERVED 15894 | OBSERVED 10380 | OBSERVED 6811 | OBSERVED 4625 |
| Handshake R → I, B | OBSERVED 15803 | OBSERVED 10289 | OBSERVED 6718 | OBSERVED 4515 |
| Handshake total, B | OBSERVED 31697 | OBSERVED 20669 | OBSERVED 13529 | OBSERVED 9140 |
| Voos de abertura, B (I/R/I) | OBSERVED 1371 / 15803 / 14523 | OBSERVED 1371 / 10289 / 9009 | OBSERVED 1383 / 6718 / 5428 | OBSERVED 1278 / 4515 / 3347 |
| Registros de abertura I → R, B | OBSERVED 1371 + 6 + 11104 + 3339 + 74 | OBSERVED 1371 + 6 + 5590 + 3339 + 74 | OBSERVED 1383 + 6 + 2009 + 3339 + 74 | OBSERVED 1278 + 3347 |
| Registros de abertura R → I, B | OBSERVED 1215 + 6 + 28 + 37 + 11104 + 3339 + 74 | OBSERVED 1215 + 6 + 28 + 37 + 5590 + 3339 + 74 | OBSERVED 1215 + 6 + 38 + 37 + 2009 + 3339 + 74 | OBSERVED 4515 |
| Credencial por lado, B (DER) | OBSERVED 5555 + 5509 | OBSERVED 5555 | OBSERVED 1974 | OBSERVED nenhuma no fio |
| HRR | OBSERVED 0 | OBSERVED 0 | OBSERVED 0 | NOT TESTED (não se aplica) |
| Fecho I → R, B | OBSERVED 24 | OBSERVED 24 | OBSERVED 24 | OBSERVED 0 |
| Fecho R → I, B | OBSERVED 24 | OBSERVED 24 | OBSERVED 24 | OBSERVED 33 |
| Fecho total, B | OBSERVED 48 | OBSERVED 48 | OBSERVED 48 | OBSERVED 33 |
| Voos completos | OBSERVED 5 | OBSERVED 5 | OBSERVED 5 | OBSERVED 4 |

**Encerramento não equivalente.** No TLS, o teste usa fecho bidirecional sequencial: R envia close_notify (voo 4) e I responde com o seu (voo 5), 48 B. No HSL, a API só oferece um CLOSE unilateral de R (voo 4), 33 B. O quinto voo do TLS decorre do protocolo de aplicação escolhido no teste, não de exigência do TLS 1.3: um fecho unilateral equivalente custaria 24 B e 4 voos, e um fecho bidirecional com o close_notify de I no voo 3 também terminaria em 4 voos. Os voos e segmentos de encerramento não devem ser lidos como vantagem do HSL.
| I apto após autenticar R, RTT | DERIVED 1 | DERIVED 1 | DERIVED 1 | DERIVED 1 |
| R apto após autenticar I, RTT | DERIVED 1,5 | DERIVED 1,5 | DERIVED 1,5 | DERIVED 1,5 |

**RTT não é cronômetro.** Origem no primeiro envio do protocolo, TCP já conectado. Contam-se meios RTT de propagação simétrica, sem atrasos de processamento, perdas ou restrições de janela. Após receber o segundo voo e validar R, I pode enviar a sua prova e, logo depois, os dados no mesmo voo. R só autentica I quando recebe e valida o terceiro voo. Nesse instante ambos já verificaram o par; I ainda não tem confirmação da aceitação por R. A primeira evidência de retorno neste fluxo é o fecho autenticado de R, não um ACK de aplicação. Assim, 1 RTT não significa que ambos já concluíram a autenticação. A fórmula é (voos de handshake − 1)/2 para I e voos/2 para R. Não se forçou HRR.

### Dados por mensagem

Bytes de registros completos, sem handshake e sem fecho. Cada célula mostra **I → R / R → I / total**.

| Medida | 1 · TLS cadeia | 2 · TLS folha | 2b · TLS RPK | 3 · HSL |
|---|---:|---:|---:|---:|
| 64 B | OBSERVED 86 / 0 / 86 | OBSERVED 86 / 0 / 86 | OBSERVED 86 / 0 / 86 | OBSERVED 97 / 0 / 97 |
| 1024 B | OBSERVED 1046 / 0 / 1046 | OBSERVED 1046 / 0 / 1046 | OBSERVED 1046 / 0 / 1046 | OBSERVED 1057 / 0 / 1057 |
| 16355 B | OBSERVED 16377 / 0 / 16377 | OBSERVED 16377 / 0 / 16377 | OBSERVED 16377 / 0 / 16377 | OBSERVED 16388 / 0 / 16388 |
| 16384 B | OBSERVED 16406 / 0 / 16406 | OBSERVED 16406 / 0 / 16406 | OBSERVED 16406 / 0 / 16406 | OBSERVED 16450 / 0 / 16450 |

Custo adicional em bytes (total de dados menos conteúdo útil).

| Medida | 1 · TLS cadeia | 2 · TLS folha | 2b · TLS RPK | 3 · HSL |
|---|---:|---:|---:|---:|
| 64 B | DERIVED 22 | DERIVED 22 | DERIVED 22 | DERIVED 33 |
| 1024 B | DERIVED 22 | DERIVED 22 | DERIVED 22 | DERIVED 33 |
| 16355 B | DERIVED 22 | DERIVED 22 | DERIVED 22 | DERIVED 33 |
| 16384 B | DERIVED 22 | DERIVED 22 | DERIVED 22 | DERIVED 66 |

O HSL admite 16.355 B por registro: 16.384 menos cabeçalho interno de 13 e tag de 16. Há ainda 4 B externos, fora desse limite. Em 16.384 B o programa entregou ao canal 16.355 e 29 B em chamadas distintas; os registros enquadrados decodificados do fluxo têm 16388 e 62 B (não são leituras individuais do relay). Não foi tentado um envio HSL acima de MAX_CONTENT. Cada TLS usou um único registro de dados, inclusive em 16.384 B.

### Fluxo completo

Bytes de **I → R / R → I / total**, incluindo abertura, mensagem e encerramento.

| Medida | 1 · TLS cadeia | 2 · TLS folha | 2b · TLS RPK | 3 · HSL |
|---|---:|---:|---:|---:|
| 64 B | OBSERVED 16004 / 15827 / 31831 | OBSERVED 10490 / 10313 / 20803 | OBSERVED 6921 / 6742 / 13663 | OBSERVED 4722 / 4548 / 9270 |
| 1024 B | OBSERVED 16964 / 15827 / 32791 | OBSERVED 11450 / 10313 / 21763 | OBSERVED 7881 / 6742 / 14623 | OBSERVED 5682 / 4548 / 10230 |
| 16355 B | OBSERVED 32295 / 15827 / 48122 | OBSERVED 26781 / 10313 / 37094 | OBSERVED 23212 / 6742 / 29954 | OBSERVED 21013 / 4548 / 25561 |
| 16384 B | OBSERVED 32324 / 15827 / 48151 | OBSERVED 26810 / 10313 / 37123 | OBSERVED 23241 / 6742 / 29983 | OBSERVED 21075 / 4548 / 25623 |

### Segmentação e orçamento inicial

DERIVED: IPv4, MTU 1500, sem opções. MSS = 1500 − 20 − 20 = 1460 B. Segmentos de um voo = ceil(bytes do voo / 1460); total = soma dos tetos separados. ✓ cabe em 10 segmentos, × excede. Trata-se de uma referência fixa de 14.600 B, não da janela efetiva nos voos seguintes. Nem TCP_NODELAY nem uma leitura do relay identificam segmentos. O cálculo supõe empacotamento ideal dentro do voo, sem misturar direções, e não inclui retransmissões.

| Medida | 1 · TLS cadeia | 2 · TLS folha | 2b · TLS RPK | 3 · HSL |
|---|---:|---:|---:|---:|
| Só handshake: I / R / I | DERIVED 1✓ / 11× / 10✓ | DERIVED 1✓ / 8✓ / 7✓ | DERIVED 1✓ / 5✓ / 4✓ | DERIVED 1✓ / 4✓ / 3✓ |
| 64 B | DERIVED 1✓ / 11× / 11× / 1✓ / 1✓ = 25 | DERIVED 1✓ / 8✓ / 7✓ / 1✓ / 1✓ = 18 | DERIVED 1✓ / 5✓ / 4✓ / 1✓ / 1✓ = 12 | DERIVED 1✓ / 4✓ / 3✓ / 1✓ = 9 |
| 1024 B | DERIVED 1✓ / 11× / 11× / 1✓ / 1✓ = 25 | DERIVED 1✓ / 8✓ / 7✓ / 1✓ / 1✓ = 18 | DERIVED 1✓ / 5✓ / 5✓ / 1✓ / 1✓ = 13 | DERIVED 1✓ / 4✓ / 4✓ / 1✓ = 10 |
| 16355 B | DERIVED 1✓ / 11× / 22× / 1✓ / 1✓ = 36 | DERIVED 1✓ / 8✓ / 18× / 1✓ / 1✓ = 29 | DERIVED 1✓ / 5✓ / 15× / 1✓ / 1✓ = 23 | DERIVED 1✓ / 4✓ / 14× / 1✓ = 20 |
| 16384 B | DERIVED 1✓ / 11× / 22× / 1✓ / 1✓ = 36 | DERIVED 1✓ / 8✓ / 18× / 1✓ / 1✓ = 29 | DERIVED 1✓ / 5✓ / 15× / 1✓ / 1✓ = 23 | DERIVED 1✓ / 4✓ / 14× / 1✓ = 20 |

Nas linhas por tamanho, a sequência é I / R / I / R / I para TLS e I / R / I / R para HSL. O terceiro voo **inclui dados**; não some de novo os segmentos do handshake. Exemplo: na cadeia, os 14.523 B finais da abertura cabem em 10 segmentos, mas o voo com o registro de 64 B úteis soma 14.609 B e passa a 11. A resposta de 15.803 B já excede esse orçamento antes de qualquer dado.

**De onde vem a diferença entre TLS com RPK e HSL (4.389 B).** A maior parte vem de o RFC 7250 ainda transmitir a chave pública ML-DSA-65 de cada lado (1.974 B por lado, 3.948 B no total), enquanto o HSL não envia chaves, só identificadores. O restante vem de mensagens que a v3 não tem, como os Finished de confirmação explícita de chave do TLS, e do enquadramento de registros do TLS. A economia do HSL é, portanto, consequência de pré-distribuir as chaves, não de eficiência intrínseca.

## Evidência e método

- OBSERVED: OpenSSL 3.5.10 1 Dec 2026 (Library: OpenSSL 3.5.10 1 Dec 2026). [Tarball oficial](https://github.com/openssl/openssl/releases/download/openssl-3.5.10/openssl-3.5.10.tar.gz), SHA-256 `809c73022dfbda5dc7c6c6908cb838d59cbbace61c02f4e6b5cbf0b3c456ca03`, verificado a cada execução; na CI só o tarball é mantido em cache e a compilação é refeita. Binário C ligado estaticamente às bibliotecas desse prefixo; não se usa o TLS do Python nem o OpenSSL do sistema. O backend de cryptography é separado.
- OBSERVED: Python 3.12.15, cryptography 51.0.1, [liboqs 0.16.0](https://github.com/open-quantum-safe/liboqs/commit/5a1a854b0dc9f2141bdc771c555ee60c37950183), liboqs-python 0.16.0.2. Compilação mínima para ML-KEM-768 e ML-DSA-65; não serve como ambiente completo da suíte PQC.
- TCP real com TCP_NODELAY nas duas pontas e no relay. Dois encaminhadores contam cada byte lido uma vez; um voo é uma sequência máxima numa direção sem resposta intercalada. O teste principal compara contagens por bloco, direção e voo entre duas execuções com identidades regeneradas, não ciphertext, hashes, tempo ou segmentos. As três variantes TLS usam as mesmas folhas dentro de cada bateria. Os tamanhos e campos de certificados são específicos do perfil, não constantes universais.
- TLS: TLS_AES_256_GCM_SHA384, mldsa65, SNI server.test, sem tickets ou dados antecipados. O parser verificou X25519MLKEM768 no primeiro ClientHello (grupo 0x11ec, 1216 B de key_share), o grupo efetivamente negociado e o marcador HRR no ServerHello. O callback do OpenSSL registrou mensagens e cabeçalhos emitidos; o relay reconferiu tamanho e tipo de cada registro. Os registros de compatibilidade ChangeCipherSpec de 6 B foram incluídos. CertificateVerify nos dois sentidos: esquema 0x0905 e assinatura de 3309 B. Dois alertas close_notify verificados, um por lado.
- Na coluna 1 o trust store contém só a raiz; folha e intermediária são enviadas, sem raiz. Na 2, a folha exata do par serve de âncora parcial e é comparada ao certificado recebido. Na 2b, [RFC 7250](https://www.rfc-editor.org/rfc/rfc7250), somente RPK é negociada: SPKI fixado por SSL_add_expected_rpk nos dois lados, sem consulta DNS e sem certificado no fio. Os SHA-256 das entradas realmente enviadas foram confrontados com os DER gerados. O JSON registra os tamanhos, hashes e mensagens, nunca chaves ou certificados.
- HSL: client.test e server.test com chaves públicas ML-DSA-65 pré-distribuídas. Challenge, Response e Verify foram serializados, transmitidos e validados. OBSERVED: 1278, 4515 e 3347 B enquadrados. DERIVED: corpos de 1274, 4511 e 3343 B, mais três uint32_be de 4 B, **12 B já incluídos** (8 I → R e 4 R → I). Só então cada ponta usa from_session. A API encerra a sessão inteira com um CLOSE, sem resposta simétrica.
- Em primary.json, rows contém as observações, blocks e totals usam a ordem I → R, R → I. flights e handshake_flights usam pares [direção, bytes] com 0 para I → R e 1 para R → I. records lista os registros por direção; openssl contém as duas trilhas de mensagens e credenciais. O console também emite o JSON. As chaves, os nonces e os hashes de credenciais mudam entre baterias sem mudar a contagem. Os seriais X.509 são fixados em 1 a 4 e os nomes têm tamanho fixo, justamente para que a contagem não varie; com seriais aleatórios, cada certificado poderia variar 1 a 2 B.

## Experimento secundário: rede emulada

Namespaces ligados diretamente por veth, sem relay intermediário, MTU 1500, TSO/GSO/GRO desligados e verificados, 25 ms de saída em cada lado (50 ms de RTT). Perda por direção, não por RTT. Dez tentativas por combinação de variante, tamanho e perda.

Fonte: execução 52772280796 (tentativa 1) do workflow tls-compare na main, commit 5b5f26f, runner ubuntu-24.04 do GitHub. Artefato tls-compare-52772280796-1, sha256 15bc57e66bbb252e098e87035ee3e0fb88cc7f65ab616ecc9fb3f0ffa1a3e54b, igual ao digest registrado pelo GitHub. Os arquivos do artefato e o log do job estão em [evidence/tls-compare-run-52772280796](evidence/tls-compare-run-52772280796/), com SHA256SUMS. Na mesma pasta, secondary_table.csv é um resumo derivado, gerado depois a partir de netem-*.json, e não faz parte do artefato. As medianas e os MAD foram recalculados a partir das tentativas em netem-*.json e conferem com os resumos do arquivo e com as linhas SECONDARY do log. primary.json desta execução reproduz os totais de handshake das tabelas acima.

**Perda 0% por ponta.** Mediana em ms (MAD) e sucessos/falhas.

| Variante | 64 B | 1.024 B | 16.355 B | 16.384 B |
|---|---:|---:|---:|---:|
| 1 · TLS cadeia | OBSERVED 227.4 (0.1) · 10/0 | OBSERVED 227.3 (0.0) · 10/0 | OBSERVED 227.3 (0.1) · 10/0 | OBSERVED 227.3 (0.1) · 10/0 |
| 2 · TLS folha | OBSERVED 129.4 (0.5) · 10/0 | OBSERVED 128.9 (0.5) · 10/0 | OBSERVED 179.5 (1.0) · 10/0 | OBSERVED 179.5 (0.7) · 10/0 |
| 2b · TLS RPK | OBSERVED 129.6 (0.3) · 10/0 | OBSERVED 129.5 (0.5) · 10/0 | OBSERVED 180.3 (0.7) · 10/0 | OBSERVED 179.1 (0.5) · 10/0 |
| 3 · HSL | OBSERVED 102.7 (0.1) · 10/0 | OBSERVED 102.6 (0.2) · 10/0 | OBSERVED 152.4 (0.1) · 10/0 | OBSERVED 152.3 (0.1) · 10/0 |

**Perda 1% por ponta.** Mediana em ms (MAD) e sucessos/falhas.

| Variante | 64 B | 1.024 B | 16.355 B | 16.384 B |
|---|---:|---:|---:|---:|
| 1 · TLS cadeia | OBSERVED 227.4 (0.1) · 10/0 | OBSERVED 227.3 (0.3) · 10/0 | OBSERVED 227.4 (0.2) · 10/0 | OBSERVED 227.3 (0.1) · 10/0 |
| 2 · TLS folha | OBSERVED 129.7 (1.0) · 10/0 | OBSERVED 129.5 (0.5) · 10/0 | OBSERVED 180.3 (1.7) · 10/0 | OBSERVED 180.9 (1.8) · 10/0 |
| 2b · TLS RPK | OBSERVED 130.6 (0.5) · 10/0 | OBSERVED 131.1 (0.7) · 10/0 | OBSERVED 179.1 (0.3) · 10/0 | OBSERVED 179.6 (1.0) · 10/0 |
| 3 · HSL | OBSERVED 102.7 (0.2) · 10/0 | OBSERVED 102.7 (0.2) · 10/0 | OBSERVED 152.4 (0.2) · 10/0 | OBSERVED 152.5 (0.2) · 10/0 |

**Perda 5% por ponta.** Mediana em ms (MAD) e sucessos/falhas.

| Variante | 64 B | 1.024 B | 16.355 B | 16.384 B |
|---|---:|---:|---:|---:|
| 1 · TLS cadeia | OBSERVED 227.3 (0.1) · 10/0 | OBSERVED 227.3 (0.2) · 10/0 | OBSERVED 278.1 (8.1) · 10/0 | OBSERVED 277.1 (17.8) · 10/0 |
| 2 · TLS folha | OBSERVED 129.5 (0.7) · 10/0 | OBSERVED 154.0 (25.7) · 10/0 | OBSERVED 179.9 (1.5) · 10/0 | OBSERVED 179.6 (0.7) · 10/0 |
| 2b · TLS RPK | OBSERVED 130.6 (1.6) · 10/0 | OBSERVED 132.0 (2.8) · 10/0 | OBSERVED 254.7 (74.1) · 10/0 | OBSERVED 229.9 (48.8) · 10/0 |
| 3 · HSL | OBSERVED 102.7 (0.4) · 10/0 | OBSERVED 102.7 (0.2) · 10/0 | OBSERVED 152.6 (0.3) · 10/0 | OBSERVED 152.6 (0.5) · 10/0 |

Todas as 48 células tiveram 10 sucessos e nenhuma falha. A MAD resume a dispersão típica; tentativas isoladas com perda chegaram a valores muito acima da mediana (máximo observado: 7.900 ms, TLS cadeia, 16.384 B, 5%), compatíveis com timeouts de retransmissão do TCP. Os valores mínimo e máximo de cada célula estão em secondary_table.csv na pasta de evidência.

Descartes do netem (tc -s; contadores acumulados entre níveis, valores por nível obtidos por subtração), nas duas interfaces. O contador Sent conta só os pacotes transmitidos, sem os descartados. Sem perda: 0 e 0 descartados. A 1%: 36 descartados e 4.044 enviados; 25 descartados e 2.606 enviados. A 5%: 149 descartados e 4.025 enviados; 116 descartados e 2.664 enviados.

**Leitura.**
- DERIVED: com 64 B, a cadeia fica cerca de 98 ms (cerca de 2 RTT) acima da folha. Com o registro de 64 B, a cadeia tem voos de 11 e 11 segmentos derivados contra 8 e 7 da folha, e o resultado é compatível com o limite de 10 segmentos da janela inicial do TCP. Não houve captura de pacotes, então isso é hipótese, não observação. A afirmação vale apenas para este perfil (ML-DSA-65, cadeia com intermediária) nesta rede emulada: a folha pós-quântica sozinha coube na janela inicial.
- DERIVED: sem perda e a 1%, com 16.355 e 16.384 B, folha, RPK e HSL sobem cerca de 50 ms (1 RTT), compatível com o voo de dados também passar de 10 segmentos; a cadeia não muda, compatível com o terceiro voo já exceder 10 segmentos com 64 B. A 5% essa leitura não vale: a cadeia e o RPK também sobem.
- DERIVED: a diferença entre HSL e TLS RPK, cerca de 27 ms, corresponde a meio RTT, o quinto voo de fechamento do TLS neste teste (ver Encerramento não equivalente). Descontado esse voo, não sobra vantagem de latência para o HSL nesta medição.
- Com 1% e 5% de perda e 10 tentativas, as medianas mais altas e as MAD grandes (por exemplo TLS RPK a 5% com 16 KB) dependem de quais pacotes a perda aleatória atingiu. Não se tira conclusão sobre robustez à perda a partir destes dados.

Apenas nessa etapa mede-se relógio monotônico entre liberação dos endpoints preparados e conclusão do fluxo, sem conexão TCP inicial nem geração das identidades. Inclui processamento, agendamento e coordenação local. netem-*.json guarda tentativas, erros, sucessos, mediana e MAD (mediana dos desvios absolutos em relação à mediana, sem escala), em ms sobre sucessos. Células sem sucessos falham explicitamente. Não substituir erros por zeros.

## Limites e observações de engenharia

- Uma máquina, rede emulada apenas no experimento secundário, que rodou uma única vez, num único runner do GitHub, com 10 tentativas por célula. O tempo medido inclui processamento: o HSL roda em Python e o TLS em C, então ele não compara a velocidade dos protocolos. Na primeira reprodução, fora da CI, o kernel não tinha sch_netem e o experimento secundário não rodou. Nenhuma equivalência de segurança é inferida. Não há auditoria externa nem modelo formal da v3 e do canal registrados nesta base; verificações de versões anteriores não se transferem.
- Não há rotação automática acima de 2^20 registros por direção: o último é reservado para CLOSE. O registro de impressões de envio cresce por processo, não coordena reinícios e não substitui a emissão única no handshake.
- A v3 não dá confirmação explícita de chave; finish libera a sessão antes de complete no par. A primeira mensagem não é autenticada e o respondente já executa operações criptográficas antes de autenticar o iniciador. O envelope do laboratório altera temporariamente o timeout do socket; aqui não há leituras simultâneas na mesma ponta. Não foram alterados os módulos medidos.
- O repositório fixa checkout e setup-python por SHA no workflow do canal, mas cache e upload-artifact aparecem somente como tags em outros workflows. O experimento resolve essas referências v4 para commits completos. Workflow exclusivamente manual em main, sem gate de PR.

## Reprodução em Linux x86-64

Usar o checkout da base indicada com tls-compare.patch aplicado. Pré-requisitos: CPython 3.12 com venv, Git, curl, Perl, make, compilador C, CMake e ferramentas básicas. Rodar a partir da raiz. Não versionar .tls-build, .venv nem results.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --require-hashes --only-binary=:all: -r tests_channel/requirements.txt -r tests_channel/requirements-v3.txt
.venv/bin/python -m pip check
bash bench/tls_compare/build.sh
export OQS_INSTALL_PATH="$PWD/.tls-build/oqs"
export LD_LIBRARY_PATH="$OQS_INSTALL_PATH/lib"
.venv/bin/python -m pytest -q -s bench/tls_compare/test_determinism.py
.venv/bin/python -m bench.tls_compare.measure results/primary.json
```

Somente em runner descartável e confiável com sudo, iproute2, ethtool e suporte do kernel a sch_netem:

```bash
sudo modprobe sch_netem
sudo bash bench/tls_compare/netns.sh 10
```

Alternativa: executar manualmente TLS and HSL wire experiment em main após integrar o patch. O workflow ubuntu-24.04 preserva os JSON e logs como artefatos mesmo em falha parcial.
