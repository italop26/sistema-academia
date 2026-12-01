export class ApiError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}

const messages = {
  student_access_unavailable: 'Confira se o aluno esta ativo, tem e-mail cadastrado e ainda nao possui acesso.',
  student_access_exists: 'Este aluno ja possui acesso ao portal.',
  student_invitation_invalid: 'Convite invalido ou expirado. Peca um novo convite a academia.',
  forbidden: 'Sua conta nao tem permissao para acessar esta area.',
  setup_denied: 'Código local de configuração inválido ou cadastro inicial indisponível.',
  admin_exists: 'A primeira conta já foi criada. Use o login para entrar.',
  user_conflict: 'Este e-mail já está cadastrado.',
  schedule_conflict: 'Já existe uma aula nesse intervalo. Escolha outro horário.',
  past_schedule: 'Escolha um horário futuro.',
  request_conflict: 'Esta solicitação já foi usada com outros dados. Atualize a agenda.',
  stale_version: 'A aula mudou. Atualize a agenda antes de continuar.',
  closed_trial: 'Esta aula já foi finalizada.',
  started_trial: 'A aula já começou e não pode ser reagendada.',
  inactive_student: 'Selecione um aluno ativo.',
  same_schedule: 'Informe um novo intervalo para reagendar.',
  invalid_confirmation: 'Aula indisponível para confirmação.',
  future_outcome: 'Aguarde o início da aula para registrar o resultado.',
  invalid_period: 'Confira o período informado.',
  absence_disabled: 'A detecção de ausências está desativada.',
  followup_changed: 'O acompanhamento foi atualizado. Atualize a lista antes de continuar.',
  attendance_ineligible: 'Aluno sem matrícula disponível para presença. Confira a vigência e as suspensões.',
  idempotency_conflict: 'Esta operação já foi registrada com dados diferentes. Atualize a consulta.',
  automation_disabled: 'A automação financeira está desativada.',
  reminder_not_retryable: 'Este lembrete não permite reabrir tentativas.',
  record_conflict: 'Registro duplicado ou relacionamento inválido.',
  not_found: 'O registro não foi encontrado.',
  inactive_record: 'Aluno e plano devem estar ativos.',
  invalid_competence: 'A competência deve estar dentro da vigência da matrícula ativa.',
  amount_mismatch: 'O valor informado difere do valor da mensalidade.',
  invalid_transition: 'Esta alteração não é permitida para o estado atual do registro.',
  database_busy: 'O banco está ocupado. Tente novamente.',
};

export function createHttpClient(baseUrl = '/api', fetcher = fetch) {
  return async function request(path, { token, body, signal, method = 'GET' } = {}) {
    const timeout = AbortSignal.timeout(10000);
    let response;
    try {
      response = await fetcher(`${baseUrl.replace(/\/$/, '')}${path}`, {
        method, signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
        headers: { ...(body ? { 'Content-Type': 'application/json' } : {}),
          ...(token ? { Authorization: `Bearer ${token}` } : {}) },
        ...(body ? { body: JSON.stringify(body) } : {}),
        cache: 'no-store', credentials: 'omit',
      });
    } catch (error) {
      if (signal?.aborted) throw error;
      throw new ApiError(0, 'Não foi possível acessar a API. Tente novamente.');
    }
    if (!response.ok) {
      let code;
      try { code = (await response.json())?.error?.code; } catch { /* Use a generic message. */ }
      const generic = response.status === 401 ? 'E-mail ou senha inválidos.'
        : response.status === 403 ? 'Este acesso exige uma conta de administrador.'
          : response.status === 422 ? 'Confira os dados informados.'
            : 'Serviço indisponível. Tente novamente.';
      // Whitelist local messages; never echo arbitrary proxy/provider response bodies.
      throw new ApiError(response.status, messages[code] || generic);
    }
    if (response.status === 204) return null;
    try { return await response.json(); } catch {
      throw new ApiError(502, 'A API retornou uma resposta inválida.');
    }
  };
}
