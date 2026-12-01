import { useEffect, useRef, useState } from 'react';
import { createAuthApi } from '../api/auth.js';

export default function Login({ session, state, apiUrl, mode = 'student' }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [setup, setSetup] = useState(false);
  const [activation, setActivation] = useState(false);
  const [available, setAvailable] = useState(false);
  const [setupError, setSetupError] = useState(false);
  const [setupRevision, setSetupRevision] = useState(0);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const pending = useRef(false);
  const busy = saving || ['authenticating', 'signingOut'].includes(state.status);
  useEffect(() => {
    const controller = new AbortController();
    setSetupError(false);
    createAuthApi(apiUrl).request('/auth/setup', { signal: controller.signal })
      .then(result => { if (!controller.signal.aborted) setAvailable(result.available); })
      .catch(() => { if (!controller.signal.aborted) setSetupError(true); });
    return () => controller.abort();
  }, [apiUrl, setupRevision]);
  async function register(event) {
    event.preventDefault();
    if (pending.current) return;
    const form = event.currentTarget;
    const data = Object.fromEntries(new FormData(form));
    if (data.password !== data.confirmation) { setError('As senhas não coincidem.'); return; }
    pending.current = true; setSaving(true); setError('');
    try {
      await createAuthApi(apiUrl).request('/auth/setup', { method: 'POST', body: {
        name: data.name, email: data.email, password: data.password, setup_code: data.setup_code,
      } });
      setEmail(data.email); setPassword(''); setAvailable(false); setSetup(false);
      setMessage('Conta criada. Entre com seu e-mail e sua senha.');
    } catch (failure) { setError(failure.message); }
    finally { pending.current = false; setSaving(false); }
  }
  async function activateStudent(event) {
    event.preventDefault();
    if (pending.current) return;
    const data = Object.fromEntries(new FormData(event.currentTarget));
    if (data.password !== data.confirmation) { setError('As senhas não coincidem.'); return; }
    pending.current = true; setSaving(true); setError(''); setMessage('');
    try {
      await createAuthApi(apiUrl).activateStudent({
        invitation_token: data.invitation_token, email: data.email, password: data.password,
      });
      setEmail(data.email); setPassword(''); setActivation(false);
      setMessage('Acesso ativado. Entre com seu e-mail e a senha que você criou.');
    } catch (failure) { setError(failure.message); }
    finally { pending.current = false; setSaving(false); }
  }
  function submit(event) {
    event.preventDefault();
    const secret = password;
    setPassword('');
    void session.login(email, secret);
  }
  return (
    <section className="login-layout">
      <div className="intro"><p className="eyebrow">GESTÃO EM MOVIMENTO</p><h1>Seu espaço.<br /><span>Mais próximo.</span></h1><p className="description">Da primeira aula à rotina de cada aluno. Organize seu estúdio com clareza, tempo e atenção.</p><div className="movement-art" aria-hidden="true"><div className="orbit orbit-one" /><div className="orbit orbit-two" /><div className="orbit orbit-three" /><span>equilíbrio<br /><strong>em movimento.</strong></span></div><p className="intro-note">Alunos · Agenda · Financeiro · Acompanhamento</p></div>
      <section className="status-card login-card" aria-labelledby="login-title" aria-busy={busy}>
        <p className="eyebrow">SEU ESPAÇO DE TRABALHO</p><h2 id="login-title">{activation ? 'Ativar acesso de aluno' : setup ? 'Criar primeira conta' : 'Entrar no sistema'}</h2>
        <p className="hint">{mode === 'admin' ? 'Acesso administrativo do sistema.' : 'Entre com a conta de aluno fornecida pela academia.'}</p>
        {state.error && <p className="error" role="alert">{state.error}</p>}
        {error && <p className="error" role="alert">{error}</p>}
        {message && <p className="success" role="status">{message}</p>}
        {activation ? <form onSubmit={activateStudent}>
          <label htmlFor="activation-email">E-mail cadastrado na academia</label><input id="activation-email" name="email" type="email" autoComplete="username" required maxLength={254} disabled={busy} />
          <label htmlFor="activation-token">Código de convite</label><input id="activation-token" name="invitation_token" type="password" autoComplete="off" required minLength={32} maxLength={128} disabled={busy} />
          <label htmlFor="activation-password">Crie sua senha</label><input id="activation-password" name="password" type="password" autoComplete="new-password" minLength={12} maxLength={128} required disabled={busy} />
          <label htmlFor="activation-confirmation">Repita sua senha</label><input id="activation-confirmation" name="confirmation" type="password" autoComplete="new-password" minLength={12} maxLength={128} required disabled={busy} />
          <p className="hint">O convite vale por 24 horas e só pode ser usado uma vez. Use o e-mail já informado à academia.</p>
          <button disabled={busy}>{saving ? 'Ativando acesso…' : 'Ativar acesso'}</button>
          <button type="button" className="secondary" disabled={busy} onClick={() => { setActivation(false); setError(''); }}>Voltar ao login</button>
        </form> : setup ? <form onSubmit={register}>
          <label htmlFor="setup-name">Seu nome</label><input id="setup-name" name="name" autoComplete="name" required maxLength={100} disabled={busy} />
          <label htmlFor="setup-email">E-mail da conta</label><input id="setup-email" name="email" type="email" autoComplete="username" required maxLength={254} disabled={busy} />
          <label htmlFor="setup-password">Crie uma senha</label><input id="setup-password" name="password" type="password" autoComplete="new-password" minLength={12} maxLength={128} required disabled={busy} />
          <label htmlFor="setup-confirmation">Repita a senha</label><input id="setup-confirmation" name="confirmation" type="password" autoComplete="new-password" minLength={12} maxLength={128} required disabled={busy} />
          <label htmlFor="setup-code">Código local de configuração</label><input id="setup-code" name="setup_code" type="password" autoComplete="off" minLength={32} maxLength={128} required disabled={busy} aria-describedby="setup-help" />
          <p id="setup-help" className="hint">Use o código fornecido na instalação. Ele não é enviado por e-mail. Sua senha deve ter pelo menos 12 caracteres. O cadastro inicial fecha após a criação desta conta.</p>
          <button disabled={busy}>{saving ? 'Criando conta…' : 'Criar conta'}</button>
          <button type="button" className="secondary" disabled={busy} onClick={() => { setSetup(false); setError(''); }}>Voltar ao login</button>
        </form> : <form onSubmit={submit}>
          <label htmlFor="email">E-mail</label>
          <input id="email" type="email" autoComplete="username" required maxLength={254} value={email} onChange={(event) => setEmail(event.target.value)} disabled={busy} />
          <label htmlFor="password">Senha</label>
          <input id="password" type="password" autoComplete="current-password" required maxLength={128} value={password} onChange={(event) => setPassword(event.target.value)} disabled={busy} />
          <button type="submit" disabled={busy}>{busy ? 'Aguarde…' : 'Entrar'}</button>
          {busy && <p role="status" className="hint">{state.status === 'signingOut' ? 'Encerrando sessão…' : 'Validando acesso…'}</p>}
        </form>}
        {mode === 'admin' && !setup && !activation && available && <div className="setup-callout"><p>Primeiro acesso administrativo?</p><button type="button" className="secondary" disabled={busy} onClick={() => { setSetup(true); setError(''); setMessage(''); }}>Criar primeira conta</button></div>}
        {mode === 'student' && !setup && !activation && <div className="setup-callout"><p>Recebeu um convite da academia?</p><button type="button" className="secondary" disabled={busy} onClick={() => { setActivation(true); setError(''); setMessage(''); }}>Ativar acesso de aluno</button></div>}
        {!setup && !activation && <div className="setup-callout"><p>{mode === 'admin' ? 'Acesso de aluno?' : 'Equipe administrativa?'}</p><a href={mode === 'admin' ? '/' : '/adm'}>{mode === 'admin' ? 'Voltar ao portal do aluno' : 'Abrir demonstração administrativa'}</a></div>}
        {setupError && <p className="hint">Não foi possível consultar o cadastro inicial. <button type="button" className="secondary" onClick={() => setSetupRevision(value => value + 1)}>Consultar novamente</button></p>}
      </section>
    </section>
  );
}
