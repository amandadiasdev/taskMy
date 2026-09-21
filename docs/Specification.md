# 1. Product summary

> Current time model: [ADR 0012](adr/0012-automatic-task-elapsed-time.md)
> replaces the manual-session requirements and related flows below. Time is
> calculated automatically from creation until completion, including periods
> when the app is closed. The interface has no start/pause controls or manual
> hours. The dashboard shows elapsed duration and the count of tasks in progress.
> Earlier session requirements remain here as the historical baseline.

O `taskMy` é o nome de trabalho de um aplicativo desktop pessoal para organizar tarefas, planejamento semanal, notas e tempo investido. A primeira versão será destinada a uma única usuária, funcionará offline e terá como alvo inicial Linux desktop compatível com Ubuntu e Debian.

O aplicativo deverá ser instalado como um programa independente, com janela, atalho, ícone, instalador e desinstalador. A usuária não deverá precisar abrir navegador, iniciar servidor local, instalar Python ou Node.js, nem executar comandos no terminal para usar o release.

A direção técnica aprovada é:

- Python no núcleo da aplicação;
- React com TypeScript na interface;
- Vite para gerar a build estática da interface;
- PySide6 como janela desktop;
- Qt WebEngine para carregar a interface React localmente;
- Qt WebChannel para a comunicação entre React e Python;
- SQLite acessado pelo módulo `sqlite3`;
- `pyside6-deploy` para empacotar o aplicativo.

O nome, a logo e o ícone finais continuam sujeitos à aprovação visual. O design system existente será a referência para cores, tipografia, espaçamento, estados de componentes e temas claro e escuro.

Neste documento:

- **MUST** significa obrigatório;
- **SHOULD** significa recomendado, mas adiável com justificativa;
- **MAY** significa opcional.

# 2. Problems the application solves

O aplicativo resolve os seguintes problemas:

- tarefas espalhadas em um arquivo Markdown manual;
- dificuldade para distinguir tarefas ainda não planejadas das tarefas já distribuídas na semana;
- atualização lenta de datas, estados e ordem das tarefas;
- perda de visão sobre o que foi concluído e o que ficou para trás;
- dificuldade para medir o tempo realmente investido em cada atividade;
- mistura entre tempo planejado, tempo trabalhado e tempo decorrido;
- notas que precisam ser encontradas junto do trabalho relacionado;
- falta de visão histórica por categoria;
- risco de perder dados ao mudar de computador ou atualizar o aplicativo;
- necessidade de trabalhar sem internet.

# 3. User profile and usage scenarios

## Usuária principal

A usuária principal é uma estudante de Engenharia de Software que organiza atividades de universidade, iniciação científica, projetos pessoais, estudos, leituras, responsabilidades domésticas e atividades relacionadas à saúde.

O produto é inicialmente pessoal. Não há necessidade demonstrada de contas, permissões, colaboração ou uso simultâneo por várias pessoas.

## Cenários de uso

1. A usuária registra rapidamente uma tarefa no backlog e detalha seus campos mais tarde.
2. A usuária arrasta uma tarefa do backlog para terça-feira sem iniciar o temporizador.
3. A usuária reordena as tarefas da semana para refletir sua prioridade de execução.
4. A usuária inicia, pausa, retoma e encerra uma sessão de trabalho.
5. A usuária conclui uma tarefa clicando no controle de conclusão.
6. A usuária consulta tarefas atrasadas e decide manualmente quais serão reagendadas.
7. A usuária cria uma nota geral ou a vincula a uma tarefa específica.
8. A usuária consulta quanto tempo investiu em cada categoria.
9. A usuária importa seu arquivo Markdown atual durante a migração inicial.
10. A usuária cria um backup, instala o aplicativo em outro computador e restaura os dados.

# 4. Functional requirements

## 4.1 Categories

- **FR-CAT-01 MUST** permitir criar categorias.
- **FR-CAT-02 MUST** permitir editar o nome e a cor de uma categoria.
- **FR-CAT-03 MUST** permitir uma categoria por tarefa e, opcionalmente, uma categoria por nota.
- **FR-CAT-04 MUST** permitir filtrar tarefas e notas por categoria.
- **FR-CAT-05 MUST** permitir arquivar uma categoria.
- **FR-CAT-06 MUST** manter tarefas, notas, sessões e referências históricas de uma categoria arquivada.
- **FR-CAT-07 MUST** impedir o uso de categoria arquivada em novos itens, salvo restauração explícita da categoria.
- **FR-CAT-08 MUST** manter categorias com histórico arquiváveis, mas não permanentemente excluíveis no MVP.

## 4.2 Tasks

Uma tarefa MUST poder conter:

- título obrigatório;
- descrição opcional;
- categoria opcional;
- situação da tarefa;
- prioridade opcional, com baixa, média, alta ou sem prioridade;
- data planejada opcional;
- prazo final opcional;
- subtarefas;
- estimativa de tempo opcional;
- tempo realizado;
- timestamp de criação;
- timestamp de conclusão, quando concluída.

O sistema MUST separar a situação da tarefa do planejamento. A situação inicial será não iniciada. Iniciar uma sessão de trabalho colocará a tarefa em andamento. Concluir a tarefa será uma ação explícita.

O controle de conclusão MUST ser clicável. Um clique no checkbox ou botão de conclusão deverá concluir a tarefa quando as regras de subtarefas forem atendidas. O cartão da tarefa não deverá concluir a tarefa apenas por ser clicado para abrir seus detalhes.

## 4.3 Subtasks

- **FR-SUB-01 MUST** permitir adicionar, editar, remover e reordenar subtarefas.
- **FR-SUB-02 MUST** permitir marcar uma subtarefa como concluída.
- **FR-SUB-03 MUST** calcular o progresso como subtarefas concluídas dividido pelo total de subtarefas.
- **FR-SUB-04 MUST** impedir a conclusão da tarefa principal enquanto houver subtarefas incompletas.
- **FR-SUB-05 MUST** tratar subtarefas como checklist, sem sessão de trabalho própria no MVP.

## 4.4 Backlog

- **FR-BAC-01 MUST** permitir adicionar uma tarefa rapidamente ao backlog.
- **FR-BAC-02 MUST** permitir editar os detalhes da tarefa.
- **FR-BAC-03 MUST** permitir arrastar uma tarefa da coluna Backlog da semana para um dia. A página Backlog é uma lista simples: clicar na tarefa abre o painel de detalhes, onde o dia é escolhido.
- **FR-BAC-04 MUST** permitir atribuir data por formulário.
- **FR-BAC-05 MUST** permitir remover a data e devolver a tarefa ao backlog.
- **FR-BAC-06 MUST** permitir filtrar e ordenar tarefas do backlog.
- **FR-BAC-07 MUST** não iniciar uma sessão de trabalho ao planejar uma tarefa.

## 4.5 Weekly planning

- **FR-WEK-01 MUST** exibir seis dias de planejamento, de segunda-feira a sábado, sem uma coluna para domingo.
- **FR-WEK-02 MUST** permitir navegar entre semanas.
- **FR-WEK-03 MUST** permitir arrastar tarefas entre dias.
- **FR-WEK-04 MUST** permitir reordenar tarefas dentro de um dia.
- **FR-WEK-05 MUST** permitir devolver uma tarefa ao backlog.
- **FR-WEK-06 MUST** manter uma tarefa não concluída no dia original quando a data passar.
- **FR-WEK-07 MUST** indicar visualmente planejamento perdido e prazo vencido com texto e ícone, não somente com cor.
- **FR-WEK-08 MUST** manter tarefas concluídas visíveis no dia original, com aparência distinta.

## 4.6 Time tracking

- **FR-TIM-01 MUST** permitir iniciar, pausar, retomar e parar uma sessão de trabalho.
- **FR-TIM-02 MUST** permitir adicionar uma sessão manualmente.
- **FR-TIM-03 MUST** permitir corrigir uma sessão existente.
- **FR-TIM-04 MUST** permitir apenas uma sessão ativa em todo o aplicativo.
- **FR-TIM-05 MUST** impedir sessões sobrepostas ou duplicadas.
- **FR-TIM-06 MUST** registrar a sessão na tarefa correspondente.
- **FR-TIM-07 MUST** registrar a categoria histórica da sessão.
- **FR-TIM-08 MUST** não transformar o planejamento de uma tarefa em trabalho iniciado.
- **FR-TIM-09 MUST** exigir que uma sessão ativa seja parada explicitamente antes da conclusão da tarefa.
- **FR-TIM-10 MUST** manter os registros quando a tarefa for retirada de um dia, arquivada ou movida para a lixeira.
- **FR-TIM-11 MUST** rejeitar intervalos futuros, com duração não positiva ou sobrepostos.

## 4.7 Notes

- **FR-NOT-01 MUST** permitir criar uma nota sem tarefa vinculada.
- **FR-NOT-02 MUST** permitir título, conteúdo, categoria opcional, criação, última edição, fixação e arquivamento.
- **FR-NOT-03 MUST** permitir conteúdo textual com suporte básico a Markdown.
- **FR-NOT-04 MUST** permitir vínculo opcional com no máximo uma tarefa.
- **FR-NOT-05 MUST** permitir pesquisar notas pelo título e conteúdo.
- **FR-NOT-06 MUST** permitir fixar e arquivar notas.
- **FR-NOT-07 MUST** manter a nota quando a tarefa vinculada for movida para a lixeira ou excluída permanentemente.

## 4.8 Search and dashboard

- **FR-REP-01 MUST** oferecer busca global em tarefas e notas.
- **FR-REP-02 MUST** apresentar em uma dashboard a contagem de tarefas pendentes e concluídas.
- **FR-REP-03 MUST** listar na dashboard as tarefas com planejamento perdido e prazo vencido.
- **FR-REP-04 MUST** exibir na dashboard o tempo total realizado.
- **FR-REP-05 MUST** indicar quando existe uma sessão de trabalho ativa e a tarefa associada.
- **FR-REP-06 MUST** apresentar estados vazios úteis quando não houver tarefas que precisem de atenção.

## 4.9 Interface and accessibility

- **FR-UI-01 MUST** separar visualmente dashboard, backlog, planejamento semanal, notas e lixeira.
- **FR-UI-02 MUST** oferecer tema claro e escuro.
- **FR-UI-03 MUST** manter contraste suficiente.
- **FR-UI-04 MUST** não usar cor como único indicador de estado.
- **FR-UI-05 MUST** permitir navegação por teclado nas ações principais.
- **FR-UI-06 MUST** usar o sistema visual aprovado sem reproduzir exatamente interfaces ou assets protegidos de outras marcas.
- **FR-UI-07 MUST** pedir confirmação antes de exclusão permanente.
- **FR-UI-08 SHOULD** avaliar a verificação ortográfica nativa disponível na tecnologia escolhida para português e inglês.

## 4.10 Import, export and transfer

- **FR-DAT-01 MUST** importar o formato simples do Markdown atual como migração inicial.
- **FR-DAT-02 MUST** permitir criar backup em local escolhido pela usuária.
- **FR-DAT-03 MUST** permitir restaurar backup em outra instalação.
- **FR-DAT-04 MUST** exportar os dados completos para JSON.
- **FR-DAT-05 MUST** exportar tarefas e notas para Markdown legível.
- **FR-DAT-06 MUST** não sincronizar automaticamente os dados entre computadores no MVP.

## 4.11 Gift lists

- **FR-GFT-01 MUST** provide a separate Presentes tab with one list per person.
- **FR-GFT-02 MUST** allow creating and renaming people and creating and editing gift ideas.
- **FR-GFT-03 MUST** require a gift name and accept an optional web link, observation, and one image.
- **FR-GFT-04 MUST** accept local PNG, JPEG, and WebP images up to 5 MB and 20 million pixels; images must remain available without the original file.
- **FR-GFT-05 MUST** allow enlarging images and opening HTTP or HTTPS links in the system browser.
- **FR-GFT-06 MUST** move removed ideas and lists to the recoverable trash. Restoring a list preserves its ideas and their earlier removal states.
- **FR-GFT-07 MUST** require confirmation for permanent deletion. Deleting a person permanently also deletes that person's ideas.
- **FR-GFT-08 MUST** preserve gift lists and images through application restart, backup restoration, and full JSON export.
- **FR-GFT-09 MUST** warn before abandoning unsaved edits and support the existing light and dark themes.

# 5. Business rules

- **BR-01** Uma tarefa pode estar no backlog ou ter uma única data planejada por vez.
- **BR-02** Planejar, mover ou reordenar uma tarefa não inicia o temporizador.
- **BR-03** Situação da tarefa, planejamento, categoria e prioridade são conceitos diferentes.
- **BR-04** Uma tarefa com data planejada passada terá planejamento perdido, mas não será reagendada automaticamente.
- **BR-05** Uma tarefa com prazo final passado e não concluída terá prazo vencido.
- **BR-06** Uma tarefa pode ter planejamento perdido e prazo vencido ao mesmo tempo.
- **BR-07** Uma data planejada posterior ao prazo final será permitida, mas exibirá conflito para a usuária.
- **BR-08** O clique de conclusão conclui a tarefa somente quando todas as subtarefas estiverem concluídas.
- **BR-09** Uma tarefa pode ser marcada como em andamento sem possuir uma sessão de tempo ativa.
- **BR-10** Iniciar o temporizador muda a tarefa para em andamento, mas parar o temporizador não a conclui.
- **BR-11** Pausar preserva o tempo já realizado e permite retomar a sessão; parar encerra a sessão.
- **BR-12** Uma nova sessão não pode ser iniciada enquanto outra estiver ativa.
- **BR-13** A soma do tempo realizado considera somente períodos válidos e não sobrepostos.
- **BR-14** Correções manuais devem manter início anterior ao fim, duração positiva e ausência de sobreposição.
- **BR-15** Retirar uma tarefa do planejamento não remove seu tempo, conclusão ou histórico.
- **BR-16** Arquivar um item o retira das listas ativas sem apagar seu conteúdo.
- **BR-17** Mover um item para a lixeira o retira das listas normais, mas permite restauração.
- **BR-18** Exclusão permanente exige confirmação e não poderá ser desfeita.
- **BR-19** Tarefas com registros de tempo não podem ser excluídas permanentemente no MVP.
- **BR-20** Categorias arquivadas preservam tarefas, notas, sessões e consultas históricas.
- **BR-21** Uma nota sem vínculo continua pesquisável, editável e arquivável.
- **BR-22** Uma nota vinculada permanece quando sua tarefa é movida para a lixeira.
- **BR-23** Excluir permanentemente uma tarefa remove somente o vínculo da nota, não o conteúdo da nota.
- **BR-24** O backup não é sincronização e a exportação não substitui automaticamente a base local.
- **BR-25** Restaurar um backup substitui a base local somente após validação, cópia de segurança e confirmação.
- **BR-26** Backup incompatível ou corrompido não pode alterar a base atual.
- **BR-27** Fechar, reiniciar ou atualizar o aplicativo não pode apagar dados.
- **BR-28** Desinstalar o programa preserva a base local e os backups por padrão.
- **BR-29** Duas instalações podem conter dados diferentes.

# 6. Information model

O modelo conceitual é formado pelas entidades abaixo. Os nomes são de domínio e não definem, sozinhos, tabelas ou classes.

| Entidade           | Responsabilidade                                 | Relações principais                                              |
| ------------------ | ------------------------------------------------ | ---------------------------------------------------------------- |
| Categoria          | Classificar uma área de trabalho                 | Pode ser usada por tarefas e notas; é preservada no histórico    |
| Tarefa             | Representar uma unidade de trabalho              | Pode ter uma categoria, uma data planejada, subtarefas e sessões |
| Subtarefa          | Representar uma etapa da tarefa                  | Pertence a uma tarefa e participa do seu progresso               |
| Planejamento       | Associar uma tarefa a um dia e posição da semana | Cada tarefa tem no máximo um planejamento ativo                  |
| Sessão de trabalho | Registrar tempo realizado                        | Pertence a uma tarefa e guarda categoria histórica               |
| Nota               | Armazenar conteúdo textual                       | Pode não ter vínculo ou ter vínculo com uma tarefa               |
| Item na lixeira    | Representar remoção recuperável                  | Aponta para uma tarefa ou nota removida                          |
| Configuração       | Guardar preferências da instalação               | Inclui tema, preferências de interface e opções locais           |
| Backup             | Representar uma cópia restaurável                | Contém versão, metadados e dados da instalação                   |

## Dados essenciais

### Tarefa

Título, descrição, situação, prioridade, categoria atual opcional, data planejada opcional, prazo final opcional, estimativa, timestamps de criação e conclusão e estado de ciclo de vida.

### Subtarefa

Título, ordem, situação de conclusão e referência à tarefa principal.

### Sessão de trabalho

Referência da tarefa, categoria histórica, início, fim, duração efetivamente contabilizada e estado de sessão.

### Nota

Título, conteúdo Markdown, categoria opcional, referência opcional à tarefa, timestamps, estado de fixação e estado de arquivamento.

### Categoria

Nome, cor, estado ativo ou arquivado e timestamps necessários para histórico.

## Regras de relacionamento

- Uma categoria pode classificar muitas tarefas e notas.
- Uma tarefa pode ter muitas subtarefas e muitas sessões.
- Uma tarefa pode ter no máximo um planejamento ativo.
- Uma nota pode ter zero ou uma tarefa vinculada.
- Uma sessão preserva a categoria histórica mesmo se a categoria atual da tarefa mudar.

# 7. Primary user flows

## 7.1 Adicionar tarefa rapidamente

1. A usuária clica em "Nova tarefa" e uma janela é aberta.
2. Informa o título; descrição, prioridade, categoria, dia planejado e prazo são opcionais.
3. O sistema cria a tarefa como não iniciada, no backlog quando nenhum dia foi escolhido.
4. A usuária pode abrir os detalhes para completar ou alterar os demais campos.

## 7.2 Planejar a semana

1. A usuária abre o backlog ou a semana.
2. Arrasta a tarefa para um dia ou informa a data por formulário.
3. O sistema atualiza somente o planejamento.
4. O temporizador permanece parado.
5. A usuária pode reordenar a tarefa ou devolvê-la ao backlog.

## 7.3 Trabalhar em uma tarefa

1. A usuária abre uma tarefa e inicia uma sessão.
2. O sistema muda a tarefa para em andamento.
3. Se outra sessão estiver ativa, o sistema impede a nova sessão e informa o motivo.
4. A usuária pode pausar e retomar a sessão.
5. Ao parar, o sistema salva o intervalo.
6. A usuária pode corrigir o intervalo, respeitando as regras de validade.

## 7.4 Concluir uma tarefa por clique

1. A usuária clica no controle de conclusão.
2. Se houver sessão ativa, o sistema exige que ela seja parada.
3. Se houver subtarefas incompletas, o sistema informa que a tarefa não pode ser concluída.
4. Caso contrário, o sistema marca a tarefa como concluída e registra o timestamp.
5. A tarefa permanece visível no dia original, com indicador de concluída.

## 7.5 Resolver uma tarefa com planejamento perdido

1. O sistema identifica que a data planejada passou.
2. A tarefa continua no dia original.
3. O sistema exibe planejamento perdido.
4. A usuária decide se mantém, reagenda ou devolve a tarefa ao backlog.

## 7.6 Criar e pesquisar nota

1. A usuária cria uma nota geral ou a partir de uma tarefa.
2. Informa título e conteúdo.
3. Opcionalmente escolhe categoria e tarefa vinculada.
4. O sistema salva automaticamente.
5. A busca global encontra a nota por título ou conteúdo.

## 7.7 Arquivar categoria

1. A usuária escolhe arquivar uma categoria.
2. O sistema retira a categoria dos seletores de novos itens.
3. Tarefas, notas e sessões continuam preservadas.
4. Consultas históricas continuam podendo usar a categoria preservada.

## 7.8 Remover e restaurar item

1. A usuária move uma tarefa ou nota para a lixeira.
2. O item desaparece das listas ativas.
3. A usuária abre a lixeira e escolhe restaurar.
4. O item retorna ao estado anterior, respeitando mudanças posteriores válidas.

## 7.9 Transferir dados

1. A usuária cria um backup na instalação de origem.
2. Copia o arquivo para outro computador.
3. Instala o taskMy na instalação de destino.
4. Escolhe restaurar backup.
5. O sistema valida o arquivo.
6. O sistema preserva a base atual da instalação de destino.
7. Após confirmação, substitui a base pelos dados do backup.

# 8. Minimum Viable Product

| Recurso                             | Problema que resolve                                | Prioridade | Dependências                | Justificativa                                                    | Critério de aceitação                                                                         |
| ----------------------------------- | --------------------------------------------------- | ---------: | --------------------------- | ---------------------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| Aplicativo desktop local            | Evita depender de navegador, servidor ou internet   |         P0 | Plataforma Linux            | É a finalidade principal do produto                              | O release abre por atalho sem terminal ou navegador                                           |
| Categorias                          | Organiza áreas diferentes da vida                   |         P0 | Tarefa, nota, dashboard     | A usuária trabalha com universidade, pesquisa e outras áreas     | É possível criar, editar, colorir, filtrar e arquivar uma categoria                           |
| Tarefas                             | Centraliza unidades de trabalho                     |         P0 | Categoria opcional          | É o núcleo do produto                                            | Uma tarefa pode ser criada, editada, planejada e concluída                                    |
| Controle de conclusão por clique    | Torna a atualização rápida                          |         P0 | Tarefas, subtarefas         | A usuária solicitou conclusão por clique                         | Um clique válido conclui e persiste a tarefa                                                  |
| Subtarefas checklist                | Divide trabalhos grandes sem criar outro fluxo      |         P0 | Tarefa                      | Resolve decomposição com regra simples                           | A tarefa mostra progresso e bloqueia conclusão com subtarefas abertas                         |
| Backlog                             | Guarda tarefas ainda não planejadas                 |         P0 | Tarefas, planejamento       | Substitui a seção geral do Markdown atual                        | Uma tarefa pode ir ao backlog e sair dele sem iniciar tempo                                   |
| Planejamento semanal                | Permite visualizar e reorganizar os dias            |         P0 | Backlog, datas              | É o principal fluxo temporal                                     | É possível navegar, arrastar, reordenar e devolver ao backlog                                 |
| Atraso sem reagendamento automático | Evita perda de controle                             |         P0 | Data planejada, prazo final | A usuária decide o que fazer com o atraso                        | Uma tarefa atrasada permanece no dia original                                                 |
| Sessões de trabalho                 | Mede tempo efetivamente investido                   |         P0 | Tarefas, relógio local      | Responde onde o tempo foi usado                                  | É possível iniciar, pausar, retomar, parar e editar uma sessão                                |
| Bloqueio de sobreposição            | Evita contagem duplicada                            |         P0 | Sessões                     | Uma usuária não deve registrar duas atividades simultâneas       | Um intervalo sobreposto é rejeitado com mensagem clara                                        |
| Notas em Markdown simples           | Mantém o fluxo textual atual                        |         P0 | Busca, tarefas opcionais    | Evita editor rico prematuro                                      | Uma nota pode existir, ser editada, pesquisada e arquivada sem tarefa                         |
| Busca global                        | Recupera informação acumulada                       |         P0 | Tarefas, notas              | Sem busca, o arquivo cresce sem ser encontrável                  | Um termo encontra tarefas e notas correspondentes                                             |
| Prioridades simples                 | Ajuda a escolher o que vem primeiro                 |         P1 | Tarefas, filtros            | É útil sem criar regras complexas                                | Uma tarefa aceita baixa, média, alta ou sem prioridade                                        |
| Adição rápida                       | Reduz o atrito para registrar ideias                |         P0 | Tarefas, notas              | O problema atual exige atualização rápida                        | Um título cria uma tarefa ou nota sem preencher formulário completo                           |
| Dashboard                           | Resume o momento atual sem exigir análise detalhada |         P0 | Dados de tarefas e sessões  | Reúne pendências, conclusão, atenção e tempo em uma tela simples | A dashboard mostra contagens, planejamento perdido, prazo vencido, tempo total e sessão ativa |
| Importação do Markdown atual        | Evita recadastrar dados existentes                  |         P1 | Parser do formato definido  | Facilita a migração inicial                                      | O exemplo documentado é importado sem virar uma sincronização                                 |
| Lixeira recuperável                 | Protege contra remoção acidental                    |         P0 | Ciclo de vida               | A usuária precisa corrigir ações destrutivas                     | Um item removido pode ser restaurado                                                          |
| Backup manual                       | Protege os dados e permite transferência            |         P0 | SQLite, arquivo versionado  | É o mecanismo de recuperação do MVP                              | A usuária escolhe o local e cria um backup validável                                          |
| Restauração segura                  | Transfere dados entre instalações                   |         P0 | Backup, cópia de segurança  | Substituição é mais simples que mesclagem                        | Backup inválido não altera a base atual                                                       |
| Exportação JSON e Markdown          | Permite consultar e transportar dados fora do app   |         P1 | Modelo de dados             | Backup não deve ser a única saída dos dados                      | A aplicação gera os dois formatos sem apagar a base                                           |
| Temas claro e escuro                | Melhora conforto e acessibilidade                   |         P1 | Design system               | É requisito visual definido                                      | A preferência persiste após reinicialização                                                   |
| Atalhos principais                  | Acelera ações frequentes e ajuda teclado            |         P1 | Interface                   | Acessibilidade exige alternativas ao mouse                       | Criar, buscar, navegar, iniciar, pausar e concluir possuem atalhos                            |
| Atualização manual                  | Permite corrigir e evoluir o release                |         P0 | Migrações                   | É mais simples que atualização automática                        | Um novo instalador mantém dados e configurações                                               |

# 9. Later improvements

| Recurso                               | Problema que resolve                                      | Prioridade | Dependências                     | Justificativa                                                        | Critério de aceitação                                                   |
| ------------------------------------- | --------------------------------------------------------- | ---------: | -------------------------------- | -------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| Filtros salvos                        | Evita reconstruir consultas frequentes                    |         P2 | Busca, filtros                   | É conveniência, não núcleo                                           | A usuária salva e reaplica um filtro                                    |
| Tarefas recorrentes                   | Reduz cadastro repetido                                   |         P2 | Datas, regras de recorrência     | Adiciona exceções e ocorrências                                      | Uma regra cria ocorrências sem duplicar histórico indevidamente         |
| Modelos de tarefas recorrentes        | Facilita padrões de trabalho                              |         P2 | Recorrência, duplicação          | Só faz sentido após observar repetição real                          | Um modelo gera uma nova tarefa editável                                 |
| Lembretes                             | Ajuda a lembrar prazos                                    |         P2 | Datas, notificações              | Exige comportamento temporal adicional                               | Um lembrete configurado dispara no momento esperado                     |
| Notificações do sistema               | Traz avisos para fora da janela                           |         P2 | Lembretes, plataforma Linux      | Depende de suporte do sistema                                        | Uma notificação pode ser ativada e desativada                           |
| Tags                                  | Permite classificações cruzadas                           |         P2 | Categorias, busca                | Deve ser validado para não duplicar categorias                       | Uma tarefa pode ser encontrada por tag sem mudar sua categoria          |
| Calendário mensal                     | Oferece visão de longo prazo                              |         P2 | Planejamento semanal             | Não é necessário para o fluxo inicial                                | A usuária navega por mês e identifica tarefas planejadas                |
| Planejamento diário                   | Detalha um dia específico                                 |         P2 | Semana, ordem                    | Deve ser validado após o uso da semana                               | A usuária organiza o foco de um dia separado                            |
| Visão de foco diário                  | Limita o conjunto de tarefas em destaque                  |         P2 | Planejamento diário, prioridades | Pode ajudar concentração, mas não é necessário inicialmente          | A usuária seleciona um pequeno conjunto para o dia                      |
| Duplicação de tarefas                 | Reduz criação manual de tarefas parecidas                 |         P2 | Tarefas, subtarefas              | É conveniência                                                       | Uma cópia não herda histórico ou conclusão indevidamente                |
| Editor rico de notas                  | Melhora formatação visual                                 |         P2 | Notas, acessibilidade            | Markdown simples é suficiente inicialmente                           | A usuária aplica formatação sem perder conteúdo                         |
| Desfazer geral                        | Recupera alterações recentes                              |         P2 | Histórico de operações           | Requer definir escopo e persistência do desfazer                     | Uma ação suportada pode ser desfeita e refeita                          |
| Resumo semanal                        | Resume desempenho da semana                               |         P2 | Dashboard, períodos              | É útil depois de haver histórico                                     | O resumo mostra dados reais e estado vazio quando necessário            |
| Relatórios detalhados                 | Analisa tempo e conclusão por tarefa, categoria e período |         P2 | Dashboard, sessões e histórico   | Comparações e períodos não são necessários para a visão atual do MVP | A usuária seleciona um período e consulta tempo por tarefa e categoria  |
| Metas de tempo por categoria          | Compara investimento com uma meta                         |         P3 | Sessões, relatórios              | Pode criar pressão desnecessária sem necessidade comprovada          | A usuária cria uma meta e vê realizado versus meta                      |
| Histórico de alterações               | Explica mudanças importantes                              |         P3 | Eventos, armazenamento           | Aumenta o volume e a complexidade do histórico                       | Uma alteração importante pode ser consultada com data e origem          |
| Atualização automática                | Reduz manutenção manual                                   |         P2 | Instalador, distribuição         | Exige download, permissões e rollback                                | A usuária pode atualizar com confirmação e preservação de dados         |
| Versão portátil                       | Executa sem instalação tradicional                        |         P3 | Distribuição Linux, identidade   | Não é necessária para o requisito de instalador                      | Uma cópia portátil funciona sem modificar a instalação principal        |
| Bloqueio local                        | Evita acesso casual aos dados                             |         P2 | Configurações, recuperação       | É uma proteção adicional, não autenticação completa                  | O app bloqueia e desbloqueia após configuração explícita                |
| Criptografia da base                  | Protege dados em repouso                                  |         P2 | Gerenciamento de chave, backup   | Tem custo de recuperação e compatibilidade                           | A base criptografada pode ser aberta apenas com a chave válida          |
| Pasta de dados escolhida pela usuária | Atende necessidades específicas de armazenamento          |         P3 | Backup, permissões, migrações    | Pode causar perda se a pasta for removida                            | A pasta pode ser alterada com validação e cópia de segurança            |
| Suporte a outras distribuições Linux  | Amplia instalação                                         |         P2 | Empacotamento, testes            | Cada distribuição pode ter dependências diferentes                   | O release é validado em cada distribuição anunciada                     |
| Suporte a Windows e macOS             | Amplia o público                                          |         P3 | Empacotamento, testes, ícones    | Não é necessário para validar o MVP Linux                            | O instalador e os fluxos principais funcionam em cada sistema anunciado |

# 10. Optional features

| Recurso                               | Problema que resolve                                  | Prioridade | Dependências                      | Justificativa                                                         | Critério de aceitação                                               |
| ------------------------------------- | ----------------------------------------------------- | ---------: | --------------------------------- | --------------------------------------------------------------------- | ------------------------------------------------------------------- |
| Anexos em notas                       | Guarda arquivos ou imagens junto da anotação          |         P3 | Armazenamento, backup, exportação | Pode ser útil em estudos, mas aumenta o risco de backup e privacidade | Um anexo pode ser adicionado, aberto, removido e incluído no backup |
| Verificador ortográfico personalizado | Melhora sugestões específicas para português e inglês |         P3 | Editor, dicionários, distribuição | A capacidade nativa deve ser avaliada primeiro                        | A usuária pode ativar o recurso sem impedir a edição offline        |
| Exportações adicionais                | Atende fluxos que não usam JSON ou Markdown           |         P3 | Modelo de dados                   | Deve nascer de uma necessidade concreta                               | Um formato adicional é exportado sem alterar os dados internos      |

# 11. Features not recommended now

| Recurso                           | Problema alegado                            |     Prioridade | Dependências                                      | Justificativa                                                           | Critério de decisão                                                  |
| --------------------------------- | ------------------------------------------- | -------------: | ------------------------------------------------- | ----------------------------------------------------------------------- | -------------------------------------------------------------------- |
| Sincronização automática          | Manter computadores com os mesmos dados     | Fora do escopo | Rede, autenticação, conflitos e proteção de dados | Não há necessidade demonstrada e backup resolve a transferência inicial | Não implementar enquanto instalações independentes forem suficientes |
| Integração com calendário externo | Repetir o planejamento em outro serviço     | Fora do escopo | APIs, permissões, conflitos e internet            | Duplicaria fontes de verdade                                            | Reavaliar somente após problema real de duplicação                   |
| Colaboração                       | Compartilhar tarefas com outras pessoas     | Fora do escopo | Contas, permissões, servidor e sincronização      | O produto é de uso pessoal                                              | Não adicionar sem necessidade demonstrada                            |
| Recursos sociais                  | Criar interação entre usuários              | Fora do escopo | Contas e serviço online                           | Não resolve o problema descrito                                         | Não incluir no planejamento atual                                    |
| Gamificação                       | Incentivar uso por pontuação ou recompensas | Fora do escopo | Modelo de pontos e notificações                   | Acrescentaria comportamento sem evidência de necessidade                | Não incluir no MVP ou no roadmap atual                               |

# 12. Required screens

## Tela de primeira execução

Deve apresentar o nome de trabalho, explicar que os dados são locais e permitir iniciar o uso. Não deve exigir conta ou conexão.

## Janela principal

Deve conter navegação lateral ou equivalente para:

- Dashboard;
- Backlog;
- Semana;
- Notas;
- Lixeira;
- Configurações.

Também deve indicar quando existe uma sessão de trabalho ativa.

## Backlog

Deve permitir adição rápida, busca, filtros, ordenação, edição e arrastar tarefas para a semana.

## Semana

Deve mostrar os seis dias de planejamento, de segunda-feira a sábado, sem domingo. Também deve mostrar tarefas ordenáveis, tarefas concluídas, indicadores de planejamento perdido e prazo vencido e ações de conclusão, edição e retorno ao backlog.

## Detalhes da tarefa

Deve editar todos os campos da tarefa, mostrar subtarefas, progresso, estimativa, tempo realizado, sessões, categoria, situação, prioridade, data planejada e prazo final.

## Notas

Deve listar notas, permitir busca, fixação, arquivamento, categorização e criação de nota geral.

## Editor de nota

Deve permitir título, conteúdo Markdown simples, categoria opcional e vínculo opcional com uma tarefa.
Notas existentes devem abrir em modo de visualização. A ação “Editar nota” deve ficar no canto superior direito, com ícone de lápis e texto visível. Durante a edição, a ação “Visualizar nota” deve ficar no canto superior direito do campo de conteúdo Markdown, com espaço suficiente para não sobrepor a barra de rolagem.
Mover uma nota para a lixeira deve abrir uma confirmação visual do próprio aplicativo. A confirmação deve informar que a nota sairá das listas ativas, continuará restaurável e oferecer as ações “Cancelar” e “Mover para a lixeira”.

## Dashboard

Deve mostrar cartões e listas simples para pendências, conclusão, planejamento perdido, prazo vencido, tempo total realizado e sessão de trabalho ativa. Não deve exigir seleção de período, gráficos ou comparação entre tempo planejado e realizado no MVP.

## Categorias

Deve permitir criar, editar, escolher cor, filtrar e arquivar categorias.

## Lixeira

Deve listar tarefas e notas removidas, com restauração e exclusão permanente mediante confirmação.

## Backup e restauração

Deve permitir criar backup, escolher arquivo de destino, selecionar backup para restauração, validar compatibilidade e confirmar substituição.

## Configurações

Deve permitir tema, preferências de interface, atalhos quando configuráveis e ações de backup.

## Sobre

Deve mostrar nome do aplicativo, versão instalada, plataforma suportada e informações básicas de identidade.

## Estados comuns

Todas as telas relevantes devem possuir estados para carregamento, vazio, erro, desativado, foco, hover, selecionado e confirmação de ação destrutiva.

# 13. Local storage and backups

## Base local

- SQLite será a fonte oficial dos dados operacionais.
- A base será criada automaticamente na primeira execução.
- A base ficará no diretório apropriado de dados da aplicação no Linux, fora do diretório de instalação.
- O sistema salvará alterações automaticamente.
- Operações relacionadas usarão transações atômicas.
- A estrutura terá versão e migrações versionadas.
- Reiniciar, fechar ou atualizar o programa não poderá apagar dados.
- A usuária não precisará abrir ou editar o arquivo interno normalmente.

## Formato de backup

O backup do MVP será um pacote versionado com extensão própria do taskMy, contendo:

- manifesto com versão do formato;
- versão da aplicação que criou o backup;
- versão do esquema de dados;
- data de criação;
- identificação da instalação de origem, sem dados pessoais desnecessários;
- checksum para verificar integridade;
- cópia dos dados necessária para restauração.

O formato exato do pacote será implementado de forma a não depender de edição manual. A restauração deverá validar o manifesto, a integridade, a compatibilidade e a presença dos dados necessários.

## Regras de restauração

1. O sistema seleciona e lê o manifesto.
2. Rejeita arquivo incompatível, incompleto ou corrompido.
3. Mantém a base atual intacta durante a validação.
4. Cria uma cópia de segurança da base atual.
5. Explica que os dados atuais serão substituídos.
6. Solicita confirmação explícita.
7. Restaura os dados somente depois da confirmação.
8. Reabre a base restaurada e valida sua leitura.

Não haverá mesclagem de bases no MVP.

## Exportação

- JSON será o formato completo e portátil para dados estruturados.
- Markdown será o formato legível para tarefas e notas.
- Exportar não apagará nem substituirá os dados locais.

# 14. Installation, updates, and uninstallation

## Desenvolvimento e release

Durante o desenvolvimento, será aceitável usar Python, Node.js, Vite e terminal. No release, esses recursos deverão estar empacotados ou ser desnecessários para a usuária.

## Instalação

O release Linux deverá:

- instalar sem exigir Python ou Node.js previamente instalados;
- criar executável e arquivos necessários;
- registrar nome e ícone do aplicativo;
- criar atalho quando solicitado;
- abrir em janela própria;
- não depender de navegador externo;
- oferecer processo claro de desinstalação.

O formato final do pacote Linux será validado durante o protótipo de distribuição. A prioridade é um pacote compatível com Ubuntu e Debian, gerado a partir do bundle PySide6.

## Atualização

- O MVP usará atualização manual por novo instalador.
- A atualização deverá preservar tarefas, notas, categorias, configurações, sessões e histórico.
- Migrações deverão ser executadas de forma versionada e segura.
- Falhas de migração deverão impedir perda silenciosa de dados e explicar o problema.

## Desinstalação

- Desinstalar o programa removerá arquivos do aplicativo.
- A base local e os backups serão preservados por padrão.
- A remoção definitiva de dados será separada da desinstalação e exigirá confirmação.
- O aplicativo deverá explicar a diferença entre remover o programa e remover os dados.

# 15. Dashboard

## Daily overview and birthdays (approved update)

The first sections show tasks planned or due today and in the next two calendar
days, followed by birthdays in the next 30 days. Each birthday belongs to a
person in Presentes and stores an optional day and month. Clicking a task opens
its details; clicking a birthday opens that person's gift list. Existing metrics
and overdue lists remain below these sections. See ADR 0011 for date and migration
rules.

A dashboard do MVP deve responder:

1. O que preciso fazer?
2. O que concluí?
3. Onde investi meu tempo?
4. O que está atrasado?

## Indicadores

- quantidade de tarefas pendentes;
- quantidade de tarefas concluídas;
- quantidade de tarefas com planejamento perdido;
- quantidade de tarefas com prazo vencido;
- tempo total realizado;
- tarefa associada à sessão de trabalho ativa, quando houver.

A dashboard deverá indicar claramente quando não houver tarefas que precisem de atenção. Seleção de período, gráficos, tempo por tarefa ou categoria e comparação entre tempo planejado e realizado ficam fora do MVP.

# 16. Risks, ambiguities, and pending decisions

## Riscos técnicos

- Empacotar Qt WebEngine pode aumentar o tamanho do release.
- A distribuição do Qt WebEngine e suas dependências precisa ser validada em uma instalação Linux limpa.
- A ponte Qt WebChannel deve expor uma API pequena para evitar acoplamento excessivo entre React e Python.
- O formato de backup precisa ser testado contra arquivos incompletos, corrompidos e de versões diferentes.
- Migrações SQLite precisam ser testadas com dados reais e cópias antigas.
- O arrastar e soltar precisa continuar acessível por teclado e alternativas de ação.
- A verificação ortográfica nativa precisa ser avaliada para português e inglês.

## Pendências não bloqueadoras

- aprovação do nome final, logo e ícone;
- versão mínima do Ubuntu/Debian a anunciar;
- formato final do pacote instalável Linux;
- tamanhos finais dos assets de ícone;
- detalhes visuais do tema escuro;
- confirmação do comportamento da verificação ortográfica nativa.

Essas pendências não alteram o modelo de domínio já aprovado. A implementação não deve começar antes de um protótipo validar a janela PySide6, a build React local, a ponte com Python e a distribuição Linux.

# 17. MVP acceptance criteria

O MVP será aceito quando atender aos critérios abaixo:

- [ ] Uma tarefa removida da quarta-feira volta ao backlog sem perder o tempo já registrado.
- [ ] Mover uma tarefa do backlog para terça-feira não inicia o temporizador.
- [ ] Iniciar uma tarefa enquanto outra sessão estiver ativa é bloqueado com explicação.
- [ ] Uma categoria arquivada mantém tarefas, notas e registros disponíveis em consultas históricas.
- [ ] Uma tarefa principal não pode ser concluída com subtarefas incompletas.
- [ ] Uma tarefa cujo dia passou nunca é reagendada silenciosamente.
- [ ] Uma nota sem tarefa vinculada pode ser criada, editada, pesquisada e arquivada.
- [ ] Uma dashboard sem tarefas que precisem de atenção mostra estados vazios úteis.
- [ ] Criar, editar, planejar, registrar tempo, pesquisar e consultar a dashboard funciona sem internet.
- [ ] Os dados permanecem disponíveis depois de fechar e reabrir o aplicativo e reiniciar o computador.
- [ ] Uma atualização do aplicativo preserva tarefas, notas, categorias, configurações e sessões.
- [ ] O release pode ser instalado em outro computador sem instalar ferramentas de programação.
- [ ] Duas instalações podem manter bases locais independentes.
- [ ] Um backup pode ser copiado e restaurado em outro computador.
- [ ] Backup incompatível ou corrompido é rejeitado sem alterar a base atual.
- [ ] Um item na lixeira pode ser restaurado.
- [ ] O programa instalado aparece com nome e ícone próprios.
- [ ] O release pode ser aberto sem navegador ou terminal.
- [ ] A desinstalação explica se a base e os backups serão preservados ou removidos.
- [ ] Sincronização, integrações externas, recursos sociais e colaboração não são adicionados ao MVP.
- [ ] Um clique no controle de conclusão conclui uma tarefa válida e persiste a alteração.
- [ ] O clique de conclusão é bloqueado ou explicado quando houver subtarefas incompletas.
- [ ] Um intervalo de tempo sobreposto é rejeitado.
- [ ] A categoria histórica de uma sessão permanece correta após a tarefa mudar de categoria.
- [ ] Uma sessão pausada pode ser retomada e uma sessão parada não é retomada diretamente.

# 18. Recommended next steps

1. Criar a estrutura inicial do projeto, separando frontend React e núcleo Python.
2. Configurar React com TypeScript e Vite usando build com caminhos relativos para arquivos locais.
3. Criar uma janela PySide6 com Qt WebEngine carregando a build React.
4. Implementar uma ponte mínima via Qt WebChannel para criar, listar e concluir uma tarefa.
5. Validar a conclusão por clique e a persistência em SQLite.
6. Definir o primeiro esquema SQLite e suas migrações.
7. Implementar o fluxo de backlog, semana, subtarefas e sessões de trabalho.
8. Implementar notas, busca, dashboard, lixeira e backups.
9. Empacotar o primeiro release Linux com `pyside6-deploy`.
10. Validar instalação, atualização, restauração e desinstalação em uma instalação limpa.

A implementação deve começar pelo pequeno protótipo da ponte React, PySide6 e Python. Esse protótipo reduz o risco mais específico da escolha tecnológica antes de construir o restante do produto.
