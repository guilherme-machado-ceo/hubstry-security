# HSL Auth v2 no ProVerif 2.05

Execução local em 4 de dezembro de 2026. O ProVerif 2.05 foi compilado com OCaml 4.13.1 a partir do pacote oficial. O SHA-256 do pacote, `4871f53c32ab4a04669a060c4886ba5d9080496963fb980a9a62d2c429ceabc4`, foi conferido com o valor fixado no CI e com o publicado no opam. Os [gabaritos](../../formal/proverif/expected/) contêm as linhas `RESULT` dessa execução.

## Resultados

A e B são os nós honestos. C é um par registrado e controlado pelo atacante. A seta indica a ordem iniciador → respondente, e `sA` e `sB` são as assinaturas exatas do iniciador e do respondente.

| Propriedade | Consulta | Principal | Controle sem verificação da M3 |
|---|---|---|---|
| P1 | A → B. `AcceptI` implica `BeginR` injetivamente com o mesmo `T, sB` | Verdadeiro | Verdadeiro |
| P1 | B → A. Mesma correspondência com os papéis invertidos | Verdadeiro | Verdadeiro |
| P2 | A → B. `AcceptR` implica `BeginI` injetivamente com o mesmo `T, sB, sA` | Verdadeiro | Falso, com traço também para a forma não injetiva |
| P2 | B → A. Mesma correspondência com os papéis invertidos | Verdadeiro | Falso, com traço também para a forma não injetiva |
| P3 | Assinatura de M2 emitida por nó honesto jamais aceita como M3 | Verdadeiro | Falso, com traço |
| P3 | Assinatura de M3 emitida por nó honesto jamais aceita como M2 | Verdadeiro | Verdadeiro |
| P3 | `RecordChallenge` exige identidades distintas | Verdadeiro | Verdadeiro |
| P3 | `AcceptI` com o próprio identificador é inalcançável | Verdadeiro | Verdadeiro |
| P4 | `ConsumeI` implica `PendingI` injetivamente para o mesmo nó e nonce | Verdadeiro | Verdadeiro |
| P4 | `ConsumeR` implica `PendingR` injetivamente para o mesmo nó e nonce | Verdadeiro | Verdadeiro |
| P4 | Dois registros com a mesma chave `(nó, idA, H(M1))` implicam a mesma ocorrência | Inconclusivo | Inconclusivo |

## Traços e limite de P4

**Controle, P2.** O traço entrega a B um desafio atribuído a A, com nonce e timestamp escolhidos pelo atacante. B registra o desafio e emite M2. O atacante devolve uma M3 com o nonce anunciado por B e um termo arbitrário no campo de assinatura. O controle dispara `AcceptR(B,A,T,sB,sA)` sem evento `BeginI(A,B,T,sB,sA)`. O ProVerif também reconstrói o traço com A e B trocados.

**Controle, P3.** C inicia duas sessões com B. B emite duas respostas. O atacante apresenta a assinatura da primeira M2 como a assinatura da M3 da segunda sessão, acompanhada do nonce da segunda resposta. O controle dispara `AcceptR` com a mesma assinatura observada em `BeginR`.

**Principal e controle, desafio idêntico (P4).** O ProVerif retorna `cannot be proved`. Uma derivação abstrata entrega a B duas cópias da mesma M1 atribuída a A e deriva dois eventos `RecordChallenge(B,A,H(M1))` em instâncias distintas. A tradução para cláusulas de Horn admite o ramo de ausência da tabela nas duas instâncias sem verificar a ausência da entrada. Na reconstrução, a primeira inserção ocorre sob a trava, e a segunda consulta encontra a entrada. A ferramenta informa `Could not find a trace corresponding to this derivation`. O gabarito registra a inconclusão nas duas execuções.

Uma variante bem formada de M1 que mude apenas o timestamp conserva o nonce e produz outra chave no registro. A M2 dessa variante é assinada sobre o timestamp alterado, enquanto A verifica com o timestamp que guardou. Essa relação segue da construção de `T` e do índice do registro. As consultas P4 da tabela medem a unicidade de aceitação e a unicidade de registro. A disponibilidade e o tratamento de mensagens inválidas estão fora da prova, conforme a [seção 13 da especificação](../specs/hsl-auth-v2-spec.md#13-verificação-formal).
