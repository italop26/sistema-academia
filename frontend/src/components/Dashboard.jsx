import { useEffect, useState } from 'react';
import Management from './Management.jsx';
import NotificationsPanel from './NotificationsPanel.jsx';
import AttendancePanel from './AttendancePanel.jsx';
import FollowupsPanel from './FollowupsPanel.jsx';
import TrialClassesPanel from './TrialClassesPanel.jsx';
import Overview from './Overview.jsx';
import TrainingAdminPanel from './TrainingAdminPanel.jsx';
import { brand } from '../brand.js';

const pages = [
  ['visao-geral', 'Visão geral', '01'], ['alunos', 'Alunos', '02'],
  ['planos', 'Planos comerciais', '03'], ['matriculas', 'Matrículas', '04'],
  ['treinos', 'Exercícios e jornadas', '05'], ['financeiro', 'Financeiro', '06'],
  ['frequencia', 'Frequência', '07'], ['acompanhamento', 'Acompanhamento', '08'],
  ['aulas', 'Aulas experimentais', '09'],
];
const currentPage = () => location.hash.replace(/^#\/?/, '') || 'visao-geral';

export default function Dashboard({ user, session, apiUrl }) {
  const [page, setPage] = useState(currentPage);
  useEffect(() => {
    const navigate = () => { setPage(currentPage()); document.getElementById('main-content')?.focus(); };
    window.addEventListener('hashchange', navigate);
    return () => window.removeEventListener('hashchange', navigate);
  }, []);
  const selected = pages.find(([id]) => id === page);
  useEffect(() => { document.title = `${selected?.[1] || 'Página não encontrada'} · ${brand.name}`; }, [page]);
  return <div className="workspace">
    <aside className="sidebar"><p className="eyebrow">SEU ESTÚDIO</p>
      <nav aria-label="Navegação principal">{pages.map(([id, label, number]) => <a key={id} href={`#/${id}`} aria-current={page === id ? 'page' : undefined}><span aria-hidden="true">{number}</span>{label}</a>)}</nav>
      <div className="sidebar-note"><span className="small-dot" />Cada aluno tem uma história.<br />Acompanhe de perto.</div>
    </aside>
    <div className="page-content">
      <header className="panel-heading"><div><p className="eyebrow">ÁREA ADMINISTRATIVA</p><h1>{selected?.[1] || 'Página não encontrada'}</h1><p className="description">Olá, {user.name}. Vamos cuidar do seu espaço.</p></div><button className="secondary" onClick={() => session.logout()}>Sair</button></header>
      {page === 'visao-geral' && <Overview session={session} apiUrl={apiUrl} />}
      {page === 'alunos' && <Management key="students" session={session} mode="students" />}
      {page === 'planos' && <Management key="plans" session={session} mode="plans" />}
      {page === 'matriculas' && <Management key="enrollments" session={session} mode="enrollments" />}
      {page === 'treinos' && <TrainingAdminPanel session={session} />}
      {page === 'financeiro' && <><Management key="finance" session={session} mode="finance" /><NotificationsPanel session={session} /></>}
      {page === 'frequencia' && <AttendancePanel session={session} />}
      {page === 'acompanhamento' && <FollowupsPanel session={session} userId={user.id} />}
      {page === 'aulas' && <TrialClassesPanel session={session} />}
      {!selected && <section className="status-card"><p>Este endereço não corresponde a uma página.</p><a href="#/visao-geral">Voltar à visão geral</a></section>}
    </div>
  </div>;
}
