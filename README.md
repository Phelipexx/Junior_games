# JuniorGames

  <img src="{{ url_for('static', filename='imagens/logo.png') }}" alt="Junior Games Logo" width="200">

## Sobre o Projeto

Breve descrição do projeto.

## Integrantes

- ALLYSON FELIPE DONIZETE DA SILVA​
- CARLOS EDUARDO GOMES DOS SANTOS ​
- CECÍLIA FIGUEIREDO COMBAT ​
- EDIMILSON ALVES DOS REIS JUNIOR​
- PEDRO DOMINGUES HORTA NETO​
- PHELIPE SILVA BOTELHO ​
- LUCAS GUEDES MOURA

 

## Como Usar

Este projeto foi desenvolvido utilizando o framework Flask, executado no Visual Studio Code (VS Code). As linguagens de programação utilizadas incluem Python para a lógica de backend, HTML para a estrutura das páginas web, CSS para a estilização.

### Pré-requisitos

Certifique-se de ter o Python instalado em sua máquina. Você também precisará do Visual Studio Code como seu ambiente de desenvolvimento integrado (IDE).

### Passo a Passo para Configuração e Execução

1. **Clone o Repositório**

   Clone este repositório para sua máquina local:

   ```bash
   git clone https://github.com/Ceciliacombat/Junior_Games.git

2. **Instale as Dependências**

Instale as dependências do projeto: 

pip install flask 
pip install flask-sqlalchemy 


4. **Configuração do Banco de Dados**

Configure o banco de dados conforme necessário. Execute as migrações para criar as tabelas no banco de dados:

flask db upgrade

5. **Execute a Aplicação**

Com todas as dependências instaladas e o banco de dados configurado, você pode executar a aplicação Flask:

flask run

A aplicação estará disponível em http://127.0.0.1:5000/ ou em http://192.168.1.9:5000 no seu telefone se estiver usando a mesma rede do seu computador.


### Estrutura do Projeto
app.py: Arquivo principal para inicialização da aplicação Flask.
/templates: Contém os arquivos HTML renderizados pelo Flask.
/static: Contém os arquivos estáticos como CSS e imagens.
/models: Definições dos modelos de dados.
/routes: Definição das rotas da aplicação.

### Funcionalidades Principais
Catálogo de Jogos: Exibição dos Jogos disponíveis.
Carrinho de Compras: Adicionar e remover itens do carrinho. 
Finalização de Compra: Processo de checkout, confirmação de pedido e pagamento.
Ambiente Admin.


### Tecnologias Utilizadas
Flask: Framework web usado para o desenvolvimento do backend.
Python: Linguagem de programação principal para a lógica do servidor.
HTML/CSS: Para estruturação e estilização das páginas web.
SQLite: Banco de dados utilizado para armazenar informações.

Seguindo esses passos, você estará pronto para utilizar e explorar todas as funcionalidades do projeto MaximusCamisaria. 

Se precisar de mais ajuda, consulte a documentação do Flask ou entre em contato com um dos integrantes do projeto.
