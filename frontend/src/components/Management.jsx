import { useEffect, useRef, useState } from 'react';
import { loadCollection, money, parseCents, statusLabel } from '../api/business.js';

const localDate = () => new Intl.DateTimeFormat('sv-SE', { timeZone: 'America/Fortaleza' }).format(new Date());
const dateLabel = (date) => date?.slice(0, 10).split('-').reverse().join('/') || '—';

export default function Management({ session, mode = 'finance' }) {
  const [students, setStudents] = useState([]);
  const [plans, setPlans] = useState([]);
  const [enrollments, setEnrollments] = useState([]);
  const [fees, setFees] = useState([]);
  const [adminTraining, setAdminTraining] = useState([]);
  const [trainingOptions, setTrainingOptions] = useState([]);
  const [selectedPlanId, setSelectedPlanId] = useState('');
  const [selectedProgramId, setSelectedProgramId] = useState('');
  const [studentId, setStudentId] = useState('');
  const [competence, setCompetence] = useState(localDate().slice(0, 7));
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [history, setHistory] = useState(null);
  const [studentInvitation, setStudentInvitation] = useState(null);
  const [operation, setOperation] = useState(null);
  const [reason, setReason] = useState('');
  const [amount, setAmount] = useState('');
  const query = useRef(null);
  const actionPending = useRef(false);
  const selected = students.find((student) => student.id === studentId);

  async function selectPlan(planId) {
    setSelectedPlanId(planId);
    setSelectedProgramId('');
    setTrainingOptions([]);
    if (!planId) return;
    try {
      const options = await session.request(`/admin/training/plans/${planId}/options`);
      setTrainingOptions(options);
    } catch (failure) { setError(failure.message); }
  }

  async function refresh(signal) {
    const [allStudents, allPlans, allEnrollments, allFees, allTraining] = await Promise.all([
      loadCollection(session, '/admin/students', signal),
      loadCollection(session, '/admin/plans', signal),
      studentId ? loadCollection(session, `/admin/enrollments?student_id=${studentId}`, signal) : [],
      studentId ? loadCollection(session, `/admin/monthly-fees?student_id=${studentId}&competence=${competence}`, signal) : [],
      mode === 'enrollments' && studentId
        ? loadCollection(session, `/admin/training/enrollments?student_id=${studentId}`, signal)
        : [],
    ]);
    if (signal?.aborted) return;
    setStudents(allStudents); setPlans(allPlans); setEnrollments(allEnrollments); setFees(allFees); setAdminTraining(allTraining);
  }

  useEffect(() => {
    const controller = new AbortController();
    query.current = controller;
    setLoading(true); setError(''); setHistory(null); setOperation(null); setNotice(''); setStudentInvitation(null);
    setEnrollments([]); setFees([]); setAdminTraining([]); setTrainingOptions([]);
    refresh(controller.signal).catch((failure) => {
      if (!controller.signal.aborted) setError(failure.message);
    }).finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [studentId, competence, session, mode]);

  async function act(work, message, { reload = true } = {}) {
    if (actionPending.current) return;
    actionPending.current = true;
    setBusy(true); setError(''); setNotice('');
    try {
      await work();
      if (reload) { setOperation(null); setHistory(null); setReason(''); await refresh(query.current?.signal); }
      setNotice(message);
    } catch (failure) { setError(failure.message); }
    finally { actionPending.current = false; setBusy(false); }
  }

  function submitCreate(event, kind) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = Object.fromEntries(new FormData(form));
    void act(async () => {
      if (kind === 'students') {
        await session.request('/admin/students', {
          method: 'POST', body: { name: data.name, ...(data.email ? { email: data.email } : {}) },
        });
      } else if (kind === 'plans') {
        await session.request('/admin/plans', { method: 'POST', body: {
          name: data.name, monthly_amount_cents: parseCents(data.price),
          ...(data.modality_code ? { modality_code: data.modality_code } : {}),
        } });
      } else if (kind === 'enrollments') {
        await session.request('/admin/enrollments', { method: 'POST', body: {
          student_id: studentId, plan_id: data.plan_id, starts_on: data.starts_on,
          ends_on: data.ends_on || null, due_day: Number(data.due_day),
          ...(data.training_program_id ? { training_program_id: data.training_program_id } : {}),
        } });
      }
      form.reset();
    }, 'Cadastro registrado com histórico.');
  }

  function openOperation(kind, item) {
    setOperation({ kind, item }); setHistory(null); setReason('');
    setAmount(item.amount_cents ? (item.amount_cents / 100).toFixed(2) : '');
  }

  function showHistory(kind, item) {
    void act(async () => {
      const events = await loadCollection(session, `/admin/history?entity_type=${kind}&entity_id=${item.id}`);
      setHistory({ kind, events }); setOperation(null);
    }, '', { reload: false });
  }

  function confirmOperation(event) {
    event.preventDefault();
    const { kind, item } = operation;
    const path = kind === 'pay' ? `/admin/monthly-fees/${item.id}/pay`
      : kind === 'cancel-fee' ? `/admin/monthly-fees/${item.id}/cancel`
        : kind === 'cancel-enrollment' ? `/admin/enrollments/${item.id}/cancel`
          : `/admin/${kind}/${item.id}/deactivate`;
    void act(() => session.request(path, { method: 'POST', body: kind === 'pay'
      ? { amount_cents: parseCents(amount), note: reason } : { reason } }),
    kind === 'pay' ? `Mensalidade de ${selected?.name} concluída. Pagamento e histórico registrados.`
      : 'Alteração registrada com histórico.');
  }

  return (
    <section className="management" aria-label="Gestão administrativa" aria-busy={busy || loading}>
      <h2>{{ students: 'Alunos', plans: 'Planos comerciais', enrollments: 'Matrículas', finance: 'Financeiro' }[mode]}</h2>
      <p className="description">{{ students: 'Cadastros, acesso e situação dos alunos.', plans: 'Ofertas comerciais e valores mensais.', enrollments: 'Contratos e jornadas dos alunos.', finance: 'Mensalidades emitidas e recebimentos registrados.' }[mode]}</p>
      {error && <p role="alert" className="error">{error}</p>}
      {notice && <p role="status" className="success">{notice}</p>}
      {loading && <p role="status">Carregando cadastros…</p>}
      <fieldset disabled={busy || loading}>
        <legend className="sr-only">Cadastros e cobranças</legend>
        {mode === 'students' && <form className="status-card" onSubmit={(event) => submitCreate(event, 'students')}>
            <h3>Novo aluno</h3>
            <label htmlFor="student-name">Nome do aluno</label><input id="student-name" name="name" required maxLength={100} />
            <label htmlFor="student-email">E-mail do aluno (opcional)</label><input id="student-email" name="email" type="email" maxLength={254} />
            <button>Cadastrar aluno</button>
          </form>}
        {mode === 'plans' && <form className="status-card" onSubmit={(event) => submitCreate(event, 'plans')}>
            <h3>Novo plano</h3>
            <label htmlFor="plan-name">Nome do plano</label><input id="plan-name" name="name" required maxLength={100} />
            <label htmlFor="plan-price">Mensalidade do plano (R$)</label><input id="plan-price" name="price" inputMode="decimal" placeholder="199,90" required />
            <label htmlFor="plan-modality">Modalidade (opcional)</label><select id="plan-modality" name="modality_code" defaultValue=""><option value="">Definir depois</option><option value="musculacao">Musculação</option><option value="calistenia">Calistenia</option><option value="pilates">Pilates</option></select>
            <button>Cadastrar plano</button>
          </form>}
        {mode !== 'plans' && <div className="filters">
          <div><label htmlFor="selected-student">Aluno em atendimento</label>
            <select id="selected-student" value={studentId} onChange={(event) => setStudentId(event.target.value)}>
              <option value="">Selecione um aluno</option>
              {students.map((student) => <option key={student.id} value={student.id}>{student.name}{student.email ? ` · ${student.email}` : ''}{!student.is_active ? ' (inativo)' : ''}</option>)}
            </select>
          </div>
          {mode === 'finance' && <div><label htmlFor="competence">Competência</label><input id="competence" type="month" value={competence} required onChange={(event) => { if (event.target.value) setCompetence(event.target.value); }} /></div>}
        </div>}
        {mode !== 'plans' && !students.length && !loading && <p>Nenhum aluno cadastrado.</p>}
        {mode === 'plans' && <section className="status-card"><h3>Planos cadastrados ({plans.length})</h3>
          <ul className="record-list">{plans.map((plan) => <li key={plan.id}>
            <span><strong>{plan.name}</strong> · {money(plan.monthly_amount_cents)} · {plan.modality_code || 'Modalidade não definida'} · {plan.is_active ? 'Ativo' : 'Inativo'}</span>
            <div className="actions"><button type="button" className="secondary" onClick={() => showHistory('plan', plan)}>Histórico do plano</button>
              {plan.is_active && <button type="button" className="secondary" onClick={() => openOperation('plans', plan)}>Desativar plano</button>}</div>
          </li>)}</ul>
        </section>}
        {selected && mode !== 'plans' && <>
          <div className="status-heading"><h3>Atendimento: {selected.name}</h3><div className="actions">
            {mode === 'students' && selected.is_active && selected.email && !selected.user_id && <button type="button" disabled={busy} onClick={() => void act(async () => {
              const invite = await session.request(`/admin/students/${selected.id}/access-invitation`, { method: 'POST' });
              setStudentInvitation({ studentId: selected.id, ...invite });
            }, 'Convite criado. Copie o codigo e compartilhe com este aluno.')}>Gerar acesso do aluno</button>}
            <button type="button" className="secondary" onClick={() => showHistory('student', selected)}>Histórico do aluno</button>
            {selected.is_active && <button type="button" className="secondary" onClick={() => openOperation('students', selected)}>Desativar aluno</button>}
          </div></div>
          {selected.user_id && <p className="success" role="status">Este aluno ja possui acesso ao portal.</p>}
          {studentInvitation?.studentId === selected.id && <section className="status-card" aria-label="Convite de acesso do aluno">
            <h3>Convite de uso unico</h3><p>Compartilhe este codigo somente com {selected.name}. Ele expira em 24 horas e desaparece ao sair desta tela.</p>
            <label htmlFor="student-invitation-token">Codigo de ativacao</label>
            <input id="student-invitation-token" type="text" readOnly value={studentInvitation.invitation_token} onFocus={event => event.target.select()} />
            <p className="hint">Vencimento: {new Date(studentInvitation.expires_at).toLocaleString('pt-BR', { timeZone: 'America/Fortaleza' })}. O codigo pode ser usado uma vez para criar a conta vinculada a este cadastro.</p>
          </section>}
          {mode === 'enrollments' && <><form className="status-card" onSubmit={(event) => submitCreate(event, 'enrollments')}>
            <h3>Nova matrícula</h3>
            <label htmlFor="enrollment-plan">Plano da matrícula</label>
            <select id="enrollment-plan" name="plan_id" value={selectedPlanId} onChange={(event) => void selectPlan(event.target.value)} required><option value="" disabled>Selecione um plano ativo</option>
              {plans.filter((plan) => plan.is_active).map((plan) => <option key={plan.id} value={plan.id}>{plan.name} · {money(plan.monthly_amount_cents)}</option>)}
            </select>
            {trainingOptions.length > 0 ? <>
              <label htmlFor="enrollment-training">Jornada liberada pelo plano</label>
              <select id="enrollment-training" name="training_program_id" value={selectedProgramId} onChange={(event) => setSelectedProgramId(event.target.value)}>
                <option value="">Deixar aluno escolher depois</option>
                {trainingOptions.map((option) => <option key={option.program_id} value={option.program_id}>{option.program.name}{option.is_recommended ? ' · recomendada' : ''}</option>)}
              </select>
              <p className="hint">Se não escolher aqui, a jornada recomendada inicia automaticamente. O aluno pode trocar a recomendação antes de concluir o primeiro treino.</p>
            </> : selectedPlanId && <p className="hint">Este plano ainda não tem jornadas associadas. A matrícula será registrada sem jornada até a equipe configurar as opções.</p>}
            <div className="management-grid">
              <div><label htmlFor="starts-on">Início da matrícula</label><input id="starts-on" name="starts_on" type="date" defaultValue={localDate()} required /></div>
              <div><label htmlFor="ends-on">Fim da matrícula (opcional)</label><input id="ends-on" name="ends_on" type="date" /></div>
              <div><label htmlFor="due-day">Dia do vencimento</label><input id="due-day" name="due_day" type="number" min="1" max="31" step="1" defaultValue="10" required /></div>
            </div>
            <p className="hint">O valor é preservado na matrícula. Meses curtos usam o último dia disponível; não há cobrança proporcional.</p>
            <button disabled={!selected.is_active || !plans.some((plan) => plan.is_active)}>Matricular aluno</button>
          </form>
          <h3>Matrículas do aluno</h3>
          {!enrollments.length && <p>Nenhuma matrícula para este aluno.</p>}
          <ul className="record-list">{enrollments.map((enrollment) => <li key={enrollment.id}>
            <span><strong>{plans.find((plan) => plan.id === enrollment.plan_id)?.name || 'Plano'}</strong> · {money(enrollment.amount_cents)} · {enrollment.status === 'ativa' ? 'Ativa' : 'Cancelada'}<br />Início em {dateLabel(enrollment.starts_on)} · Vencimento dia {enrollment.due_day}
              {adminTraining.find((entry) => entry.enrollment_id === enrollment.id)?.assigned_program && <><br />Jornada: {adminTraining.find((entry) => entry.enrollment_id === enrollment.id).assigned_program.name}</>}
              {!adminTraining.find((entry) => entry.enrollment_id === enrollment.id)?.assigned_program && <><br />Jornada: aluno escolherá entre as opções liberadas</>}
              {adminTraining.find((entry) => entry.enrollment_id === enrollment.id)?.workout_history?.length > 0 && <details className="workout-history admin-workout-history">
                <summary>Histórico de treinos ({adminTraining.find((entry) => entry.enrollment_id === enrollment.id).workout_history.length})</summary>
                <ol>{adminTraining.find((entry) => entry.enrollment_id === enrollment.id).workout_history.map((entry) => <li key={entry.id}>{entry.program_name} · {entry.day_name} · {new Date(entry.completed_at.endsWith('Z') || /[+-]\d\d:\d\d$/.test(entry.completed_at) ? entry.completed_at : `${entry.completed_at}Z`).toLocaleString('pt-BR', { timeZone: 'America/Fortaleza' })}</li>)}</ol>
              </details>}
            </span>
            <div className="actions"><button type="button" className="secondary" onClick={() => showHistory('enrollment', enrollment)}>Histórico da matrícula</button>
              {enrollment.status === 'ativa' && <button type="button" className="secondary" onClick={() => openOperation('cancel-enrollment', enrollment)}>Cancelar matrícula</button>}
            </div>
          </li>)}</ul>
          </>}
          {mode === 'finance' && <>
          <h3>Mensalidades de {selected.name} · {competence}</h3>
          <div className="status-card fee-generation"><h4>Emitir mensalidade da competência</h4>
            {enrollments.filter((enrollment) => enrollment.status === 'ativa').length ? <div className="record-list">{enrollments.filter((enrollment) => enrollment.status === 'ativa').map((enrollment) => <div key={enrollment.id}>
              <span>{plans.find((plan) => plan.id === enrollment.plan_id)?.name || 'Plano'} · {money(enrollment.amount_cents)}</span>
              <button type="button" className="secondary" disabled={busy} onClick={() => void act(() => session.request('/admin/monthly-fees/generate', { method: 'POST', body: { enrollment_id: enrollment.id, competence } }), 'Mensalidade emitida ou já existente para esta competência.')}>Emitir / consultar</button>
            </div>)}</div> : <p>Não há matrícula ativa para este aluno.</p>}
            <p className="hint">A emissão usa o valor registrado na matrícula e não duplica uma mensalidade da mesma competência.</p>
          </div>
          {!fees.length && <p>Nenhuma mensalidade nesta competência.</p>}
          <div className="table-scroll"><table><caption className="sr-only">Mensalidades do aluno selecionado</caption>
            <thead><tr><th>Competência</th><th>Vencimento</th><th>Valor</th><th>Situação</th><th>Ações</th></tr></thead>
            <tbody>{fees.map((fee) => <tr key={fee.id}>
              <td>{fee.competence}</td><td>{dateLabel(fee.due_on)}</td><td>{money(fee.amount_cents)}</td>
              <td><span className={`badge ${fee.completed ? 'available' : fee.status === 'vencida' ? 'overdue' : ''}`}>{statusLabel(fee)}</span></td>
              <td><div className="actions"><button type="button" className="secondary" onClick={() => showHistory('monthly_fee', fee)}>Histórico</button>
                {['pendente', 'vencida'].includes(fee.status) && <><button type="button" onClick={() => openOperation('pay', fee)}>Registrar pagamento</button><button type="button" className="secondary" onClick={() => openOperation('cancel-fee', fee)}>Cancelar mensalidade</button></>}
              </div></td>
            </tr>)}</tbody>
          </table></div></>}
          {mode === 'students' && <p><a href="#/matriculas">Abrir matrículas de {selected.name} →</a></p>}
        </>}
        {operation && <form className="status-card operation" onSubmit={confirmOperation} aria-label="Confirmar alteração">
          <h3>{operation.kind === 'pay' ? 'Confirmar pagamento manual' : 'Confirmar alteração'}</h3>
          <p>{operation.kind === 'pay' || operation.kind === 'cancel-fee'
            ? `${operation.item.student_name} · ${operation.item.competence} · ${money(operation.item.amount_cents)}`
            : operation.item.name || selected?.name}</p>
          {operation.kind === 'pay' && <><label htmlFor="paid-amount">Valor recebido (R$)</label><input id="paid-amount" inputMode="decimal" value={amount} onChange={(event) => setAmount(event.target.value)} required /></>}
          <label htmlFor="operation-reason">{operation.kind === 'pay' ? 'Observação do recebimento' : 'Motivo da alteração'}</label>
          <textarea id="operation-reason" minLength={3} maxLength={500} value={reason} onChange={(event) => setReason(event.target.value)} required />
          <p className="hint">{operation.kind === 'pay' ? 'Confirme somente após verificar o recebimento. Esta ação conclui apenas esta mensalidade e não permite cancelamento direto posterior.' : 'O histórico será preservado. Cancelar uma matrícula não cancela mensalidades já emitidas.'}</p>
          <div className="actions"><button>Confirmar registro</button><button type="button" className="secondary" onClick={() => setOperation(null)}>Voltar</button></div>
        </form>}
        {history && <section className="status-card" aria-label="Histórico de alterações"><h3>Histórico de alterações</h3>
          {!history.events.length && <p>Nenhuma alteração registrada.</p>}
          <ol>{history.events.map((entry) => <li key={entry.id}>
            <strong>{{ created: 'Cadastro', deactivated: 'Desativação', cancelled: 'Cancelamento', issued: 'Emissão', paid: 'Pagamento concluído' }[entry.action] || entry.action}</strong>
            {' · '}{new Date(entry.created_at.endsWith('Z') || /[+-]\d\d:\d\d$/.test(entry.created_at) ? entry.created_at : `${entry.created_at}Z`).toLocaleString('pt-BR', { timeZone: 'America/Fortaleza' })}
            <p>Responsável: {entry.actor_type === 'system' ? 'Sistema' : entry.actor_id}{entry.reason ? ` · ${entry.reason}` : ''}</p>
            {entry.after.amount_cents && <p>Valor registrado: {money(entry.after.amount_cents)}</p>}
          </li>)}</ol>
          <button type="button" className="secondary" onClick={() => setHistory(null)}>Fechar histórico</button>
        </section>}
      </fieldset>
      {error && <button type="button" disabled={busy || loading} onClick={() => act(async () => {}, 'Dados atualizados.')}>Atualizar dados</button>}
    </section>
  );
}
