import { useCallback, useEffect, useState } from 'react';

const money = (cents) => new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(cents / 100);
const dateLabel = (value) => value ? value.slice(0, 10).split('-').reverse().join('/') : 'Sem data de encerramento';
const dateTimeLabel = (value) => new Date(value.endsWith('Z') || /[+-]\d\d:\d\d$/.test(value) ? value : `${value}Z`)
  .toLocaleString('pt-BR', { timeZone: 'America/Fortaleza' });

function ExerciseCard({ item, position }) {
  const exercise = item.exercise;
  return <li className="student-exercise">
    <strong>{position}. {exercise.name}</strong>
    <span className="badge">{exercise.category}</span>
    <p>{exercise.instructions}</p>
    {exercise.equipment && <p className="hint">Equipamento: {exercise.equipment}</p>}
    <dl className="exercise-prescription">
      {item.sets && <div><dt>Séries</dt><dd>{item.sets}</dd></div>}
      {item.repetitions && <div><dt>Repetições</dt><dd>{item.repetitions}</dd></div>}
      {item.duration_seconds && <div><dt>Duração</dt><dd>{Math.round(item.duration_seconds / 60)} min</dd></div>}
      {item.rest_seconds !== null && item.rest_seconds !== undefined && <div><dt>Descanso</dt><dd>{item.rest_seconds} s</dd></div>}
    </dl>
    {!item.sets && !item.repetitions && !item.duration_seconds && <p className="hint">Séries, repetições e duração devem seguir a orientação do professor.</p>}
    {item.coach_notes && <p className="coach-note">Orientação: {item.coach_notes}</p>}
  </li>;
}

export default function StudentPortal({ user, session }) {
  const [profile, setProfile] = useState(null);
  const [training, setTraining] = useState([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  const refresh = useCallback(async (signal) => {
    const [profileResult, trainingResult] = await Promise.all([
      session.request('/student/me', { signal }),
      session.request('/student/training', { signal }),
    ]);
    if (!signal?.aborted) {
      setProfile(profileResult);
      setTraining(trainingResult);
    }
  }, [session]);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true); setError('');
    refresh(controller.signal)
      .catch((failure) => { if (!controller.signal.aborted) setError(failure.message); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [refresh]);

  async function chooseProgram(enrollmentId, programId) {
    setBusy(true); setError('');
    try {
      await session.request(`/student/enrollments/${enrollmentId}/training`, {
        method: 'POST', body: { program_id: programId },
      });
      await refresh();
    } catch (failure) { setError(failure.message); }
    finally { setBusy(false); }
  }

  async function completeWorkout(enrollmentId, dayId) {
    setBusy(true); setError('');
    try {
      await session.request(`/student/enrollments/${enrollmentId}/training-days/${dayId}/complete`, { method: 'POST' });
      await refresh();
    } catch (failure) { setError(failure.message); }
    finally { setBusy(false); }
  }

  return <div className="student-portal">
    <header className="panel-heading">
      <div><p className="eyebrow">ÁREA DO ALUNO</p><h1>Olá, {profile?.name || user.name}</h1>
        <p className="description">Seu plano ativo, sua jornada e os treinos em um só lugar.</p></div>
      <button className="secondary" onClick={() => session.logout()}>Sair</button>
    </header>
    {error && <section className="status-card"><p className="error" role="alert">{error}</p>
      <button type="button" onClick={() => { setLoading(true); refresh().catch((failure) => setError(failure.message)).finally(() => setLoading(false)); }}>Tentar novamente</button></section>}
    {loading && <section className="status-card" aria-busy="true"><p role="status">Carregando seus dados...</p></section>}
    {profile && <section className="status-card student-profile" aria-labelledby="student-profile-title">
      <p className="eyebrow">SEU PERFIL</p><h2 id="student-profile-title">Dados da conta</h2>
      <dl><div><dt>Nome</dt><dd>{profile.name}</dd></div>
        <div><dt>E-mail</dt><dd>{profile.email || 'Não informado'}</dd></div>
        <div><dt>Situação</dt><dd>{profile.is_active ? 'Ativo' : 'Inativo'}</dd></div>
      </dl>
    </section>}
    {!loading && !error && !training.length && <section className="status-card">
      <p className="eyebrow">MATRÍCULA</p><h2>Nenhum plano ativo encontrado</h2>
      <p className="description">Quando a equipe registrar sua matrícula, os detalhes e as jornadas disponíveis aparecerão aqui.</p>
    </section>}
    {training.map((item) => {
      const enrollment = item.enrollment;
      const program = item.assigned_program;
      return <section className="student-enrollment" key={enrollment.id}>
        <section className="status-card enrollment-summary" aria-labelledby={`enrollment-${enrollment.id}`}>
          <div className="status-heading"><div><p className="eyebrow">PLANO E MATRÍCULA</p><h2 id={`enrollment-${enrollment.id}`}>{enrollment.plan_name}</h2></div>
            <span className={`badge ${enrollment.status === 'ativa' ? 'available' : ''}`}>{enrollment.status}</span></div>
          <dl className="enrollment-facts">
            <div><dt>Início</dt><dd>{dateLabel(enrollment.starts_on)}</dd></div>
            <div><dt>Fim</dt><dd>{dateLabel(enrollment.ends_on)}</dd></div>
            <div><dt>Vencimento</dt><dd>Dia {enrollment.due_day}</dd></div>
            <div><dt>Valor mensal contratado</dt><dd>{money(enrollment.amount_cents)}</dd></div>
          </dl>
          <p className="hint">A situação das mensalidades aparece na área financeira da academia.</p>
        </section>
        {program ? <section className="status-card student-program" aria-label="Jornada de treino atual">
          <div><p className="eyebrow">JORNADA ATIVA · {program.modality_name}</p><h2>{program.name}</h2><p className="description">{program.objective}</p></div>
          {program.days.map((day) => <details className="student-workout" key={day.id} open={program.days.length === 1}>
            <summary>{day.name} <span>{day.exercises.length} exercícios</span></summary>
            {day.description && <p className="hint">{day.description}</p>}
            <ol className="student-exercise-list">{day.exercises.map((exercise, index) => <ExerciseCard key={exercise.id} item={exercise} position={index + 1} />)}</ol>
            <button type="button" disabled={busy} onClick={() => void completeWorkout(enrollment.id, day.id)}>
              {busy ? 'Salvando...' : 'Marcar treino como concluído'}
            </button>
          </details>)}
        </section> : <section className="status-card journey-choice" aria-label="Escolher jornada de treino">
          <p className="eyebrow">ESCOLHA SUA JORNADA</p><h2>Opções da academia</h2>
          <p className="description">Estas jornadas estão liberadas para seu plano. A equipe pode ajudar na escolha e na adaptação dos exercícios.</p>
          {item.options.length ? <div className="journey-options">{item.options.map((option) => <article className="journey-option" key={option.id}>
            <div><span className="badge">{option.modality_name}</span><h3>{option.name}</h3><p>{option.objective}</p></div>
            <button type="button" disabled={busy} onClick={() => void chooseProgram(enrollment.id, option.id)}>{busy ? 'Salvando...' : 'Começar esta jornada'}</button>
          </article>)}</div> : <p>A equipe ainda não publicou jornadas para este plano.</p>}
        </section>}
        {item.workout_history.length > 0 && <details className="status-card workout-history">
          <summary>Histórico de treinos ({item.workout_history.length})</summary>
          <ol>{item.workout_history.map((entry) => <li key={entry.id}>{entry.program_name} · {entry.day_name} · {dateTimeLabel(entry.completed_at)}</li>)}</ol>
        </details>}
      </section>;
    })}
  </div>;
}
