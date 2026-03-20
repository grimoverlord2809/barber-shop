# BarberShop — Sistema de Agendamento Online

Sistema web completo para barbearia com agendamento via site e bot Telegram, painel administrativo e notificações automáticas.

---

## Sumário

- [Visão Geral](#visão-geral)
- [Tecnologias](#tecnologias)
- [Estrutura do Projeto](#estrutura-do-projeto)
- [Instalação e Configuração](#instalação-e-configuração)
- [Variáveis de Ambiente](#variáveis-de-ambiente)
- [Banco de Dados](#banco-de-dados)
- [Rotas e Endpoints](#rotas-e-endpoints)
- [Bot Telegram](#bot-telegram)
- [Módulos Python](#módulos-python)
- [Frontend](#frontend)
- [Credenciais Padrão](#credenciais-padrão)
- [Funcionalidades](#funcionalidades)

---

## Visão Geral

O **BarberShop** é uma aplicação web desenvolvida em Flask que permite:

- Agendamento de horários diretamente pelo site (clientes cadastrados)
- Agendamento pelo bot do Telegram (sem necessidade de cadastro no site)
- Painel administrativo completo para gestão de barbeiros, serviços, agendamentos e contatos
- Notificações automáticas por Telegram quando o status do agendamento é alterado
- Lembretes automáticos enviados 30 minutos antes do horário marcado

---

## Tecnologias

| Camada | Tecnologia |
|--------|-----------|
| Back-end | Python 3.x, Flask 3.1 |
| ORM | Flask-SQLAlchemy 3.1 |
| Autenticação | Flask-Login 0.6, Werkzeug |
| Banco de Dados | SQLite |
| Bot | python-telegram-bot |
| HTTP Assíncrono | httpx |
| Front-end | HTML5, CSS3, Vanilla JavaScript |
| Fontes | Bebas Neue, Barlow (Google Fonts) |

---

## Estrutura do Projeto

```
barber-shop/
├── app.py                  # Ponto de entrada, fábrica da app Flask, seed e scheduler
├── config.py               # Configurações (chave secreta, BD, uploads, Telegram)
├── models.py               # Modelos ORM (Usuario, Barbeiro, Servico, Agendamento, Contato)
├── routes.py               # Blueprints e todas as rotas/endpoints
├── telegram_bot.py         # Bot Telegram com ConversationHandler
├── requirements.txt        # Dependências Python
├── barbershop.db           # Banco SQLite (gerado automaticamente)
├── static/
│   ├── css/
│   │   └── style.css       # Estilos globais (dark theme + acentos dourados)
│   ├── js/
│   │   ├── main.js         # Navbar responsiva, scroll
│   │   ├── agendamento.js  # Lógica de agendamento (cliente)
│   │   └── admin.js        # Lógica do painel admin
│   └── uploads/            # Fotos de usuários e barbeiros
└── templates/
    ├── base.html           # Layout base com navbar e rodapé
    ├── index.html          # Página inicial pública
    ├── login.html          # Página de login
    ├── registro.html       # Página de cadastro
    ├── meus_agendamentos.html  # Área do cliente logado
    └── admin.html          # Painel administrativo
```

---

## Instalação e Configuração

### Pré-requisitos

- Python 3.10+
- pip

### Passos

```bash
# 1. Clone o repositório (ou acesse a pasta)
cd barber-shop

# 2. Crie e ative um ambiente virtual
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/macOS
source venv/bin/activate

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Execute a aplicação
python app.py
```

A aplicação estará disponível em `http://localhost:5000`.

> O banco de dados `barbershop.db` é criado automaticamente na primeira execução, junto com os dados iniciais (seed).

---

## Variáveis de Ambiente

As configurações estão centralizadas em [config.py](config.py). Valores podem ser sobrescritos por variáveis de ambiente:

| Variável | Padrão | Descrição |
|----------|--------|-----------|
| `SECRET_KEY` | `dev-secret-key-barbershop-2026` | Chave de sessão Flask |
| `TELEGRAM_BOT_TOKEN` | *(desabilitado)* | Token do bot Telegram |

> **Atenção em produção:** defina `SECRET_KEY` com um valor aleatório forte via variável de ambiente. Nunca use a chave padrão em produção.

Para habilitar o bot Telegram, descomente a linha no [config.py](config.py):

```python
TELEGRAM_BOT_TOKEN = "SEU_TOKEN_AQUI"
```

---

## Banco de Dados

### Modelos

#### `Usuario`
| Campo | Tipo | Descrição |
|-------|------|-----------|
| `id` | Integer PK | Identificador |
| `nome` | String(100) | Nome completo |
| `email` | String(120) unique | E-mail de acesso |
| `telefone` | String(20) | Telefone de contato |
| `senha_hash` | String(255) | Senha com hash Werkzeug |
| `role` | String(20) | `"admin"` ou `"cliente"` |
| `foto` | String(200) | Nome do arquivo de foto |
| `criado_em` | DateTime | Data de cadastro |

#### `Barbeiro`
| Campo | Tipo | Descrição |
|-------|------|-----------|
| `id` | Integer PK | Identificador |
| `nome` | String(100) | Nome do barbeiro |
| `especialidade` | String(150) | Especialidades (ex: "Corte Degradê, Barba") |
| `foto` | String(200) | Nome do arquivo de foto |
| `ativo` | Boolean | Se aparece no site e aceita agendamentos |

#### `Servico`
| Campo | Tipo | Descrição |
|-------|------|-----------|
| `id` | Integer PK | Identificador |
| `nome` | String(100) | Nome do serviço |
| `descricao` | String(250) | Descrição |
| `preco` | Float | Preço em reais |
| `duracao_min` | Integer | Duração em minutos |
| `ativo` | Boolean | Se está disponível para agendamento |

#### `Agendamento`
| Campo | Tipo | Descrição |
|-------|------|-----------|
| `id` | Integer PK | Identificador |
| `usuario_id` | FK → Usuario | Usuário (nulo se for via Telegram) |
| `barbeiro_id` | FK → Barbeiro | Barbeiro selecionado |
| `servico_id` | FK → Servico | Serviço selecionado |
| `data` | Date | Data do agendamento |
| `hora` | String(5) | Hora no formato `HH:MM` |
| `status` | String(20) | `pendente`, `confirmado`, `concluido`, `cancelado` |
| `telegram_chat_id` | String(50) | Chat ID do cliente no Telegram |
| `telegram_nome` | String(100) | Nome do cliente (Telegram) |
| `telegram_telefone` | String(20) | Telefone do cliente (Telegram) |
| `origem` | String(20) | `"web"` ou `"telegram"` |
| `criado_em` | DateTime | Data de criação |

#### `Contato`
| Campo | Tipo | Descrição |
|-------|------|-----------|
| `id` | Integer PK | Identificador |
| `nome` | String(100) | Nome do remetente |
| `email` | String(120) | E-mail do remetente |
| `telefone` | String(20) | Telefone (opcional) |
| `mensagem` | Text | Conteúdo da mensagem |
| `lido` | Boolean | Se foi marcado como lido pelo admin |
| `criado_em` | DateTime | Data de envio |

---

## Rotas e Endpoints

### Páginas (Blueprint `main`)

| Método | Rota | Acesso | Descrição |
|--------|------|--------|-----------|
| GET | `/` | Público | Página inicial |
| GET | `/login` | Público | Página de login |
| GET | `/registro` | Público | Página de cadastro |
| GET | `/dashboard` | Autenticado | Redireciona para admin ou meus agendamentos |
| GET | `/meus-agendamentos` | Cliente | Agendamentos do usuário logado |
| GET | `/admin` | Admin | Painel administrativo |
| POST | `/admin/servico/novo` | Admin | Criar serviço |
| POST | `/admin/servico/<id>/editar` | Admin | Editar serviço |
| POST | `/admin/servico/<id>/excluir` | Admin | Excluir serviço |
| POST | `/admin/barbeiro/novo` | Admin | Criar barbeiro |
| POST | `/admin/barbeiro/<id>/editar` | Admin | Editar barbeiro |
| POST | `/admin/barbeiro/<id>/excluir` | Admin | Excluir barbeiro |
| POST | `/admin/contato/<id>/lido` | Admin | Marcar contato como lido |
| POST | `/admin/contato/<id>/excluir` | Admin | Excluir contato |

### Autenticação (Blueprint `auth`, prefixo `/auth`)

| Método | Rota | Descrição |
|--------|------|-----------|
| POST | `/auth/login` | Processar login |
| POST | `/auth/registro` | Processar cadastro |
| GET | `/auth/logout` | Encerrar sessão |

### API REST (Blueprint `api`, prefixo `/api`)

| Método | Rota | Acesso | Descrição |
|--------|------|--------|-----------|
| GET | `/api/barbeiros` | Público | Lista barbeiros ativos (JSON) |
| GET | `/api/servicos` | Público | Lista serviços ativos (JSON) |
| GET | `/api/horarios` | Público | Horários disponíveis por barbeiro e data |
| POST | `/api/agendar` | Autenticado | Criar agendamento |
| POST | `/api/agendar-admin` | Admin | Criar agendamento pelo admin |
| PATCH | `/api/agendamento/<id>/status` | Admin | Atualizar status do agendamento |
| POST | `/api/contato` | Público | Enviar mensagem de contato |

#### `GET /api/horarios`

Parâmetros de query:

| Parâmetro | Tipo | Descrição |
|-----------|------|-----------|
| `barbeiro_id` | integer | ID do barbeiro |
| `data` | string | Data no formato `YYYY-MM-DD` |

Resposta:
```json
{
  "horarios": ["09:00", "09:30", "10:00", "..."]
}
```

#### `POST /api/agendar`

Corpo (JSON ou form):

| Campo | Tipo | Obrigatório | Descrição |
|-------|------|-------------|-----------|
| `barbeiro_id` | integer | Sim | ID do barbeiro |
| `servico_id` | integer | Sim | ID do serviço |
| `data` | string | Sim | Data (`YYYY-MM-DD`) |
| `hora` | string | Sim | Hora (`HH:MM`) |

#### `PATCH /api/agendamento/<id>/status`

Corpo (JSON):
```json
{ "status": "confirmado" }
```

Valores aceitos: `pendente`, `confirmado`, `concluido`, `cancelado`.

---

## Bot Telegram

O bot permite que clientes agendem serviços diretamente pelo aplicativo Telegram, sem precisar de um cadastro no site.

### Comandos Disponíveis

| Comando | Descrição |
|---------|-----------|
| `/start` | Mensagem de boas-vindas |
| `/agendar` | Iniciar fluxo de agendamento |
| `/meushorarios` | Ver agendamentos ativos |
| `/cancelar` | Cancelar operação em andamento |

### Fluxo de Agendamento

```
/agendar
  └─▶ Informe seu telefone
        └─▶ Escolha o barbeiro  (botões inline)
              └─▶ Escolha o serviço  (botões inline)
                    └─▶ Informe a data (DD/MM/AAAA)
                          └─▶ Escolha o horário  (botões inline)
                                └─▶ Confirmação  (Sim / Não)
                                      └─▶ Agendamento criado ✅
```

### Lembretes Automáticos

Um scheduler interno verifica a cada **10 minutos** se há agendamentos com status `confirmado` nos próximos 30 minutos e envia uma mensagem de lembrete ao cliente via Telegram.

---

## Módulos Python

### `app.py`

Fábrica da aplicação Flask (`create_app()`). Responsável por:

- Inicializar SQLAlchemy e Flask-Login
- Registrar os blueprints (`main_bp`, `api_bp`, `auth_bp`)
- Criar as tabelas e inserir dados iniciais (`_seed`)
- Iniciar o bot Telegram em thread separada
- Executar o scheduler de lembretes em thread separada

### `config.py`

Classe `Config` com todas as configurações da aplicação. Lê variáveis de ambiente quando disponíveis.

### `models.py`

Define os cinco modelos ORM: `Usuario`, `Barbeiro`, `Servico`, `Agendamento` e `Contato`. O modelo `Usuario` implementa `UserMixin` do Flask-Login e usa `generate_password_hash` / `check_password_hash` do Werkzeug.

### `routes.py`

Contém todos os blueprints e suas rotas. Destaques:

- **`admin_required`**: decorador que combina `@login_required` com verificação de `role == "admin"`
- **`_notificar_telegram`**: envia mensagem Telegram em thread daemon para não bloquear a requisição

### `telegram_bot.py`

Bot construído com `python-telegram-bot` usando `ConversationHandler`. Integra diretamente com o banco de dados SQLAlchemy, reaproveitando os modelos da aplicação.

---

## Frontend

### Templates

| Arquivo | Descrição |
|---------|-----------|
| `base.html` | Layout base: navbar fixa, flash messages, rodapé |
| `index.html` | Landing page com hero, serviços, barbeiros, galeria, agendamento e contato |
| `login.html` | Formulário de login com credenciais de teste exibidas |
| `registro.html` | Cadastro com upload de foto e preview em tempo real |
| `meus_agendamentos.html` | Área do cliente: tabela de agendamentos + form de novo agendamento |
| `admin.html` | Painel admin com abas: Agendamentos, Serviços, Barbeiros, Clientes, Contatos |

### JavaScript

| Arquivo | Responsabilidade |
|---------|-----------------|
| `main.js` | Toggle do menu mobile, sombra na navbar ao rolar |
| `agendamento.js` | Carrega horários via API, valida domingo, submete agendamento |
| `admin.js` | Atualiza status de agendamentos, controla modais, carrega horários no admin |

### CSS

- Variáveis CSS com paleta dark (fundo `#111`) e acento dourado (`#d4a74a`)
- Grid e Flexbox para layout responsivo
- Breakpoints em **768px** e **480px**
- Componentes: navbar com backdrop blur, cards, galeria 4 colunas, tabelas, badges de status, modais, flash messages com animação `slideIn`

---

## Credenciais Padrão

Inseridas automaticamente no primeiro `_seed` ao iniciar a aplicação:

| Perfil | E-mail | Senha |
|--------|--------|-------|
| Administrador | `admin@barbershop.com` | `admin123` |
| Cliente | `cliente@teste.com` | `cliente123` |

> Altere as senhas padrão antes de usar em produção.

---

## Funcionalidades

### Cliente
- [x] Cadastro com foto de perfil
- [x] Login e logout
- [x] Visualizar serviços e barbeiros disponíveis
- [x] Agendar horário (web)
- [x] Agendar horário (Telegram, sem cadastro no site)
- [x] Visualizar e acompanhar agendamentos
- [x] Receber notificações de status via Telegram
- [x] Receber lembretes de agendamento via Telegram
- [x] Enviar mensagem pelo formulário de contato

### Administrador
- [x] Painel com visão geral de todos os agendamentos
- [x] Atualizar status de agendamento (pendente / confirmado / concluído / cancelado)
- [x] Criar agendamento manualmente
- [x] CRUD completo de Serviços
- [x] CRUD completo de Barbeiros (com foto)
- [x] Visualizar clientes cadastrados
- [x] Gerenciar mensagens de contato (marcar lido / excluir)
