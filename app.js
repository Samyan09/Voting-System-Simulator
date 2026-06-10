/**
 * VoteGraph - Voting System Analysis App
 * Uses Combinatorics, Graph Theory, and Inclusion-Exclusion
 */

// ── Globals & State ── //
const state = {
  candidates: [],
  voters: 0,
  profiles: [], // array of { perm: [...], count: n }
  h2h: {}, // h2h[a][b] = margin of a over b
  relation: {}, // relation[a][b] = a ≻ b (boolean)
  colors: ['#6378ff', '#a259ff', '#00e5c3', '#ff6b6b', '#f59e0b', '#22c55e']
};

// ── DOM Elements ── //
const els = {
  numCand: document.getElementById('numCandidates'),
  candVal: document.getElementById('candidatesVal'),
  numVot: document.getElementById('numVoters'),
  votVal: document.getElementById('votersVal'),
  candNames: document.getElementById('candidateNames'),
  btnRun: document.getElementById('runAnalysis'),
  btnMC: document.getElementById('runMonteCarlo')
};

// ── Initialization ── //
function init() {
  els.numCand.addEventListener('input', (e) => { els.candVal.textContent = e.target.value; });
  els.numVot.addEventListener('input', (e) => { els.votVal.textContent = e.target.value; });
  
  els.btnRun.addEventListener('click', runAnalysis);
  els.btnMC.addEventListener('click', runMonteCarlo);
  
  // Hero canvas animation
  initHeroCanvas();
  
  // Run initial
  runAnalysis();
}

function runAnalysis() {
  const nCand = parseInt(els.numCand.value);
  const nVot = parseInt(els.numVot.value);
  const namesStr = els.candNames.value.trim();
  
  let names = namesStr.split(',').map(s => s.trim()).filter(s => s);
  if (names.length < nCand) {
    for (let i = names.length; i < nCand; i++) names.push(`C${i+1}`);
  }
  state.candidates = names.slice(0, nCand);
  state.voters = nVot;
  
  document.getElementById('stat-candidates').textContent = nCand;
  document.getElementById('stat-voters').textContent = nVot;
  
  generateProfiles();
  calculateH2H();
  
  // Update Sections
  renderGraphSection();
  renderPermutationsSection();
  renderInclusionExclusionSection();
  renderRelationsSection();
  renderFairnessSection();
  renderSimulationSection();
}

// ── Core Logic ── //

// Generate random voter preference profiles
function generateProfiles() {
  // We'll generate a few prominent "factions" (permutations)
  const perms = [];
  const numFactions = Math.min(state.candidates.length * 2, 8); // e.g., 4 to 8 main factions
  
  // Generate random permutations for factions
  for (let i = 0; i < numFactions; i++) {
    const p = [...state.candidates].sort(() => Math.random() - 0.5);
    perms.push(p);
  }
  
  // Distribute voters using Dirichlet-like random or just random chunks
  let remaining = state.voters;
  state.profiles = [];
  
  for (let i = 0; i < numFactions - 1; i++) {
    const portion = Math.floor(Math.random() * (remaining * 0.5));
    if (portion > 0) {
      state.profiles.push({ perm: perms[i], count: portion });
      remaining -= portion;
    }
  }
  if (remaining > 0) {
    state.profiles.push({ perm: perms[numFactions - 1], count: remaining });
  }
  
  // Sort by count desc
  state.profiles.sort((a, b) => b.count - a.count);
}

// Calculate Head-to-Head matrix (Graph Edges)
function calculateH2H() {
  const c = state.candidates;
  state.h2h = {};
  state.relation = {};
  
  c.forEach(x => {
    state.h2h[x] = {};
    state.relation[x] = {};
    c.forEach(y => {
      if (x === y) { state.h2h[x][y] = 0; state.relation[x][y] = false; return; }
      
      // How many voters prefer x over y
      let xWins = 0;
      state.profiles.forEach(prof => {
        const xIdx = prof.perm.indexOf(x);
        const yIdx = prof.perm.indexOf(y);
        if (xIdx < yIdx) xWins += prof.count;
      });
      
      state.h2h[x][y] = xWins;
      state.relation[x][y] = xWins > (state.voters / 2);
    });
  });
}

// Get Condorcet Winner
function getCondorcetWinner() {
  for (const c of state.candidates) {
    let winsAll = true;
    for (const opp of state.candidates) {
      if (c !== opp && !state.relation[c][opp]) {
        winsAll = false;
        break;
      }
    }
    if (winsAll) return c;
  }
  return null;
}

// Get Condorcet Loser
function getCondorcetLoser() {
  for (const c of state.candidates) {
    let losesAll = true;
    for (const opp of state.candidates) {
      if (c !== opp && state.relation[c][opp]) {
        losesAll = false;
        break;
      }
    }
    if (losesAll) return c;
  }
  return null;
}

// ── Section Renderers ── //

function renderGraphSection() {
  const h2hWrap = document.getElementById('h2hMatrixWrapper');
  let html = `<table class="matrix-table"><tr><th></th>`;
  
  state.candidates.forEach(c => html += `<th>${c}</th>`);
  html += `</tr>`;
  
  state.candidates.forEach(x => {
    html += `<tr><th>${x}</th>`;
    state.candidates.forEach(y => {
      if (x === y) {
        html += `<td class="diag">-</td>`;
      } else {
        const score = state.h2h[x][y];
        const isWin = state.relation[x][y];
        const isLoss = state.relation[y][x];
        const cls = isWin ? 'win' : (isLoss ? 'loss' : 'draw');
        html += `<td class="${cls}">${score}</td>`;
      }
    });
    html += `</tr>`;
  });
  html += `</table>`;
  h2hWrap.innerHTML = html;
  
  document.getElementById('graphFormula').textContent = 
    `G = (V, E) where V = {${state.candidates.join(', ')}}, E = {(a,b) | votes(a≻b) > ${state.voters/2}}`;
    
  drawPreferenceGraph();
}

function drawPreferenceGraph() {
  const canvas = document.getElementById('graphCanvas');
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  
  const w = canvas.width, h = canvas.height;
  const n = state.candidates.length;
  const cx = w/2, cy = h/2;
  const r = 140;
  
  const cWinner = getCondorcetWinner();
  const cLoser = getCondorcetLoser();
  
  const nodes = [];
  state.candidates.forEach((c, i) => {
    const angle = (i * 2 * Math.PI) / n - Math.PI / 2;
    nodes.push({
      name: c,
      x: cx + r * Math.cos(angle),
      y: cy + r * Math.sin(angle),
      isWinner: c === cWinner,
      isLoser: c === cLoser
    });
  });
  
  // Draw edges
  ctx.lineWidth = 1.5;
  for (let i = 0; i < n; i++) {
    for (let j = 0; j < n; j++) {
      if (i === j) continue;
      const c1 = nodes[i].name;
      const c2 = nodes[j].name;
      if (state.relation[c1][c2]) { // c1 ≻ c2
        // Calculate margin
        const margin = state.h2h[c1][c2] - state.h2h[c2][c1];
        const strength = Math.min(1, margin / state.voters + 0.2);
        
        ctx.strokeStyle = `rgba(99, 120, 255, ${strength})`;
        drawArrow(ctx, nodes[i].x, nodes[i].y, nodes[j].x, nodes[j].y, 25);
      }
    }
  }
  
  // Draw nodes
  nodes.forEach(node => {
    ctx.beginPath();
    ctx.arc(node.x, node.y, 25, 0, 2*Math.PI);
    if (node.isWinner) {
      ctx.fillStyle = '#22c55e';
      ctx.shadowColor = '#22c55e';
      ctx.shadowBlur = 15;
    } else if (node.isLoser) {
      ctx.fillStyle = '#ef4444';
      ctx.shadowColor = '#ef4444';
      ctx.shadowBlur = 10;
    } else {
      ctx.fillStyle = '#1a1f35';
      ctx.shadowColor = 'transparent';
      ctx.shadowBlur = 0;
    }
    ctx.fill();
    ctx.lineWidth = 3;
    ctx.strokeStyle = node.isWinner ? '#86efac' : (node.isLoser ? '#fca5a5' : '#6378ff');
    ctx.stroke();
    ctx.shadowBlur = 0;
    
    ctx.fillStyle = '#fff';
    ctx.font = '600 12px Inter';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(node.name.substring(0,3), node.x, node.y);
  });
}

function drawArrow(ctx, fromX, fromY, toX, toY, radius) {
  const dx = toX - fromX;
  const dy = toY - fromY;
  const angle = Math.atan2(dy, dx);
  
  // Adjust to start/end at node boundaries
  const startX = fromX + radius * Math.cos(angle);
  const startY = fromY + radius * Math.sin(angle);
  const endX = toX - radius * Math.cos(angle);
  const endY = toY - radius * Math.sin(angle);
  
  ctx.beginPath();
  ctx.moveTo(startX, startY);
  ctx.lineTo(endX, endY);
  ctx.stroke();
  
  // Arrowhead
  const headlen = 10;
  ctx.beginPath();
  ctx.moveTo(endX, endY);
  ctx.lineTo(endX - headlen * Math.cos(angle - Math.PI/6), endY - headlen * Math.sin(angle - Math.PI/6));
  ctx.lineTo(endX - headlen * Math.cos(angle + Math.PI/6), endY - headlen * Math.sin(angle + Math.PI/6));
  ctx.lineTo(endX, endY);
  ctx.fillStyle = ctx.strokeStyle;
  ctx.fill();
}

// ── Section 2: Permutations
function factorial(n) { return n <= 1 ? 1 : n * factorial(n - 1); }

function renderPermutationsSection() {
  const n = state.candidates.length;
  const fact = factorial(n);
  
  document.getElementById('stat-perms').textContent = fact;
  document.getElementById('totalPermsVal').textContent = fact;
  document.getElementById('permFormula').textContent = `P(${n}, ${n}) = ${n}! = ${fact}`;
  
  // Top perm
  const top = state.profiles[0];
  document.getElementById('topPermVal').textContent = top.perm.join(' ≻ ');
  
  // Diversity (Number of distinct profiles generated)
  document.getElementById('diversityVal').textContent = `${state.profiles.length} / ${fact} seen`;
  
  // Table
  const tbody = document.getElementById('permTable');
  let html = `<table class="perm-table"><tr><th>Preference Order</th><th>Voters</th><th>%</th></tr>`;
  state.profiles.forEach(p => {
    const pct = ((p.count / state.voters) * 100).toFixed(1);
    html += `<tr>
      <td>${p.perm.join(' ≻ ')}</td>
      <td>${p.count}</td>
      <td>
        <div>${pct}%</div>
        <div class="perm-bar" style="width: ${pct}%"></div>
      </td>
    </tr>`;
  });
  html += `</table>`;
  tbody.innerHTML = html;
  
  // Chart
  const canvas = document.getElementById('permChart');
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0,0, canvas.width, canvas.height);
  
  const w = canvas.width, h = canvas.height;
  const padding = 40;
  const maxCount = state.profiles[0].count;
  
  // Axes
  ctx.beginPath();
  ctx.moveTo(padding, padding);
  ctx.lineTo(padding, h - padding);
  ctx.lineTo(w - padding, h - padding);
  ctx.strokeStyle = '#636b8e';
  ctx.stroke();
  
  const barW = (w - 2*padding) / state.profiles.length * 0.8;
  const gap = (w - 2*padding) / state.profiles.length * 0.2;
  
  state.profiles.forEach((p, i) => {
    const barH = (p.count / maxCount) * (h - 2*padding - 20);
    const x = padding + gap/2 + i * (barW + gap);
    const y = h - padding - barH;
    
    // Gradient
    const grad = ctx.createLinearGradient(0, y, 0, h-padding);
    grad.addColorStop(0, state.colors[i % state.colors.length]);
    grad.addColorStop(1, 'rgba(26, 31, 53, 0.5)');
    
    ctx.fillStyle = grad;
    ctx.fillRect(x, y, barW, barH);
    
    // label
    ctx.fillStyle = '#9ba3c7';
    ctx.font = '10px Inter';
    ctx.textAlign = 'center';
    ctx.fillText(`P${i+1}`, x + barW/2, h - padding + 15);
  });
}

// ── Section 3: Inclusion-Exclusion
function renderInclusionExclusionSection() {
  const selects = ['ieA1', 'ieB1', 'ieA2', 'ieB2'];
  const opts = state.candidates.map(c => `<option value="${c}">${c}</option>`).join('');
  
  selects.forEach(id => {
    const el = document.getElementById(id);
    el.innerHTML = opts;
  });
  
  // Defaults
  if (state.candidates.length >= 4) {
    document.getElementById('ieB1').selectedIndex = 1;
    document.getElementById('ieA2').selectedIndex = 2;
    document.getElementById('ieB2').selectedIndex = 3;
  }
  
  document.getElementById('calcIE').onclick = calcIE;
  calcIE(); // initial run
  
  // Render Pairwise table
  const tblWrap = document.getElementById('pairwiseTable');
  let html = `<table class="pairwise-table"><tr><th>P(Row ≻ Col)</th>`;
  state.candidates.forEach(c => html += `<th>${c}</th>`);
  html += `</tr>`;
  
  state.candidates.forEach(x => {
    html += `<tr><th>${x}</th>`;
    state.candidates.forEach(y => {
      if (x === y) {
        html += `<td class="diag">-</td>`;
      } else {
        const prob = (state.h2h[x][y] / state.voters).toFixed(3);
        html += `<td class="prob-cell">${prob}</td>`;
      }
    });
    html += `</tr>`;
  });
  html += `</table>`;
  tblWrap.innerHTML = html;
}

function calcIE() {
  const a1 = document.getElementById('ieA1').value;
  const b1 = document.getElementById('ieB1').value;
  const a2 = document.getElementById('ieA2').value;
  const b2 = document.getElementById('ieB2').value;
  
  let set1 = 0, set2 = 0, inter = 0;
  
  state.profiles.forEach(p => {
    const v = p.perm;
    const cond1 = v.indexOf(a1) < v.indexOf(b1);
    const cond2 = v.indexOf(a2) < v.indexOf(b2);
    
    if (cond1) set1 += p.count;
    if (cond2) set2 += p.count;
    if (cond1 && cond2) inter += p.count;
  });
  
  const p1 = set1 / state.voters;
  const p2 = set2 / state.voters;
  const pInter = inter / state.voters;
  const pUnion = p1 + p2 - pInter; // Inclusion-Exclusion formula!
  
  document.getElementById('ieP1').textContent = p1.toFixed(3);
  document.getElementById('ieP2').textContent = p2.toFixed(3);
  document.getElementById('iePinter').textContent = pInter.toFixed(3);
  document.getElementById('iePunion').textContent = pUnion.toFixed(3);
  
  // Draw Venn
  drawVenn(p1, p2, pInter);
}

function drawVenn(p1, p2, pInter) {
  const canvas = document.getElementById('vennCanvas');
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0,0, canvas.width, canvas.height);
  
  const cx1 = 180, cy = 150, r = 90;
  const cx2 = 280;
  
  ctx.globalCompositeOperation = 'screen';
  
  // Set 1
  ctx.beginPath();
  ctx.arc(cx1, cy, r, 0, Math.PI*2);
  ctx.fillStyle = 'rgba(99, 120, 255, 0.4)';
  ctx.fill();
  
  // Set 2
  ctx.beginPath();
  ctx.arc(cx2, cy, r, 0, Math.PI*2);
  ctx.fillStyle = 'rgba(0, 229, 195, 0.4)';
  ctx.fill();
  
  ctx.globalCompositeOperation = 'source-over';
  
  ctx.fillStyle = '#e8eaf6';
  ctx.font = '12px Inter';
  ctx.textAlign = 'center';
  
  ctx.fillText(`Event 1`, 130, cy - 20);
  ctx.fillText(`${(p1*100).toFixed(1)}%`, 130, cy);
  
  ctx.fillText(`Event 2`, 330, cy - 20);
  ctx.fillText(`${(p2*100).toFixed(1)}%`, 330, cy);
  
  ctx.fillText(`Intersection`, 230, cy - 20);
  ctx.fillText(`${(pInter*100).toFixed(1)}%`, 230, cy);
}

// ── Section 4: Relations
function renderRelationsSection() {
  const R = state.relation;
  const c = state.candidates;
  
  // Check properties
  let isReflexive = true; // a≻a (False by definition here, but let's check)
  let isIrreflexive = true; // no a≻a
  let isSymmetric = true; // a≻b => b≻a
  let isAsymmetric = true; // a≻b => !b≻a
  let isTransitive = true; // a≻b, b≻c => a≻c
  let isComplete = true; // a≻b or b≻a for a!=b
  
  // Find cycles (Paradox)
  const cycles = [];
  
  for (let i=0; i<c.length; i++) {
    const x = c[i];
    if (R[x][x]) isIrreflexive = false; else isReflexive = false;
    
    for (let j=0; j<c.length; j++) {
      const y = c[j];
      if (x === y) continue;
      
      if (R[x][y] && R[y][x]) isAsymmetric = false;
      if (R[x][y] && !R[y][x]) isSymmetric = false;
      if (!R[x][y] && !R[y][x]) isComplete = false; // tie
      
      if (R[x][y]) {
        for (let k=0; k<c.length; k++) {
          const z = c[k];
          if (x===z || y===z) continue;
          if (R[y][z] && !R[x][z]) isTransitive = false;
          
          // Cycle detection length 3
          if (R[y][z] && R[z][x]) {
            // Found cycle x->y->z->x
            const cyc = `${x} ≻ ${y} ≻ ${z} ≻ ${x}`;
            // Avoid duplicates
            const perms = [
              `${y} ≻ ${z} ≻ ${x} ≻ ${y}`,
              `${z} ≻ ${x} ≻ ${y} ≻ ${z}`
            ];
            if (!cycles.includes(cyc) && !cycles.includes(perms[0]) && !cycles.includes(perms[1])) {
              cycles.push(cyc);
            }
          }
        }
      }
    }
  }
  
  const totalOrder = isTransitive && isAsymmetric && isComplete;
  
  const props = [
    { name: 'Reflexive', val: isReflexive, icon: '↺', desc: 'x ≻ x' },
    { name: 'Irreflexive', val: isIrreflexive, icon: '⊘', desc: 'Not (x ≻ x)' },
    { name: 'Symmetric', val: isSymmetric, icon: '↔', desc: 'x ≻ y ⇒ y ≻ x' },
    { name: 'Asymmetric', val: isAsymmetric, icon: '→', desc: 'x ≻ y ⇒ Not (y ≻ x)' },
    { name: 'Transitive', val: isTransitive, icon: '⇢', desc: 'x ≻ y, y ≻ z ⇒ x ≻ z' },
    { name: 'Complete', val: isComplete, icon: '∀', desc: 'x ≻ y or y ≻ x (no ties)' },
    { name: 'Total Order', val: totalOrder, icon: '☰', desc: 'Asym, Trans, Complete' },
  ];
  
  let gridHtml = '';
  props.forEach(p => {
    const statCls = p.val ? 'yes' : 'no';
    gridHtml += `
      <div class="relation-card">
        <div class="rel-icon">${p.icon}</div>
        <div>
          <div class="rel-name">${p.name}</div>
          <div class="rel-status ${statCls}">${p.val ? 'True' : 'False'} <span style="color:#636b8e">(${p.desc})</span></div>
        </div>
      </div>
    `;
  });
  document.getElementById('relationsGrid').innerHTML = gridHtml;
  
  // Matrix (0/1)
  const rWrap = document.getElementById('relationMatrixWrapper');
  let mHtml = `<table class="matrix-table"><tr><th>≻</th>`;
  c.forEach(x => mHtml += `<th>${x}</th>`);
  mHtml += `</tr>`;
  c.forEach(x => {
    mHtml += `<tr><th>${x}</th>`;
    c.forEach(y => {
      const val = x===y ? '-' : (R[x][y] ? '1' : '0');
      const cls = val==='1' ? 'win' : (val==='0' ? 'draw' : 'diag');
      mHtml += `<td class="${cls}">${val}</td>`;
    });
    mHtml += `</tr>`;
  });
  mHtml += `</table>`;
  rWrap.innerHTML = mHtml;
  
  // Cycles Report
  const cycWrap = document.getElementById('cycleReport');
  if (cycles.length > 0) {
    let ch = `<div class="cycle-item warning">
      <div class="cycle-label">Condorcet Paradox Detected!</div>
      <div class="cycle-detail">The collective preference relation is not transitive. Cycles found:</div>
    </div>`;
    cycles.forEach(cy => {
      ch += `<div class="cycle-item warning"><div class="cycle-detail">${cy}</div></div>`;
    });
    cycWrap.innerHTML = ch;
  } else {
    cycWrap.innerHTML = `<div class="cycle-item safe">
      <div class="cycle-label">No Cycles Detected</div>
      <div class="cycle-detail">The preference relation is transitive. There is no Condorcet paradox.</div>
    </div>`;
  }
}

// ── Section 5: Fairness Evaluator
function renderFairnessSection() {
  const criteria = [
    {
      title: "Condorcet Criterion", icon: "👑",
      desc: "If a candidate beats every other candidate in pairwise matchups, they must win.",
      methods: { Plurality: false, Borda: false, IRV: false, Copeland: true }
    },
    {
      title: "Majority Criterion", icon: "50+",
      desc: "If a candidate is the first choice of >50% of voters, they must win.",
      methods: { Plurality: true, Borda: false, IRV: true, Copeland: true }
    },
    {
      title: "Monotonicity", icon: "📈",
      desc: "Ranking a candidate higher should never hurt them, and lower should never help them.",
      methods: { Plurality: true, Borda: true, IRV: false, Copeland: true }
    },
    {
      title: "Independence of Irrelevant Alternatives (IIA)", icon: "🚫",
      desc: "The relative outcome between A and B shouldn't change if C is added or removed.",
      methods: { Plurality: false, Borda: false, IRV: false, Copeland: false }
    }
  ];
  
  let grid = '';
  criteria.forEach(c => {
    grid += `
      <div class="fairness-card">
        <div class="fc-header">
          <span class="fc-icon">${c.icon}</span>
          <span class="fc-title">${c.title}</span>
        </div>
        <p class="fc-desc">${c.desc}</p>
        <div style="display:flex; gap:6px; flex-wrap:wrap">
          ${Object.entries(c.methods).map(([m, val]) => 
            `<span class="fc-badge ${val ? 'pass' : 'fail'}">${m}</span>`
          ).join('')}
        </div>
      </div>
    `;
  });
  document.getElementById('fairnessGrid').innerHTML = grid;
  
  // Table comparison
  let tHtml = `<table class="method-table">
    <tr><th>Criterion</th><th>Plurality</th><th>Borda Count</th><th>IRV</th><th>Copeland</th></tr>`;
  
  criteria.forEach(c => {
    tHtml += `<tr>
      <td>${c.title}</td>
      <td>${c.methods.Plurality ? '<span class="tick">✔</span>' : '<span class="cross">✘</span>'}</td>
      <td>${c.methods.Borda ? '<span class="tick">✔</span>' : '<span class="cross">✘</span>'}</td>
      <td>${c.methods.IRV ? '<span class="tick">✔</span>' : '<span class="cross">✘</span>'}</td>
      <td>${c.methods.Copeland ? '<span class="tick">✔</span>' : '<span class="cross">✘</span>'}</td>
    </tr>`;
  });
  tHtml += `</table>`;
  document.getElementById('methodComparison').innerHTML = tHtml;
}

// ── Section 6: Simulations (Voting Methods)
function simulatePlurality(profiles) {
  const scores = {};
  state.candidates.forEach(c => scores[c] = 0);
  profiles.forEach(p => scores[p.perm[0]] += p.count);
  return scores;
}

function simulateBorda(profiles) {
  const scores = {};
  const n = state.candidates.length;
  state.candidates.forEach(c => scores[c] = 0);
  
  profiles.forEach(p => {
    p.perm.forEach((c, idx) => {
      scores[c] += (n - 1 - idx) * p.count; // Top gets n-1 pts, bottom gets 0
    });
  });
  return scores;
}

function simulateIRV(profiles) {
  let active = [...state.candidates];
  const scoresObj = {}; // Just keeping track of final round scores for display
  state.candidates.forEach(c => scoresObj[c] = 0);
  
  while (active.length > 1) {
    const counts = {};
    active.forEach(c => counts[c] = 0);
    
    // Count first preferences among active
    profiles.forEach(p => {
      for (const c of p.perm) {
        if (active.includes(c)) {
          counts[c] += p.count;
          break;
        }
      }
    });
    
    // Check for majority
    const total = state.voters;
    let winner = null;
    let minScore = Infinity;
    let loser = null;
    
    for (const c of active) {
      if (counts[c] > total / 2) winner = c;
      if (counts[c] < minScore) { minScore = counts[c]; loser = c; }
    }
    
    if (winner) {
      active.forEach(c => scoresObj[c] = counts[c]);
      return { winner, scores: scoresObj };
    }
    
    // Eliminate loser
    active = active.filter(c => c !== loser);
    
    // Record scores for the last round computed
    if (active.length === 1) {
      active.forEach(c => scoresObj[c] = counts[c] || 0); // Need final
      // recalc for winner
      let wScore = 0;
      profiles.forEach(p => {
        for (const c of p.perm) {
          if (c === active[0]) { wScore += p.count; break; }
        }
      });
      scoresObj[active[0]] = wScore;
    }
  }
  
  return { winner: active[0], scores: scoresObj };
}

function simulateCopeland() {
  const scores = {};
  state.candidates.forEach(c => scores[c] = 0);
  
  for (let i=0; i<state.candidates.length; i++) {
    for (let j=i+1; j<state.candidates.length; j++) {
      const c1 = state.candidates[i];
      const c2 = state.candidates[j];
      
      if (state.relation[c1][c2]) scores[c1] += 1;
      else if (state.relation[c2][c1]) scores[c2] += 1;
      else { scores[c1] += 0.5; scores[c2] += 0.5; }
    }
  }
  return scores;
}

function renderSimulationSection() {
  const plur = simulatePlurality(state.profiles);
  const borda = simulateBorda(state.profiles);
  const irv = simulateIRV(state.profiles);
  const cope = simulateCopeland();
  
  const getWinner = (scores) => Object.entries(scores).sort((a,b) => b[1]-a[1])[0][0];
  
  const methods = [
    { name: "Plurality", scores: plur, winner: getWinner(plur) },
    { name: "Borda Count", scores: borda, winner: getWinner(borda) },
    { name: "Instant-Runoff (IRV)", scores: irv.scores, winner: irv.winner },
    { name: "Copeland (Pairwise)", scores: cope, winner: getWinner(cope) }
  ];
  
  const simWrap = document.getElementById('simResults');
  let html = '';
  
  methods.forEach((m, idx) => {
    let maxS = Math.max(...Object.values(m.scores));
    if (maxS === 0) maxS = 1;
    
    html += `<div class="sim-method">
      <div class="sim-method-header">
        <span class="sim-method-name">${m.name}</span>
        <span class="sim-winner-badge">Winner: ${m.winner}</span>
      </div>
      <div class="sim-bar-wrap">`;
      
    // Sort candidates by score
    const sorted = Object.entries(m.scores).sort((a,b)=>b[1]-a[1]);
    
    sorted.forEach(([c, s]) => {
      const pct = (s / maxS) * 100;
      const col = state.candidates.indexOf(c);
      html += `
        <div class="sim-bar-row">
          <span class="sim-bar-label">${c}</span>
          <div class="sim-bar-track">
            <div class="sim-bar-fill" style="width: ${pct}%; background: ${state.colors[col % state.colors.length]}"></div>
          </div>
          <span class="sim-bar-val">${s}</span>
        </div>
      `;
    });
    
    html += `</div></div>`;
  });
  
  simWrap.innerHTML = html;
  
  // Render Chart
  const canvas = document.getElementById('simChart');
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0,0, canvas.width, canvas.height);
  
  // Draw simplified grouped bar chart
  const w = canvas.width, h = canvas.height, p = 30;
  const cands = state.candidates;
  
  ctx.fillStyle = '#636b8e';
  ctx.font = '10px Inter';
  ctx.textAlign = 'center';
  
  // Normalize scores for chart (0 to 1)
  const normScores = methods.map(m => {
    const max = Math.max(...Object.values(m.scores)) || 1;
    return cands.map(c => m.scores[c] / max);
  });
  
  const groupW = (w - 2*p) / cands.length;
  const barW = groupW * 0.8 / methods.length;
  
  cands.forEach((c, cIdx) => {
    ctx.fillText(c, p + cIdx*groupW + groupW/2, h - 10);
    
    methods.forEach((m, mIdx) => {
      const val = normScores[mIdx][cIdx];
      const bh = val * (h - 2*p - 20);
      const bx = p + cIdx*groupW + groupW*0.1 + mIdx*barW;
      const by = h - p - bh;
      
      ctx.fillStyle = state.colors[mIdx % state.colors.length];
      ctx.globalAlpha = 0.8;
      ctx.fillRect(bx, by, barW-1, bh);
      ctx.globalAlpha = 1.0;
    });
  });
  
  // Legend
  ctx.textAlign = 'left';
  methods.forEach((m, i) => {
    ctx.fillStyle = state.colors[i % state.colors.length];
    ctx.fillRect(p + i*100, 10, 10, 10);
    ctx.fillStyle = '#e8eaf6';
    ctx.fillText(m.name.substring(0,8), p + i*100 + 15, 19);
  });
}

// ── Monte Carlo Simulation
function runMonteCarlo() {
  const btn = els.btnMC;
  btn.textContent = "Running 1000 Simulations...";
  btn.disabled = true;
  
  setTimeout(() => {
    const trials = 1000;
    const wins = { Plurality: {}, Borda: {}, IRV: {}, Copeland: {} };
    
    state.candidates.forEach(c => {
      wins.Plurality[c] = 0; wins.Borda[c] = 0; wins.IRV[c] = 0; wins.Copeland[c] = 0;
    });
    
    for (let t=0; t<trials; t++) {
      // Create slight noise in profile counts
      const noisyProfiles = state.profiles.map(p => {
        // +/- 20% noise
        const noise = 1 + (Math.random() * 0.4 - 0.2);
        return { perm: p.perm, count: p.count * noise };
      });
      
      const pScores = simulatePlurality(noisyProfiles);
      const pWin = Object.entries(pScores).sort((a,b)=>b[1]-a[1])[0][0];
      wins.Plurality[pWin]++;
      
      const bScores = simulateBorda(noisyProfiles);
      const bWin = Object.entries(bScores).sort((a,b)=>b[1]-a[1])[0][0];
      wins.Borda[bWin]++;
      
      const irvRes = simulateIRV(noisyProfiles);
      wins.IRV[irvRes.winner]++;
      
      // Need pairwise relations for copeland with noise
      const relObj = {};
      state.candidates.forEach(x => {
        relObj[x] = {};
        state.candidates.forEach(y => {
          if (x===y) { relObj[x][y] = false; return; }
          let xW = 0;
          noisyProfiles.forEach(prof => {
            if (prof.perm.indexOf(x) < prof.perm.indexOf(y)) xW += prof.count;
          });
          const totalN = noisyProfiles.reduce((sum, p) => sum + p.count, 0);
          relObj[x][y] = xW > totalN/2;
        });
      });
      
      const cScores = {};
      state.candidates.forEach(c => cScores[c] = 0);
      for (let i=0; i<state.candidates.length; i++) {
        for (let j=i+1; j<state.candidates.length; j++) {
          const c1 = state.candidates[i], c2 = state.candidates[j];
          if (relObj[c1][c2]) cScores[c1]++;
          else if (relObj[c2][c1]) cScores[c2]++;
          else { cScores[c1]+=0.5; cScores[c2]+=0.5; }
        }
      }
      const cWin = Object.entries(cScores).sort((a,b)=>b[1]-a[1])[0][0];
      wins.Copeland[cWin]++;
    }
    
    renderMonteCarloResults(wins, trials);
    
    btn.textContent = "🎯 Run Monte Carlo (1,000 trials)";
    btn.disabled = false;
  }, 100);
}

function renderMonteCarloResults(wins, trials) {
  const wrap = document.getElementById('monteCarloResults');
  let html = '';
  
  Object.keys(wins).forEach(method => {
    // Find highest
    const topCand = Object.entries(wins[method]).sort((a,b)=>b[1]-a[1])[0];
    const winRate = ((topCand[1] / trials) * 100).toFixed(1);
    
    html += `
      <div class="mc-card">
        <div class="mc-name">${method}</div>
        <div style="font-size:0.8rem; color:#9ba3c7; margin-bottom:4px">Most Frequent Winner</div>
        <div style="display:flex; justify-content:space-between; align-items:flex-end">
          <span style="font-weight:700; color:#e8eaf6">${topCand[0]}</span>
          <span class="mc-winrate">${winRate}%</span>
        </div>
      </div>
    `;
  });
  wrap.innerHTML = html;
}

// ── Hero Canvas Background ── //
function initHeroCanvas() {
  const canvas = document.getElementById('hero-canvas');
  const ctx = canvas.getContext('2d');
  
  function resize() {
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
  }
  window.addEventListener('resize', resize);
  resize();
  
  const nodes = Array.from({length: 40}, () => ({
    x: Math.random() * canvas.width,
    y: Math.random() * canvas.height,
    vx: (Math.random() - 0.5) * 0.5,
    vy: (Math.random() - 0.5) * 0.5,
    r: Math.random() * 2 + 1
  }));
  
  function anim() {
    ctx.clearRect(0,0, canvas.width, canvas.height);
    
    nodes.forEach(n => {
      n.x += n.vx;
      n.y += n.vy;
      if (n.x < 0 || n.x > canvas.width) n.vx *= -1;
      if (n.y < 0 || n.y > canvas.height) n.vy *= -1;
      
      ctx.beginPath();
      ctx.arc(n.x, n.y, n.r, 0, Math.PI*2);
      ctx.fillStyle = 'rgba(99, 120, 255, 0.4)';
      ctx.fill();
    });
    
    ctx.lineWidth = 0.5;
    for (let i=0; i<nodes.length; i++) {
      for (let j=i+1; j<nodes.length; j++) {
        const dx = nodes[i].x - nodes[j].x;
        const dy = nodes[i].y - nodes[j].y;
        const dist = Math.sqrt(dx*dx + dy*dy);
        
        if (dist < 150) {
          ctx.beginPath();
          ctx.moveTo(nodes[i].x, nodes[i].y);
          ctx.lineTo(nodes[j].x, nodes[j].y);
          ctx.strokeStyle = `rgba(162, 89, 255, ${1 - dist/150})`;
          ctx.stroke();
        }
      }
    }
    requestAnimationFrame(anim);
  }
  anim();
  
  // Mini graph
  const mc = document.getElementById('mini-graph-canvas');
  const mctx = mc.getContext('2d');
  
  function drawMini() {
    mctx.clearRect(0,0, mc.width, mc.height);
    const n = 5;
    const cx = mc.width/2, cy = mc.height/2, r = 100;
    const pts = [];
    for(let i=0; i<n; i++) {
      const a = i * 2*Math.PI/n - Math.PI/2;
      pts.push({x: cx + r*Math.cos(a), y: cy + r*Math.sin(a)});
    }
    
    mctx.lineWidth = 2;
    for(let i=0; i<n; i++) {
      for(let j=i+1; j<n; j++) {
        mctx.beginPath(); mctx.moveTo(pts[i].x, pts[i].y); mctx.lineTo(pts[j].x, pts[j].y);
        mctx.strokeStyle = 'rgba(99, 120, 255, 0.3)'; mctx.stroke();
      }
    }
    pts.forEach(p => {
      mctx.beginPath(); mctx.arc(p.x, p.y, 8, 0, Math.PI*2);
      mctx.fillStyle = '#a259ff'; mctx.fill();
      mctx.shadowColor = '#a259ff'; mctx.shadowBlur = 10;
    });
  }
  drawMini();
}

// Nav active state
window.addEventListener('scroll', () => {
  const sections = document.querySelectorAll('section[id]');
  let current = '';
  sections.forEach(sec => {
    const top = sec.offsetTop;
    if (pageYOffset >= top - 150) {
      current = sec.getAttribute('id');
    }
  });
  
  document.querySelectorAll('.nav-link').forEach(li => {
    li.classList.remove('active');
    if (li.getAttribute('href').includes(current)) {
      li.classList.add('active');
    }
  });
  
  const nav = document.getElementById('navbar');
  if (window.scrollY > 50) nav.style.background = 'rgba(10,12,20,0.95)';
  else nav.style.background = 'rgba(10,12,20,0.85)';
});

// Mobile menu toggle
document.getElementById('menuToggle').addEventListener('click', () => {
  const links = document.querySelector('.nav-links');
  links.style.display = links.style.display === 'flex' ? 'none' : 'flex';
  links.style.flexDirection = 'column';
  links.style.position = 'absolute';
  links.style.top = '100%';
  links.style.left = '0';
  links.style.right = '0';
  links.style.background = 'var(--bg)';
  links.style.padding = '20px';
  links.style.borderBottom = '1px solid var(--border)';
});

// Run
window.addEventListener('DOMContentLoaded', init);
