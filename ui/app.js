'use strict';

const $ = id => document.getElementById(id);
const paths = {
  gauge: 'M3 19a10 10 0 1 1 18 0H3ZM12 14l4-5M6 13h.1M8 8h.1M12 6h.1M18 13h.1',
  history: 'M3 12a9 9 0 1 0 2.6-6.4L3 8m0-5v5h5m4 0v5l3 2',
  help: 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M9 9a3 3 0 1 1 4.7 2.5Q12 12.5 12 14m0 3h.01',
  moon: 'M21 13A9 9 0 1 1 11 3a7.2 7.2 0 0 0 10 10Z',
  sun: 'M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1',
  play: 'M6 4.9Q6 2 8.6 3.6l11.5 7q2 1.4 0 2.8l-11.5 7Q6 22 6 19Z',
  stop: 'M6 4h12q2 0 2 2v12q0 2-2 2H6q-2 0-2-2V6q0-2 2-2Z',
  sliders: 'M3 6h4m4 0h10M3 12h10m4 0h4M3 18h4m4 0h10M11 6a2 2 0 1 1-4 0 2 2 0 1 1 4 0m6 6a2 2 0 1 1-4 0 2 2 0 1 1 4 0m-6 6a2 2 0 1 1-4 0 2 2 0 1 1 4 0',
  search: 'M18 10.5A7.5 7.5 0 1 1 3 10.5a7.5 7.5 0 1 1 15 0Zm-2 5.5 5 5',
  filter: 'M2 5h20m-17 7h14m-11 7h8',
  down: 'M6 9l6 6 6-6', up: 'M6 15l6-6 6 6', right: 'M9 6l6 6-6 6', left: 'M15 6l-6 6 6 6',
  plus: 'M12 4v16M4 12h16', x: 'M6 6l12 12M6 18 18 6',
  sort: 'M8 20V4m-4 4 4-4 4 4m4-4v16m-4-4 4 4 4-4',
  copy: 'M9 11q0-2 2-2h8q2 0 2 2v8q0 2-2 2h-8q-2 0-2-2ZM15 6V5q0-2-2-2H5Q3 3 3 5v8q0 2 2 2h1',
  globe: 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M2 12h20M12 2c-6 5-6 15 0 20 6-5 6-15 0-20Z',
  server: 'M5 3h14q2 0 2 2v3q0 2-2 2H5q-2 0-2-2V5q0-2 2-2Zm0 11h14q2 0 2 2v3q0 2-2 2H5q-2 0-2-2v-3q0-2 2-2ZM7 6.5h.3M7 17.5h.3',
  shield: 'M12 2Q8 5 4 5v7q0 6 8 10 8-4 8-10V5q-4 0-8-3Zm-4 10 3 3 5-6',
  download: 'M12 3v12m-5-5 5 5 5-5M4 16v3q0 2 2 2h12q2 0 2-2v-3',
  refresh: 'M3 10a9 9 0 0 1 15-5l3 3m0-5v5h-5m5 6a9 9 0 0 1-15 5l-3-3m0 5v-5h5',
  bolt: 'M14 2 4 14h7l-1 8 10-12h-7Z',
};

function icon(name) {
  const solid = name === 'play' || name === 'stop';
  return `<svg class="ico" viewBox="0 0 24 24" fill="${solid ? 'currentColor' : 'none'}" stroke="${solid ? 'none' : 'currentColor'}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[name]}"/></svg>`;
}
document.querySelectorAll('[data-icon]').forEach(el => { el.outerHTML = icon(el.dataset.icon); });

const logos = {
  Cloudflare: ['orange', '<path fill="#fa8015" d="M1 18a5 5 0 0 1 3.6-6 4 4 0 0 1 3-.1 6.7 6.7 0 0 1 13-1.6l-2 4H9l8 1.3.8 2.4Z"/><path fill="#ffb135" d="M18.5 18l1-2.7-1.2-.8 2-3A4.6 4.6 0 0 1 24 18Z"/>'],
  Google: ['google', '<path fill="#4285f4" d="M22.6 12.2c0-.8-.1-1.5-.2-2.2H12v4.2h5.9a5.1 5.1 0 0 1-2.2 3.3v2.8h3.6c2.1-1.9 3.3-4.7 3.3-8.1Z"/><path fill="#34a853" d="M12 23c3 0 5.5-1 7.3-2.7l-3.6-2.8a6.6 6.6 0 0 1-10-3.4H2v2.8A11 11 0 0 0 12 23Z"/><path fill="#fbbc05" d="M5.7 14.1a7 7 0 0 1 0-4.2V7.1H2a11 11 0 0 0 0 9.8Z"/><path fill="#ea4335" d="M12 5.3c1.7 0 3.1.6 4.3 1.7l3.2-3.1A11 11 0 0 0 2 7.1l3.7 2.8A6.6 6.6 0 0 1 12 5.3Z"/>'],
  Shecan: ['blue', '<path fill="#2885f5" d="m12 1 10 5v6l-7 4 4 2-7 5-10-6v-5l7-4-4-2Z"/><path fill="none" stroke="white" stroke-width="2.3" stroke-linecap="round" d="m17 7-9 5 8 1-8 4"/>'],
  Quad9: ['red','<path fill="none" stroke="#e52949" stroke-width="3.5" stroke-linejoin="round" d="M19 11a8 8 0 1 1-16 0 8 8 0 1 1 16 0ZM14 14l7 7"/>'],
  AdGuard: ['green','<path fill="#54b77d" d="M2 5Q12 0 22 5q0 12-10 18Q2 17 2 5"/><path fill="#379e71" d="M12 3v20Q2 17 2 5Q7 3 12 3"/><path fill="none" stroke="#fff" stroke-width="2.3" d="m6 11 4 4 8-8"/>'],
  Begzar: ['blue','<path fill="#2677ed" d="M2 12 12 2l10 10-10 10Z"/><path stroke="white" stroke-width="2" d="m8 14 4-4 4 4" fill="none"/>'],
  OpenDNS: ['orange','<circle r="8" cx="12" cy="12" stroke="#f08c22" stroke-width="5" fill="none"/>'],
  Yandex: ['red','<path d="M15 21V4h-3a5 5 0 0 0-2 10l-5 7" fill="none" stroke="#e43f30" stroke-width="3"/>'],
};
function logo(provider) {
  const entry = logos[provider.split(' ')[0]];
  if (!entry) return `<span class="logo">${icon('server')}</span>`;
  return `<span class="logo ${entry[0]}"><svg viewBox="0 0 24 24" aria-hidden="true">${entry[1]}</svg></span>`;
}

const fa = n => String(n).replace(/\d/g, d => '۰۱۲۳۴۵۶۷۸۹'[d]).replace('.', '٫');
const latin = value => value.replace(/[۰-۹٠-٩]/g, c => String(c.charCodeAt(0) & 15));
const time = n => n == null ? '<span class="dash">—</span>' : `<bdi dir="ltr">${fa(n)} <span class="unit">ms</span></bdi>`;
const label = r => ({System: 'دی‌ان‌اس دستگاه', Custom: 'سرور شخصی'})[r.provider] || r.provider;
const addr = ip => `<span class="addr"><code>${ip}</code><button class="copy" data-copy="${ip}" title="کپی نشانی" aria-label="کپی نشانی ⁦${ip}⁩">${icon('copy')}</button></span>`;
const stamp = date => new Date(date).toLocaleString('fa-IR', {month:'long', day:'numeric', hour:'2-digit', minute:'2-digit'});

let servers = [], selected = new Set(), run = null;
let settings = {rounds: 2, timeout: 1.5, icmp: true, ipv4: false};
let page = 1, sortKey = '', direction = 1, filtered = [];
let timer, toastTimer, pending = false;
const pageSize = 10;
const running = () => run && ['running', 'stopping'].includes(run.status);
const active = () => servers.filter(r => !settings.ipv4 || !r.ip.includes(':'));
const chosen = () => active().filter(r => selected.has(r.ip));
const region = r => ['Shecan', 'Begzar'].includes(r.provider) ? 'iran' :
  (['System', 'Custom'].includes(r.provider) ? 'other' : 'global');

function toast(message) {
  clearTimeout(toastTimer);
  $('toast').textContent = message;
  $('toast').hidden = false;
  toastTimer = setTimeout(() => { $('toast').hidden = true; }, 2600);
}

function showError(message = '') {
  $('error').textContent = message;
  $('error').hidden = !message;
}

async function api(url, data) {
  let response;
  try {
    response = await fetch('/api/' + url, data ? {
      method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(data)
    } : {});
  } catch {
    throw Error('اتصال به برنامه قطع شد. اجرای پینگ‌آزما را بررسی و صفحه را تازه کنید.');
  }
  if (!response.ok) {
    const message = (await response.json().catch(() => ({}))).error;
    throw Error(message || 'درخواست انجام نشد. دوباره تلاش کنید.');
  }
  return response.json();
}

function resetTable() {
  $('search').value = '';
  sortKey = '';
  page = 1;
  const filters = run ? {all:'همهٔ نتایج', good:'معتبر', bad:'نامعتبر', current:'فعلی'} :
    {all:'همهٔ سرورها', iran:'ایران', global:'جهانی', current:'فعلی', custom:'شخصی', selected:'انتخاب‌شده'};
  $('filter').replaceChildren(...Object.entries(filters).map(([v, s]) => new Option(s, v)));
}

function matches(r) {
  const query = latin($('search').value).trim().toLowerCase();
  if (![label(r), r.ip, ({Shecan:'شکن', Begzar:'بگذر'})[r.provider] || ''].some(s => s.toLowerCase().includes(query))) return false;
  const metric = run?.metrics[r.ip];
  switch ($('filter').value) {
    case 'all': return true;
    case 'current': return r.current;
    case 'custom': return r.provider === 'Custom';
    case 'selected': return selected.has(r.ip);
    case 'good': return metric?.eligible;
    case 'bad': return metric && !metric.eligible;
    default: return region(r) === $('filter').value;
  }
}

function area(r) {
  if (region(r) === 'iran') return '<span class="region"><svg width="18" height="13" viewBox="0 0 18 13" aria-hidden="true"><path fill="#28ad70" d="M0 4V2Q0 0 2 0h14q2 0 2 2v2Z"/><path fill="white" d="M0 4h18v5H0Z"/><path fill="#ec4b58" d="M0 9h18v2q0 2-2 2H2q-2 0-2-2Z"/><circle fill="#ec4b58" cx="9" cy="6.5" r="1.5"/></svg>ایران</span>';
  if (region(r) === 'global') return `<span class="region">${icon('globe')}جهانی</span>`;
  return r.current ? 'دستگاه' : 'شخصی';
}

function latency(metric, key) {
  const value = metric?.[key];
  if (value == null || running()) return time(value);
  const values = Object.values(run.metrics).map(m => m[key]).filter(n => n != null);
  if (values.length < 2) return time(value);
  const max = Math.max(1, ...values);
  return time(value) + `<meter class="${key}" aria-hidden="true" min="0" max="${max}" value="${value}"></meter>`;
}

function rowHtml(r) {
  const m = run?.metrics[r.ip];
  const rank = run && m?.eligible && !running() ? run.servers.indexOf(r) + 1 : null;
  const check = run ? `<span class="rank ${rank === 1 ? 'first' : ''}">${rank ? fa(rank) : '—'}</span>` :
    `<input type="checkbox" data-ip="${r.ip}" aria-label="انتخاب ⁦${r.ip}⁩" ${selected.has(r.ip) ? 'checked' : ''}>`;
  let status = '<span class="badge">در انتظار</span>';
  if (run) {
    if (!m) status = '<span class="badge busy">در صف</span>';
    else if (!m.eligible) status = `<span class="badge bad">${m.valid ? 'نامعتبر' : 'ناموفق'}</span>`;
    else if (run.icmp && !m.pingDone) status = '<span class="badge busy">در حال تست</span>';
    else status = '<span class="badge good">معتبر</span>';
  }
  const success = m ? `${fa(m.valid)} از ${fa(m.total)}` : '—';
  return `<tr>
    <td class="select">${check}</td>
    <td><button class="name" data-info="${r.ip}">${logo(r.provider)}<span><bdi>${label(r)}</bdi>${r.current ? '<small>فعلی</small>' : ''}</span></button></td>
    <td>${addr(r.ip)}</td>
    <td>${run ? success : area(r)}</td>
    <td data-label="پینگ">${latency(m, 'ping')}</td>
    <td data-label="پاسخ ⁦DNS⁩">${latency(m, 'median')}</td>
    <td>${status}</td>
  </tr>`;
}

function renderTable() {
  const source = run ? run.servers : active();
  filtered = source.filter(matches);
  if (run && sortKey) {
    filtered.sort((a, b) => {
      const x = run.metrics[a.ip]?.[sortKey], y = run.metrics[b.ip]?.[sortKey];
      if (x == null || y == null) return Number(x == null) - Number(y == null);
      return direction * (x - y);
    });
  }
  const pages = Math.max(1, Math.ceil(filtered.length / pageSize));
  page = Math.min(page, pages);
  $('count').textContent = fa(filtered.length);
  $('listTitle').textContent = run ? 'نتایج تست' : 'سرورهای ⁦DNS⁩';
  $('scope').textContent = run ? 'پاسخ معتبر' : 'محدوده';
  $('rows').innerHTML = filtered.slice((page-1)*pageSize, page*pageSize).map(rowHtml).join('');
  $('all').hidden = Boolean(run);
  $('rank').hidden = !run;
  const picked = filtered.filter(r => selected.has(r.ip)).length;
  $('all').checked = picked > 0 && picked === filtered.length;
  $('all').indeterminate = picked > 0 && picked < filtered.length;
  $('all').disabled = !filtered.length;
  $('selection').textContent = run ? `${fa(Object.values(run.metrics).filter(m => m.eligible).length)} سرور معتبر` :
    `${fa(chosen().length)} سرور انتخاب شده`;
  $('page').textContent = `${fa(page)} از ${fa(pages)}`;
  $('prev').disabled = page === 1;
  $('next').disabled = page === pages;
  $('empty').hidden = filtered.length !== 0;
  $('empty').textContent = 'سروری با این مشخصات پیدا نشد.';
  $('start').disabled = pending || (!run && !chosen().length) || run?.status === 'stopping';
  document.querySelectorAll('[data-sort]').forEach(button => {
    const on = button.dataset.sort === sortKey;
    button.disabled = !run || (button.dataset.sort === 'ping' && !run.icmp);
    button.setAttribute('aria-pressed', String(on));
    button.lastElementChild.outerHTML = icon(on ? (direction === 1 ? 'up' : 'down') : 'sort');
  });
}

function card(title, symbol, ip, field, fallback) {
  const r = run.servers.find(s => s.ip === ip);
  return `<section class="card"><h3>${icon(symbol)}${title}</h3>${r ?
    `<div class="stat"><bdi>${label(r)}</bdi><strong>${time(run.metrics[ip][field])}</strong></div>${addr(ip)}` :
    `<p>${fallback}</p>`}</section>`;
}

function render() {
  const busy = Boolean(running());
  const complete = run?.status === 'complete';
  $('add').hidden = Boolean(run);
  $('download').hidden = !complete;
  $('settings').hidden = busy;
  $('subtitle').hidden = busy;
  $('progressBox').hidden = !busy;
  $('summary').hidden = !complete;
  if (busy) {
    const total = run.servers.length * (run.icmp ? 2 : 1);
    const percentage = Math.floor(run.done * 100 / total);
    const phaseDone = run.done - (run.phase === 'Ping' ? run.servers.length : 0);
    $('title').textContent = run.status === 'stopping' ? 'در حال توقف…' : 'در حال سنجش…';
    $('phase').textContent = `${run.phase === 'Ping' ? 'پینگ' : 'پاسخ ⁦DNS⁩'} · ${fa(phaseDone)} از ${fa(run.servers.length)}`;
    $('percent').textContent = fa(percentage) + '٪';
    $('progress').value = percentage;
    $('start').innerHTML = icon('stop') + 'توقف تست';
  } else if (complete) {
    $('title').textContent = 'نتیجهٔ تست پینگ';
    $('subtitle').textContent = `${fa(run.servers.length)} سرور بررسی شد · ${stamp(run.date)}`;
    $('start').innerHTML = icon('refresh') + 'تست دوباره';
    $('settings').innerHTML = icon('sliders') + 'ویرایش تست';
    $('download').href = '/report/' + run.id;
    $('summary').innerHTML = card('دی‌ان‌اس پیشنهادی', 'shield', run.best, 'median',
      'هیچ سروری شرایط پیشنهاد را نداشت. اتصال و محدودیت‌های شبکه را بررسی کنید.') +
      (run.icmp ? card(run.comparable ? 'کمترین پینگ' : 'پینگ سرور معتبر', 'bolt', run.fastest, 'ping',
        'برای مقایسهٔ پینگ، حداقل دو پاسخ از هر سرور معتبر لازم است.') : '');
  } else {
    $('title').textContent = 'تست پینگ ⁦DNS⁩';
    $('subtitle').textContent = 'سریع‌ترین و پایدارترین دی‌ان‌اس را برای اینترنت خود پیدا کنید.';
    $('start').innerHTML = icon('play') + 'شروع تست';
    $('settings').innerHTML = icon('sliders') + 'تنظیمات تست';
  }
  renderTable();
}

function loadRun(data) {
  const changed = data.id !== run?.id;
  if (data.status === 'failed') showError('تست کامل نشد. دوباره تلاش کنید.');
  if (data.status === 'cancelled') toast('تست متوقف شد.');
  run = ['running', 'stopping', 'complete'].includes(data.status) ? data : null;
  if (changed || !run) resetTable();
  render();
  clearTimeout(timer);
  if (running()) timer = setTimeout(poll, 650);
}

async function poll() {
  if (pending) return;
  try {
    const state = await api('state');
    if (!pending && running()) {
      showError();
      loadRun(state);
    }
  } catch (e) {
    showError(e.message);
    if (running()) timer = setTimeout(poll, 2500);
  }
}

function edit() {
  if (!run || running()) return;
  const known = new Set(servers.map(r => r.ip));
  servers.push(...run.servers.filter(r => !known.has(r.ip)));
  selected = new Set(run.servers.map(r => r.ip));
  settings = {rounds:run.rounds, timeout:run.timeout, icmp:run.icmp, ipv4:false};
  run = null;
  resetTable();
  render();
}

$('start').onclick = async () => {
  if (pending) return;
  pending = true;
  $('start').disabled = true;
  showError();
  clearTimeout(timer);
  try {
    let next;
    if (running()) {
      next = await api('cancel', {});
    } else {
      const ips = (run ? run.servers : chosen()).map(r => r.ip);
      const {rounds, timeout, icmp} = run || settings;
      next = await api('start', {ips, rounds, timeout, icmp});
      selected = new Set(ips);
    }
    loadRun(next);
  } catch (e) {
    showError(e.message);
    if (running()) timer = setTimeout(poll, 1000);
  } finally {
    pending = false;
    renderTable();
  }
};

$('settings').onclick = () => {
  if (run) return edit();
  $('rounds').value = settings.rounds;
  $('timeout').value = settings.timeout;
  $('icmp').checked = settings.icmp;
  $('ipv4').checked = settings.ipv4;
  $('config').showModal();
};
$('configForm').onsubmit = e => {
  e.preventDefault();
  settings = {
    rounds: Number($('rounds').value), timeout: Number($('timeout').value),
    icmp: $('icmp').checked, ipv4: $('ipv4').checked,
  };
  $('config').close();
  resetTable();
  renderTable();
  toast('تنظیمات ذخیره شد.');
};

$('add').onclick = () => {
  $('invalid').textContent = '';
  $('customForm').reset();
  $('custom').showModal();
  $('ips').focus();
};
$('customForm').onsubmit = async e => {
  e.preventDefault();
  const submit = $('customForm').querySelector('button');
  submit.disabled = true;
  try {
    const ips = latin($('ips').value).split(/[\s,،]+/).filter(Boolean);
    const entries = await api('check', {ips});
    if (settings.ipv4 && entries.some(r => r.ip.includes(':'))) {
      throw Error('برای افزودن این آدرس، گزینهٔ «فقط نشانی‌های ⁦IPv4⁩» را غیرفعال کنید.');
    }
    const added = new Set(entries.map(r => r.ip));
    servers = [...entries.map(r => servers.find(s => s.ip === r.ip) || r), ...servers.filter(r => !added.has(r.ip))];
    for (const ip of added) selected.add(ip);
    $('custom').close();
    resetTable();
    renderTable();
    toast('نشانی‌ها در ابتدای فهرست انتخاب شدند.');
  } catch (e) {
    $('invalid').textContent = e.message;
  } finally {
    submit.disabled = false;
  }
};

function showDetails(ip) {
  const r = (run?.servers || servers).find(s => s.ip === ip);
  const m = run?.metrics[ip];
  $('detailTitle').textContent = label(r);
  $('info').innerHTML = addr(ip) + (m ? `<dl>
    <dt>میانهٔ زمان پاسخ</dt><dd>${time(m.median)}</dd>
    <dt>صدک ۹۵</dt><dd>${time(m.p95)}</dd>
    <dt>پاسخ معتبر</dt><dd>${fa(m.valid)} از ${fa(m.total)}</dd>
    <dt>پینگ</dt><dd>${run.icmp ? time(m.ping) : 'غیرفعال'}</dd>
    ${m.pingDone ? `<dt>پاسخ پینگ</dt><dd>${fa(m.replies)} از ۳</dd>` : ''}
    </dl><p>${m.note}</p>` : `<p>${r.current ? 'این نشانی در تنظیمات فعلی دستگاه دیده شده است.' : ''} هنوز نتیجه‌ای برای این سرور ثبت نشده است.</p>`);
  $('details').showModal();
}

$('history').onclick = async () => {
  $('runs').textContent = 'در حال دریافت…';
  $('past').showModal();
  try {
    const list = await api('history');
    $('runs').innerHTML = list.map((item, index) => `<div class="history-item">
      <div>${stamp(item.date)} · ${fa(item.servers.length)} سرور
      <p>${item.best ? `پیشنهاد <bdi>${item.best}</bdi>` : 'بدون پیشنهاد'}</p></div>
      <a href="/report/${item.id}" download>دانلود</a>
      <button class="btn soft" data-past="${index}" ${running() ? 'disabled' : ''}>مشاهده</button></div>`
    ).join('') || '<div class="empty">هنوز تستی تمام نشده است.</div>';
    $('runs').onclick = e => {
      const button = e.target.closest('[data-past]');
      if (!button || running()) return;
      $('past').close();
      loadRun(list[Number(button.dataset.past)]);
    };
  } catch (e) {
    $('runs').textContent = e.message;
  }
};

$('home').onclick = () => {
  edit();
  window.scrollTo({top:0});
};
$('help').onclick = () => $('guide').showModal();
document.querySelectorAll('dialog').forEach(dialog => {
  dialog.querySelector('.close').onclick = () => dialog.close();
  dialog.addEventListener('click', e => {
    if (e.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (e.clientX < rect.left || e.clientX > rect.right || e.clientY < rect.top || e.clientY > rect.bottom) dialog.close();
  });
});
function setDark(dark) {
  document.documentElement.classList.toggle('dark', dark);
  $('theme').innerHTML = icon(dark ? 'sun' : 'moon');
  $('theme').title = dark ? 'حالت روشن' : 'حالت تیره';
  $('theme').setAttribute('aria-label', $('theme').title);
  try { localStorage.setItem('dark', String(dark)); } catch {}
}
$('theme').onclick = () => setDark(!document.documentElement.classList.contains('dark'));
try { setDark(localStorage.getItem('dark') === 'true'); } catch {}

$('all').onchange = () => {
  for (const r of filtered) {
    if ($('all').checked) selected.add(r.ip);
    else selected.delete(r.ip);
  }
  renderTable();
};
$('rows').onchange = e => {
  const ip = e.target.dataset.ip;
  if (!ip) return;
  if (e.target.checked) selected.add(ip);
  else selected.delete(ip);
  renderTable();
  [...$('rows').querySelectorAll('input')].find(input => input.dataset.ip === ip)?.focus({preventScroll:true});
};
$('search').oninput = $('filter').onchange = () => { page = 1; renderTable(); };
function flipPage(step) {
  page += step;
  renderTable();
  if ($('listTitle').getBoundingClientRect().top < 0) $('listTitle').scrollIntoView({block:'start'});
}
$('next').onclick = () => flipPage(1);
$('prev').onclick = () => flipPage(-1);
document.querySelectorAll('[data-sort]').forEach(button => {
  button.onclick = () => {
    const field = button.dataset.sort;
    if (field !== sortKey) { sortKey = field; direction = 1; }
    else if (direction === 1) direction = -1;
    else sortKey = '';
    page = 1;
    renderTable();
  };
});
document.addEventListener('click', async e => {
  const button = e.target.closest('button');
  if (!button) return;
  if (button.dataset.info) showDetails(button.dataset.info);
  if (!button.dataset.copy) return;
  try {
    await navigator.clipboard.writeText(button.dataset.copy);
    if (button.closest('dialog')) {
      button.innerHTML = icon('shield');
    } else toast('نشانی کپی شد.');
  } catch {
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.selectAllChildren(button.previousElementSibling);
    button.focus();
    if (!button.closest('dialog')) toast('نشانی را به‌صورت دستی کپی کنید.');
  }
});

async function init() {
  try {
    const [catalog, state] = await Promise.all([api('catalog'), api('state')]);
    servers = catalog.servers;
    selected = new Set(servers.map(r => r.ip));
    $('domains').textContent = catalog.domains.join(', ');
    $('route').textContent = catalog.ipv6 ? 'مسیر ⁦IPv6⁩ روی این شبکه در دسترس است.' :
      'مسیر عمومی ⁦IPv6⁩ پیدا نشد. سرورهای عمومی این نسخه از فهرست پیش‌فرض حذف شده‌اند.';
    loadRun(state);
  } catch (e) {
    showError(e.message);
    $('empty').textContent = 'برای اتصال دوباره، صفحه را تازه کنید.';
  }
}
init();
