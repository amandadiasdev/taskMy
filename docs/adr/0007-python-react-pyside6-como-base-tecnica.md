# Python, React e PySide6 como base técnica

**Status:** accepted

O taskMy usará Python no núcleo da aplicação e React com TypeScript na interface. O frontend será construído com Vite e carregado como arquivos locais em uma janela PySide6 usando Qt WebEngine. A comunicação entre a interface e o núcleo Python ocorrerá por Qt WebChannel, sem iniciar um servidor local no release. SQLite será acessado pelo módulo `sqlite3`, e a distribuição será empacotada inicialmente com `pyside6-deploy`, avaliando o formato de pacote Linux durante a validação do release.

## Opções consideradas

- **Electron com React:** oferece uma integração web direta, mas desloca o núcleo para JavaScript e aumenta o peso da aplicação.
- **React com servidor local Python:** preserva Python, porém introduz um processo de servidor, ciclo de vida e comunicação HTTP que não são necessários para o MVP.
- **PySide6 com widgets Qt:** usa Python, mas abandona React e não atende à preferência definida para a interface.

## Consequências

- O release não dependerá de Node.js, Python instalado ou terminal na máquina da usuária.
- A interface poderá reutilizar componentes React e o sistema visual existente.
- O pacote será maior por incluir o Qt WebEngine.
- A integração entre frontend e Python deverá ter uma API pequena e testável.
- A implantação com WebEngine e o instalador Linux são riscos técnicos a validar em um protótipo.
