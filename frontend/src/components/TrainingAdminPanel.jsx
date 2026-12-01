import { useEffect, useMemo, useState } from 'react';

const modalityLabels = {
  musculacao: 'Musculação',
  calistenia: 'Calistenia',
  pilates: 'Pilates',
};

const blankDays = () => [
  { name: 'Treino A', selected: [] },
  { name: 'Treino B', selected: [] },
];

const mapProgramDays = (days) => [0, 1].map((index) => {
  const day = days[index];
  return {
    name: day?.name || `Treino ${index === 0 ? 'A' : 'B'}`,
    selected: day?.exercises?.map((item) => ({
      exercise_id: item.exercise_id,
      sets: item.sets ?? '',
      repetitions: item.repetitions ?? '',
      duration_seconds: item.duration_seconds ?? '',
      rest_seconds: item.rest_seconds ?? '',
      coach_notes: item.coach_notes ?? '',
    })) || [],
  };
});

export default function TrainingAdminPanel({ session }) {
  const [modalities, setModalities] = useState([]);
  const [modality, setModality] = useState('musculacao');
  const [exercises, setExercises] = useState([]);
  const [programs, setPrograms] = useState([]);
  const [plans, setPlans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [exerciseForm, setExerciseForm] = useState({ name: '', category: '', instructions: '', equipment: '', source_url: '' });
  const [programForm, setProgramForm] = useState({ name: '', objective: '', days: blankDays() });
  const [editingProgram, setEditingProgram] = useState(null);
  const [planId, setPlanId] = useState('');
  const [planOptions, setPlanOptions] = useState([]);
  const [recommendedId, setRecommendedId] = useState('');

  async function loadAll(signal) {
    const [allModalities, allExercises, allPrograms, allPlans] = await Promise.all([
      session.request('/admin/training/modalities', { signal }),
      session.request('/admin/training/exercises?include_archived=true', { signal }),
      session.request('/admin/training/programs', { signal }),
      session.request('/admin/plans', { signal }),
    ]);
    if (signal?.aborted) return;
    setModalities(allModalities);
    setExercises(allExercises);
    setPrograms(allPrograms);
    setPlans(allPlans);
    if (!allModalities.some((item) => item.code === modality) && allModalities.length) {
      setModality(allModalities[0].code);
    }
  }

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    loadAll(controller.signal)
      .catch((failure) => { if (!controller.signal.aborted) setError(failure.message); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [session]);

  const modalityExercises = useMemo(
    () => exercises.filter((item) => item.modality_code === modality && item.status === 'active'),
    [exercises, modality],
  );
  const modalityPrograms = useMemo(
    () => programs.filter((item) => item.modality_code === modality),
    [programs, modality],
  );
  const publishedPrograms = useMemo(
    () => modalityPrograms.filter((item) => item.status === 'published'),
    [modalityPrograms],
  );

  async function reload() {
    setLoading(true);
    setError('');
    try { await loadAll(); }
    catch (failure) { setError(failure.message); }
    finally { setLoading(false); }
  }

  async function createExercise(event) {
    event.preventDefault();
    setSaving(true); setError(''); setNotice('');
    try {
      await session.request('/admin/training/exercises', {
        method: 'POST',
        body: {
          modality_code: modality,
          ...exerciseForm,
          equipment: exerciseForm.equipment || null,
          source_url: exerciseForm.source_url || null,
        },
      });
      setExerciseForm({ name: '', category: '', instructions: '', equipment: '', source_url: '' });
      setNotice('Exercício adicionado ao catálogo.');
      await reload();
    } catch (failure) { setError(failure.message); }
    finally { setSaving(false); }
  }

  function editProgram(program) {
    setEditingProgram(program.id);
    setModality(program.modality_code);
    setProgramForm({ name: program.name, objective: program.objective, days: mapProgramDays(program.days) });
  }

  function cancelProgramEdit() {
    setEditingProgram(null);
    setProgramForm({ name: '', objective: '', days: blankDays() });
  }

  function toggleExercise(dayIndex, exerciseId) {
    setProgramForm((current) => {
      const days = [...current.days];
      const selected = [...days[dayIndex].selected];
      const existing = selected.findIndex((item) => item.exercise_id === exerciseId);
      if (existing >= 0) selected.splice(existing, 1);
      else selected.push({ exercise_id: exerciseId, sets: '', repetitions: '', duration_seconds: '', rest_seconds: '', coach_notes: '' });
      days[dayIndex] = { ...days[dayIndex], selected };
      return { ...current, days };
    });
  }

  function changePrescription(dayIndex, exerciseId, field, value) {
    setProgramForm((current) => {
      const days = [...current.days];
      days[dayIndex] = {
        ...days[dayIndex],
        selected: days[dayIndex].selected.map((item) => item.exercise_id === exerciseId ? { ...item, [field]: value } : item),
      };
      return { ...current, days };
    });
  }

  async function saveProgram(event) {
    event.preventDefault();
    setSaving(true); setError(''); setNotice('');
    const payload = {
      modality_code: modality,
      name: programForm.name,
      objective: programForm.objective,
      level: 'iniciante',
      days: programForm.days.map((day, index) => ({
        name: day.name,
        position: index + 1,
        exercises: day.selected.map((item, position) => ({
          exercise_id: item.exercise_id,
          position: position + 1,
          sets: item.sets === '' ? null : Number(item.sets),
          repetitions: item.repetitions || null,
          duration_seconds: item.duration_seconds === '' ? null : Number(item.duration_seconds),
          rest_seconds: item.rest_seconds === '' ? null : Number(item.rest_seconds),
          coach_notes: item.coach_notes || null,
        })),
      })),
    };
    try {
      await session.request(editingProgram ? `/admin/training/programs/${editingProgram}` : '/admin/training/programs', {
        method: editingProgram ? 'PUT' : 'POST', body: payload,
      });
      cancelProgramEdit();
      setNotice(editingProgram ? 'Rascunho atualizado.' : 'Jornada criada como rascunho.');
      await reload();
    } catch (failure) { setError(failure.message); }
    finally { setSaving(false); }
  }

  async function publishProgram(program) {
    setSaving(true); setError(''); setNotice('');
    try {
      await session.request(`/admin/training/programs/${program.id}/publish`, { method: 'POST' });
      setNotice('Jornada publicada e disponível para associação aos planos.');
      await reload();
    } catch (failure) { setError(failure.message); }
    finally { setSaving(false); }
  }

  async function archiveExercise(exercise) {
    setSaving(true); setError(''); setNotice('');
    try {
      await session.request(`/admin/training/exercises/${exercise.id}/archive`, { method: 'POST' });
      setNotice('Exercício arquivado. O histórico foi preservado.');
      await reload();
    } catch (failure) { setError(failure.message); }
    finally { setSaving(false); }
  }

  async function openPlanOptions(id) {
    setPlanId(id);
    setPlanOptions([]); setRecommendedId(''); setError('');
    if (!id) return;
    const selectedPlan = plans.find((plan) => plan.id === id);
    if (selectedPlan?.modality_code) setModality(selectedPlan.modality_code);
    try {
      const result = await session.request(`/admin/training/plans/${id}/options`);
      setPlanOptions(result.map((item) => item.program_id));
      setRecommendedId(result.find((item) => item.is_recommended)?.program_id || '');
    } catch (failure) { setError(failure.message); }
  }

  function togglePlanProgram(programId) {
    setPlanOptions((current) => {
      if (current.includes(programId)) {
        if (recommendedId === programId) setRecommendedId('');
        return current.filter((id) => id !== programId);
      }
      return [...current, programId];
    });
  }

  async function savePlanOptions() {
    if (!planId) return;
    setSaving(true); setError(''); setNotice('');
    try {
      await session.request(`/admin/training/plans/${planId}/options`, {
        method: 'PUT',
        body: { program_ids: planOptions, recommended_program_id: recommendedId || null },
      });
      setNotice('Jornadas associadas ao plano. A matrícula poderá usar essas opções.');
    } catch (failure) { setError(failure.message); }
    finally { setSaving(false); }
  }

  return <section className="management" aria-label="Catálogo e jornadas de treino" aria-busy={loading || saving}>
    <p className="description">Organize o catálogo, monte jornadas e publique apenas o conteúdo revisado pela equipe.</p>
    {error && <p role="alert" className="error">{error}</p>}
    {notice && <p role="status" className="success">{notice}</p>}
    {loading && <p role="status">Carregando catálogo...</p>}
    <div className="actions" role="group" aria-label="Modalidade">
      {modalities.map((item) => <button key={item.code} type="button" className={modality === item.code ? '' : 'secondary'} onClick={() => { setModality(item.code); cancelProgramEdit(); }}>
        {item.name}
      </button>)}
    </div>
    <section className="status-card">
      <h2>{modalityLabels[modality]} · exercícios</h2>
      <form className="management-grid" onSubmit={createExercise}>
        <div><label htmlFor="exercise-name">Nome</label><input id="exercise-name" value={exerciseForm.name} maxLength={120} required onChange={(event) => setExerciseForm({ ...exerciseForm, name: event.target.value })} /></div>
        <div><label htmlFor="exercise-category">Grupo ou categoria</label><input id="exercise-category" value={exerciseForm.category} maxLength={80} required onChange={(event) => setExerciseForm({ ...exerciseForm, category: event.target.value })} /></div>
        <div><label htmlFor="exercise-equipment">Equipamento (opcional)</label><input id="exercise-equipment" value={exerciseForm.equipment} maxLength={160} onChange={(event) => setExerciseForm({ ...exerciseForm, equipment: event.target.value })} /></div>
        <div><label htmlFor="exercise-source">Referência (opcional)</label><input id="exercise-source" type="url" value={exerciseForm.source_url} onChange={(event) => setExerciseForm({ ...exerciseForm, source_url: event.target.value })} /></div>
        <div className="full-width"><label htmlFor="exercise-instructions">Instruções</label><textarea id="exercise-instructions" value={exerciseForm.instructions} minLength={8} maxLength={4000} required onChange={(event) => setExerciseForm({ ...exerciseForm, instructions: event.target.value })} /></div>
        <button disabled={saving}>Adicionar exercício</button>
      </form>
      <ul className="record-list">{modalityExercises.map((exercise) => <li key={exercise.id}>
        <span><strong>{exercise.name}</strong><br />{exercise.category} · {exercise.equipment || 'Sem equipamento específico'}<br />{exercise.instructions}
          {exercise.source_url && <><br /><a href={exercise.source_url} target="_blank" rel="noreferrer">Ver referência</a></>}</span>
        <button type="button" className="secondary" disabled={saving} onClick={() => archiveExercise(exercise)}>Arquivar</button>
      </li>)}</ul>
      {!modalityExercises.length && <p>Nenhum exercício ativo nesta modalidade.</p>}
    </section>
    <section className="status-card">
      <h2>{editingProgram ? 'Editar jornada em rascunho' : `Nova jornada de ${modalityLabels[modality]}`}</h2>
      <form onSubmit={saveProgram}>
        <label htmlFor="program-name">Nome da jornada</label><input id="program-name" value={programForm.name} maxLength={120} required onChange={(event) => setProgramForm({ ...programForm, name: event.target.value })} />
        <label htmlFor="program-objective">Objetivo e orientação geral</label><textarea id="program-objective" value={programForm.objective} maxLength={2000} minLength={8} required onChange={(event) => setProgramForm({ ...programForm, objective: event.target.value })} />
        <p className="hint">A jornada nasce como rascunho. Revise as instruções e a prescrição antes de publicar.</p>
        {programForm.days.map((day, dayIndex) => <fieldset className="status-card" key={dayIndex}>
          <legend>{day.name}</legend>
          <label htmlFor={`day-description-${dayIndex}`}>Nome do treino</label>
          <input id={`day-description-${dayIndex}`} value={day.name} maxLength={100} required onChange={(event) => setProgramForm((current) => {
            const days = [...current.days]; days[dayIndex] = { ...days[dayIndex], name: event.target.value }; return { ...current, days };
          })} />
          <div className="record-list">{modalityExercises.map((exercise) => {
            const selected = day.selected.find((item) => item.exercise_id === exercise.id);
            return <div className="exercise-builder-row" key={exercise.id}>
              <label><input type="checkbox" checked={Boolean(selected)} onChange={() => toggleExercise(dayIndex, exercise.id)} /> {exercise.name}</label>
              {selected && <div className="management-grid">
                <div><label>Séries</label><input type="number" min="1" max="20" value={selected.sets} onChange={(event) => changePrescription(dayIndex, exercise.id, 'sets', event.target.value)} /></div>
                <div><label>Repetições ou faixa</label><input maxLength="32" placeholder="Ex.: conforme orientação" value={selected.repetitions} onChange={(event) => changePrescription(dayIndex, exercise.id, 'repetitions', event.target.value)} /></div>
                <div><label>Duração (segundos)</label><input type="number" min="1" max="7200" value={selected.duration_seconds} onChange={(event) => changePrescription(dayIndex, exercise.id, 'duration_seconds', event.target.value)} /></div>
                <div><label>Descanso (segundos)</label><input type="number" min="0" max="3600" value={selected.rest_seconds} onChange={(event) => changePrescription(dayIndex, exercise.id, 'rest_seconds', event.target.value)} /></div>
                <div className="full-width"><label>Orientação do professor (opcional)</label><input maxLength="1000" value={selected.coach_notes} onChange={(event) => changePrescription(dayIndex, exercise.id, 'coach_notes', event.target.value)} /></div>
              </div>}
            </div>;
          })}</div>
        </fieldset>)}
        <div className="actions"><button disabled={saving || programForm.days.some((day) => !day.selected.length)}>{saving ? 'Salvando...' : editingProgram ? 'Salvar rascunho' : 'Criar rascunho'}</button>
          {editingProgram && <button type="button" className="secondary" onClick={cancelProgramEdit}>Cancelar edição</button>}</div>
      </form>
    </section>
    <section className="status-card">
      <h2>Jornadas de {modalityLabels[modality]} ({modalityPrograms.length})</h2>
      {modalityPrograms.map((program) => <details className="program-card" key={program.id}>
        <summary>{program.name} · {program.status === 'published' ? 'Publicado' : program.status === 'draft' ? 'Rascunho para revisão' : 'Arquivado'}</summary>
        <p>{program.objective}</p>
        {program.days.map((day) => <div key={day.id}>
          <h3>{day.name}</h3>
          <ol>{day.exercises.map((item) => <li key={item.id}>{item.exercise.name} — {item.sets ? `${item.sets} séries` : 'séries a definir'}{item.repetitions ? ` · ${item.repetitions} repetições` : ''}{item.duration_seconds ? ` · ${Math.round(item.duration_seconds / 60)} min` : ''}
            <p>{item.exercise.instructions}</p>{item.coach_notes && <p className="hint">{item.coach_notes}</p>}</li>)}</ol>
        </div>)}
        {program.status === 'draft' && <div className="actions"><button type="button" className="secondary" disabled={saving} onClick={() => editProgram(program)}>Editar rascunho</button><button type="button" disabled={saving} onClick={() => publishProgram(program)}>Publicar após revisão</button></div>}
      </details>)}
    </section>
    <section className="status-card">
      <h2>Jornadas oferecidas em um plano comercial</h2>
      <label htmlFor="training-plan">Plano da academia</label>
      <select id="training-plan" value={planId} onChange={(event) => void openPlanOptions(event.target.value)}>
        <option value="">Selecione um plano existente</option>
        {plans.filter((plan) => plan.is_active).map((plan) => <option key={plan.id} value={plan.id}>{plan.name} · {plan.modality_code ? modalityLabels[plan.modality_code] : 'modalidade será definida'}</option>)}
      </select>
      {planId && <>
        {!publishedPrograms.length && <p>Publique uma jornada de {modalityLabels[modality]} antes de associá-la.</p>}
        <div className="record-list">{publishedPrograms.map((program) => <div key={program.id}>
          <label><input type="checkbox" checked={planOptions.includes(program.id)} onChange={() => togglePlanProgram(program.id)} /> {program.name}</label>
          {planOptions.includes(program.id) && <label className="inline-choice"><input type="radio" name="recommended-training" checked={recommendedId === program.id} onChange={() => setRecommendedId(program.id)} /> Jornada recomendada</label>}
        </div>)}</div>
        <button type="button" disabled={saving} onClick={() => void savePlanOptions()}>Salvar jornadas do plano</button>
      </>}
      <p className="hint">A matrícula pode iniciar a jornada recomendada. Quando há mais opções, o aluno pode escolher uma antes de começar.</p>
    </section>
  </section>;
}
