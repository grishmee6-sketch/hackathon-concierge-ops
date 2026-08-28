let activeTab = 'hackathons';
let currentInspectEventId = null;
let inspectActiveTab = 'leaderboard';

// Verify gatekeeper passcode on console start
function verifyGatekeeper() {
  const passcode = document.getElementById('gatekeeper-passcode').value;
  const errorEl = document.getElementById('gatekeeper-error');
  if (passcode === 'gem2026') {
    document.getElementById('modal-gatekeeper').classList.add('hidden');
    document.getElementById('admin-app-container').classList.remove('hidden');
    lucide.createIcons();
    initAdminConsole();
  } else {
    errorEl.textContent = 'Invalid passcode. Access denied.';
    errorEl.classList.remove('hidden');
  }
}

// Modal helper controls
function openModal(id) {
  document.getElementById(id).classList.remove('hidden');
}
function closeModal(id) {
  document.getElementById(id).classList.add('hidden');
}

// Initial Data Loading
async function initAdminConsole() {
  loadHackathons();
  loadTelemetryDocs();
  loadTriageTickets();
  loadAnalytics();
}

// Tab Switching (Main Sidebar)
function switchAdminTab(tabId) {
  activeTab = tabId;
  
  // Hide all views
  document.querySelectorAll('.admin-view').forEach(v => v.classList.add('hidden'));
  document.querySelectorAll('nav button').forEach(b => {
    b.className = "w-full flex items-center space-x-3 px-3.5 py-3 rounded-2xl text-xs font-semibold transition-all text-slate-400 hover:text-slate-200 hover:bg-slate-800/40";
  });

  // Activate selected view & nav button
  document.getElementById(`view-${tabId}`).classList.remove('hidden');
  const activeBtn = document.getElementById(`nav-btn-${tabId}`);
  activeBtn.className = "w-full flex items-center space-x-3 px-3.5 py-3 rounded-2xl text-xs font-black transition-all bg-indigo-600/10 text-indigo-300 border border-indigo-500/20";

  // Customize headers
  const title = document.getElementById('view-title');
  const subtitle = document.getElementById('view-subtitle');

  if (tabId === 'hackathons') {
    title.textContent = 'Hackathons & Leaderboard Console';
    subtitle.textContent = 'View all active events, inspect rosters, and evaluate submissions.';
    loadHackathons();
  } else if (tabId === 'knowledge') {
    title.textContent = 'Grounded Knowledge Base (PDF)';
    subtitle.textContent = 'Upload and ingest PDF rulebooks to populate vector databases.';
    loadTelemetryDocs();
  } else if (tabId === 'triage') {
    title.textContent = 'Live Incident Triage Board';
    subtitle.textContent = 'Review live participant reports and resolve technical blockers.';
    loadTriageTickets();
  } else if (tabId === 'analytics') {
    title.textContent = 'Organizer Command Analytics';
    subtitle.textContent = 'Examine aggregate hackathon performance metrics.';
    loadAnalytics();
  }

  lucide.createIcons();
}

// Escape HTML utility
function escapeHtml(str) {
  if (!str) return '';
  return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#039;');
}

// ==================== HACKATHON MANAGEMENT ====================
async function loadHackathons() {
  const container = document.getElementById('hackathons-grid');
  if (!container) return;

  try {
    const res = await fetch('/api/events');
    const hackathons = await res.json();

    if (hackathons.length === 0) {
      container.innerHTML = `<div class="col-span-full text-center py-12 text-slate-500 text-xs">No active hackathons found.</div>`;
      return;
    }

    container.innerHTML = hackathons.map(h => {
      const statusBadge = h.status === 'upcoming' 
        ? 'bg-amber-500/20 text-amber-300 border-amber-500/40' 
        : 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40';

      return `
        <div class="glass-card rounded-2xl p-5 flex flex-col justify-between space-y-4">
          <div>
            <div class="flex items-center justify-between mb-2">
              <span class="px-2.5 py-0.5 rounded-full text-[9px] font-black uppercase border ${statusBadge}">${h.status}</span>
              <span class="text-xs font-bold text-amber-400">${h.prize_pool}</span>
            </div>
            <h4 class="text-base font-extrabold text-white leading-tight">${h.title}</h4>
            <p class="text-xs text-slate-400 mt-1 line-clamp-2">${h.description}</p>
            <div class="flex flex-wrap gap-1 mt-2">
              ${(h.tracks || []).map(t => `<span class="px-2 py-0.5 rounded text-[9px] font-semibold bg-slate-900 text-indigo-300 border border-indigo-500/20">${t}</span>`).join('')}
            </div>
          </div>

          <div class="pt-2 border-t border-white/5 space-y-2">
            <div class="flex items-center justify-between text-[11px] text-slate-300">
              <span>Registered Hackers: <strong class="text-white">${h.registered_count || 0}</strong></span>
              <div class="flex items-center gap-2">
                <button onclick="openEditHackathonModal('${h.id}')" class="text-indigo-400 hover:underline">Edit</button>
                <button onclick="deleteHackathon('${h.id}')" class="text-red-400 hover:underline">Delete</button>
              </div>
            </div>
            <button onclick="inspectHackathon('${h.id}')" class="w-full py-2 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 text-xs font-black shadow-md transition-all flex items-center justify-center gap-1.5">
              <i data-lucide="eye" class="w-3.5 h-3.5"></i> Inspect Hackathon Console
            </button>
          </div>
        </div>
      `;
    }).join('');

    lucide.createIcons();
  } catch (err) {
    console.error('Failed to load hackathons:', err);
  }
}

// Add Hackathon
function openCreateHackathonModal() {
  openModal('modal-create-hackathon');
}

async function handleCreateHackathonSubmit(e) {
  e.preventDefault();
  const payload = {
    title: document.getElementById('h-title').value.trim(),
    description: document.getElementById('h-desc').value.trim(),
    prize_pool: document.getElementById('h-prize').value.trim(),
    status: document.getElementById('h-status').value,
    start_date: document.getElementById('h-start').value,
    end_date: document.getElementById('h-end').value,
    tracks: document.getElementById('h-tracks').value.split(',').map(t => t.trim()),
    banner_url: document.getElementById('h-banner').value.trim() || null,
    passcode: document.getElementById('h-passcode').value
  };

  try {
    const res = await fetch('/api/events', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    if (res.ok) {
      closeModal('modal-create-hackathon');
      loadHackathons();
    } else {
      const err = await res.json();
      alert(err.detail || 'Error creating hackathon');
    }
  } catch (err) {
    alert('Error adding hackathon');
  }
}

// Edit Hackathon
async function openEditHackathonModal(id) {
  try {
    const res = await fetch(`/api/events/${id}/details`);
    const data = await res.json();
    const h = data.event;

    document.getElementById('edit-h-id').value = h.id;
    document.getElementById('edit-h-title').value = h.title;
    document.getElementById('edit-h-desc').value = h.description;
    document.getElementById('edit-h-prize').value = h.prize_pool;
    document.getElementById('edit-h-status').value = h.status;
    document.getElementById('edit-h-start').value = h.start_date ? h.start_date.substring(0, 16) : '';
    document.getElementById('edit-h-end').value = h.end_date ? h.end_date.substring(0, 16) : '';
    document.getElementById('edit-h-tracks').value = (h.tracks || []).join(', ');
    document.getElementById('edit-h-banner').value = h.banner_url || '';
    
    openModal('modal-edit-hackathon');
  } catch (e) {
    alert('Error loading event details for editing');
  }
}

async function handleEditHackathonSubmit(e) {
  e.preventDefault();
  const id = document.getElementById('edit-h-id').value;
  const payload = {
    title: document.getElementById('edit-h-title').value.trim(),
    description: document.getElementById('edit-h-desc').value.trim(),
    prize_pool: document.getElementById('edit-h-prize').value.trim(),
    status: document.getElementById('edit-h-status').value,
    start_date: document.getElementById('edit-h-start').value,
    end_date: document.getElementById('edit-h-end').value,
    tracks: document.getElementById('edit-h-tracks').value.split(',').map(t => t.trim()),
    banner_url: document.getElementById('edit-h-banner').value.trim() || null,
    passcode: document.getElementById('edit-h-passcode').value
  };

  try {
    const res = await fetch(`/api/events/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    if (res.ok) {
      closeModal('modal-edit-hackathon');
      loadHackathons();
    } else {
      const err = await res.json();
      alert(err.detail || 'Error updating event');
    }
  } catch (e) {
    alert('Error updating event');
  }
}

// Remove Hackathon
async function deleteHackathon(id) {
  const confirmDel = confirm('Are you sure you want to delete this hackathon event?');
  if (!confirmDel) return;

  try {
    const res = await fetch(`/api/events/${id}?passcode=gem2026`, { method: 'DELETE' });
    if (res.ok) {
      loadHackathons();
    } else {
      const err = await res.json();
      alert(err.detail || 'Failed to delete hackathon');
    }
  } catch (err) {
    alert('Error deleting hackathon');
  }
}

// ==================== INSPECTION CONSOLE ====================
async function inspectHackathon(id) {
  currentInspectEventId = id;
  const consoleEl = document.getElementById('inspection-console');
  consoleEl.classList.remove('hidden');
  
  // Smooth scroll
  consoleEl.scrollIntoView({ behavior: 'smooth' });

  try {
    const res = await fetch(`/api/events/${id}/details`);
    const data = await res.json();
    const h = data.event;

    document.getElementById('inspect-title').textContent = h.title;
    document.getElementById('inspect-desc').textContent = h.description;

    loadLeaderboard(id);
    renderInspectSubmissions(data.submissions);
    renderInspectTeams(data.teams);
  } catch (e) {
    console.error('Error loading inspection details:', e);
  }
}

function closeInspectionConsole() {
  currentInspectEventId = null;
  document.getElementById('inspection-console').classList.add('hidden');
}

function switchInspectSubTab(subTab) {
  inspectActiveTab = subTab;
  
  // Hide all panels
  document.getElementById('inspect-panel-leaderboard').classList.add('hidden');
  document.getElementById('inspect-panel-submissions').classList.add('hidden');
  document.getElementById('inspect-panel-teams').classList.add('hidden');

  document.getElementById('inspect-tab-btn-leaderboard').className = 'px-4 py-2 border-b-2 border-transparent text-slate-400 hover:text-white font-bold text-xs flex items-center gap-2 whitespace-nowrap';
  document.getElementById('inspect-tab-btn-submissions').className = 'px-4 py-2 border-b-2 border-transparent text-slate-400 hover:text-white font-bold text-xs flex items-center gap-2 whitespace-nowrap';
  document.getElementById('inspect-tab-btn-teams').className = 'px-4 py-2 border-b-2 border-transparent text-slate-400 hover:text-white font-bold text-xs flex items-center gap-2 whitespace-nowrap';

  document.getElementById(`inspect-panel-${subTab}`).classList.remove('hidden');
  const activeBtn = document.getElementById(`inspect-tab-btn-${subTab}`);

  if (subTab === 'leaderboard') {
    activeBtn.className = 'px-4 py-2 border-b-2 border-indigo-500 text-indigo-300 font-extrabold text-xs flex items-center gap-2 whitespace-nowrap';
    if (currentInspectEventId) loadLeaderboard(currentInspectEventId);
  } else if (subTab === 'submissions') {
    activeBtn.className = 'px-4 py-2 border-b-2 border-indigo-500 text-indigo-300 font-extrabold text-xs flex items-center gap-2 whitespace-nowrap';
  } else if (subTab === 'teams') {
    activeBtn.className = 'px-4 py-2 border-b-2 border-indigo-500 text-indigo-300 font-extrabold text-xs flex items-center gap-2 whitespace-nowrap';
  }

  lucide.createIcons();
}

// 1. Leaderboard & Marks
async function loadLeaderboard(eventId) {
  const container = document.getElementById('leaderboard-list');
  if (!container) return;

  try {
    const res = await fetch(`/api/events/${eventId}/leaderboard`);
    const leaderboard = await res.json();

    if (leaderboard.length === 0) {
      container.innerHTML = `<div class="text-center py-8 text-slate-500 text-xs">No teams on the leaderboard yet.</div>`;
      return;
    }

    container.innerHTML = leaderboard.map(t => {
      const rankBadge = t.rank === 1 ? '🥇 1st Place' :
                        t.rank === 2 ? '🥈 2nd Place' :
                        t.rank === 3 ? '🥉 3rd Place' : `#${t.rank}`;
      
      const badgeClass = t.rank === 1 ? 'bg-amber-500/20 text-amber-300 border-amber-500/40' :
                         t.rank === 2 ? 'bg-slate-400/20 text-slate-200 border-slate-400/40' :
                         t.rank === 3 ? 'bg-amber-700/20 text-amber-400 border-amber-700/40' :
                         'bg-slate-900 text-slate-400 border-dark-border';

      return `
        <div class="glass-card rounded-2xl p-4 border border-white/10 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div class="flex items-center space-x-3.5">
            <span class="px-3 py-1 rounded-xl text-xs font-black uppercase border ${badgeClass} shadow-md">${rankBadge}</span>
            <div>
              <div class="font-extrabold text-white text-base flex items-center gap-2">
                <span>${t.name}</span>
                <span class="text-xs text-purple-300 font-normal">(${t.track})</span>
              </div>
              <div class="text-xs text-slate-300 mt-0.5">
                Project: <strong class="text-white">${t.sub_project_title || t.project_title}</strong>
              </div>
              ${t.judge_feedback ? `<p class="text-[11px] text-amber-300/90 italic mt-1">💬 Judge Note: "${t.judge_feedback}"</p>` : ''}
            </div>
          </div>

          <div class="flex items-center gap-4">
            <div class="flex items-center space-x-3 bg-slate-950/80 px-4 py-2 rounded-xl border border-white/5">
              <div class="text-right">
                <div class="text-[10px] text-slate-400 font-bold uppercase">Judge Marks</div>
                <div class="text-sm font-black text-amber-400">${t.judge_score}<span class="text-[10px] text-slate-500">/100</span></div>
              </div>
              <div class="w-px h-6 bg-slate-850"></div>
              <div class="text-right">
                <div class="text-[10px] text-slate-400 font-bold uppercase">Health Score</div>
                <div class="text-sm font-black text-emerald-400">${t.health_score}<span class="text-[10px] text-slate-500">/100</span></div>
              </div>
              <div class="w-px h-6 bg-slate-850"></div>
              <div class="text-right">
                <div class="text-[10px] text-indigo-300 font-bold uppercase">Total Rank Score</div>
                <div class="text-lg font-black text-white">${t.total_score}</div>
              </div>
            </div>

            <button onclick="openGiveMarksModal('${t.id}', '${escapeHtml(t.name)}', ${t.judge_score || 0}, '${escapeHtml(t.judge_feedback || '')}')" class="px-3.5 py-2 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 text-xs font-black shadow-md transition-all flex items-center gap-1.5 whitespace-nowrap">
              <i data-lucide="star" class="w-3.5 h-3.5"></i> Give Marks
            </button>
          </div>
        </div>
      `;
    }).join('');

    lucide.createIcons();
  } catch (e) {
    console.error('Failed to load event leaderboard:', e);
  }
}

function openGiveMarksModal(teamId, teamName, currentScore, currentFeedback) {
  document.getElementById('marks-team-id').value = teamId;
  document.getElementById('marks-team-name').textContent = teamName;
  document.getElementById('marks-score').value = currentScore || 85;
  document.getElementById('marks-feedback').value = currentFeedback || '';
  openModal('modal-give-marks');
}

async function handleGiveMarksSubmit(e) {
  e.preventDefault();
  const team_id = document.getElementById('marks-team-id').value;
  const score = parseFloat(document.getElementById('marks-score').value);
  const feedback = document.getElementById('marks-feedback').value.trim();
  const passcode = document.getElementById('marks-passcode').value.trim();

  try {
    const res = await fetch(`/api/events/${currentInspectEventId}/score-team`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ team_id, score, feedback, passcode })
    });
    if (res.ok) {
      closeModal('modal-give-marks');
      loadLeaderboard(currentInspectEventId);
      inspectHackathon(currentInspectEventId);
    } else {
      const err = await res.json();
      alert(err.detail || 'Error saving marks');
    }
  } catch (err) {
    alert('Error saving marks');
  }
}

// 2. Submissions Evaluation
function renderInspectSubmissions(submissions) {
  const container = document.getElementById('submissions-list');
  if (!container) return;

  if (submissions.length === 0) {
    container.innerHTML = `<div class="text-center py-8 text-slate-500 text-xs">No project submissions uploaded for this hackathon yet.</div>`;
    return;
  }

  container.innerHTML = submissions.map(s => {
    const gradeClass = s.health_grade === 'Excellent' ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40' :
                       s.health_grade === 'Good' ? 'bg-indigo-500/20 text-indigo-300 border-indigo-500/40' :
                       s.health_grade === 'Needs Attention' ? 'bg-amber-500/20 text-amber-300 border-amber-500/40' :
                       'bg-red-500/20 text-red-300 border-red-500/40';

    return `
      <div class="glass-card rounded-2xl p-5 border border-white/5 space-y-4">
        <div class="flex items-start justify-between border-b border-white/5 pb-3">
          <div>
            <h4 class="text-base font-extrabold text-white">${s.project_title}</h4>
            <p class="text-xs text-slate-400 mt-0.5">${s.tagline || ''}</p>
          </div>
          <span class="px-3 py-1 rounded-xl text-xs font-black uppercase border ${gradeClass}">
            ${s.health_score}/100 • ${s.health_grade}
          </span>
        </div>

        <p class="text-xs text-slate-300 leading-relaxed">${s.description || 'No description provided.'}</p>

        <div class="grid grid-cols-2 gap-4 text-xs">
          <div>
            <span class="block text-slate-400 font-medium">Tech Stack:</span>
            <div class="flex flex-wrap gap-1 mt-1">
              ${(s.tech_stack || []).map(t => `<span class="px-2 py-0.5 rounded text-[10px] font-semibold bg-slate-900 text-indigo-300 border border-indigo-500/10">${t}</span>`).join('')}
            </div>
          </div>
          <div class="space-y-1">
            <span class="block text-slate-400 font-medium">Deliverables:</span>
            <div class="flex items-center gap-2">
              ${s.repo_url ? `<a href="${s.repo_url}" target="_blank" class="text-indigo-400 hover:underline flex items-center gap-1"><i data-lucide="github" class="w-3.5 h-3.5"></i> Repo</a>` : ''}
              ${s.demo_url ? `<a href="${s.demo_url}" target="_blank" class="text-indigo-400 hover:underline flex items-center gap-1"><i data-lucide="external-link" class="w-3.5 h-3.5"></i> Demo</a>` : ''}
            </div>
          </div>
        </div>

        <div class="pt-3 border-t border-white/5 flex items-center justify-between">
          <span class="text-[10px] text-slate-500">Submitted at: ${s.submitted_at ? s.submitted_at.substring(0, 16) : 'N/A'}</span>
          <button onclick="recalculateSubmissionHealth('${s.id}')" class="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-bold text-slate-200 flex items-center gap-1">
            <i data-lucide="refresh-cw" class="w-3 h-3"></i> Evaluate Health
          </button>
        </div>
      </div>
    `;
  }).join('');
  lucide.createIcons();
}

async function recalculateSubmissionHealth(submissionId) {
  try {
    const res = await fetch(`/api/submissions/${submissionId}/health`, { method: 'POST' });
    if (res.ok) {
      inspectHackathon(currentInspectEventId);
    } else {
      alert('Failed to evaluate submission health');
    }
  } catch (e) {
    alert('Error running evaluation');
  }
}

// 3. Teams & Members
function renderInspectTeams(teams) {
  const container = document.getElementById('teams-list');
  if (!container) return;

  if (teams.length === 0) {
    container.innerHTML = `<div class="col-span-full text-center py-8 text-slate-500 text-xs">No registered teams yet.</div>`;
    return;
  }

  container.innerHTML = teams.map(t => {
    const members = t.members || [];
    const membersHtml = members.map(m => {
      const isLeader = m.id === t.leader_id;
      return `
        <div class="p-2 rounded-xl bg-slate-950 border border-white/5 flex items-center justify-between text-xs">
          <div>
            <div class="font-bold text-white flex items-center gap-1">
              <span>${m.name}</span>
              ${isLeader ? `<span class="text-[9px] bg-purple-500/20 text-purple-300 px-1 py-0.2 rounded font-extrabold">LEAD</span>` : ''}
            </div>
            <div class="text-[10px] text-slate-400">${m.role} • ${m.email}</div>
          </div>
          ${!isLeader ? `
            <button onclick="adminRemoveMember('${t.id}', '${m.id}')" class="text-red-400 hover:text-red-300 font-bold">Remove</button>
          ` : ''}
        </div>
      `;
    }).join('');

    return `
      <div class="glass-card rounded-2xl p-5 flex flex-col justify-between space-y-4">
        <div class="space-y-3">
          <div class="flex items-start justify-between">
            <div>
              <h4 class="font-extrabold text-white text-base">${t.name}</h4>
              <p class="text-xs text-purple-300 font-medium">Track: ${t.track}</p>
            </div>
            <span class="text-xs font-bold text-slate-400">${members.length}/${t.max_members || 4} Members</span>
          </div>

          <div class="space-y-1.5">
            <span class="block text-[10px] text-slate-400 font-bold uppercase tracking-wider">Roster:</span>
            ${membersHtml}
          </div>
        </div>

        <div class="pt-3 border-t border-white/5 flex items-center justify-between">
          <button onclick="promptAddMember('${t.id}', '${escapeHtml(t.name)}')" class="px-2.5 py-1.5 rounded-lg bg-indigo-650 hover:bg-indigo-600 text-[11px] font-bold text-white flex items-center gap-1">
            <i data-lucide="user-plus" class="w-3.5 h-3.5"></i> Add Member
          </button>
          <button onclick="adminRemoveTeamFromEvent('${t.id}')" class="px-2.5 py-1.5 rounded-lg bg-red-950/80 hover:bg-red-900 text-[11px] font-bold text-red-300 border border-red-500/30 flex items-center gap-1">
            <i data-lucide="trash" class="w-3.5 h-3.5"></i> Remove Team
          </button>
        </div>
      </div>
    `;
  }).join('');
  lucide.createIcons();
}

async function adminRemoveMember(teamId, memberId) {
  const confirmDel = confirm('Are you sure you want to remove this member from the team?');
  if (!confirmDel) return;

  try {
    const res = await fetch(`/api/teams/${teamId}/remove-member`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        target_member_id: memberId,
        leader_id: 'admin_override' // Backend checks override or uses leader
      })
    });
    if (res.ok) {
      inspectHackathon(currentInspectEventId);
    } else {
      const err = await res.json();
      alert(err.detail || 'Error removing member');
    }
  } catch (e) {
    alert('Error removing member');
  }
}

async function promptAddMember(teamId, teamName) {
  try {
    const res = await fetch('/api/teams/participants?looking_for_team=true');
    const freeAgents = await res.json();

    if (freeAgents.length === 0) {
      alert('No unassigned hackers currently looking for a team.');
      return;
    }

    const options = freeAgents.map(p => `${p.id}: ${p.name} (${p.role})`).join('\n');
    const selectedId = prompt(`Enter Participant ID to add to "${teamName}":\n\nAvailable Hackers:\n${options}`, freeAgents[0].id);

    if (!selectedId) return;

    const addRes = await fetch(`/api/teams/${teamId}/add-member?participant_id=${encodeURIComponent(selectedId)}`, { method: 'POST' });
    if (addRes.ok) {
      inspectHackathon(currentInspectEventId);
    } else {
      const err = await addRes.json();
      alert(err.detail || 'Failed to add member to team');
    }
  } catch (e) {
    alert('Error adding member to team');
  }
}

async function adminRemoveTeamFromEvent(teamId) {
  const confirmDel = confirm('Are you sure you want to remove this team from the hackathon?');
  if (!confirmDel) return;

  try {
    const res = await fetch(`/api/teams/${teamId}`, { method: 'DELETE' });
    if (res.ok) {
      inspectHackathon(currentInspectEventId);
    } else {
      alert('Failed to remove team');
    }
  } catch (e) {
    alert('Error removing team');
  }
}

async function promptAddTeamToEvent() {
  if (!currentInspectEventId) return;
  try {
    const res = await fetch('/api/teams');
    const teams = await res.json();
    
    if (teams.length === 0) {
      alert('No teams available.');
      return;
    }

    const options = teams.map(t => `${t.id}: ${t.name} (${t.track})`).join('\n');
    const selectedTeamId = prompt(`Enter Team ID to register to this hackathon:\n\nAvailable Teams:\n${options}`, teams[0].id);

    if (!selectedTeamId) return;

    const addRes = await fetch(`/api/events/${currentInspectEventId}/add-team?team_id=${encodeURIComponent(selectedTeamId)}&passcode=gem2026`, { method: 'POST' });
    if (addRes.ok) {
      inspectHackathon(currentInspectEventId);
    } else {
      const err = await addRes.json();
      alert(err.detail || 'Failed to add team to event');
    }
  } catch (e) {
    alert('Error registering team');
  }
}


// ==================== KNOWLEDGE BASE (PDF) ====================
async function loadTelemetryDocs() {
  const tbody = document.getElementById('telemetry-docs-table');
  if (!tbody) return;

  try {
    const res = await fetch('/api/documents');
    const docs = await res.json();

    if (docs.length === 0) {
      tbody.innerHTML = `<tr><td colspan="4" class="p-3 text-center text-slate-500">No rulebooks uploaded yet.</td></tr>`;
      return;
    }

    tbody.innerHTML = docs.map(d => `
      <tr class="border-b border-white/5 hover:bg-slate-900/40">
        <td class="p-3 font-semibold text-white">${escapeHtml(d.filename)}</td>
        <td class="p-3 font-mono">${d.total_chunks || 0} chunks</td>
        <td class="p-3 text-slate-400">${d.created_at ? d.created_at.substring(0, 16) : 'N/A'}</td>
        <td class="p-3">
          <span class="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">${d.status}</span>
        </td>
      </tr>
    `).join('');
  } catch (err) {
    console.error('Error loading documents:', err);
  }
}

async function handlePdfUpload(e) {
  e.preventDefault();
  const fileInput = document.getElementById('pdf-file-input');
  if (fileInput.files.length === 0) return;

  const file = fileInput.files[0];
  const formData = new FormData();
  formData.append('file', file);

  try {
    const res = await fetch('/api/documents/upload', {
      method: 'POST',
      body: formData
    });
    if (res.ok) {
      fileInput.value = '';
      loadTelemetryDocs();
    } else {
      alert('Failed to upload and process PDF');
    }
  } catch (err) {
    alert('Error uploading PDF');
  }
}


// ==================== INCIDENT TRIAGE ====================
async function loadTriageTickets() {
  const tbody = document.getElementById('triage-tickets-table');
  if (!tbody) return;

  try {
    const res = await fetch('/api/issues');
    const tickets = await res.json();

    if (tickets.length === 0) {
      tbody.innerHTML = `<tr><td colspan="6" class="p-3 text-center text-slate-500">No incident tickets logged.</td></tr>`;
      return;
    }

    tbody.innerHTML = tickets.map(t => {
      const priorityClass = t.priority === 'High' || t.priority === 'Urgent' ? 'text-red-400 font-bold' : 'text-slate-400';
      const statusBadge = t.status === 'Resolved' ? 'bg-emerald-500/20 text-emerald-300' : 'bg-pink-500/20 text-pink-300';

      return `
        <tr class="border-b border-white/5 hover:bg-slate-900/40">
          <td class="p-3">
            <div class="font-semibold text-white">${escapeHtml(t.title)}</div>
            <div class="text-[10px] text-slate-400">${escapeHtml(t.description)}</div>
          </td>
          <td class="p-3 text-slate-300">${escapeHtml(t.team_name || 'N/A')}</td>
          <td class="p-3 ${priorityClass}">${t.priority}</td>
          <td class="p-3">
            <span class="px-2 py-0.5 rounded text-[10px] font-bold ${statusBadge}">${t.status}</span>
          </td>
          <td class="p-3 text-slate-400">${escapeHtml(t.reported_by)}</td>
          <td class="p-3">
            ${t.status !== 'Resolved' ? `
              <button onclick="resolveTicket('${t.id}')" class="px-2 py-1 rounded bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-[10px]">Resolve</button>
            ` : 'N/A'}
          </td>
        </tr>
      `;
    }).join('');
  } catch (err) {
    console.error('Error loading tickets:', err);
  }
}

async function resolveTicket(ticketId) {
  try {
    const res = await fetch(`/api/issues/${ticketId}/resolve`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ resolution_notes: 'Resolved via Redesigned Admin Console' })
    });
    if (res.ok) {
      loadTriageTickets();
    } else {
      alert('Failed to resolve ticket');
    }
  } catch (err) {
    alert('Error resolving ticket');
  }
}


// ==================== ORGANIZER ANALYTICS ====================
async function loadAnalytics() {
  try {
    const res = await fetch('/api/analytics');
    const data = await res.json();
    const ov = data.overview || {};

    document.getElementById('analytics-participants').textContent = ov.total_participants || 0;
    document.getElementById('analytics-teams').textContent = ov.total_teams || 0;
    document.getElementById('analytics-submissions').textContent = ov.total_submissions || 0;
    document.getElementById('analytics-avg-health').textContent = `${ov.avg_health_score || 0}%`;

    const distContainer = document.getElementById('analytics-distribution');
    if (distContainer) {
      const dist = data.score_distributions || {};
      distContainer.innerHTML = Object.entries(dist).map(([range, count]) => `
        <div class="space-y-1">
          <div class="flex items-center justify-between text-xs text-slate-300">
            <span>Score Range: ${range}</span>
            <span class="font-extrabold">${count} submissions</span>
          </div>
          <div class="w-full bg-slate-900 rounded-full h-1.5 border border-white/5">
            <div class="bg-indigo-500 h-1.5 rounded-full" style="width: ${Math.min(100, (count / (ov.total_submissions || 1)) * 100)}%"></div>
          </div>
        </div>
      `).join('');
    }
  } catch (err) {
    console.error('Error loading analytics:', err);
  }
}

// ==================== FLOATING CHATBOT WIDGET ====================
function toggleAdminChat() {
  const panel = document.getElementById('admin-chat-panel');
  if (panel.classList.contains('hidden')) {
    panel.classList.remove('hidden');
    // Scroll to bottom
    const msgList = document.getElementById('admin-chat-messages');
    msgList.scrollTop = msgList.scrollHeight;
  } else {
    panel.classList.add('hidden');
  }
}

function sendSuggestedQuery(text) {
  document.getElementById('admin-chat-input').value = text;
  document.getElementById('admin-chat-input').focus();
}

async function handleAdminChatSubmit(e) {
  e.preventDefault();
  const inputEl = document.getElementById('admin-chat-input');
  const query = inputEl.value.trim();
  if (!query) return;

  inputEl.value = '';

  const msgList = document.getElementById('admin-chat-messages');
  
  // 1. Append User Message
  msgList.innerHTML += `
    <div class="flex items-start gap-2.5 justify-end">
      <div class="p-2.5 rounded-2xl bg-indigo-600 text-white max-w-[85%]">
        ${escapeHtml(query)}
      </div>
    </div>
  `;
  msgList.scrollTop = msgList.scrollHeight;

  // 2. Append Typing Indicator
  const typingId = 'typing_' + Date.now();
  msgList.innerHTML += `
    <div id="${typingId}" class="flex items-start gap-2.5">
      <div class="p-2.5 rounded-2xl bg-slate-900 border border-white/5 text-slate-400 max-w-[85%] flex items-center gap-1">
        <span class="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce"></span>
        <span class="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce [animation-delay:0.2s]"></span>
        <span class="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce [animation-delay:0.4s]"></span>
      </div>
    </div>
  `;
  msgList.scrollTop = msgList.scrollHeight;

  try {
    const res = await fetch('/api/admin/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query })
    });
    const data = await res.json();
    
    // Remove Typing Indicator
    const typingEl = document.getElementById(typingId);
    if (typingEl) typingEl.remove();

    // 3. Append Assistant Answer with Action Pill if executed
    let actionBadgeHtml = '';
    if (data.action_taken) {
      actionBadgeHtml = `
        <div class="my-1.5 px-3 py-1.5 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-300 text-xs font-semibold flex items-center gap-2">
          <span class="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
          <span>⚡ Action Executed: ${escapeHtml(data.action_taken)}</span>
        </div>
      `;
    }

    msgList.innerHTML += `
      <div class="flex flex-col items-start gap-1">
        ${actionBadgeHtml}
        <div class="p-2.5 rounded-2xl bg-slate-900 border border-white/5 text-slate-200 max-w-[85%] whitespace-pre-line leading-relaxed text-xs">
          ${escapeHtml(data.answer)}
        </div>
      </div>
    `;
    msgList.scrollTop = msgList.scrollHeight;

    // 4. Refresh Page Data across views if an Action was taken
    if (data.action_taken) {
      console.log(`[Copilot Action Executed]: ${data.action_taken}`);
      loadHackathons();
      loadTriageTickets();
      loadAnalytics();
      loadTelemetryDocs();
      if (currentInspectEventId) inspectHackathon(currentInspectEventId);
    }
  } catch (err) {
    const typingEl = document.getElementById(typingId);
    if (typingEl) typingEl.remove();
    msgList.innerHTML += `
      <div class="flex items-start gap-2.5">
        <div class="p-2.5 rounded-2xl bg-red-950/40 border border-red-800/40 text-red-300 max-w-[85%] text-xs">
          Failed to process query. Please check your connection.
        </div>
      </div>
    `;
    msgList.scrollTop = msgList.scrollHeight;
  }
}


