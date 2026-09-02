# Restauração de backup por substituição segura

**Status:** accepted

No MVP, restaurar um backup substituirá a base local atual somente depois de validar o arquivo, preservar uma cópia de segurança recuperável da base atual e obter confirmação explícita da usuária. O taskMy não tentará mesclar bases, pois a mesclagem exigiria resolver conflitos entre tarefas, notas, categorias, sessões e configurações.

## Consequências

- Backups incompatíveis ou corrompidos não alteram a base atual.
- A restauração em outro computador será possível sem sincronização.
- O sistema deverá explicar claramente que a operação substitui os dados atuais.
- Mesclagem de dados fica para uma possível melhoria futura.
