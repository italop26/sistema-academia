import { useEffect, useRef, useState } from 'react';
import { loadCollection, newRequestId } from '../api/business.js';
import { trialStatus, messageStatus, fortalezaDate, fortalezaTime, scheduleBody } from '../api/trials.js';

export default function TrialClassesPanel({ session }) {
  const [students, setStudents] = useState([]);
  const [rows, setRows] = useState([]);
  const [day, setDay] = useState('');
  const [status, setStatus] = useState('');
  const [studentFilter, setStudentFilter] = useState('');
  const [offset, setOffset] = useState(0);
  const [revision, setRevision] = useState(0);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [editor, setEditor] = useState(null);
  const [details, setDetails] = useState(null);
  const [operation, setOperation] = useState(null);
  const [reason, setReason] = useState('');
  const pending = useRef(false);
  const requestKey = useRef(null);
  const detailQuery = useRef(null);
  const formHeading = useRef(null);
  useEffect(() => { if (editor || operation) formHeading.current?.focus(); }, [editor, operation]);
  useEffect(() => {
    const controller = new AbortController();
    setLoading(true); setError('');
    const params = new URLSearchParams({ offset, limit: 20 });
    if (status) params.set('status', status);
    if (studentFilter) params.set('student_id', studentFilter);
    if (day) {
      const start = new Date(`${day}T00:00:00-03:00`);
      params.set('starts_from', start.toISOString());
      params.set('starts_before', new Date(+start + 86400000).toISOString());
    }
    Promise.all([loadCollection(session, '/admin/students', controller.signal), session.request(`/admin/trial-classes?${params}`, { signal: controller.signal })])
      .then(([nextStudents, nextRows]) => { if (!controller.signal.aborted) { setStudents(nextStudents); setRows(nextRows); } })
      .catch(failure => { if (!controller.signal.aborted) setError(failure.message); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [session, day, status, studentFilter, offset, revision]);
  useEffect(() => () => detailQuery.current?.abort(), []);

  async function act(work, success) {
    if (pending.current) return;
    pending.current = true; setBusy(true); setError(''); setNotice('');
    try { await work(); setEditor(null); setOperation(null); setDetails(null); setReason(''); requestKey.current = null; setNotice(success); setRevision(value => value + 1); }
    catch (failure) { setError(failure.message); }
    finally { pending.current = false; setBusy(false); }
  }
  function save(event) {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget));
    void act(async () => {
      const times = scheduleBody(values.day, values.start, values.end);
      if (editor.id) await session.request(`/admin/trial-classes/${editor.id}/reschedule`, { method: 'POST', body: { ...times, expected_version: editor.version, reason: values.reason } });
      else {
        requestKey.current ||= newRequestId();
        await session.request('/admin/trial-classes', { method: 'POST', body: { ...times, student_id: values.student_id, request_key: requestKey.current } });
      }
    }, editor.id ? 'Aula reagendada. O lembrete do horário anterior foi invalidado.' : 'Aula agendada. A confirmação do aluno será registrada separadamente.');
  }
  async function showDetails(row) {
    detailQuery.current?.abort();
    const controller = new AbortController(); detailQuery.current = controller;
    setDetails({ row, loading: true }); setEditor(null); setOperation(null); setError('');
    try {
      const [messages, history] = await Promise.all([
        session.request(`/admin/trial-classes/${row.id}/messages`, { signal: controller.signal }),
        loadCollection(session, `/admin/history?entity_type=trial_class&entity_id=${row.id}`, controller.signal),
      ]);
      if (!controller.signal.aborted) setDetails({ row, messages, history });
    } catch (failure) { if (!controller.signal.aborted) { setDetails(null); setError(failure.message); } }
  }
  const studentName = id => students.find(student => student.id === id)?.name || 'Aluno';
  const openEditor = row => { detailQuery.current?.abort(); setEditor(row || {}); setDetails(null); setOperation(null); setError(''); requestKey.current = null; };
  return <section className="trial-panel" aria-label="Agenda de aulas experimentais" aria-busy={loading || busy}>
    <div className="section-toolbar"><p className="description">Uma experiência bem planejada é o começo de uma boa relação.</p><button className="accent" disabled={busy || loading} onClick={() => openEditor()}>Agendar aula</button></div>
    <p className="hint">Agenda compartilhada · Horários de Fortaleza · Uma aula por intervalo · Mensagens simuladas</p>
    {error && <div className="error" role="alert">{error}<button type="button" className="secondary" disabled={busy} onClick={() => { setEditor(null); setOperation(null); setDetails(null); setRevision(value => value + 1); }}>Atualizar agenda</button></div>}
    {notice && <p role="status" className="success">{notice}</p>}
    {editor && <form className="status-card" onSubmit={save} onChange={() => { requestKey.current = null; }}>
      <h2 ref={formHeading} tabIndex={-1}>{editor.id ? 'Reagendar aula' : 'Nova aula experimental'}</h2>
      <fieldset disabled={busy}><legend className="sr-only">Dados do agendamento</legend>
        <label htmlFor="trial-student">Aluno da aula</label><select id="trial-student" name="student_id" required defaultValue={editor.student_id || ''} disabled={Boolean(editor.id)}><option value="">Selecione um aluno ativo</option>{students.filter(student => student.is_active || student.id === editor.student_id).map(student => <option key={student.id} value={student.id}>{student.name}</option>)}</select>
        {!students.some(student => student.is_active) && <p><a href="#/alunos">Cadastre o primeiro aluno para agendar.</a></p>}
        <div className="schedule-fields"><div><label htmlFor="trial-day">Data da aula</label><input id="trial-day" name="day" type="date" min={fortalezaDate()} defaultValue={editor.id ? fortalezaDate(editor.starts_at) : day || fortalezaDate()} required /></div><div><label htmlFor="trial-start">Início</label><input id="trial-start" name="start" type="time" defaultValue={editor.id ? fortalezaTime(editor.starts_at) : '09:00'} required /></div><div><label htmlFor="trial-end">Término</label><input id="trial-end" name="end" type="time" defaultValue={editor.id ? fortalezaTime(editor.ends_at) : '10:00'} required /></div></div>
        {editor.id && <><label htmlFor="reschedule-reason">Motivo do reagendamento</label><textarea id="reschedule-reason" name="reason" required minLength={3} maxLength={500} /></>}
        <p className="hint">Sem necessidade de matrícula. Duração máxima de quatro horas. O envio simulado entra na janela de 24 horas antes da aula.</p>
        <div className="actions"><button disabled={!students.some(student => student.is_active)}>{busy ? 'Salvando…' : editor.id ? 'Salvar novo horário' : 'Salvar agendamento'}</button><button type="button" className="secondary" onClick={() => setEditor(null)}>Voltar à agenda</button></div>
      </fieldset>
    </form>}
    {operation && <form className="status-card operation" onSubmit={event => { event.preventDefault(); void act(() => session.request(`/admin/trial-classes/${operation.row.id}/status`, { method: 'POST', body: { status: operation.status, expected_version: operation.row.version, reason } }), 'Status da aula atualizado com histórico.'); }}>
      <h2 ref={formHeading} tabIndex={-1}>{trialStatus[operation.status]} · {studentName(operation.row.student_id)}</h2>
      <label htmlFor="trial-reason">Observação da alteração</label><textarea id="trial-reason" value={reason} onChange={event => setReason(event.target.value)} required minLength={3} maxLength={500} disabled={busy} />
      <div className="actions"><button disabled={busy}>Confirmar alteração</button><button className="secondary" type="button" disabled={busy} onClick={() => setOperation(null)}>Voltar</button></div>
    </form>}
    <div className="trial-filters"><div><label htmlFor="trial-filter-date">Filtrar por data</label><input id="trial-filter-date" type="date" value={day} disabled={busy} onChange={event => { setDay(event.target.value); setOffset(0); }} /></div><div><label htmlFor="trial-filter-status">Status da aula</label><select id="trial-filter-status" value={status} disabled={busy} onChange={event => { setStatus(event.target.value); setOffset(0); }}><option value="">Todos os status</option>{Object.entries(trialStatus).map(([key, label]) => <option key={key} value={key}>{label}</option>)}</select></div><div><label htmlFor="trial-filter-student">Filtrar por aluno</label><select id="trial-filter-student" value={studentFilter} disabled={busy} onChange={event => { setStudentFilter(event.target.value); setOffset(0); }}><option value="">Todos os alunos</option>{students.map(student => <option key={student.id} value={student.id}>{student.name}</option>)}</select></div></div>
    {loading ? <p role="status" className="empty-state">Carregando agenda…</p> : !rows.length ? <div className="empty-state"><h3>Nenhuma aula neste período</h3><p>Agende uma experiência ou ajuste os filtros para consultar o histórico.</p></div> : <ul className="trial-list">{rows.map(row => {
      const future = new Date(row.starts_at) > new Date();
      const active = ['agendada', 'confirmada'].includes(row.status);
      return <li key={row.id} className="trial-card"><div className="trial-time"><strong>{fortalezaTime(row.starts_at)}</strong><span>até {fortalezaTime(row.ends_at)}</span><span>{fortalezaDate(row.starts_at).split('-').reverse().join('/')}</span></div><div className="trial-person"><h3>{studentName(row.student_id)}</h3><span className={`badge status-${row.status}`}>{trialStatus[row.status]}</span><p className="hint">Aula experimental · Individual</p></div><div className="actions"><button className="secondary" disabled={busy} onClick={() => showDetails(row)}>Detalhes</button>{active && <><button className="secondary" disabled={busy || !future} onClick={() => openEditor(row)}>Reagendar</button>{(future && row.status === 'agendada' ? ['confirmada', 'cancelada'] : future ? ['cancelada'] : ['realizada', 'faltou', 'cancelada']).map(next => <button key={next} className={next === 'cancelada' ? 'secondary' : ''} disabled={busy} onClick={() => { detailQuery.current?.abort(); setOperation({ row, status: next }); setReason(''); setEditor(null); setDetails(null); }}>{({ confirmada: 'Registrar confirmação', realizada: 'Registrar realização', faltou: 'Registrar falta', cancelada: 'Cancelar aula' })[next]}</button>)}</>}</div></li>;
    })}</ul>}
    <div className="pagination"><button className="secondary" disabled={loading || busy || offset === 0} onClick={() => setOffset(value => Math.max(0, value - 20))}>Anterior</button><span>Página {offset / 20 + 1}</span><button className="secondary" disabled={loading || busy || rows.length < 20} onClick={() => setOffset(value => value + 20)}>Próxima</button></div>
    {details && <section className="status-card" aria-label="Detalhes da aula" aria-busy={Boolean(details.loading)}><h2>Detalhes · {studentName(details.row.student_id)}</h2>{details.loading ? <p role="status">Carregando histórico…</p> : <><h3>Solicitação de confirmação</h3><p className="hint">Uma mensagem enviada não significa que o aluno confirmou. Nenhuma mensagem real é enviada nesta versão.</p><ul className="record-list">{details.messages.map(message => <li key={message.id}><div><strong>{messageStatus[message.status]}</strong><p>Horário versão {message.schedule_version} · {message.attempts} tentativa(s)</p>{message.message && <p>{message.message}</p>}</div></li>)}</ul><h3>Histórico</h3><ol className="timeline">{details.history.map(event => <li key={event.id}><strong>{({ created: 'Agendamento criado', rescheduled: 'Horário alterado', confirmation_simulated: 'Mensagem simulada', ...trialStatus })[event.action] || event.action}</strong><p>{new Date(event.created_at).toLocaleString('pt-BR', { timeZone: 'America/Fortaleza' })}{event.reason ? ` · ${event.reason}` : ''}</p></li>)}</ol></>}<button className="secondary" onClick={() => { detailQuery.current?.abort(); setDetails(null); }}>Fechar detalhes</button></section>}
  </section>;
}
