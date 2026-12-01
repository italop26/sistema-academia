"""Exercise catalog, training journeys and enrollment options."""

from uuid import NAMESPACE_URL, uuid5

import sqlalchemy as sa
from alembic import op

revision = "20261201_01"
down_revision = "20261130_01"
branch_labels = None
depends_on = None


def _id(value: str) -> str:
    return str(uuid5(NAMESPACE_URL, f"academia-training:{value}"))


def upgrade():
    op.create_table(
        "training_modalities",
        sa.Column("code", sa.String(24), primary_key=True),
        sa.Column("name", sa.String(80), nullable=False, unique=True),
        sa.Column("description", sa.Text(), nullable=False),
    )
    op.create_table(
        "exercises",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("modality_code", sa.String(24), sa.ForeignKey("training_modalities.code", ondelete="RESTRICT"), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("category", sa.String(80), nullable=False),
        sa.Column("instructions", sa.Text(), nullable=False),
        sa.Column("equipment", sa.String(160)),
        sa.Column("difficulty", sa.String(20), nullable=False, server_default="iniciante"),
        sa.Column("source_url", sa.String(500)),
        sa.Column("status", sa.String(12), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("modality_code", "name", name="uq_exercises_modality_name"),
        sa.CheckConstraint("status IN ('active', 'archived')", name="ck_exercises_status"),
    )
    op.create_index("ix_exercises_modality_status_name", "exercises", ["modality_code", "status", "name"])
    op.create_table(
        "training_programs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("modality_code", sa.String(24), sa.ForeignKey("training_modalities.code", ondelete="RESTRICT"), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("objective", sa.Text(), nullable=False),
        sa.Column("level", sa.String(24), nullable=False, server_default="iniciante"),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("status", sa.String(12), nullable=False, server_default="draft"),
        sa.Column("created_by", sa.String(36), sa.ForeignKey("users.id", ondelete="RESTRICT")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("modality_code", "name", "version", name="uq_program_modality_name_version"),
        sa.CheckConstraint("status IN ('draft', 'published', 'archived')", name="ck_training_programs_status"),
        sa.CheckConstraint("version >= 1", name="ck_training_programs_version"),
    )
    op.create_index("ix_training_programs_modality_status", "training_programs", ["modality_code", "status"])
    op.create_table(
        "training_days",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("program_id", sa.String(36), sa.ForeignKey("training_programs.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("description", sa.Text()),
        sa.UniqueConstraint("program_id", "position", name="uq_training_days_position"),
    )
    op.create_index("ix_training_days_program_id", "training_days", ["program_id"])
    op.create_table(
        "training_day_exercises",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("day_id", sa.String(36), sa.ForeignKey("training_days.id", ondelete="CASCADE"), nullable=False),
        sa.Column("exercise_id", sa.String(36), sa.ForeignKey("exercises.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("sets", sa.Integer()),
        sa.Column("repetitions", sa.String(32)),
        sa.Column("duration_seconds", sa.Integer()),
        sa.Column("rest_seconds", sa.Integer()),
        sa.Column("coach_notes", sa.Text()),
        sa.UniqueConstraint("day_id", "position", name="uq_day_exercises_position"),
        sa.CheckConstraint("sets IS NULL OR sets BETWEEN 1 AND 20", name="ck_training_day_exercises_sets_range"),
        sa.CheckConstraint("duration_seconds IS NULL OR duration_seconds BETWEEN 1 AND 7200", name="ck_training_day_exercises_duration_range"),
        sa.CheckConstraint("rest_seconds IS NULL OR rest_seconds BETWEEN 0 AND 3600", name="ck_training_day_exercises_rest_range"),
    )
    op.create_index("ix_training_day_exercises_day_id", "training_day_exercises", ["day_id"])
    op.create_index("ix_training_day_exercises_exercise_id", "training_day_exercises", ["exercise_id"])
    op.create_table(
        "plan_training_options",
        sa.Column("plan_id", sa.String(36), sa.ForeignKey("plans.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("program_id", sa.String(36), sa.ForeignKey("training_programs.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("is_recommended", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.CheckConstraint("is_recommended IN (false, true)", name="ck_plan_training_options_recommended_boolean"),
    )
    op.create_table(
        "enrollment_program_assignments",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("enrollment_id", sa.String(36), sa.ForeignKey("enrollments.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("program_id", sa.String(36), sa.ForeignKey("training_programs.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("assigned_by", sa.String(36), sa.ForeignKey("users.id", ondelete="RESTRICT")),
        sa.Column("source", sa.String(12), nullable=False),
        sa.Column("status", sa.String(8), nullable=False, server_default="active"),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("status IN ('active', 'ended')", name="ck_enrollment_program_assignments_status"),
        sa.CheckConstraint("source IN ('admin', 'student', 'recommended')", name="ck_enrollment_program_assignments_source"),
        sa.CheckConstraint("ends_at IS NULL OR ends_at >= starts_at", name="ck_enrollment_program_assignments_time_order"),
    )
    op.create_index("ix_enrollment_program_assignments_enrollment_id", "enrollment_program_assignments", ["enrollment_id"])
    op.create_index(
        "uq_enrollment_program_active",
        "enrollment_program_assignments",
        ["enrollment_id"],
        unique=True,
        sqlite_where=sa.text("status = 'active'"),
        postgresql_where=sa.text("status = 'active'"),
    )
    op.create_table(
        "workout_sessions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("assignment_id", sa.String(36), sa.ForeignKey("enrollment_program_assignments.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("day_id", sa.String(36), sa.ForeignKey("training_days.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("status", sa.String(12), nullable=False, server_default="completed"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status = 'completed'", name="ck_workout_sessions_status"),
    )
    op.create_index("ix_workout_sessions_assignment_completed", "workout_sessions", ["assignment_id", "completed_at"])

    with op.batch_alter_table("plans") as batch:
        batch.add_column(
            sa.Column(
                "modality_code",
                sa.String(24),
                sa.ForeignKey("training_modalities.code", ondelete="RESTRICT"),
                nullable=True,
            )
        )

    bind = op.get_bind()
    modalities = sa.table(
        "training_modalities",
        sa.column("code", sa.String),
        sa.column("name", sa.String),
        sa.column("description", sa.Text),
    )
    bind.execute(
        modalities.insert(),
        [
            {"code": "musculacao", "name": "Musculação", "description": "Treino de resistência com máquinas, pesos livres ou acessórios. As cargas e progressões são definidas pela equipe."},
            {"code": "calistenia", "name": "Calistenia", "description": "Exercícios de força com o peso corporal e progressões de movimento."},
            {"code": "pilates", "name": "Pilates", "description": "Práticas de solo e aparelhos com atenção à respiração, controle, postura e movimento."},
        ],
    )

    source_strength = "https://www.nhs.uk/live-well/exercise/strength-exercises/"
    source_bodyweight = "https://odphp.health.gov/sites/default/files/2019-09/Physical_Activity_Guidelines_2nd_edition.pdf"
    source_pilates = "https://www.nhs.uk/live-well/exercise/pilates-and-yoga/pilates-for-beginners/"
    source_bridge = "https://www.fhft.nhs.uk/patients-and-visitors/patient-information-library/pelvic-health-core-and-diastasis-recti-abdominis-exercises/"
    exercises = [
        ("musculacao", "Agachamento assistido", "Pernas", "Fique em pé com apoio estável por perto. Leve o quadril para trás e flexione os joelhos em uma amplitude confortável; retorne devagar.", "Banco ou apoio firme", source_strength),
        ("musculacao", "Leg press", "Pernas", "Ajuste o equipamento com orientação da equipe. Empurre a plataforma sem travar os joelhos e retorne com controle, respeitando a amplitude confortável.", "Máquina de leg press", source_strength),
        ("musculacao", "Chest press na máquina", "Peito e braços", "Ajuste o assento para as alças ficarem na altura do peito. Empurre à frente sem travar os cotovelos e retorne devagar.", "Máquina de chest press", source_strength),
        ("musculacao", "Remada sentada", "Costas e braços", "Sente-se com o tronco confortável. Puxe a alça em direção ao corpo sem balançar e retorne controladamente.", "Máquina ou cabo", source_strength),
        ("musculacao", "Puxada na frente", "Costas e braços", "Com a equipe ajustando o equipamento, puxe a barra em direção à parte superior do peito e retorne sem soltar o controle.", "Polia alta", source_strength),
        ("musculacao", "Elevação de panturrilha", "Pernas", "Com apoio estável, eleve os calcanhares devagar e desça com controle. Use a amplitude confortável.", "Apoio firme ou máquina", source_strength),
        ("musculacao", "Extensão de quadril em pé", "Quadril", "Em pé e com apoio, leve uma perna para trás sem inclinar o tronco. Volte lentamente e troque o lado.", "Apoio firme", "https://www.uclh.nhs.uk/patients-and-visitors/patient-information-pages/home-exercises-improve-strength-and-balance-following-hospital-admission"),
        ("musculacao", "Ponte de glúteos", "Quadril", "Deite de costas com joelhos flexionados. Eleve o quadril sem arquear excessivamente as costas e retorne devagar.", "Colchonete", source_bridge),
        ("calistenia", "Flexão inclinada", "Peito e braços", "Apoie as mãos em uma superfície firme elevada. Mantenha o corpo alinhado, aproxime o peito do apoio e empurre para voltar.", "Parede ou apoio firme", source_bodyweight),
        ("calistenia", "Agachamento livre", "Pernas", "Com os pés apoiados, leve o quadril para trás e flexione os joelhos em amplitude confortável. Retorne com controle.", None, source_strength),
        ("calistenia", "Prancha com apoio", "Tronco", "Apoie antebraços ou mãos em superfície firme. Mantenha o corpo alinhado e respire sem prender o ar; encerre quando perder o controle da postura.", "Parede, banco ou colchonete", source_bodyweight),
        ("calistenia", "Barra fixa assistida", "Costas e braços", "Use máquina assistida ou elástico adequado. Puxe o corpo com controle até a amplitude orientada pela equipe e desça devagar.", "Barra e assistência", source_bodyweight),
        ("calistenia", "Avanço estático", "Pernas", "Em posição alternada, flexione os joelhos em amplitude confortável e retorne. Use apoio se necessário e repita do outro lado.", "Apoio opcional", "https://www.plymouthhospitals.nhs.uk/display-pil/back-rehabilitation-programme-3972"),
        ("calistenia", "Elevação de panturrilha", "Pernas", "Com apoio estável por perto, eleve os calcanhares devagar e retorne com controle.", "Apoio firme", source_strength),
        ("calistenia", "Ponte de glúteos", "Quadril", "Deite de costas com joelhos flexionados. Eleve o quadril sem perder o controle do tronco e retorne devagar.", "Colchonete", source_bridge),
        ("calistenia", "Remada invertida assistida", "Costas e braços", "Use apenas uma barra baixa firmemente instalada e ajuste a inclinação com orientação da equipe. Puxe o peito em direção à barra mantendo o corpo alinhado.", "Barra baixa fixa", source_bodyweight),
        ("pilates", "Inclinação pélvica", "Controle do tronco", "Deite de costas com joelhos flexionados. Faça pequenos movimentos da pelve, alternando entre aproximar suavemente a lombar do solo e voltar à posição confortável.", "Colchonete", "https://www.cuh.nhs.uk/patient-information/back-mobility-exercises/"),
        ("pilates", "Ponte articulada", "Quadril e coluna", "Deite de costas com joelhos flexionados. Ative suavemente o abdômen, eleve o quadril de modo controlado e retorne gradualmente.", "Colchonete", source_bridge),
        ("pilates", "Dead bug controlado", "Estabilidade do tronco", "Deite de costas com quadris e joelhos flexionados. Mantenha o tronco estável e mova um braço e a perna oposta dentro da amplitude confortável; alterne os lados.", "Colchonete", source_bridge),
        ("pilates", "Bird dog", "Equilíbrio e controle", "Em quatro apoios, estenda um braço e a perna oposta sem girar o tronco. Retorne devagar e alterne os lados.", "Colchonete", "https://www.fhft.nhs.uk/patients-and-visitors/patient-information-library/pelvic-health-core-and-diastasis-recti-abdominis-exercises/"),
        ("pilates", "Abertura lateral de joelho", "Quadril", "Deite de lado com joelhos dobrados e pés juntos. Abra o joelho superior sem girar a pelve e retorne com controle.", "Colchonete", "https://www.uhd.nhs.uk/uploads/about/docs/our_publications/patient_information_leaflets/physiotherapy/064-24_Non-and-partial-weight-bearing-guidance-and-exercises.pdf"),
        ("pilates", "Elevação lateral da perna", "Quadril", "Deite de lado com o corpo alinhado. Eleve a perna de cima em amplitude confortável sem inclinar o tronco; desça devagar.", "Colchonete", "https://www.uhd.nhs.uk/uploads/about/docs/our_publications/patient_information_leaflets/physiotherapy/064-24_Non-and-partial-weight-bearing-guidance-and-exercises.pdf"),
        ("pilates", "Mobilidade gato-vaca", "Mobilidade da coluna", "Em quatro apoios, alterne suavemente entre arredondar e alongar a coluna, coordenando o movimento com a respiração.", "Colchonete", "https://www.royalberkshire.nhs.uk/media/qfljlxzd/physio-core-exercise-programme-matplusgynae.pdf"),
        ("pilates", "Marcha supina", "Controle do tronco", "Deite de costas com joelhos flexionados. Mantendo a pelve estável, levante um pé alguns centímetros e retorne; alterne os lados.", "Colchonete", source_pilates),
    ]
    exercise_table = sa.table(
        "exercises",
        sa.column("id", sa.String), sa.column("modality_code", sa.String),
        sa.column("name", sa.String), sa.column("category", sa.String),
        sa.column("instructions", sa.Text), sa.column("equipment", sa.String),
        sa.column("difficulty", sa.String), sa.column("source_url", sa.String),
        sa.column("status", sa.String), sa.column("created_at", sa.DateTime),
    )
    exercise_ids = {}
    now = sa.func.current_timestamp()
    for modality, name, category, instructions, equipment, source in exercises:
        key = f"{modality}:{name}"
        exercise_ids[key] = _id("exercise:" + key)
        bind.execute(
            exercise_table.insert().values(
                id=exercise_ids[key], modality_code=modality, name=name, category=category,
                instructions=instructions, equipment=equipment, difficulty="iniciante",
                source_url=source, status="active", created_at=now,
            )
        )

    programs = [
        ("musculacao", "Adaptação inicial", "Apresenta movimentos básicos de resistência com equipamentos e apoio da equipe.", [
            ("Treino A", ["Agachamento assistido", "Chest press na máquina", "Remada sentada"]),
            ("Treino B", ["Leg press", "Puxada na frente", "Elevação de panturrilha"]),
        ]),
        ("musculacao", "Corpo todo — fundamentos", "Combina padrões básicos de empurrar, puxar e movimentar pernas e quadril.", [
            ("Treino A", ["Leg press", "Remada sentada", "Ponte de glúteos"]),
            ("Treino B", ["Agachamento assistido", "Chest press na máquina", "Puxada na frente"]),
        ]),
        ("calistenia", "Base sem equipamento", "Introduz movimentos com peso corporal e opções de apoio para ajustar a execução.", [
            ("Treino A", ["Agachamento livre", "Flexão inclinada", "Prancha com apoio"]),
            ("Treino B", ["Avanço estático", "Ponte de glúteos", "Elevação de panturrilha"]),
        ]),
        ("calistenia", "Progressões com apoio", "Organiza movimentos de empurrar, puxar e estabilizar usando apoios adequados.", [
            ("Treino A", ["Flexão inclinada", "Remada invertida assistida", "Agachamento livre"]),
            ("Treino B", ["Barra fixa assistida", "Avanço estático", "Prancha com apoio"]),
        ]),
        ("pilates", "Fundamentos no solo", "Pratica respiração, movimentos controlados e estabilidade em exercícios de solo.", [
            ("Sequência A", ["Inclinação pélvica", "Ponte articulada", "Marcha supina"]),
            ("Sequência B", ["Dead bug controlado", "Bird dog", "Mobilidade gato-vaca"]),
        ]),
        ("pilates", "Mobilidade e controle", "Combina mobilidade da coluna, controle do tronco e movimentos laterais de quadril.", [
            ("Sequência A", ["Mobilidade gato-vaca", "Abertura lateral de joelho", "Ponte articulada"]),
            ("Sequência B", ["Inclinação pélvica", "Elevação lateral da perna", "Dead bug controlado"]),
        ]),
    ]
    program_table = sa.table(
        "training_programs", sa.column("id", sa.String), sa.column("modality_code", sa.String),
        sa.column("name", sa.String), sa.column("objective", sa.Text), sa.column("level", sa.String),
        sa.column("version", sa.Integer), sa.column("status", sa.String),
        sa.column("created_by", sa.String), sa.column("created_at", sa.DateTime),
    )
    day_table = sa.table(
        "training_days", sa.column("id", sa.String), sa.column("program_id", sa.String),
        sa.column("name", sa.String), sa.column("position", sa.Integer), sa.column("description", sa.Text),
    )
    day_exercise_table = sa.table(
        "training_day_exercises", sa.column("id", sa.String), sa.column("day_id", sa.String),
        sa.column("exercise_id", sa.String), sa.column("position", sa.Integer),
        sa.column("sets", sa.Integer), sa.column("repetitions", sa.String),
        sa.column("duration_seconds", sa.Integer), sa.column("rest_seconds", sa.Integer),
        sa.column("coach_notes", sa.Text),
    )
    for modality, name, objective, days in programs:
        program_id = _id(f"program:{modality}:{name}")
        bind.execute(
            program_table.insert().values(
                id=program_id, modality_code=modality, name=name, objective=objective,
                level="iniciante", version=1, status="draft", created_by=None, created_at=now,
            )
        )
        for day_position, (day_name, names) in enumerate(days, start=1):
            day_id = _id(f"day:{modality}:{name}:{day_name}")
            bind.execute(
                day_table.insert().values(
                    id=day_id, program_id=program_id, name=day_name, position=day_position,
                    description="Modelo inicial; a equipe deve ajustar séries, repetições e duração antes de publicar.",
                )
            )
            for item_position, exercise_name in enumerate(names, start=1):
                exercise_id = exercise_ids[f"{modality}:{exercise_name}"]
                bind.execute(
                    day_exercise_table.insert().values(
                        id=_id(f"day-exercise:{modality}:{name}:{day_name}:{exercise_name}"),
                        day_id=day_id, exercise_id=exercise_id, position=item_position,
                        sets=None, repetitions=None, duration_seconds=None, rest_seconds=None,
                        coach_notes="Prescrição definida pela equipe para este aluno.",
                    )
                )


def downgrade():
    op.drop_index("ix_workout_sessions_assignment_completed", table_name="workout_sessions")
    op.drop_table("workout_sessions")
    op.drop_index("uq_enrollment_program_active", table_name="enrollment_program_assignments")
    op.drop_index("ix_enrollment_program_assignments_enrollment_id", table_name="enrollment_program_assignments")
    op.drop_table("enrollment_program_assignments")
    op.drop_table("plan_training_options")
    op.drop_index("ix_training_day_exercises_exercise_id", table_name="training_day_exercises")
    op.drop_index("ix_training_day_exercises_day_id", table_name="training_day_exercises")
    op.drop_table("training_day_exercises")
    op.drop_index("ix_training_days_program_id", table_name="training_days")
    op.drop_table("training_days")
    op.drop_index("ix_training_programs_modality_status", table_name="training_programs")
    op.drop_table("training_programs")
    op.drop_index("ix_exercises_modality_status_name", table_name="exercises")
    op.drop_table("exercises")
    with op.batch_alter_table("plans") as batch:
        batch.drop_constraint("fk_plans_modality_code_training_modalities", type_="foreignkey")
        batch.drop_column("modality_code")
    op.drop_table("training_modalities")
