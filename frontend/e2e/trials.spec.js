import { readFileSync } from 'node:fs';
import { randomUUID } from 'node:crypto';
import { expect, test } from '@playwright/test';

const credentials = JSON.parse(readFileSync(process.env.E2E_CREDENTIALS, 'utf8'));

test('agenda cria, impede conflito, confirma, reagenda e cancela com histórico', async ({ page, request }) => {
  const auth = await request.post('/api/auth/login', { data: { email: credentials.email, password: credentials.password } });
  const headers = { Authorization: `Bearer ${(await auth.json()).access_token}` };
  const name = `Experimental ${randomUUID()}`;
  const created = await request.post('/api/admin/students', { headers, data: { name } });
  expect(created.ok()).toBe(true);
  const student = await created.json();
  await page.goto('/#/aulas');
  await page.getByLabel('E-mail', { exact: true }).fill(credentials.email);
  await page.getByLabel('Senha', { exact: true }).fill(credentials.password);
  await page.getByRole('button', { name: 'Entrar', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Agendar aula', exact: true })).toBeEnabled();
  const day = new Intl.DateTimeFormat('sv-SE', { timeZone: 'America/Fortaleza' }).format(new Date(Date.now() + 3 * 86400000));
  async function form() {
    await page.getByRole('button', { name: 'Agendar aula', exact: true }).click();
    await page.getByLabel('Aluno da aula', { exact: true }).selectOption(student.id);
    await page.getByLabel('Data da aula', { exact: true }).fill(day);
    await page.getByLabel('Início', { exact: true }).fill('09:00');
    await page.getByLabel('Término', { exact: true }).fill('10:00');
    await page.getByRole('button', { name: 'Salvar agendamento', exact: true }).click();
  }
  await form();
  const row = page.locator('.trial-card').filter({ hasText: name });
  await expect(row).toContainText('Agendada');
  await form();
  await expect(page.getByRole('alert')).toContainText('Já existe uma aula');
  await page.getByRole('button', { name: 'Voltar à agenda', exact: true }).click();
  await row.getByRole('button', { name: 'Registrar confirmação' }).click();
  await page.getByLabel('Observação da alteração').fill('Aluno confirmou por contato administrativo');
  await page.getByRole('button', { name: 'Confirmar alteração', exact: true }).click();
  await expect(row).toContainText('Confirmada');
  await row.getByRole('button', { name: 'Reagendar', exact: true }).click();
  await page.getByLabel('Início', { exact: true }).fill('11:00');
  await page.getByLabel('Término', { exact: true }).fill('12:00');
  await page.getByLabel('Motivo do reagendamento').fill('Aluno pediu mudança de horário');
  await page.getByRole('button', { name: 'Salvar novo horário' }).click();
  await expect(row).toContainText('11:00');
  await expect(row).toContainText('Agendada');
  await row.getByRole('button', { name: 'Cancelar aula' }).click();
  await page.getByLabel('Observação da alteração').fill('Cancelamento solicitado pelo aluno');
  await page.getByRole('button', { name: 'Confirmar alteração', exact: true }).click();
  await expect(row).toContainText('Cancelada');
  await row.getByRole('button', { name: 'Detalhes', exact: true }).click();
  const details = page.getByRole('region', { name: 'Detalhes da aula' });
  await expect(details).toContainText('Horário alterado');
  await expect(details).toContainText('Cancelamento solicitado pelo aluno');
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

test('novas páginas respondem à navegação, preservam acesso e cabem no celular', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel('E-mail', { exact: true }).fill(credentials.email);
  await page.getByLabel('Senha', { exact: true }).fill(credentials.password);
  await page.getByRole('button', { name: 'Entrar', exact: true }).click();
  const pages = ['Visão geral', 'Alunos e planos', 'Matrículas e financeiro', 'Frequência', 'Acompanhamento', 'Aulas experimentais'];
  for (const [index, label] of pages.entries()) {
    await page.getByRole('navigation').getByRole('link', { name: label }).click();
    await expect(page.getByRole('heading', { name: label, exact: true, level: 1 })).toBeVisible();
    await expect(page.locator('[aria-busy="true"]')).toHaveCount(0);
    await expect(page.getByRole('alert')).toHaveCount(0);
    if (process.env.E2E_ARTIFACT_DIR) {
      await page.setViewportSize({ width: 1440, height: 1000 });
      await page.screenshot({ path: `${process.env.E2E_ARTIFACT_DIR}/page-${index}-desktop.png`, fullPage: true });
    }
    await page.setViewportSize({ width: 390, height: 844 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    if (process.env.E2E_ARTIFACT_DIR) await page.screenshot({ path: `${process.env.E2E_ARTIFACT_DIR}/page-${index}-mobile.png`, fullPage: true });
  }
});

test('Beat e worker registram uma única confirmação simulada na janela de 24 horas', async ({ request }) => {
  test.skip(process.env.AUTOMATION_RUNTIME_TESTS !== '1', 'Exige Beat e worker isolados.');
  const auth = await request.post('/api/auth/login', { data: { email: credentials.email, password: credentials.password } });
  const headers = { Authorization: `Bearer ${(await auth.json()).access_token}` };
  const studentResponse = await request.post('/api/admin/students', { headers, data: { name: `Worker experimental ${randomUUID()}` } });
  const student = await studentResponse.json();
  const start = new Date(Date.now() + 2 * 3600000);
  const created = await request.post('/api/admin/trial-classes', { headers, data: {
    student_id: student.id, request_key: randomUUID(), starts_at: start.toISOString(), ends_at: new Date(+start + 1800000).toISOString(),
  } });
  expect(created.ok()).toBe(true);
  const row = await created.json();
  const read = async () => (await (await request.get(`/api/admin/trial-classes/${row.id}/messages`, { headers })).json())[0];
  await expect.poll(async () => (await read()).status, { timeout: 20000 }).toBe('sent');
  const message = await read();
  expect(message.message).toContain('SIMULAÇÃO');
  expect(message.attempts).toBe(1);
  // Cancellation after the receipt must preserve the history and cannot generate another message.
  const cancelled = await request.post(`/api/admin/trial-classes/${row.id}/status`, { headers, data: { status: 'cancelada', expected_version: 1, reason: 'Encerramento do cenário operacional' } });
  expect(cancelled.ok()).toBe(true);
  expect((await read()).receipt).toBe(message.receipt);
});
