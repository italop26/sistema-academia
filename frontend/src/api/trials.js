export const trialStatus = { agendada: 'Agendada', confirmada: 'Confirmada', realizada: 'Realizada', cancelada: 'Cancelada', faltou: 'Faltou' };
export const messageStatus = { pending: 'Aguardando envio', sent: 'Enviada (simulação)', suppressed: 'Envio dispensado', failed: 'Falha após 3 tentativas' };
export const fortalezaDate = value => new Intl.DateTimeFormat('sv-SE', { timeZone: 'America/Fortaleza' }).format(value ? new Date(value) : new Date());
export const fortalezaTime = value => new Date(value).toLocaleTimeString('pt-BR', { timeZone: 'America/Fortaleza', hour: '2-digit', minute: '2-digit' });
export const scheduleBody = (day, start, end) => {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(day) || !/^\d{2}:\d{2}$/.test(start) || !/^\d{2}:\d{2}$/.test(end)) throw new Error('Informe data, início e término.');
  const startsAt = new Date(`${day}T${start}:00-03:00`);
  const endsAt = new Date(`${day}T${end}:00-03:00`);
  const duration = endsAt - startsAt;
  if (!Number.isFinite(duration) || duration <= 0 || duration > 4 * 3600000) throw new Error('A aula deve durar mais de zero e no máximo quatro horas, no mesmo dia.');
  return { starts_at: startsAt.toISOString(), ends_at: endsAt.toISOString() };
};
