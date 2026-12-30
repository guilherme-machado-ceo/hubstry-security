# Gate A — instrumentação R01/R03 sem campanha

Este registro não qualifica o Gate A, não inicia o Gate B e não altera o ledger TRL.

## Estado

R01 está implementado, com encerramento pendente de campanha. R03 está instrumentado no executor e no proxy. Nada disto é aprovação do Gate A.

Escolha explícita do reorder: trocar a ordem de entrega de dois quadros da mesma direção que pertençam a duas tentativas paralelas diferentes. Trocar M1 e M3 no mesmo handshake é impossível, porque a M3 só existe depois que a M1 foi entregue e a M2 voltou. Um único handshake com reorder falha fechado: o tempo esgota, nada é aceito e nenhum quadro é inventado.

## O que não foi executado

O executor de NEG-01, NEG-02 e GA-05 ainda é um esqueleto. A falta da biblioteca, quando ocorre, não é a única razão: mesmo com o backend carregado, esse executor não corre o controle e devolve NOT TESTED.

`qualification-07` e `qualification-08` não foram criadas. Não há manifesto, evento bruto nem veredito dessas campanhas. Nenhum resultado foi preenchido.
