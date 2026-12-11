# M5c-00 — Saneamento do contrato de evidências

**Estado:** correção de contrato e reanálise offline. Esta entrega não inicia
Gate B, não qualifica o Gate A, não promove TRL e não encerra as pendências
R01, R03, R06, GA-05 ou os demais itens de R02.

## Objetivo limitado

M5c-00 remove exclusivamente a compatibilidade do classificador com o fixture
legado de timeout sem contexto. O timeout intencional passa a exigir uma
declaração estruturada e uma evidência `frame_error` exata. O valor
`receive_verify` aparece somente como etapa de fixture sintético; esta entrega
não alega que os emissores reais de instrumentação já registram esse campo.

O motor HSL, o backend PQC, os critérios normativos, os workflows, os modelos
formais e os pacotes históricos permanecem fora do escopo.

## Contrato de timeout

A declaração esperada tem os três campos obrigatórios:

```json
{
  "intentional_timeout": {
    "node_id": "B",
    "role": "responder",
    "step": "receive_verify"
  }
}
```

Para produzir `PASS`, o classificador exige **exatamente um** evento:

```json
{
  "kind": "frame_error",
  "exc_class": "TimeoutError",
  "node_id": "B",
  "role": "responder",
  "step": "receive_verify"
}
```

Os campos `node_id`, `role` e `step` precisam corresponder exatamente à
declaração. A ausência de qualquer campo da declaração, uma divergência, um
timeout não declarado, múltiplos `frame_error`, ausência da evidência esperada
ou `valid=False` não podem produzir `PASS`. Eles são classificados como
`INVALID` ou `INCONCLUSIVE`, conforme a natureza da evidência ausente ou
inválida.

A função `legacy_timeout()` foi removida. A antiga declaração booleana
`"intentional_timeout": true` não é mais uma prova de timeout intencional.

## Cobertura de regressão

`tests/lab/test_dlt_timeout_contract.py` cobre:

- declaração estruturada correspondente;
- declarações incompletas;
- divergência individual de `node_id`, `role` e `step`;
- timeout inesperado;
- múltiplos erros;
- ausência da evidência de timeout esperada;
- instrumentação inválida; e
- exigência de `frame_error` com `TimeoutError`.

`tests/lab/test_dlt_analyze.py` migra o fixture sintético legado para a
declaração estruturada e verifica que a declaração booleana deixa de passar.

## Reanálise histórica somente leitura

A reanálise não chama `analyze(..., collecting=True)` e não grava arquivos. O
teste `tests/lab/test_dlt_historical_reanalysis.py` verifica primeiro o
`SHA256SUMS` de cada pacote e então reavalia os critérios e eventos arquivados
com o mesmo avaliador de cenários. Ele compara o resultado serializado ao
`verdicts.json` registrado e compara todos os bytes do diretório antes e depois
da análise.

| Pacote | SHA-256 de `verdicts.json` esperado |
| --- | --- |
| `qualification-01` | `341c08d55ef23a4397944570cd0239d0c4a4f5ca7214129a73da1eb6e786aeae` |
| `qualification-02` | `341c08d55ef23a4397944570cd0239d0c4a4f5ca7214129a73da1eb6e786aeae` |
| `qualification-05` | `341c08d55ef23a4397944570cd0239d0c4a4f5ca7214129a73da1eb6e786aeae` |
| `qualification-06` | `341c08d55ef23a4397944570cd0239d0c4a4f5ca7214129a73da1eb6e786aeae` |
| `backend-absent` | `074b32f8b1cc3d8e27326d15817f5cecb02e68fa441a31eb172ab3ca5c204913` |

A reanálise preserva os veredictos históricos; ela não é uma nova campanha nem
uma reprodução independente. O pacote `backend-absent` continua sendo um
resultado histórico `INVALID` por `BackendUnavailable`.

## Reprodução remota

A validação desta correção ocorre somente no GitHub Actions existente. Os
checks remotos devem incluir sintaxe, suíte geral, suíte PQC com backend real e
CodeScene. Não são executadas campanhas adversariais reais, campanhas de
qualificação ou qualquer atividade de Gate B.

A reanálise de regressão é executada pelo teste remoto para os cinco pacotes.
Os manifestos históricos referenciam uma entrada de procedência que não pode ser
extraída dos commits registrados no checkout de CI. Por isso, esta entrega não
alega uma nova validação de procedência de fontes: ela verifica os checksums,
reanalia os critérios e eventos arquivados e compara os veredictos byte a byte.
A entrada histórica de procedência não foi alterada.

## Limites remanescentes

Os emissores reais atuais de `frame_error` ainda não registram todos os campos
estruturados exigidos por este contrato. Esta entrega deliberadamente não os
modifica, porque fazê-lo excederia o saneamento do classificador e a cerca de
arquivos autorizados. A obtenção de evidência real de timeout declarado, as
campanhas reduzidas completas e os demais controles do Gate A continuam
pendentes conforme o relatório M5b.
