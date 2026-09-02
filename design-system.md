# Design System do taskMy

Versão inicial do sistema visual do aplicativo taskMy.

## 1. Conceito da marca

O taskMy deve transmitir uma sensação de organização, leveza e acolhimento. A interface combina uma base quente com cores suaves de destaque, criando um ambiente agradável para planejar e acompanhar tarefas.

### Personalidade

- Leve
- Calma
- Organizada
- Amigável
- Moderna

### Direção visual

- Fundo claro e quente.
- Componentes com cantos arredondados.
- Ícones simples, preferencialmente com traços arredondados.
- Poucas sombras e baixo contraste visual entre os elementos decorativos.
- Cores usadas por significado, principalmente nos status das tarefas.

## 2. Paleta de cores

### Cores principais

| Nome | Token | HEX | Função |
|---|---|---|---|
| Powder Blush | `color-powder-blush` | `#FFA69E` | Pendente, atenção e lembretes |
| Eggshell | `color-eggshell` | `#FAF3DD` | Fundo principal da aplicação |
| Icy Aqua | `color-icy-aqua` | `#B8F2E6` | Concluído e estados positivos |
| Light Blue | `color-light-blue` | `#AED9E0` | Em andamento, informação e áreas secundárias |

O `powder-blush` é visualmente um coral alaranjado. Ele deve representar pendências e atenção, evitando o uso indiscriminado em ações gerais.

### Cores de apoio

Estas cores são necessárias para textos, bordas e foco visual. Elas não substituem as cores principais da marca.

| Nome | Token | HEX | Função |
|---|---|---|---|
| Azul-escuro | `color-text-primary` | `#243B53` | Textos principais, ícones e ações principais |
| Cinza azulado | `color-text-secondary` | `#5E6A71` | Textos auxiliares e descrições |
| Borda suave | `color-border` | `#D7E2DF` | Bordas, divisórias e campos |
| Foco | `color-focus` | `#3D7F82` | Foco de teclado e campos selecionados |

### Tokens CSS

```css
:root {
  --color-powder-blush: #ffa69e;
  --color-eggshell: #faf3dd;
  --color-icy-aqua: #b8f2e6;
  --color-light-blue: #aed9e0;

  --color-text-primary: #243b53;
  --color-text-secondary: #5e6a71;
  --color-border: #d7e2df;
  --color-focus: #3d7f82;

  --color-status-done: var(--color-icy-aqua);
  --color-status-pending: var(--color-powder-blush);
  --color-status-in-progress: var(--color-light-blue);
  --color-status-not-started: var(--color-eggshell);

  --gradient-brand: linear-gradient(
    135deg,
    var(--color-powder-blush) 0%,
    var(--color-eggshell) 38%,
    var(--color-icy-aqua) 70%,
    var(--color-light-blue) 100%
  );
}
```

## 3. Uso semântico dos status

As cores devem aparecer junto com um ícone e um texto. A cor não deve ser o único recurso usado para comunicar o estado da tarefa.

| Status | Cor | Ícone sugerido | Aplicação |
|---|---|---|---|
| Concluído | `#B8F2E6` | Check | Tarefa finalizada |
| Pendente | `#FFA69E` | Relógio ou alerta | Tarefa aguardando ação |
| Em andamento | `#AED9E0` | Carregamento ou play | Tarefa sendo realizada |
| Não iniciado | `#FAF3DD` com borda | Círculo vazio | Tarefa criada, mas ainda não iniciada |

### Regras dos status

- Tarefa concluída deve ter o texto riscado ou visualmente reduzido.
- Tarefa pendente deve permanecer visível e chamar atenção sem parecer um erro.
- Tarefa em andamento deve usar o azul-claro como destaque principal.
- Tarefa não iniciada deve usar a cor de fundo e uma borda para diferenciar-se das demais.
- Estados adicionais, como pausada ou bloqueada, devem ser definidos posteriormente para não gerar ambiguidade entre as cores.

## 4. Tipografia

### Fonte da interface

A fonte principal será **SF Pro**, por combinar com o contexto de um aplicativo moderno, limpo e organizado.

- `SF Pro Display`: títulos maiores e cabeçalhos.
- `SF Pro Text`: textos, botões, campos e tarefas.
- Helvetica e Roboto: fontes alternativas quando SF Pro não estiver disponível.

```css
:root {
  --font-ui: "SF Pro Text", -apple-system, BlinkMacSystemFont,
    "Helvetica Neue", Roboto, Arial, sans-serif;

  --font-display: "SF Pro Display", "SF Pro Text",
    -apple-system, BlinkMacSystemFont, sans-serif;
}
```

### Escala tipográfica

| Estilo | Tamanho | Peso | Uso |
|---|---:|---:|---|
| Display | 32 px | 600 | Saudação e título da página |
| Heading 1 | 24 px | 600 | Títulos principais |
| Heading 2 | 20 px | 600 | Títulos de seções |
| Body | 16 px | 400 | Texto padrão |
| Body Small | 14 px | 400 | Descrições e informações auxiliares |
| Caption | 12 px | 500 | Datas, labels e metadados |

### Logo

| Parte | Fonte | Uso |
|---|---|---|
| `my` | Macondo | Primeira parte da marca |
| `task` | Londrina Sketch | Segunda parte da marca |

As fontes Macondo e Londrina Sketch devem ser usadas somente na logo. Textos de interface devem usar SF Pro para manter a leitura confortável.

Sugestão de cores para a logo:

- `my`: `#243B53`.
- `task`: `#FFA69E`.
- Versão monocromática: `#243B53`.

## 5. Espaçamento

O sistema utiliza uma escala baseada em múltiplos de 4 pixels.

```css
:root {
  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-5: 20px;
  --space-6: 24px;
  --space-8: 32px;
  --space-10: 40px;
}
```

Uso recomendado:

- `4px` ou `8px`: distância entre ícone e texto.
- `12px` ou `16px`: preenchimento interno de botões, campos e cards.
- `24px`: separação entre componentes.
- `32px` ou `40px`: separação entre seções da aplicação.

## 6. Formas e elevação

### Bordas arredondadas

```css
:root {
  --radius-sm: 8px;
  --radius-md: 12px;
  --radius-lg: 16px;
  --radius-full: 999px;
}
```

- Botões e campos: `8px`.
- Cards: `12px`.
- Modais e áreas de destaque: `16px`.
- Tags e indicadores compactos: formato totalmente arredondado.

### Sombras

As sombras devem ser suaves e usadas apenas para separar elementos do fundo.

```css
:root {
  --shadow-sm: 0 2px 8px rgba(36, 59, 83, 0.08);
  --shadow-md: 0 6px 16px rgba(36, 59, 83, 0.12);
}
```

## 7. Componentes

### Botão primário

- Fundo: `#243B53`.
- Texto: `#FAF3DD`.
- Hover: `#3D7F82`.
- Altura recomendada: `40px`.
- Raio: `8px`.

O botão primário usa o azul-escuro para não confundir uma ação da interface com o status pendente.

### Botão secundário

- Fundo: `#B8F2E6`.
- Texto: `#243B53`.
- Hover: tonalidade mais escura do verde-água.
- Uso: ações complementares.

### Botão terciário

- Fundo: transparente.
- Texto: `#243B53`.
- Hover: fundo `#AED9E0`.
- Uso: ações de menor destaque.

### Card de tarefa

- Fundo padrão: `#FAF3DD`.
- Borda: `#D7E2DF`.
- Título: `#243B53`.
- Descrição: `#5E6A71`.
- Status: chip ou indicador colorido.
- Tarefa concluída: fundo verde-água e texto riscado.

### Chip de status

O chip deve conter:

1. Um ícone simples.
2. O nome do status.
3. A cor correspondente ao status.

Exemplo de aplicação:

```text
[✓ Concluído]       verde-água
[◷ Pendente]        coral alaranjado
[◌ Em andamento]   azul-claro
[○ Não iniciado]    eggshell com borda
```

### Campo de entrada

- Fundo: `#FAF3DD`.
- Borda padrão: `#D7E2DF`.
- Borda em foco: `#3D7F82`.
- Texto: `#243B53`.
- Placeholder: `#5E6A71`.
- Raio: `8px`.

### Navegação lateral

- Fundo: `#AED9E0` ou `#FAF3DD`.
- Item selecionado: `#B8F2E6`.
- Texto: `#243B53`.
- Ícones: traço simples, com tamanho de 20px.

### Tags e filtros

- Filtro de concluídas: verde-água.
- Filtro de pendentes: coral alaranjado.
- Filtro de tarefas em andamento: azul-claro.
- Filtro neutro: eggshell com borda.

## 8. Estados dos componentes

Todo componente interativo deve considerar estes estados:

- **Padrão:** aparência normal.
- **Hover:** pequena mudança de cor ou elevação.
- **Foco:** borda ou contorno visível usando `#3D7F82`.
- **Pressionado:** redução leve da sombra ou mudança de tonalidade.
- **Desativado:** menor contraste e interação bloqueada.
- **Selecionado:** uso da cor associada ao contexto, como verde-água para uma tarefa concluída.

## 9. Gradientes

Os gradientes devem ser usados em áreas especiais, como tela inicial, onboarding ou estados vazios.

```css
background: linear-gradient(
  135deg,
  #ffa69e 0%,
  #faf3dd 38%,
  #b8f2e6 70%,
  #aed9e0 100%
);
```

Não usar gradientes atrás de textos longos, campos ou indicadores de status, pois eles reduzem a clareza visual.

## 10. Proporção visual da paleta

- `60%`: Eggshell, como fundo principal.
- `25%`: Icy Aqua e Light Blue, em cards, navegação e áreas secundárias.
- `10%`: Powder Blush, em pendências e alertas leves.
- `5%`: Azul-escuro, em textos, ícones e ações principais.

## 11. Regras essenciais

- Usar uma única família tipográfica na interface.
- Reservar Macondo e Londrina Sketch para a logo.
- Usar o verde-água para tarefas concluídas.
- Usar o coral alaranjado para tarefas pendentes.
- Usar o azul-claro para tarefas em andamento.
- Acompanhar toda cor de status com texto ou ícone.
- Evitar texto branco sobre as cores claras da paleta.
- Manter bordas, sombras e espaçamentos consistentes.
- Não adicionar novas cores sem definir primeiro o significado delas no sistema.
