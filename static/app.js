async function refreshLedger() {
  const res = await fetch('/api/ledger');
  const data = await res.json();
  document.getElementById('ledger').textContent = JSON.stringify(data, null, 2);
}

function getTokenForRole(role) {
  return `demo-${role}`;
}

async function addTransaction(e) {
  e.preventDefault();
  const payload = {
    product_id: document.getElementById('product_id').value,
    from: document.getElementById('from').value,
    to: document.getElementById('to').value,
    quantity: document.getElementById('quantity').value,
    timestamp: document.getElementById('timestamp').value,
  };
  const res = await fetch('/api/transaction', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Token': getTokenForRole(payload.from) },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  await refreshLedger();
}

function markPhase(step) {
  document.querySelectorAll('#pbft-steps .phase').forEach(li => li.classList.remove('done'));
  const order = ['pre','prepare','commit','complete'];
  for (const s of order) {
    const el = document.querySelector(`#pbft-steps .phase[data-step="${s}"]`);
    if (el) el.classList.add('done');
    if (s === step) break;
  }
}

function updateBFTPanel(nodes) {
  const total = nodes.length;
  const f = Math.floor((total - 1) / 3);
  const malicious = nodes.filter(n => n.malicious.drop_messages || n.malicious.fake_prepare || n.malicious.fake_commit).length;
  document.getElementById('bft-total').textContent = total;
  document.getElementById('bft-f').textContent = f;
  document.getElementById('bft-malicious').textContent = malicious;
  const warn = document.getElementById('bft-warning');
  if (malicious > f) warn.style.display = 'block'; else warn.style.display = 'none';
}

async function refreshNodes() {
  const res = await fetch('/api/nodes');
  const data = await res.json();
  renderNetwork(data.nodes);
  updateBFTPanel(data.nodes);
  // also update table if present
  const tbody = document.querySelector('#nodes-table tbody');
  if (tbody) {
    tbody.innerHTML = '';
    data.nodes.forEach(n => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${n.id}</td>
        <td>${n.role}</td>
        <td>${n.malicious.drop_messages ? 'true' : 'false'}</td>
        <td>${n.malicious.fake_prepare ? 'true' : 'false'}</td>
        <td>${n.malicious.fake_commit ? 'true' : 'false'}</td>
      `;
      tbody.appendChild(tr);
    });
  }
}

function renderNetwork(nodes) {
  const svg = document.getElementById('network-svg');
  if (!svg) return;
  const width = svg.getAttribute('width');
  const height = svg.getAttribute('height');
  const cx = width / 2; const cy = height / 2; const R = Math.min(width, height) / 2 - 60;
  // clear
  while (svg.firstChild) svg.removeChild(svg.firstChild);
  // positions
  const positions = nodes.map((n, i) => {
    const angle = (2 * Math.PI * i) / nodes.length - Math.PI / 2;
    return { x: cx + R * Math.cos(angle), y: cy + R * Math.sin(angle) };
  });
  // edges (complete graph)
  for (let i = 0; i < nodes.length; i++) {
    for (let j = i + 1; j < nodes.length; j++) {
      const l = document.createElementNS('http://www.w3.org/2000/svg','line');
      l.setAttribute('x1', positions[i].x);
      l.setAttribute('y1', positions[i].y);
      l.setAttribute('x2', positions[j].x);
      l.setAttribute('y2', positions[j].y);
      l.setAttribute('class','edge');
      svg.appendChild(l);
    }
  }
  // nodes
  nodes.forEach((n, i) => {
    const g = document.createElementNS('http://www.w3.org/2000/svg','g');
    const isMal = n.malicious.drop_messages || n.malicious.fake_prepare || n.malicious.fake_commit;
    const classes = ['node', isMal ? 'malicious' : 'honest'];
    if (i === 0) classes.push('leader');
    g.setAttribute('class', classes.join(' '));
    g.setAttribute('data-role', n.role);
    const c = document.createElementNS('http://www.w3.org/2000/svg','circle');
    c.setAttribute('cx', positions[i].x);
    c.setAttribute('cy', positions[i].y);
    c.setAttribute('r', 24);
    g.appendChild(c);
    const t = document.createElementNS('http://www.w3.org/2000/svg','text');
    t.setAttribute('x', positions[i].x);
    t.setAttribute('y', positions[i].y + 4);
    t.setAttribute('text-anchor','middle');
    t.textContent = n.role;
    g.appendChild(t);
    if (i === 0) {
      const crown = document.createElementNS('http://www.w3.org/2000/svg','text');
      crown.setAttribute('x', positions[i].x);
      crown.setAttribute('y', positions[i].y - 34);
      crown.setAttribute('text-anchor','middle');
      crown.textContent = '👑';
      g.appendChild(crown);
    }
    g.addEventListener('click', async () => {
      // Toggle malicious state: if malicious -> disable all, else enable drop_messages
      if (isMal) {
        await fetch('/api/simulate', { method:'POST', headers:{'Content-Type':'application/json', 'X-Token': getTokenForRole(n.role)}, body: JSON.stringify({ role: n.role, behavior: 'drop_messages', enabled: false }) });
        await fetch('/api/simulate', { method:'POST', headers:{'Content-Type':'application/json', 'X-Token': getTokenForRole(n.role)}, body: JSON.stringify({ role: n.role, behavior: 'fake_prepare', enabled: false }) });
        await fetch('/api/simulate', { method:'POST', headers:{'Content-Type':'application/json', 'X-Token': getTokenForRole(n.role)}, body: JSON.stringify({ role: n.role, behavior: 'fake_commit', enabled: false }) });
      } else {
        await fetch('/api/simulate', { method:'POST', headers:{'Content-Type':'application/json', 'X-Token': getTokenForRole(n.role)}, body: JSON.stringify({ role: n.role, behavior: 'drop_messages', enabled: true }) });
      }
      await refreshNodes();
    });
    svg.appendChild(g);
  });
  // center lock icon
  const shield = document.createElementNS('http://www.w3.org/2000/svg','text');
  shield.setAttribute('x', cx);
  shield.setAttribute('y', cy);
  shield.setAttribute('text-anchor','middle');
  shield.textContent = '🔒';
  svg.appendChild(shield);
}

async function proposeConsensus() {
  markPhase('pre');
  const res = await fetch('/api/consensus/propose', { method: 'POST', headers: { 'X-Token': getTokenForRole('Auditor') } });
  // brief animation through phases
  setTimeout(() => markPhase('prepare'), 400);
  setTimeout(() => markPhase('commit'), 800);
  setTimeout(() => markPhase('complete'), 1200);
  const data = await res.json();
  await refreshLedger();
  await refreshNodes();
}

async function toggleBehavior(enabled) {
  const payload = {
    role: document.getElementById('sim-role').value,
    behavior: document.getElementById('sim-behavior').value,
    enabled: enabled,
  };
  const res = await fetch('/api/simulate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Token': getTokenForRole(payload.role) },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
}

window.addEventListener('DOMContentLoaded', () => {
  document.getElementById('tx-form').addEventListener('submit', addTransaction);
  document.getElementById('propose').addEventListener('click', proposeConsensus);
  document.getElementById('enable-behavior').addEventListener('click', () => { toggleBehavior(true); refreshNodes(); });
  document.getElementById('disable-behavior').addEventListener('click', () => { toggleBehavior(false); refreshNodes(); });
  refreshLedger();
  refreshNodes();
});