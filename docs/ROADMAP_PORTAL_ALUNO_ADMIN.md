# Roteiro do portal do aluno e da área administrativa

Este documento registra uma proposta de sequência e de responsabilidades para as próximas etapas. A proposta deve orientar o desenvolvimento e ser revista com a academia antes de regras de produto mais específicas serem implementadas.

## Estado atual

- O portal do aluno tem login, ativação por convite e perfil inicial. O usuário já validou a sessão/login do aluno e confirmou que está funcionando; não repetir essa validação como próxima tarefa.
- O cadastro de aluno (`Student`) e a conta de acesso (`User`) são registros diferentes, ligados na ativação.
- O convite é gerado uma vez pelo administrador e usado pelo aluno para criar a senha e concluir o vínculo. O aluno não precisa criar outra conta antes.
- A validação do login está concluída. A ativação por convite é um fluxo distinto e só deve voltar à pauta se houver uma falha observada nele.
- Catálogo e jornadas de exercícios já foram implementados no banco e nas telas: musculação, calistenia e Pilates; 24 exercícios e duas jornadas de iniciante por modalidade. As seis jornadas iniciais estão em rascunho, para a equipe revisar antes de publicar e associar a um plano comercial.
- A matrícula comercial continua sendo o contrato e registra o valor. A jornada de treino é outro registro; o administrador conecta jornadas publicadas às opções de cada plano. A tela do aluno separa matrícula, jornada, exercícios e histórico. O financeiro permanece em sua própria área.

## Vocabulário para manter as telas claras

- **Plano de mensalidade:** modalidade e valor comercial já mantidos pela área administrativa (`plans`). O aluno pode consultar sua matrícula, mas não altera cobrança ou contrato.
- **Jornada ou programa de treino:** sequência de treinos, instruções e objetivos. Deve ter nome próprio no sistema para não ser confundida com o plano de mensalidade.
- **Convite de acesso:** código individual e temporário que o administrador gera para um cadastro existente. O aluno informa esse mesmo código uma única vez para ativar o acesso.

## Responsabilidades propostas

| Área | Responsabilidade |
| --- | --- |
| Administrador/equipe | Organizar cadastros, matrículas, cobrança, frequência e acompanhamento; criar jornadas de treino; publicar opções permitidas; atribuir uma jornada quando necessário. |
| Aluno | Ativar a própria conta pelo convite; consultar seus dados; escolher entre jornadas que a academia publicou para ele; registrar treinos concluídos e acompanhar seu progresso. |
| Perfil físico | O aluno pode informar peso, altura e outros dados que a academia decidir usar. Esses campos devem ser opcionais, ter finalidade explicada e ser visíveis apenas para o aluno e para a equipe autorizada. |

**Decisão de produto sugerida:** deixar o aluno escolher entre opções aprovadas e disponibilizadas pela academia, incluindo uma jornada de iniciante. O administrador continua podendo limitar as opções ou fazer a atribuição. A escolha do aluno não cria nem altera matrícula, mensalidade ou cobrança.

Peso, altura e outros dados físicos devem apoiar o acompanhamento e a conversa com a equipe. Não devem escolher ou prescrever exercícios automaticamente nesta etapa.

## Próxima sequência de desenvolvimento

1. **Organizar a área administrativa:** agrupar navegação e ações por tarefas — alunos e frequência; matrículas e financeiro; acompanhamento; jornadas de treino. Preservar os fluxos já existentes e evitar telas com ações de domínios diferentes misturadas.
2. **Criar jornadas de treino no administrador:** cadastrar exercícios e sequências; preparar uma jornada de iniciante; revisar e publicar as opções que cada aluno poderá escolher; permitir atribuição manual.
3. **Adicionar escolha e perfil do aluno:** mostrar somente jornadas disponíveis para aquele aluno; permitir escolher uma; coletar medidas físicas de modo opcional, com finalidade e acesso definidos.
4. **Exibir os treinos no portal:** instruções, séries, repetições, descanso e registro de conclusão, vinculados à jornada ativa.
5. **Adicionar acompanhamento:** histórico de frequência e progresso, orientações da equipe e, depois, agenda de visitas/aulas.

## Limites desta proposta

- A lista de medidas físicas e quem na equipe poderá vê-las precisam ser definidos antes da implementação.
- A academia precisa decidir se a escolha do aluno é livre entre todas as jornadas publicadas ou limitada por matrícula/modalidade.
- Agenda, lembretes e integrações externas ficam para uma etapa posterior.

## Próximas decisões após a implementação

1. A equipe deve revisar as instruções e definir séries, repetições, duração e descanso adequados a cada jornada antes de publicar.
2. Publicar as jornadas aprovadas e vinculá-las a cada plano comercial. Uma matrícula existente sem vínculo continua válida; a equipe deve decidir quais jornadas o plano atual oferece.
3. Alinhar o fluxo de cobrança automática e situação financeira com a futura etapa de pagamentos. Por enquanto, a emissão e o registro financeiro continuam manuais.
4. Definir os campos de peso/altura e regras de acesso antes de coletar medidas físicas no portal.
