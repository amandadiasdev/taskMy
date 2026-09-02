# Separar situação da tarefa e planejamento

**Status:** accepted

O taskMy tratará a situação do trabalho e o planejamento como conceitos diferentes. A situação indica se a tarefa está não iniciada, em andamento ou concluída. O planejamento indica se ela está no backlog, associada a uma data, ou com planejamento perdido. Arquivamento será outro ciclo de vida. A separação evita que arrastar uma tarefa para um dia inicie o trabalho ou altere sua situação.

## Consequências

- Ir do backlog para um dia muda apenas a data planejada.
- O temporizador não começa por causa de uma ação de planejamento.
- Uma tarefa pode estar planejada e ainda não iniciada.
- Indicadores de planejamento perdido e prazo vencido devem ter rótulos distintos.
