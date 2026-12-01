import { useEffect, useState } from 'react';
import { createAuthApi } from './api/auth.js';
import { createSession } from './auth/session.js';
import Dashboard from './components/Dashboard.jsx';
import Login from './components/Login.jsx';
import StudentPortal from './components/StudentPortal.jsx';
import { brand } from './brand.js';

const apiUrl = import.meta.env.VITE_API_URL || '/api';
const session = createSession(createAuthApi(apiUrl));

export default function App() {
  const [state, setState] = useState(session.getState);
  const [area, setArea] = useState(() => location.pathname.replace(/\/+$/, '') === '/adm' ? 'admin' : 'student');

  useEffect(() => {
    const unsubscribe = session.subscribe(setState);
    const validate = () => { session.checkExpiration(); };
    const onVisibility = () => { if (!document.hidden) validate(); };
    window.addEventListener('focus', validate);
    document.addEventListener('visibilitychange', onVisibility);
    return () => {
      unsubscribe();
      window.removeEventListener('focus', validate);
      document.removeEventListener('visibilitychange', onVisibility);
    };
  }, []);

  useEffect(() => {
    const syncArea = () => setArea(location.pathname.replace(/\/+$/, '') === '/adm' ? 'admin' : 'student');
    window.addEventListener('popstate', syncArea);
    return () => window.removeEventListener('popstate', syncArea);
  }, []);

  useEffect(() => {
    if (state.status !== 'authenticated') return;
    const destination = state.user.role === 'admin' ? 'admin' : 'student';
    if (destination === area) return;
    window.history.replaceState(null, '', destination === 'admin' ? '/adm' : '/');
    setArea(destination);
  }, [state.status, state.user?.role, area]);

  return (
    <div className="shell">
      <a href="#main-content" className="skip-link" onClick={event => { event.preventDefault(); document.getElementById('main-content')?.focus(); }}>Pular para o conteúdo</a>
      <header className="brand"><span className="brand-mark" aria-hidden="true">a<span>p</span></span><div>{brand.name}<small>{brand.tagline}</small></div><span className="brand-caption">GESTÃO DO SEU ESPAÇO</span></header>
      {brand.demo && <p className="demo-banner">Ambiente de demonstração · dados fictícios · envios simulados</p>}
      <main id="main-content" tabIndex={-1}>
      {state.status === 'authenticated' ? state.user.role === 'member' && area === 'student'
        ? <StudentPortal user={state.user} session={session} />
        : state.user.role === 'admin' && area === 'admin'
          ? <Dashboard user={state.user} session={session} apiUrl={apiUrl} />
          : <section className="status-card"><p role="status">Abrindo sua área…</p></section>
        : ['verifying', 'verificationError'].includes(state.status)
          ? <section className="status-card"><h1>Validando sessão</h1>{state.error ? <><p role="alert" className="error">{state.error}</p><button onClick={() => session.validate()}>Tentar novamente</button><button className="secondary" onClick={() => session.logout()}>Sair</button></> : <p role="status">Aguarde…</p>}</section>
          : <Login session={session} state={state} apiUrl={apiUrl} mode={area} />}
      </main>
      <footer><span>{brand.name}</span><span>Organização para cuidar de cada aluno.</span></footer>
    </div>
  );
}
