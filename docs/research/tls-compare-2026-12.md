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

Configuração solicitada, não resultados: namespaces ligados diretamente por veth, sem relay intermediário, MTU 1500, TSO/GSO/GRO desligados e verificados, 25 ms de saída em cada lado (alvo de 50 ms RTT). Perda por direção, não por RTT. Dez tentativas por combinação de variante, tamanho e perda. A tabela vale para todos os tamanhos.

| Medida | 1 · TLS cadeia | 2 · TLS folha | 2b · TLS RPK | 3 · HSL |
|---|---:|---:|---:|---:|
| 0% por ponta | NOT TESTED | NOT TESTED | NOT TESTED | NOT TESTED |
| 1% por ponta | NOT TESTED | NOT TESTED | NOT TESTED | NOT TESTED |
| 5% por ponta | NOT TESTED | NOT TESTED | NOT TESTED | NOT TESTED |

A criação dos namespaces funcionou com sudo, mas tc devolveu `Error: Specified qdisc kind is unknown.` e modprobe confirmou `Module sch_netem not found in directory /lib/modules/6.1.155`. O script parou e removeu os namespaces. Um teste funcional separado pelo veth sem netem completou as quatro variantes; não é medida de latência. Não se usou lo para netem. Nenhuma execução remota de CI foi presumida.

Apenas nessa etapa mede-se relógio monotônico entre liberação dos endpoints preparados e conclusão do fluxo, sem conexão TCP inicial nem geração das identidades. Inclui processamento, agendamento e coordenação local. netem-*.json guarda tentativas, erros, sucessos, mediana e MAD (mediana dos desvios absolutos em relação à mediana, sem escala), em ms sobre sucessos. Células sem sucessos falham explicitamente. Não substituir erros por zeros.

## Limites e observações de engenharia

- Uma máquina, rede emulada apenas no experimento secundário. Python contra C: sem comparação de CPU. Nenhuma equivalência de segurança é inferida. Não há auditoria externa nem modelo formal da v3 e do canal registrados nesta base; verificações de versões anteriores não se transferem.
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
