# Aplicativo local, offline e de usuário único

**Status:** accepted

O taskMy será um aplicativo desktop local, offline e inicialmente destinado a uma única usuária. Cada instalação manterá sua própria base de dados, e a transferência entre computadores ocorrerá por backup e restauração, sem conta, servidor, colaboração ou sincronização automática no MVP. Essa decisão preserva a simplicidade, atende ao uso pessoal e evita introduzir autenticação, conflitos de dados e requisitos de rede antes de existir uma necessidade demonstrada.

## Consequências

- As funções centrais devem funcionar sem internet.
- Duas instalações podem ter dados diferentes.
- Sincronização automática permanece fora do MVP.
- Backups passam a ser importantes para transferência e recuperação.
