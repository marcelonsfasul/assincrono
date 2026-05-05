# Análise e Resumo do Projeto "Assíncrono"

## 1. Propósito do Projeto

O projeto consiste em uma plataforma web robusta para gerenciar e executar scripts Python de forma assíncrona. O sistema utiliza Redis como um message broker para enfileirar tarefas que são consumidas por workers dedicados. O objetivo é fornecer um ambiente controlado para desenvolvimento, teste e execução de scripts que processam dados de filas, com funcionalidades de logging, versionamento e gerenciamento de usuários.

## 2. Arquitetura e Tecnologias

A arquitetura é baseada em microserviços orquestrados com `docker-compose.yml`, garantindo isolamento, escalabilidade e persistência de dados.

- **Framework Web:** Django (Python)
- **Banco de Dados:** PostgreSQL
- **Message Broker:** Redis
- **Processamento de Filas:** RQ (Redis Queue) com `django-rq`
- **Servidor Web:** Gunicorn
- **Proxy Reverso:** Nginx
- **Orquestração:** Docker e Docker Compose

### Componentes (Serviços Docker):

- `web`: A aplicação principal Django que serve o dashboard.
- `db`: O serviço do PostgreSQL que armazena todos os dados persistentes (usuários, scripts, logs).
- `redis`: O serviço do Redis que gerencia as filas de tarefas.
- `worker`: Um ou mais contêineres que executam os workers RQ para processar as tarefas das filas.
- `nginx`: Atua como proxy reverso, gerenciando o tráfego HTTP e servindo arquivos estáticos.

## 3. Estrutura do Projeto Django

O projeto Django é modular e bem organizado em aplicações distintas:

- `accounts`: Gerencia a autenticação, autorização e o cadastro de usuários.
- `core`: Contém as views principais da aplicação, como o dashboard inicial.
- `scripts`: É o coração da funcionalidade. Permite criar, editar e gerenciar os scripts Python. O modelo `Script` armazena o código em duas versões: `code_draft` (para desenvolvimento) e `code_production` (para execução pelos workers).
- `queues`: Fornece uma interface para monitorar o estado das filas do Redis (número de jobs, falhas, etc.).

## 4. Funcionalidades Principais

- **Autenticação Segura:** Utiliza o sistema de autenticação nativo do Django.
- **Gerenciamento de Scripts:**
    - Interface web para escrever e editar código Python.
    - Fluxo de trabalho de "rascunho" para "produção", permitindo testes antes da implantação.
    - Associação de scripts a filas específicas (`high`, `default`, `low`).
- **Monitoramento de Filas:** Um dashboard que exibe estatísticas em tempo real das filas do Redis.
- **Processamento Assíncrono:** Workers dedicados consomem tarefas das filas, executando o código de produção dos scripts correspondentes.
- **Persistência de Dados:** Utiliza volumes nomeados do Docker para garantir que os dados do PostgreSQL e do Redis não sejam perdidos ao reiniciar os contêineres.
- **Configuração Centralizada:** As configurações sensíveis (chaves secretas, senhas de banco de dados) são gerenciadas de forma segura através de um arquivo `.env`.

## 5. Fluxo de Execução

1. Um sistema externo (ex: uma aplicação PHP) envia uma mensagem (job) para uma fila específica no Redis.
2. Um dos `workers` disponíveis, que está monitorando aquela fila, pega o job.
3. O worker consulta o banco de dados para encontrar o script correspondente ao job.
4. O worker executa o `code_production` do script.
5. (Futuramente) O resultado da execução (sucesso ou falha) é registrado em um log no banco de dados.
