# SQLite como fonte oficial dos dados locais

**Status:** accepted

O taskMy usará SQLite como a fonte oficial dos dados operacionais da instalação. Tarefas, subtarefas, categorias, planejamento, sessões de trabalho, notas, configurações e histórico necessário serão persistidos em uma base local, em vez de serem distribuídos em arquivos independentes. SQLite atende ao uso offline sem exigir um servidor separado e mantém os dados em um formato transacional adequado ao aplicativo pessoal.

## Consequências

- A base ficará no diretório de dados da aplicação, não no diretório de instalação.
- Alterações relacionadas deverão ser salvas em transações atômicas.
- Atualizações de estrutura exigirão migrações versionadas.
- O arquivo interno não será o mecanismo normal de edição ou transferência pela usuária.
