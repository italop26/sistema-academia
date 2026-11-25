import { useEffect, useState } from 'react';
import { createAuthApi } from './api/auth.js';
import { createSession } from './auth/session.js';
import Dashboard from './components/Dashboard.jsx';
import Login from './components/Login.jsx';
import { brand } from './brand.js';

const apiUrl = import.meta.env.VITE_API_URL || '/api';
const session = createSession(createAuthApi(apiUrl));

export default function App() {
  const [state, setState] = useState(session.getState);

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

  return (
    <div className="shell">
      <a href="#main-content" className="skip-link" onClick={event => { event.preventDefault(); document.getElementById('main-content')?.focus(); }}>Pular para o conteúdo</a>
      <header className="brand"><span className="brand-mark" aria-hidden="true">a<span>p</span></span><div>{brand.name}<small>{brand.tagline}</small></div><span className="brand-caption">GESTÃO DO SEU ESPAÇO</span></header>
      {brand.demo && <p className="demo-banner">Ambiente de demonstração · dados fictícios · envios simulados</p>}
      <main id="main-content" tabIndex={-1}>
      {state.status === 'authenticated' ? <Dashboard user={state.user} session={session} apiUrl={apiUrl} />
        : ['verifying', 'verificationError'].includes(state.status)
          ? <section className="status-card"><h1>Validando sessão</h1>{state.error ? <><p role="alert" className="error">{state.error}</p><button onClick={() => session.validate()}>Tentar novamente</button><button className="secondary" onClick={() => session.logout()}>Sair</button></> : <p role="status">Aguarde…</p>}</section>
          : <Login session={session} state={state} apiUrl={apiUrl} />}
      </main>
      <footer><span>{brand.name}</span><span>Organização para cuidar de cada aluno.</span></footer>
    </div>
  );
}
