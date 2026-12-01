# HelpDesk TI · Microsserviços

**[Vídeo de demonstração no YouTube](https://youtu.be/4JqLZ-dkPQs)**

Trabalho individual de Arquitetura de Software. A aplicação usa a [base do Prof. Filipe Cavalcante](https://github.com/prof-filipecavalcante/helpdesk-ti).

## Arquitetura

```mermaid
flowchart LR
    Tela["Navegador"] -->|"HTTP :8000"| Gateway["API Gateway"]
    Gateway -->|"auth / usuarios"| Usuarios["Usuários"]
    Gateway -->|"ativos"| Inventario["Inventário"]
    Gateway -->|"chamados / notificacoes"| Chamados["Chamados"]
    Chamados -->|"HTTP · valida a conta e o técnico"| Usuarios
    Inventario -->|"HTTP · valida a conta"| Usuarios
    Chamados -->|"HTTP · valida o equipamento"| Inventario
    Usuarios --> BU[("usuarios.db")]
    Inventario --> BI[("inventario.db")]
    Chamados --> BC[("chamados.db")]
```

| Serviço | Responsabilidade |
| --- | --- |
| Usuários | Login, emissão de JWT e cadastro de usuários. |
| Inventário | Cadastro e consulta de equipamentos. |
| Chamados | Abertura, atribuição, SLA, status, comentários, painel e avisos de cada usuário. |
| Gateway | Entrega a tela e encaminha as requisições. É o único contêiner com porta publicada. |

## Como rodar

Com Docker Desktop ou Docker Engine com Compose e Python 3, rode na raiz do repositório:

```bash
python3 configurar.py
docker compose up --build
```

O primeiro comando gera o `.env` local com um segredo aleatório. É feito uma vez. Para liberar o terminal para outros comandos, acrescente `-d --wait` ao comando do Compose.

- Tela em [localhost:8000](http://localhost:8000/).
- Swagger em [localhost:8000/docs](http://localhost:8000/docs). Escolha a API no seletor.
- Estado dos serviços em [localhost:8000/saude](http://localhost:8000/saude).

| Conta de exemplo | Perfil |
| --- | --- |
| `carla@empresa.com` | Técnica |
| `ana@empresa.com` | Solicitante |
| `bruno@empresa.com` | Solicitante |
| `admin@empresa.com` | Administrador |

Senha de exemplo `Helpdesk2026`. A configuração `DADOS_EXEMPLO=0` desliga a carga inicial. Cada serviço pode iniciar sozinho com `docker compose up --build <serviço>`. Os nomes são `usuarios`, `inventario` e `chamados`.

## Decisões

- Mantive FastAPI e SQLite. Cada serviço tem seu próprio processo, arquivo de banco e volume do Docker. Em Chamados, referência a equipamento, técnico e autor é um ID. A chave estrangeira de comentário para chamado continua dentro do mesmo banco.
- Chamados consulta Inventário quando um equipamento é informado e Usuários para confirmar o perfil de quem será atribuído. As consultas repassam o cabeçalho `Authorization` e têm timeout de dois segundos. Indisponibilidade retorna `503` antes de gravar a operação que depende daquele serviço.
- Usuários assina o JWT. Inventário e Chamados validam localmente a assinatura e a validade do token e consultam `/auth/eu` no serviço de Usuários para confirmar a conta ativa e seu perfil atual. Isso preserva a revogação de acesso e torna Usuários uma dependência das rotas autenticadas.
- Os avisos continuam no banco de Chamados. A mudança do chamado e o aviso são gravados na mesma transação.
- Cada serviço testa o próprio banco na rota `/saude`. O gateway consulta os três e mostra o resultado por serviço. Se um deles cair, a rota de saúde retorna `503` com estado `degradado`, enquanto as rotas sem aquela dependência continuam atendendo.

## Testes

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q
```

A suíte usa bancos separados em memória. Ela cobre o fluxo original, as permissões, a validação de token em cada serviço e a falha de Inventário e Usuários. O GitHub Actions executa a suíte e a auditoria de dependências.

Para conferir a falha no Docker:

```bash
docker compose stop inventario
curl -i http://localhost:8000/saude
docker compose start inventario
```

Com Inventário parado, a listagem de chamados continua disponível. A abertura de um chamado que inclui equipamento recebe `503`.
