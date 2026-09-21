# Contexto do taskMy

Este documento define o vocabulário do taskMy, um aplicativo pessoal para organizar trabalho, planejamento semanal, notas e tempo investido. Os termos abaixo são a linguagem comum para requisitos, interface e futuras implementações.

## Organização do trabalho

**Tarefa**:
Uma unidade de trabalho que a usuária deseja realizar, acompanhar ou concluir.
_Evitar_: atividade, item, compromisso, quando esses termos criarem ambiguidade.

**Subtarefa**:
Uma etapa menor pertencente a uma tarefa e usada como checklist para acompanhar seu progresso.
_Evitar_: tarefa independente, quando a etapa não puder existir fora da tarefa principal.

**Backlog**:
Conjunto de tarefas ainda sem uma data planejada.
_Evitar_: lista de atrasadas, fila de execução.

**Planejamento semanal**:
Organização das tarefas de segunda-feira a sábado por um dia planejado. Domingo fica fora do quadro semanal.
_Evitar_: agenda, quando o assunto for apenas a organização interna de tarefas.

**Data planejada**:
Dia em que a usuária pretende trabalhar em uma tarefa.
_Evitar_: prazo, due date, deadline.

**Prazo final**:
Data limite até a qual a tarefa deve ser concluída.
_Evitar_: data planejada, dia de trabalho.

**Planejamento perdido**:
Situação em que a data planejada passou e a tarefa ainda não foi concluída.
_Evitar_: prazo vencido, quando não houver relação com o prazo final.

**Prazo vencido**:
Situação em que o prazo final passou e a tarefa ainda não foi concluída.
_Evitar_: tarefa atrasada, sem especificar qual tipo de atraso está sendo indicado.

**Situação da tarefa**:
Estado do trabalho da tarefa: não iniciada, em andamento ou concluída.
_Evitar_: planejamento, categoria, prioridade.

**Prioridade**:
Indicação opcional da importância relativa de uma tarefa, com os níveis baixa, média e alta.
_Evitar_: urgência, status.

**Categoria**:
Classificação principal e única de uma tarefa ou nota, definida pela usuária para organizar áreas como universidade, pesquisa ou saúde.
_Evitar_: tag, marcador, situação.

**Arquivamento**:
Ação que retira um item das listas ativas sem apagar seus dados ou histórico.
_Evitar_: exclusão, lixeira.

**Lixeira**:
Área de recuperação para itens removidos das listas normais, mas ainda restauráveis.
_Evitar_: arquivo morto, exclusão definitiva.

**Exclusão permanente**:
Ação confirmada que remove definitivamente um item e que não oferece restauração.
_Evitar_: arquivamento, remoção comum.

## Tempo e histórico

Current behavior follows [ADR 0012](adr/0012-automatic-task-elapsed-time.md):
only elapsed time is displayed, automatically from creation until completion.
While a task is unfinished, the end is the current instant. Reopening keeps its
original creation date. The session, planned-time, actual-time, and historical
category definitions below describe legacy records, not current interface controls.

**Sessão de trabalho**:
Intervalo de trabalho associado a uma tarefa, que pode ser iniciado, pausado, retomado e encerrado.
_Evitar_: temporizador, quando o assunto for o registro persistido do trabalho.

**Tempo planejado**:
Estimativa opcional de quanto tempo a tarefa deve consumir.
_Evitar_: tempo real, tempo decorrido.

**Tempo realizado**:
Soma dos períodos efetivamente registrados nas sessões de trabalho da tarefa.
_Evitar_: tempo planejado, tempo desde a criação.

**Tempo decorrido**:
Período de calendário entre a criação e a conclusão da tarefa, independentemente de trabalho registrado.
_Evitar_: tempo trabalhado.

**Categoria histórica**:
Categoria associada a uma sessão de trabalho no momento em que o trabalho foi registrado.
_Evitar_: categoria atual, quando a consulta tratar do histórico.

## Notas e dados

**Nota**:
Registro textual que pode existir de forma independente ou estar vinculado a uma única tarefa.
_Evitar_: descrição da tarefa, anexo.

**Vínculo de nota**:
Relação opcional entre uma nota e uma tarefa.
_Evitar_: dependência, pertencimento obrigatório.

**Backup**:
Cópia versionada dos dados do aplicativo destinada à restauração da base local.
_Evitar_: exportação, sincronização.

**Exportação**:
Cópia dos dados em formato legível ou portátil para consulta e transporte, sem substituir a base local automaticamente.
_Evitar_: backup restaurável, sincronização.

**Restauração**:
Processo que valida um backup e substitui a base local após preservar uma cópia recuperável da base atual.
_Evitar_: importação incremental, mesclagem.

**Instalação**:
Disponibilização do programa em um computador, com seus arquivos executáveis, atalho e identidade visual.
_Evitar_: sincronização, transferência de dados.

**Sincronização**:
Manutenção automática dos mesmos dados em mais de um computador.
_Evitar_: instalação em vários computadores, restauração de backup.
