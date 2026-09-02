# taskMy UI prototype

Protótipo descartável para responder à pergunta: **qual organização visual torna a conclusão e o planejamento de tarefas mais claros?**

Ele contém três variações estruturais na mesma rota:

- `?variant=A`: semana em colunas;
- `?variant=B`: foco do dia;
- `?variant=C`: lista com painel de detalhes.

## Executar

```bash
npm install
npm run dev
```

Depois, abrir o endereço informado pelo Vite. As setas do rodapé ou as teclas `←` e `→` alternam as variações.

O estado é somente em memória. Recarregar a página restaura os dados iniciais.
