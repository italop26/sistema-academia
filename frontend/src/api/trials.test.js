import test from 'node:test';
import assert from 'node:assert/strict';
import { scheduleBody, fortalezaDate } from './trials.js';
import { createHttpClient } from './http.js';

test('horário da agenda usa Fortaleza independentemente do fuso do navegador', () => {
  assert.deepEqual(scheduleBody('2028-02-10', '09:00', '10:00'), {
    starts_at: '2028-02-10T12:00:00.000Z', ends_at: '2028-02-10T13:00:00.000Z',
  });
  assert.equal(fortalezaDate('2028-02-11T02:59:00Z'), '2028-02-10');
});
test('intervalos vazios, invertidos e longos são rejeitados', () => {
  for (const end of ['08:00', '09:00', '14:00']) assert.throws(() => scheduleBody('2028-02-10', '09:00', end));
  assert.throws(() => scheduleBody('', '09:00', '10:00'));
});
test('conflito da agenda tem mensagem específica sem expor detalhes do servidor', async () => {
  const request = createHttpClient('/api', async () => new Response(JSON.stringify({
    error: { code: 'schedule_conflict', message: 'private server detail' },
  }), { status: 409 }));
  await assert.rejects(request('/admin/trial-classes'), error => error.status === 409 && error.message.startsWith('Já existe uma aula') && !error.message.includes('private'));
});
