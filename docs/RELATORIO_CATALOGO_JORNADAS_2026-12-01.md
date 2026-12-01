# Relatório — catálogo, jornadas e matrícula do aluno

**Data:** 01/12/2026  
**Estado:** implementação salva no workspace; pronta para validação manual posterior.

## O que foi implementado

- Catálogo persistido para musculação, calistenia e Pilates, com 8 exercícios de exemplo por modalidade.
- Seis jornadas iniciais, duas por modalidade, organizadas em dois treinos cada. Foram criadas como rascunho para que a equipe revise instruções, séries, repetições, duração e descanso antes de publicar.
- Associação entre planos comerciais e jornadas publicadas. O plano comercial continua responsável pelo preço e a matrícula continua registrando o valor contratado; a jornada de treino é uma entidade separada.
- Na administração, páginas distintas para planos, matrículas, catálogo/jornadas e financeiro, com histórico dos treinos na matrícula do aluno.
- No portal, exibição separada das informações da matrícula, da jornada ativa, dos exercícios e do histórico. O aluno só escolhe jornadas publicadas que estejam liberadas pelo plano.
- Registro de treino concluído e emissão/consulta de mensalidade na área financeira.

## Banco e preservação de dados

- Migração aplicada: `20261201_01`.
- Resultado após a migração: 3 modalidades, 24 exercícios, 6 jornadas e 12 dias de treino; as seis jornadas estão em rascunho.
- Dados existentes preservados: 1 aluno, 1 plano, 1 matrícula e 2 usuários.
- O plano existente continua sem modalidade definida (`modality_code = NULL`) e a matrícula existente não recebeu uma jornada automaticamente. Isso evita escolher uma modalidade sem confirmação da academia.
- Antes da migração foi criado o backup `academia-pre-training-20261201.db` dentro do volume Docker persistente `sistemadeacademia_sqlite_data`. Durante a primeira tentativa, SQLite rejeitou a alteração da chave estrangeira; o banco foi restaurado desse backup e a migração corrigida foi aplicada. A tentativa também foi copiada para `academia-after-failed-training.db` no mesmo volume.
- Não foram criados preços nem planos comerciais novos. O valor deve ser definido pela academia antes de criar planos comerciais adicionais.

## Compilação e estado do ambiente

- `docker compose up --build -d` concluiu e os serviços backend, frontend, Redis, worker e scheduler ficaram ativos; o backend reportou estado saudável.
- O Vite compilou a interface com sucesso: 46 módulos transformados.
- A API registrou 14 rotas de treinamento, incluindo `/student/training` e `/admin/training/enrollments`.
- Não foram executados testes automatizados.
- A validação do login do aluno já havia sido confirmada pelo usuário anteriormente; este trabalho não alterou essa validação.

## Roteiro de validação manual para retomar depois

1. Entrar na área administrativa usando o acesso já validado.
2. Abrir **Exercícios e jornadas**, revisar os seis rascunhos e definir a prescrição adequada com a equipe antes de publicar.
3. Publicar as jornadas aprovadas e associar pelo menos duas opções da mesma modalidade ao plano comercial correto, escolhendo uma recomendada se fizer sentido.
4. Se necessário, criar planos comerciais com preços definidos pela academia. Não atribuir o plano atual a uma modalidade sem confirmar qual ele representa.
5. Em **Matrículas**, criar uma matrícula selecionando plano e, opcionalmente, jornada. A matrícula atual permanece sem vínculo até a decisão da academia.
6. Entrar no portal do aluno já validado, conferir matrícula, opções de jornada, exercícios e registrar um treino de demonstração.
7. Conferir no administrador o histórico do treino e, separadamente, emitir/consultar a mensalidade da competência escolhida.

## Arquivos principais

- Backend: `backend/app/modules/training/` e `backend/migrations/versions/20261201_01_training_library.py`.
- Administração: `frontend/src/components/TrainingAdminPanel.jsx` e `frontend/src/components/Management.jsx`.
- Portal do aluno: `frontend/src/components/StudentPortal.jsx`.
- Plano de continuação: `docs/ROADMAP_PORTAL_ALUNO_ADMIN.md`.

## Referências usadas para exemplos de movimentos

- [NHS — exercícios de força](https://www.nhs.uk/live-well/exercise/strength-exercises/)
- [NHS — Pilates para iniciantes](https://www.nhs.uk/live-well/exercise/pilates-and-yoga/pilates-for-beginners/)
- [Diretrizes de atividade física dos EUA — exemplos com peso corporal](https://odphp.health.gov/sites/default/files/2019-09/Physical_Activity_Guidelines_2nd_edition.pdf)
- [ACSM — recomendações de treinamento resistido](https://acsm.org/resistance-training-guidelines-update-2026/)

Os links dão exemplos gerais; a academia deve revisar e adaptar as prescrições ao aluno antes de disponibilizar cada jornada.
