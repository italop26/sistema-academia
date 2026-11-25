import { useEffect, useState } from 'react';
import { fetchHealth } from '../api/health.js';
import { loadCollection, money } from '../api/business.js';

export default function Overview({ session, apiUrl }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setError(''); setData(null);
    const competence = new Intl.DateTimeFormat('sv-SE', { timeZone: 'America/Fortaleza' }).format(new Date()).slice(0, 7);
    Promise.all([
      loadCollection(session, '/admin/students', controller.signal),
      loadCollection(session, '/admin/enrollments', controller.signal),
      loadCollection(session, `/admin/monthly-fees?competence=${competence}`, controller.signal),
      loadCollection(session, '/admin/trial-classes', controller.signal),
      fetchHealth(apiUrl, { signal: controller.signal }),
    ]).then(([students, enrollments, fees, trials, health]) => {
      if (!controller.signal.aborted) setData({ students, enrollments, fees, trials, health, competence });
    }).catch(failure => { if (!controller.signal.aborted) setError(failure.message || 'Não foi possível carregar o resumo.'); });
    return () => controller.abort();
  }, [session, apiUrl, revision]);
  if (error) return <section className="status-card"><p className="error" role="alert">{error}</p><button onClick={() => setRevision(value => value + 1)}>Tentar novamente</button></section>;
  if (!data) return <section className="status-card" aria-busy="true"><p role="status">Preparando a visão do seu espaço…</p></section>;
  const upcoming = data.trials.filter(row => ['agendada', 'confirmada'].includes(row.status) && new Date(row.starts_at) > new Date());
  const completed = data.trials.filter(row => row.status === 'realizada');
  const attendedStudents = [...new Set(completed.map(row => row.student_id))];
  const converted = attendedStudents.filter(id => data.enrollments.some(enrollment => enrollment.student_id === id && enrollment.status === 'ativa'
    && completed.some(trial => trial.student_id === id && enrollment.starts_on >= new Intl.DateTimeFormat('sv-SE', { timeZone: 'America/Fortaleza' }).format(new Date(trial.starts_at))))).length;
  const outstanding = data.fees.filter(fee => ['pendente', 'vencida'].includes(fee.status)).reduce((total, fee) => total + fee.amount_cents, 0);
  return <>
    <section className="overview-hero"><div><p className="eyebrow">DO PRIMEIRO CONTATO À ROTINA</p><h2>Um bom começo.<br />Um cuidado contínuo.</h2><p>Acompanhe as próximas aulas e mantenha cada etapa organizada.</p><a className="button-link accent" href="#/aulas">Agendar aula experimental <span aria-hidden="true">↗</span></a></div><div className="hero-symbol" aria-hidden="true"><span /><span /><span /></div></section>
    <div className="metric-grid" aria-label="Resumo dos cadastros">
      <article><span>Alunos ativos</span><strong>{data.students.filter(row => row.is_active).length}</strong><a href="#/alunos">Ver cadastros ↗</a></article>
      <article><span>Matrículas ativas</span><strong>{data.enrollments.filter(row => row.status === 'ativa').length}</strong><a href="#/financeiro">Ver matrículas ↗</a></article>
      <article><span>Próximas experimentais</span><strong>{upcoming.length}</strong><a href="#/aulas">Abrir agenda ↗</a></article>
      <article><span>A receber · {data.competence}</span><strong className="money-metric">{money(outstanding)}</strong><a href="#/financeiro">Ver financeiro ↗</a></article>
    </div>
    <div className="overview-columns"><section className="status-card"><p className="eyebrow">JORNADA DO ALUNO</p><h2>Da experiência à matrícula</h2><div className="journey"><div><strong>{data.trials.length}</strong><span>Aulas cadastradas</span></div><div><strong>{attendedStudents.length}</strong><span>Alunos que participaram</span></div><div><strong>{converted}</strong><span>Com matrícula após a aula</span></div></div><p className="hint">Considera matrícula ativa com início na data da aula realizada ou depois dela. Não atribui a matrícula automaticamente à aula.</p></section>
    <section className="status-card"><p className="eyebrow">PRÓXIMOS ENCONTROS</p><h2>Na agenda</h2>{!upcoming.length ? <p className="empty-state">Sua próxima experiência começa com um agendamento.</p> : <ul className="record-list">{upcoming.slice(0, 3).map(row => <li key={row.id}><div><strong>{data.students.find(student => student.id === row.student_id)?.name || 'Aluno'}</strong><p>{new Date(row.starts_at).toLocaleString('pt-BR', { timeZone: 'America/Fortaleza', dateStyle: 'short', timeStyle: 'short' })}</p></div><span className="badge">{row.status === 'confirmada' ? 'Confirmada' : 'Agendada'}</span></li>)}</ul>}<a href="#/aulas">Ver agenda completa →</a></section></div>
    <details className="status-card"><summary>Disponibilidade dos serviços</summary><dl><div><dt>API</dt><dd>{data.health.status === 'ok' ? 'Conectada' : 'Indisponível'}</dd></div><div><dt>Banco de dados</dt><dd>{data.health.database === 'ok' ? 'Conectado' : 'Indisponível'}</dd></div><div><dt>Fila de automações</dt><dd>{data.health.redis === 'ok' ? 'Conectada' : 'Indisponível'}</dd></div></dl><p className="hint">A conectividade da fila não indica execução de automações.</p><button onClick={() => setRevision(value => value + 1)}>Verificar novamente</button></details>
  </>;
}
