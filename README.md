# Academia/Pilates

Sistema administrativo para academias e estúdios de Pilates, com cadastros, matrículas, mensalidades, presença e acompanhamento de ausência. Construído como monólito modular com **FastAPI, SQLAlchemy, SQLite, Alembic, Redis, Celery e React com Vite em JavaScript**.

Este README apresenta o projeto para o GitHub. O [README_VALIDACAO.md](README_VALIDACAO.md) explica o uso passo a passo, os comandos de terminal e os roteiros de validação por etapa.

## Estado da revisão — 23/11/2026

O sistema tem os módulos administrativos implementados e pode seguir para testes locais em ambiente isolado, mas **a versão atual ainda não está totalmente validada para uso real**. Há também código e testes de aulas experimentais. Pix e envio de mensagens continuam simulados.

Nesta revisão, os **27 testes JavaScript** e o **build da interface** passaram. No backend, a execução local apresentou **290 testes aprovados, 3 falhas de CORS e 2 testes de integração não selecionados**. O `.env` local permite a porta 5174, enquanto esses testes esperam 5173. Com `CORS_ORIGINS` definido apenas no processo de teste para a origem esperada, os **4 casos de CORS reexecutados passaram**. A suíte completa não foi repetida com essa configuração. Ruff e formatação de `app` e `tests` passaram.

Na consulta ao Docker, nenhum ambiente da academia estava em execução. Testes de navegador, integração com serviços reais e estado das migrações do banco principal **não foram revalidados nesta rodada**. Nenhum código funcional, configuração persistente ou banco principal foi alterado. Resultados antigos abaixo são históricos, não uma certificação da versão atual.

Próximos passos: isolar a configuração dos testes do `.env` local; executar integração e navegador no ambiente descartável; validar manualmente os fluxos antes de liberar uso real. Consulte os comandos e as pendências no [guia de validação](README_VALIDACAO.md#revisão-de-prontidão--23112026).

## Módulos implementados

| Módulo | Comportamento |
| --- | --- |
| Autenticação | Login administrativo, JWT em memória, expiração, permissões e logout com revogação no Redis |
| Alunos e planos | Cadastros administrativos, desativação e histórico |
| Matrículas | Vigência, preço contratado, vencimento e cancelamento |
| Mensalidades | Geração por competência, baixa manual integral, cancelamento e histórico transacional |
| Pix simulado | Cobrança de teste, webhook autenticado, validação e proteção contra quitação duplicada |
| Lembretes financeiros | Identificação de vencidas, envio exclusivamente simulado, retries e acompanhamento |
| Frequência | Uma presença diária por aluno, histórico individual, última visita e suspensão/retomada com motivo |
| Ausência | Detecção de alunos elegíveis após 240 horas completas sem presença |
| Acompanhamento | Fila com pendente, em acompanhamento, resolvido e encerrado; responsável, observações e histórico |
| Acesso do aluno | Convite individual para cadastro existente, login JWT, vínculo validado por requisição e perfil inicial protegido |

Pix e mensagens externas ainda não usam provedores reais. A área do aluno começou com convite, login e perfil inicial; treinos, frequência pessoal e outras funções ainda estão planejados. Presença por aula e emissão automática de novas mensalidades também não estão disponíveis.

## Área do aluno: etapa inicial

A primeira etapa do portal está implementada no código e ainda precisa de validação. O administrador pode gerar um convite individual para um cadastro de aluno ativo que já tenha e-mail e ainda não possua acesso. O aluno usa o convite de uso único, válido por 24 horas, para criar a própria senha. O fluxo vincula a conta ao cadastro existente e não cria alunos duplicados.

O login usa o JWT já adotado pelo sistema. Em cada requisição, o backend valida a sessão e deriva o cadastro do aluno a partir do usuário autenticado; o perfil inicial expõe somente os dados daquele vínculo. As regras e rotas do portal ficam organizadas em arquivos próprios dentro do módulo `students`. A tela inicial já apresenta nome, e-mail e situação, preparada para receber os próximos recursos.

As regressões existentes de autenticação/cadastros e frontend passaram; o build também passou. O fluxo completo de convite e ativação ainda precisa de validação funcional específica. Treinos, progresso, orientação, visitas, dados de matrícula e tour guiado permanecem planejados.

## Próximas etapas do portal e da área administrativa

A sessão/login do aluno já foi validada pelo usuário. A próxima sequência proposta é organizar as tarefas administrativas e criar jornadas de treino no administrador antes de permitir que o aluno escolha opções aprovadas pela academia. O plano de mensalidade continua separado da jornada de treino. O roteiro, as responsabilidades e as decisões ainda pendentes estão em [docs/ROADMAP_PORTAL_ALUNO_ADMIN.md](docs/ROADMAP_PORTAL_ALUNO_ADMIN.md).
## Regras de frequência e ausência

O check-in usa o horário do servidor e a data de **America/Fortaleza**. Exige aluno ativo e matrícula pertencente ao aluno, vigente, ativa e sem suspensão. Repetições no mesmo dia conservam uma única presença; chaves de idempotência ficam persistidas. Não há lançamento retroativo ou exclusão de presença pela API.

A suspensão afeta a disponibilidade para frequência, preservando as regras de cobrança existentes. Seu início, retomada, responsável e motivo ficam registrados.

A ausência considera **240 horas transcorridas**, a partir da última presença ou do início da elegibilidade, respeitando a carência inicial da ativação. Alunos sem check-in também são considerados. Se todas as matrículas ficarem indisponíveis, a contagem reinicia após a retomada; uma matrícula disponível mantém a elegibilidade.

Cada episódio gera no máximo um acompanhamento. Um novo check-in resolve o caso aberto na mesma transação da presença. Casos finalizados ficam no histórico e não são recriados durante o mesmo episódio. Perda de elegibilidade é reconciliada na próxima varredura.

## Arquitetura

```text
backend/
  app/
    core/                 # configuração, sessões, segurança, Redis e Celery
    models/               # Base e convenções SQLAlchemy
    modules/
      auth/ users/ health/
      students/ plans/ enrollments/
      billing/ payments/ webhooks/
      attendance/         # check-in, histórico e última visita
      absence/            # detecção e acompanhamento administrativo
      audit/              # eventos transacionais
  migrations/             # revisões Alembic
  tests/                  # regras, concorrência, migrações e integração
frontend/
  src/api/                # transporte autenticado e utilitários
  src/auth/               # sessão em memória
  src/components/         # login e painéis administrativos
  e2e/                    # testes Chromium com API real
docs/                     # contratos, relatórios e evidências
scripts/                  # preparação de ambiente e verificações
```

Routers validam HTTP e permissões; services coordenam regras e transações; repositories concentram consultas; models representam a persistência. Auditoria e alteração de negócio são confirmadas juntas. SQLite usa chaves estrangeiras e `BEGIN IMMEDIATE` nas escritas.

O banco usado neste projeto é **SQLite**. A compatibilidade anterior com PostgreSQL foi preservada, mas não é necessária para validar estas etapas. O Compose original ainda inicia seu serviço PostgreSQL auxiliar; a aplicação usa o banco definido por `DATABASE_URL`.

## Execução local com Docker

Requisitos: Docker Desktop com contêineres Linux, Docker Compose e Node.js compatível com o projeto. Na raiz:

```powershell
node scripts/setup-env.mjs --sqlite
docker compose -p sistemadeacademia up --build -d
docker compose -p sistemadeacademia ps -a
```

O script prepara o `.env`, gera segredos ausentes e preserva os existentes. O Compose aplica as migrações antes de iniciar a API. **Em uma instalação com dados, revise as migrações e faça backup antes de atualizar.** A autorização desta entrega não incluiu atualizar o banco principal com as novas etapas de frequência.

| Endereço | Finalidade |
| --- | --- |
| http://localhost:5174/ | Portal do aluno e entrada principal |
| http://localhost:5174/adm | Painel administrativo para demonstração |
| http://localhost:8002/docs | Contratos da API em desenvolvimento |
| http://localhost:8002/health | Prontidão de banco e Redis |
| http://localhost:8002/health/live | Processo da API |

Após as migrações, crie o administrador inicial em terminal interativo:

```powershell
docker compose -p sistemadeacademia run --rm --no-deps backend python -m app.modules.users.cli --name "Seu nome" --email "seu.email@exemplo.com"
```

A senha é solicitada duas vezes, sem exibição, com 12 a 128 caracteres. Não há credencial padrão nem cadastro público. A CLI recusa criar outro administrador inicial se já existir um.

## Configuração

Variáveis documentadas em [.env.example](.env.example):

| Variável | Uso |
| --- | --- |
| `DATABASE_URL` | Para SQLite local: `sqlite+pysqlite:///./data/academia.db` |
| `JWT_SECRET_KEY` | Assinatura de autenticação; segredo aleatório de pelo menos 32 caracteres |
| `REDIS_PASSWORD` | Autenticação da infraestrutura Redis |
| `VITE_API_URL` | `/api`; proxy do frontend para a API |
| `PIX_SIMULATOR_ENABLED` | Simulador de teste; desativado por padrão e bloqueado em produção |
| `FINANCIAL_AUTOMATION_ENABLED` | Lembretes financeiros simulados; desativado por padrão |
| `ABSENCE_TRACKING_ENABLED` | Detecção de ausência; desativada por padrão |
| `ABSENCE_BATCH_SIZE` | Alunos por lote; padrão 50, intervalo 1–200 |

Nunca versione `.env`, credenciais, backups ou bancos. O frontend recebe somente configuração pública; segredos não devem usar o prefixo `VITE_`.

## Tarefas e recuperação

O Beat identifica mensalidades vencidas a cada cinco minutos, publica lembretes a cada minuto e verifica ausência a cada cinco minutos. Cada funcionalidade respeita sua flag de ativação. Mantenha uma instância do scheduler.

Redis transporta tarefas; o SQLite guarda intenções, detecções, progresso, tentativas e histórico. A varredura de ausência usa cursor e reserva temporária, revalida cada aluno e confirma seu progresso junto da detecção. Falhas transitórias têm até três retries por execução, com esperas de 60/300/900 segundos. Execuções periódicas posteriores permitem nova recuperação; indisponibilidade pode atrasar a identificação.

A fila administrativa é persistida no banco. Os resultados temporários do Celery e o ping do Redis não comprovam conclusão de uma operação de negócio.

## Principais endpoints

Rotas `/admin/*` exigem usuário ativo com perfil administrador.

| Método | Caminho | Finalidade |
| --- | --- | --- |
| POST | `/auth/login` | Entrar |
| POST | `/auth/logout` | Revogar a sessão |
| POST | `/admin/students/{id}/access-invitation` | Gerar convite de ativação de uso único para um cadastro existente |
| POST | `/student-access/activate` | Ativar o acesso e definir a senha escolhida pelo aluno |
| GET | `/student/me` | Perfil do aluno autenticado, vinculado no servidor à própria conta |
| GET/POST | `/admin/students`, `/admin/plans`, `/admin/enrollments` | Cadastros e contratos |
| POST | `/admin/attendance/check-ins` | Presença idempotente |
| GET | `/admin/attendance/students/{id}` | Última visita e total |
| GET | `/admin/attendance/students/{id}/check-ins` | Histórico paginado |
| POST | `/admin/enrollments/{id}/suspend` | Suspender frequência |
| POST | `/admin/enrollments/{id}/suspensions/{period_id}/resume` | Retomar um período específico |
| GET | `/admin/absence/detections` | Fila e histórico de casos, com filtro e paginação |
| POST | `/admin/absence/detections/{id}/status` | Alterar estado com observação e versão esperada |
| GET | `/admin/absence/status`, `/admin/absence/runs` | Estado e execuções da detecção |
| POST | `/admin/absence/scan` | Verificação administrativa, respeitando reserva e backoff |
| GET | `/admin/history` | Eventos de auditoria |
| GET/POST/PUT | `/admin/training/*` | Catálogo, jornadas, vínculo com planos e acompanhamento administrativo |
| GET | `/student/training` | Matrículas ativas, jornada e exercícios liberados para o aluno |
| POST | `/student/enrollments/{id}/training` | Escolher uma jornada liberada no plano |
| POST | `/student/enrollments/{id}/training-days/{day_id}/complete` | Registrar treino concluído |

Os schemas completos ficam no OpenAPI da aplicação. O transporte usa respostas de erro padronizadas e impede cache das rotas administrativas.

## Desenvolvimento e testes

O [guia de validação](README_VALIDACAO.md) contém os comandos de ambiente virtual, instalação do Alembic, desenvolvimento sem contêineres e testes descartáveis das três etapas.

No frontend:

```powershell
Set-Location frontend
npm ci
npm test
npm run build
```

Os testes backend usam arquivos SQLite temporários; o ambiente de navegador possui rede e volume próprios, sem portas públicas e sem os volumes principais. As verificações incluem autenticação, integridade, transações, concorrência, idempotência, datas, migrações e fluxos administrativos reais.

Validação registrada em **12/11/2026**: **271 testes de backend** (269 de regressão e 2 de infraestrutura), **24 JavaScript** e **14 Chromium** passaram. Build, Ruff, formatação, ensaio de migrações e detecção pelo Beat/worker reais passaram. Consulte o [relatório de fechamento](docs/RELATORIO_FREQUENCIA_ETAPA_3.md) para evidências e limitações.

## Documentação e limites

- [Guia de uso e validação](README_VALIDACAO.md)
- [Autenticação](docs/AUTENTICACAO.md)
- [Matrículas e mensalidades](docs/MATRICULAS_MENSALIDADES.md)
- [Pix de teste](docs/PIX_SIMULADO.md)
- [Automações financeiras](docs/AUTOMACAO_FINANCEIRA.md)
- [Relatório do catálogo e jornadas de treino — 01/12/2026](docs/RELATORIO_CATALOGO_JORNADAS_2026-12-01.md)
- [Relatório de frequência — etapa 1](docs/RELATORIO_FREQUENCIA_ETAPA_1.md)
- [Relatório de ausência — etapa 2](docs/RELATORIO_FREQUENCIA_ETAPA_2.md)
- [Acompanhamento e fechamento — etapa 3](docs/RELATORIO_FREQUENCIA_ETAPA_3.md)

O Compose é destinado a desenvolvimento local e usa Vite para servir o frontend. Publicação na internet, TLS, backup recorrente, retenção e monitoramento de produção exigem preparação própria. SQLite aceita um escritor por vez; os testes locais não definem capacidade máxima. Histórico protegido pela API e por transações não é inviolável contra acesso SQL privilegiado.

## Registro do dia — 30/11/2026

- Foi definida a arquitetura inicial da área do aluno: treinos do dia com instruções, progresso e frequência, orientação antes do treino, informações de matrícula, perfil e um tour inicial pelo aplicativo. Esses recursos serão desenvolvidos por etapas.
- A área do aluno já tem uma etapa inicial de acesso com JWT, perfil protegido e vínculo com o cadastro existente. O módulo administrativo de usuários é `backend/app/modules/users/` (modelo `User`, tabela `users`); a autenticação está em `backend/app/modules/auth/`.
- A inspeção inicial confundiu o volume de prévia `academia-preview_preview_data` com o banco ativo. A conferência posterior no volume usado pelo Compose identificou 1 aluno, 1 plano, 1 matrícula e 2 usuários; esses registros foram preservados. Nenhuma conta foi transferida e senhas continuam protegidas por hash.
- Após concluir as funcionalidades, revisar a estrutura do projeto, remover ou reorganizar itens usados apenas para validação e atualizar a documentação conforme a estrutura final.

## Registro do dia — 01/12/2026

- O banco recebeu o catálogo de três modalidades (musculação, calistenia e Pilates), 24 exercícios e seis jornadas de iniciante, duas por modalidade, organizadas em dois dias cada. Os exercícios e jornadas são conteúdo inicial para revisão da equipe; as seis jornadas começam como rascunho e não são oferecidas aos alunos até publicação.
- Planos comerciais continuam separados das jornadas: o preço é definido pela academia; uma matrícula preserva o valor contratado e pode receber uma jornada ou opções de jornada publicadas no plano. Esta estrutura deixa o caminho livre para ampliar cobranças e meios de pagamento.
- O administrador tem áreas separadas para planos comerciais, matrículas, catálogo/jornadas e financeiro. O aluno vê cada matrícula, a jornada ativa e os exercícios em blocos separados, e registra a conclusão dos treinos. A equipe consulta o histórico na matrícula.
- A migração `20261201_01` foi aplicada depois de uma cópia de segurança SQLite no volume persistente (`academia-pre-training-20261201.db`). O banco ficou na revisão `20261201_01`; contagens atuais de aluno/plano/matrícula/usuários: 1/1/1/2.
- Referências para os exemplos de movimentos: [ACSM — recomendações de treinamento resistido](https://acsm.org/resistance-training-guidelines-update-2026/), [guia de atividade física dos EUA — movimentos com peso corporal](https://odphp.health.gov/sites/default/files/2019-09/Physical_Activity_Guidelines_2nd_edition.pdf), [NHS — Pilates para iniciantes](https://www.nhs.uk/live-well/exercise/pilates-and-yoga/pilates-for-beginners/) e [NHS — exercícios de força](https://www.nhs.uk/live-well/exercise/strength-exercises/). As referências informam exemplos gerais; a prescrição e adaptação cabem à equipe da academia.

## Registro de análise — 04/12/2026

- A avaliação visual do portal do aluno está positiva. O usuário relata que matrículas e outras funcionalidades parecem funcionar, mas ainda não realizou testes suficientes para considerar os fluxos validados. Não anunciar o sistema como pronto ou como desenvolvimento finalizado antes de testar as funcionalidades pendentes.
- **Prioridade urgente — renovação da sessão:** quando o access token expira e a sessão é renovada, a interface mostra a tela de login por cerca de um segundo. Corrigir essa transição para manter o aluno na área autenticada sem o flash indevido de login.
- **Organização do portal:** reunir e hierarquizar melhor as informações que o aluno precisa em uma página, incluindo matrícula, frequência, mensagens da equipe, objetivos e progresso. A tela atual ainda não está organizada como desejado.
- **Treino do dia:** mostrar claramente os exercícios previstos para o dia, com séries e repetições do aluno.
- **Jornadas e iniciantes:** melhorar a criação e a visualização das jornadas. Considerar uma pesquisa ou etapa guiada para iniciantes, apresentando opções de jornada antes da escolha. Antes de ampliar essa parte, discutir com o usuário as regras de negócio que possam afetar matrículas e a relação entre matrícula e jornada.
- **Dependências e validação:** esclarecer primeiro o envio/registro do pagamento e a emissão financeira. Testar também as demais funcionalidades ainda não verificadas antes de declarar o sistema pronto.
- **Próxima frente prevista:** avançar em breve para o financeiro, a emissão e as funcionalidades administrativas dessa área.
- Este registro contém análise e prioridades de produto; não representa implementação nem validação técnica dessas melhorias.
