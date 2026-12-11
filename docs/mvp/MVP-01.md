# MVP-01 — Demonstrador HSL Auth v2 de dois nós

## Objetivo

MVP-01 demonstra localmente uma execução do fluxo HSL Auth v2 existente entre
dois processos independentes: um iniciador e um respondedor. A demonstração usa
TCP somente em `127.0.0.1`, gera identidades efêmeras em memória e requer o
backend real ML-DSA-65/liboqs.

O demonstrador responde apenas à pergunta técnica: é possível executar uma
autenticação HSL Auth v2 reproduzível entre dois nós locais independentes com
o backend ML-DSA-65 real? A resposta depende exclusivamente da execução e dos
checks registrados para esta PR.

## Arquitetura

```text
processo pai
  ├─ processo respondedor: bind/listen em 127.0.0.1:porta-efêmera
  └─ processo iniciador: conecta somente em 127.0.0.1:porta-efêmera
```

Cada processo cria e mantém sua própria chave de assinatura ML-DSA-65. O pai
coordena somente chaves públicas e dados de controle em memória. As três
mensagens existentes do HSL Auth v2 trafegam exclusivamente no único socket
TCP loopback:

1. iniciador envia `Challenge`;
2. respondedor devolve `Response`;
3. iniciador envia `Verify`.

Não há nova mensagem de protocolo, persistência de identidade, arquivo de
chave, chave privada transferida ao pai ou exposição de porta fora de loopback.
O `session_id` exibido é um identificador público de correlação, não uma chave
ou segredo criptográfico.

## Execução

Na raiz do repositório:

```bash
python -m demo.hsl_auth_v2_two_node --json
```

Uma execução positiva produz JSON válido em `stdout`, com campos equivalentes
ao exemplo abaixo. Os valores de duração e identificador de sessão variam por
execução.

```json
{
  "demo": "mvp-01-two-node",
  "transport": "tcp-loopback",
  "initiator": "initiator",
  "responder": "responder",
  "algorithm": "ML-DSA-65",
  "authenticated": true,
  "result": "PASS",
  "session_id": "...",
  "duration_ms": 0
}
```

O framing de quatro bytes e o limite de carga de 4 KiB pertencem somente ao
transporte deste demonstrador. Eles limitam leituras antes de alocação e não
alteram os codecs, o tamanho das mensagens ou o protocolo HSL Auth v2.

## Falhas e limpeza

O demonstrador aplica timeout ao accept, à conexão, ao cabeçalho e ao corpo do
frame. Frames vazios, acima de 4 KiB, truncados ou com fechamento prematuro são
falhas. O controlador encerra e aguarda ambos os processos mesmo quando uma
falha ocorre; sockets e a porta efêmera do respondedor são fechados.

Em modo `--json`, uma falha retorna JSON válido em `stdout`, com
`"authenticated": false` e `"result": "FAIL"`; detalhes técnicos vão para
`stderr` e o código de saída é diferente de zero. Falta do backend real retorna
código `2`. Não há fallback criptográfico, algoritmo alternativo ou `PASS`
baseado apenas na conexão TCP.

Exemplo de falha sem o backend liboqs disponível:

```json
{
  "demo": "mvp-01-two-node",
  "algorithm": "ML-DSA-65",
  "authenticated": false,
  "result": "FAIL",
  "error": {"type": "RealBackendUnavailable", "message": "..."}
}
```

O endereço é validado estritamente como `127.0.0.1`. Endereços como `0.0.0.0`,
`localhost`, IPv6 e IPs não-loopback são rejeitados antes da criação dos nós.
O demonstrador não escuta em interfaces públicas.

## Dependências e CI

A execução positiva requer liboqs 0.16.0 e liboqs-python 0.16.0, conforme o
job PQC existente. Sem esse backend, a CLI falha explicitamente.

Os testes independentes de backend ficam em:

```text
tests/demo/test_hsl_auth_v2_two_node.py
```

O teste positivo com ML-DSA-65 real fica em:

```text
tests/pqc/test_mvp_01_two_node.py
```

Essa é a única exceção de escopo autorizada: o workflow PQC existente coleta
somente `tests/pqc`, portanto esse local é necessário para validar a execução
real sem alterar workflows. O teste verifica os dois PIDs independentes, a
porta loopback, o backend ML-DSA-65, o JSON público, a autenticação positiva e
a liberação da porta após o encerramento.

Os workflows existentes executam a sintaxe, a suíte geral, a suíte PQC com
backend obrigatório e CodeScene. Não são necessárias APIs pagas, infraestrutura
externa ou serviços de rede fora da máquina local.

## Limites e não alegações

MVP-01 é um demonstrador experimental, não um serviço de produção. Ele não é:

- uma validação formal de segurança;
- uma demonstração de interoperabilidade ampla;
- uma certificação;
- um deployment público, TLS, API pública ou serviço de rede;
- uma campanha adversarial;
- uma promoção do Gate A;
- uma promoção de TRL 4; nem
- o início do Gate B.

O demonstrador não imprime nem persiste chaves privadas, sementes ou segredos.
A presença de ML-DSA-65 real e de TCP loopback nesta demonstração não constitui
alegação de prontidão de produção ou segurança comprovada.
