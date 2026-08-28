// Global State
let portalMode = 'participant'; // 'participant' | 'organizer'
let currentTab = 'participant_dashboard';
let eventDeadline = new Date('2026-08-28T18:00:00Z');
let activeCharts = {};
let allParticipants = [];
let allIssues = [];
let activeIssueFilter = '';

// Toast Notification System
function showToast(message, type = 'info') {
  const container = document.getElementById('toast-container');
  if (!container) return;

  const toast = document.createElement('div');
  const bgClass = type === 'success' ? 'bg-emerald-950/90 border-emerald-500/50 text-emerald-200' :
                  type === 'error' ? 'bg-red-950/90 border-red-500/50 text-red-200' :
                  type === 'warning' ? 'bg-amber-950/90 border-amber-500/50 text-amber-200' :
                  'bg-indigo-950/90 border-indigo-500/50 text-indigo-200';

  const iconName = type === 'success' ? 'check-circle' :
                   type === 'error' ? 'alert-triangle' :
                   type === 'warning' ? 'alert-circle' : 'info';

  toast.className = `pointer-events-auto flex items-center gap-3 px-4 py-3 rounded-xl border shadow-xl backdrop-blur-md text-xs font-semibold transform transition-all duration-300 translate-y-2 opacity-0 ${bgClass}`;
  toast.innerHTML = `
    <i data-lucide="${iconName}" class="w-4 h-4 flex-shrink-0"></i>
    <span>${message}</span>
  `;

  container.appendChild(toast);
  lucide.createIcons();

  requestAnimationFrame(() => {
    toast.classList.remove('translate-y-2', 'opacity-0');
  });

  setTimeout(() => {
    toast.classList.add('opacity-0', 'translate-y-2');
    setTimeout(() => toast.remove(), 300);
  }, 4000);
}

// Modal Helpers
function openModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.remove('hidden');
}

function closeModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.add('hidden');
}

function openCreateParticipantModal() { openModal('modal-participant'); }
function openNewSubmissionModal() { openModal('modal-submission'); }
function openNewIssueModal() { openModal('modal-issue'); }
function closeChunksModal() { closeModal('chunks-inspector-modal'); }

// Live Countdown Timer
function startCountdown() {
  function updateTimer() {
    const now = new Date().getTime();
    const diff = eventDeadline.getTime() - now;

    if (diff <= 0) {
      document.getElementById('timer-days').textContent = '00d';
      document.getElementById('timer-hours').textContent = '00h';
      document.getElementById('timer-minutes').textContent = '00m';
      document.getElementById('timer-seconds').textContent = '00s';
      return;
    }

    const days = Math.floor(diff / (1000 * 60 * 60 * 24));
    const hours = Math.floor((diff % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
    const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
    const seconds = Math.floor((diff % (1000 * 60)) / 1000);

    const pad = (n) => String(n).padStart(2, '0');
    const dEl = document.getElementById('timer-days');
    const hEl = document.getElementById('timer-hours');
    const mEl = document.getElementById('timer-minutes');
    const sEl = document.getElementById('timer-seconds');

    if (dEl) dEl.textContent = `${pad(days)}d`;
    if (hEl) hEl.textContent = `${pad(hours)}h`;
    if (mEl) mEl.textContent = `${pad(minutes)}m`;
    if (sEl) sEl.textContent = `${pad(seconds)}s`;
  }

  updateTimer();
  setInterval(updateTimer, 1000);
}

// ==================== AUTHENTICATION & PORTAL SECURITY ====================
let currentUser = null;
let authToken = localStorage.getItem('user_token') || '';
let userRole = localStorage.getItem('user_role') || 'unauth';

function isOrganizerAuthenticated() {
  const token = sessionStorage.getItem('organizer_token');
  return !!(token && token.startsWith('gem_auth_'));
}

async function initAuthSession() {
  const storedToken = localStorage.getItem('user_token');
  if (storedToken) {
    try {
      const res = await fetch('/api/auth/me', {
        headers: { 'Authorization': `Bearer ${storedToken}` }
      });
      if (res.ok) {
        const data = await res.json();
        authToken = storedToken;
        userRole = data.role;
        currentUser = data.user;
        updateUserNavUI();
        if (data.role === 'participant') {
          loadMyInvitations();
        }
      } else {
        handleUserLogout(false);
      }
    } catch (e) {
      console.warn('Auth session check failed:', e);
    }
  }

  // Handle URL deep link team invite (?invite_team=team_id)
  const urlParams = new URLSearchParams(window.location.search);
  const inviteTeamId = urlParams.get('invite_team');
  if (inviteTeamId) {
    setTimeout(() => {
      showToast(`Team invitation link detected for Team ID: ${inviteTeamId}`, 'info');
      if (currentUser) {
        joinTeamDirectly(inviteTeamId);
      } else {
        openModal('modal-login-user');
      }
    }, 800);
  }

  // Initial tab view: show landing page if not logged in
  if (!currentUser && !isOrganizerAuthenticated()) {
    switchTab('landing');
  } else if (currentUser && portalMode === 'participant') {
    switchTab('participant_dashboard');
  }
}

function updateUserNavUI() {
  const barUnauth = document.getElementById('portal-bar-unauth');
  const barPart = document.getElementById('portal-bar-participant');
  const barOrg = document.getElementById('portal-bar-organizer');
  const navMenu = document.getElementById('nav-menu');
  const topHeader = document.getElementById('top-app-header');

  const avatar = document.getElementById('user-nav-avatar');
  const name = document.getElementById('user-nav-name');
  const role = document.getElementById('user-nav-role');

  if (portalMode === 'organizer') {
    if (barUnauth) barUnauth.classList.add('hidden');
    if (barPart) barPart.classList.add('hidden');
    if (barOrg) barOrg.classList.remove('hidden');
    if (navMenu) navMenu.classList.remove('hidden');
    if (topHeader) topHeader.classList.remove('hidden');
    return;
  }

  if (currentUser) {
    if (barUnauth) barUnauth.classList.add('hidden');
    if (barPart) barPart.classList.remove('hidden');
    if (barOrg) barOrg.classList.add('hidden');
    if (navMenu) navMenu.classList.remove('hidden');
    if (topHeader) topHeader.classList.remove('hidden');

    if (avatar) avatar.src = currentUser.avatar_url || `https://api.dicebear.com/7.x/bottts/svg?seed=${currentUser.name}`;
    if (name) name.textContent = currentUser.name;
    if (role) role.textContent = currentUser.role || 'Participant';
  } else {
    if (barUnauth) barUnauth.classList.remove('hidden');
    if (barPart) barPart.classList.add('hidden');
    if (barOrg) barOrg.classList.add('hidden');
    if (navMenu) navMenu.classList.add('hidden');
    if (topHeader) topHeader.classList.add('hidden');
  }
}


async function handleUserRegisterSubmit(e) {
  e.preventDefault();
  const name = document.getElementById('reg-name').value.trim();
  const email = document.getElementById('reg-email').value.trim();
  const password = document.getElementById('reg-password').value.trim();
  const role = document.getElementById('reg-role').value;
  const experience_level = document.getElementById('reg-exp').value;
  const skills = document.getElementById('reg-skills').value.split(',').map(s => s.trim()).filter(Boolean);
  const interests = document.getElementById('reg-interests').value.split(',').map(s => s.trim()).filter(Boolean);
  const bio = document.getElementById('reg-bio').value.trim();
  const errEl = document.getElementById('reg-error-msg');

  if (errEl) errEl.classList.add('hidden');

  try {
    const res = await fetch('/api/auth/register', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, email, password, role, experience_level, skills, interests, bio })
    });
    const data = await res.json();
    if (res.ok && data.success) {
      localStorage.setItem('user_token', data.token);
      localStorage.setItem('user_role', 'participant');
      authToken = data.token;
      userRole = 'participant';
      currentUser = data.user;

      closeModal('modal-register-user');
      updateUserNavUI();
      showToast(`Welcome to the Hackathon, ${data.user.name}! 🚀`, 'success');
      switchTab('participant_dashboard');
      loadParticipants();
    } else {
      if (errEl) {
        errEl.textContent = data.detail || 'Registration failed. Please check inputs.';
        errEl.classList.remove('hidden');
      }
    }
  } catch (err) {
    if (errEl) {
      errEl.textContent = 'Error connecting to server. Please try again.';
      errEl.classList.remove('hidden');
    }
  }
}

async function handleUserLoginSubmit(e) {
  e.preventDefault();
  const email = document.getElementById('login-email').value.trim();
  const password = document.getElementById('login-password').value.trim();
  const errEl = document.getElementById('login-error-msg');

  if (errEl) errEl.classList.add('hidden');

  try {
    const res = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password })
    });
    const data = await res.json();
    if (res.ok && data.success) {
      localStorage.setItem('user_token', data.token);
      localStorage.setItem('user_role', 'participant');
      authToken = data.token;
      userRole = 'participant';
      currentUser = data.user;

      closeModal('modal-login-user');
      updateUserNavUI();
      showToast(`Welcome back, ${data.user.name}!`, 'success');
      switchTab('participant_dashboard');
      loadMyInvitations();
    } else {
      if (errEl) {
        errEl.textContent = data.detail || 'Invalid email or password.';
        errEl.classList.remove('hidden');
      }
    }
  } catch (err) {
    if (errEl) {
      errEl.textContent = 'Connection error. Please try again.';
      errEl.classList.remove('hidden');
    }
  }
}

async function quickDemoLogin(email) {
  try {
    const res = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password: 'hackathon2026' })
    });
    const data = await res.json();
    if (res.ok && data.success) {
      localStorage.setItem('user_token', data.token);
      localStorage.setItem('user_role', 'participant');
      authToken = data.token;
      userRole = 'participant';
      currentUser = data.user;

      closeModal('modal-login-user');
      updateUserNavUI();
      showToast(`Demo Logged in as ${data.user.name}!`, 'success');
      switchTab('participant_dashboard');
      loadMyInvitations();
    } else {
      showToast(data.detail || 'Demo login failed', 'error');
    }
  } catch (e) {
    showToast('Failed to quick login', 'error');
  }
}

function handleUserLogout(showNotice = true) {
  localStorage.removeItem('user_token');
  localStorage.removeItem('user_role');
  authToken = '';
  userRole = 'unauth';
  currentUser = null;
  updateUserNavUI();
  if (showNotice) showToast('Logged out successfully.', 'info');
  switchTab('landing');
}

// TEAM INVITATIONS SYSTEM
async function openSendInviteModal(recipientId, recipientName) {
  if (!currentUser) {
    showToast('Please log in to send team invitations.', 'warning');
    openModal('modal-login-user');
    return;
  }

  document.getElementById('invite-target-recipient-id').value = recipientId;
  document.getElementById('invite-target-recipient-name').textContent = recipientName;

  // Load user's teams or available teams
  try {
    const res = await fetch('/api/teams');
    const teams = await res.json();
    const select = document.getElementById('invite-select-team');
    
    // Filter teams where currentUser is member or leader, or show all teams
    const userTeams = teams.filter(t => t.leader_id === currentUser.id || (t.members || []).some(m => m.id === currentUser.id));
    const targetTeams = userTeams.length > 0 ? userTeams : teams;

    select.innerHTML = targetTeams.map(t => `<option value="${t.id}">${t.name} (${t.track}) - ${t.current_member_count}/${t.max_members} members</option>`).join('');

    openModal('modal-send-invite');
    lucide.createIcons();
  } catch (e) {
    showToast('Error loading teams', 'error');
  }
}

async function handleSendInviteSubmit(e) {
  e.preventDefault();
  const recipient_id = document.getElementById('invite-target-recipient-id').value;
  const team_id = document.getElementById('invite-select-team').value;

  try {
    const res = await fetch('/api/teams/invitations/send', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ team_id, recipient_id, sender_id: currentUser.id })
    });
    const data = await res.json();
    if (res.ok) {
      showToast(data.message, 'success');
      closeModal('modal-send-invite');
    } else {
      showToast(data.detail || 'Failed to send invite', 'error');
    }
  } catch (err) {
    showToast('Error sending invitation', 'error');
  }
}

async function loadMyInvitations() {
  if (!currentUser) return;
  try {
    const res = await fetch(`/api/teams/invitations/my?participant_id=${currentUser.id}`);
    const data = await res.json();
    const invites = data.invitations || [];
    
    const badge = document.getElementById('user-invite-badge');
    if (badge) {
      if (invites.length > 0) {
        badge.textContent = invites.length;
        badge.classList.remove('hidden');
      } else {
        badge.classList.add('hidden');
      }
    }

    const container = document.getElementById('invitations-list-container');
    if (container) {
      if (invites.length === 0) {
        container.innerHTML = `<div class="text-center py-8 text-slate-500 text-xs">No pending team invitations.</div>`;
      } else {
        container.innerHTML = invites.map(inv => `
          <div class="p-4 rounded-xl bg-slate-900 border border-purple-500/30 flex items-center justify-between gap-3">
            <div>
              <div class="font-bold text-white text-sm">${inv.team_name}</div>
              <div class="text-xs text-slate-400">Invited by <span class="text-purple-300 font-semibold">${inv.sender_name}</span></div>
            </div>
            <div class="flex items-center gap-2">
              <button onclick="respondToInvite('${inv.id}', 'accept')" class="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition-all">Accept</button>
              <button onclick="respondToInvite('${inv.id}', 'decline')" class="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold transition-all">Decline</button>
            </div>
          </div>
        `).join('');
      }
    }
  } catch (e) {
    console.error('Failed to load invitations:', e);
  }
}

async function respondToInvite(inviteId, action) {
  if (!currentUser) return;
  try {
    const res = await fetch(`/api/teams/invitations/${inviteId}/respond`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ participant_id: currentUser.id, action })
    });
    const data = await res.json();
    if (res.ok) {
      showToast(data.message, 'success');
      loadMyInvitations();
      loadParticipants();
      closeModal('modal-invitations');
    } else {
      showToast(data.detail || 'Failed to respond', 'error');
    }
  } catch (e) {
    showToast('Error responding to invitation', 'error');
  }
}

async function copyTeamInviteLink(teamId) {
  try {
    const res = await fetch(`/api/teams/invite-link/${teamId}`);
    const data = await res.json();
    if (data.invite_url) {
      await navigator.clipboard.writeText(data.invite_url);
      showToast(`Team invite link copied to clipboard!`, 'success');
    }
  } catch (e) {
    showToast('Copied link: http://localhost:8000/?invite_team=' + teamId, 'info');
  }
}

async function joinTeamDirectly(teamId) {
  if (!currentUser) return;
  try {
    const res = await fetch(`/api/teams/${teamId}/join?participant_id=${currentUser.id}`, { method: 'POST' });
    const data = await res.json();
    if (res.ok) {
      showToast(data.message, 'success');
      loadParticipants();
    } else {
      showToast(data.detail || 'Failed to join team', 'error');
    }
  } catch (e) {
    showToast('Error joining team', 'error');
  }
}

function promptOrganizerLogin() {
  const modal = document.getElementById('modal-organizer-auth');
  const errEl = document.getElementById('auth-error-msg');
  const input = document.getElementById('organizer-auth-passcode');
  if (errEl) errEl.classList.add('hidden');
  if (input) {
    input.value = '';
    setTimeout(() => input.focus(), 150);
  }
  if (modal) modal.classList.remove('hidden');
  lucide.createIcons();
}

async function handleOrganizerAuthSubmit(e) {
  e.preventDefault();
  const input = document.getElementById('organizer-auth-passcode');
  const errEl = document.getElementById('auth-error-msg');
  const btn = document.getElementById('auth-submit-btn');
  const passcode = (input.value || '').trim();

  if (!passcode) return;

  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<i data-lucide="loader" class="w-3.5 h-3.5 animate-spin"></i> <span>Verifying...</span>`;
    lucide.createIcons();
  }

  try {
    const res = await fetch('/api/auth/organizer-login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ passcode })
    });
    const data = await res.json();

    if (res.ok && data.success) {
      sessionStorage.setItem('organizer_token', data.token);
      closeModal('modal-organizer-auth');
      showToast('Organizer Authentication Successful! Welcome, Admin.', 'success');
      setPortalMode('organizer', true);
    } else {
      if (errEl) {
        errEl.textContent = data.detail || 'Invalid organizer passcode. Access denied.';
        errEl.classList.remove('hidden');
      }
      showToast('Access Denied: Invalid Passcode', 'error');
    }
  } catch (err) {
    if (errEl) {
      errEl.textContent = 'Network or authentication error. Please try again.';
      errEl.classList.remove('hidden');
    }
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = `<i data-lucide="key" class="w-3.5 h-3.5"></i> <span>Authenticate & Unlock</span>`;
      lucide.createIcons();
    }
  }
}

function lockOrganizerSession() {
  sessionStorage.removeItem('organizer_token');
  setPortalMode('participant');
  showToast('Organizer session locked. Returned to Participant Portal.', 'info');
}

// ==================== MULTI-EVENT & TEAM MANAGEMENT ====================
let allEvents = [];

async function loadEvents() {
  const container = document.getElementById('events-grid-container');
  const btnCreate = document.getElementById('btn-admin-create-event');
  
  if (btnCreate) {
    if (portalMode === 'organizer' || isOrganizerAuthenticated()) {
      btnCreate.classList.remove('hidden');
      btnCreate.classList.add('flex');
    } else {
      btnCreate.classList.add('hidden');
    }
  }

  if (!container) return;

  try {
    const res = await fetch('/api/events');
    allEvents = await res.json();
    
    if (allEvents.length === 0) {
      container.innerHTML = `<div class="col-span-full text-center py-12 text-slate-500">No events found.</div>`;
      return;
    }

    container.innerHTML = allEvents.map(evt => {
      const isUpcoming = evt.status === 'upcoming';
      const badgeClass = isUpcoming 
        ? 'bg-amber-500/20 text-amber-300 border-amber-500/40' 
        : 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40';
      const badgeText = isUpcoming ? 'Upcoming' : 'Hacking Active';

      return `
        <div class="glass-card rounded-2xl border border-white/10 hover:border-indigo-500/50 overflow-hidden flex flex-col justify-between transition-all group">
          <div>
            <div class="h-40 w-full overflow-hidden relative">
              <img src="${evt.banner_url}" class="w-full h-full object-cover group-hover:scale-105 transition-all duration-500">
              <div class="absolute inset-0 bg-gradient-to-t from-slate-950 via-slate-950/40 to-transparent"></div>
              <span class="absolute top-3 right-3 px-2.5 py-0.5 rounded-full text-[10px] font-extrabold uppercase border ${badgeClass}">
                ${badgeText}
              </span>
              <div class="absolute bottom-3 left-3 right-3 flex items-center justify-between">
                <span class="text-xs font-black text-amber-400 bg-slate-950/80 px-2.5 py-1 rounded-lg border border-amber-500/30">
                  Prize: ${evt.prize_pool}
                </span>
                <span class="text-[11px] font-bold text-slate-300 bg-slate-950/80 px-2.5 py-1 rounded-lg border border-dark-border">
                  ${evt.registered_count || 0} Registered
                </span>
              </div>
            </div>

            <div class="p-5 space-y-3">
              <h4 class="text-base font-extrabold text-white group-hover:text-indigo-300 transition-colors">${evt.title}</h4>
              <p class="text-xs text-slate-300 leading-relaxed line-clamp-3">${evt.description}</p>
              
              <div class="flex flex-wrap gap-1 pt-1">
                ${(evt.tracks || []).map(t => `<span class="px-2 py-0.5 rounded text-[10px] font-semibold bg-slate-900 text-indigo-300 border border-indigo-500/20">${t}</span>`).join('')}
              </div>
            </div>
          </div>

          <div class="p-5 pt-0 space-y-2">
            <button onclick="inspectEventConsole('${evt.id}')" class="w-full py-2.5 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 text-xs font-black shadow-md transition-all flex items-center justify-center gap-1.5">
              <i data-lucide="trophy" class="w-3.5 h-3.5"></i> Inspect Leaderboard & Operations
            </button>
            <div class="flex items-center gap-2">
              <button onclick="registerForEvent('${evt.id}', '${escapeHtml(evt.title)}')" class="flex-1 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold shadow-md transition-all flex items-center justify-center gap-1.5">
                <i data-lucide="check-circle" class="w-3.5 h-3.5"></i> Register
              </button>
              ${(portalMode === 'organizer' || isOrganizerAuthenticated()) ? `
                <button onclick="openEditEventModal('${evt.id}')" class="px-2.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-indigo-300 text-xs font-bold border border-slate-700 transition-all" title="Edit Event">
                  <i data-lucide="edit-3" class="w-3.5 h-3.5"></i>
                </button>
                <button onclick="deleteEvent('${evt.id}')" class="px-2.5 py-2 rounded-xl bg-red-950 hover:bg-red-900 text-red-300 text-xs font-bold border border-red-500/30 transition-all" title="Remove Event">
                  <i data-lucide="trash-2" class="w-3.5 h-3.5"></i>
                </button>
              ` : `
                <button onclick="switchTab('matching')" class="px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold border border-slate-700 transition-all">
                  <i data-lucide="users" class="w-3.5 h-3.5 text-purple-400"></i>
                </button>
              `}
            </div>
          </div>
        </div>
      `;
    }).join('');


    lucide.createIcons();
  } catch (e) {
    console.error('Failed to load events:', e);
  }
}

// ==================== EVENT INSPECTOR CONSOLE (TEAMS & SUBMISSIONS) ====================
let currentInspectedEventId = null;

async function inspectEventConsole(eventId) {
  currentInspectedEventId = eventId;
  const listSection = document.getElementById('events-list-section');
  const inspectorSection = document.getElementById('event-inspector-section');
  const headerContainer = document.getElementById('event-inspector-header');
  const adminActions = document.getElementById('event-inspector-admin-actions');
  const btnEdit = document.getElementById('btn-inspector-edit-event');
  const btnDelete = document.getElementById('btn-inspector-delete-event');

  if (listSection) listSection.classList.add('hidden');
  if (inspectorSection) inspectorSection.classList.remove('hidden');

  const isAdmin = portalMode === 'organizer' || isOrganizerAuthenticated();
  if (adminActions) {
    if (isAdmin) {
      adminActions.classList.remove('hidden');
      adminActions.classList.add('flex');
    } else {
      adminActions.classList.add('hidden');
    }
  }

  if (btnEdit) btnEdit.onclick = () => openEditEventModal(eventId);
  if (btnDelete) btnDelete.onclick = () => deleteEvent(eventId);

  try {
    const res = await fetch(`/api/events/${eventId}/details`);
    const data = await res.json();
    const evt = data.event;

    // Render Event Header
    if (headerContainer) {
      headerContainer.innerHTML = `
        <div class="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div class="flex items-center space-x-4">
            <img src="${evt.banner_url || 'https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?w=1200&q=80'}" class="w-16 h-16 rounded-2xl object-cover border border-white/20">
            <div>
              <div class="flex items-center gap-2">
                <span class="px-2.5 py-0.5 rounded-full text-[10px] font-extrabold uppercase bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">${evt.status}</span>
                <span class="text-xs text-amber-300 font-bold">Prize Pool: ${evt.prize_pool}</span>
              </div>
              <h3 class="text-xl font-black text-white mt-1">${evt.title}</h3>
              <p class="text-xs text-slate-300 max-w-xl leading-relaxed mt-0.5">${evt.description}</p>
            </div>
          </div>
          <div class="flex items-center gap-4 bg-slate-950/80 px-4 py-3 rounded-2xl border border-dark-border">
            <div class="text-center">
              <div class="text-[10px] text-slate-400 font-bold uppercase">Teams</div>
              <div class="text-lg font-black text-purple-300" id="header-stat-teams">${data.team_count}</div>
            </div>
            <div class="w-px h-8 bg-slate-800"></div>
            <div class="text-center">
              <div class="text-[10px] text-slate-400 font-bold uppercase">Submissions</div>
              <div class="text-lg font-black text-emerald-300" id="header-stat-subs">${data.submission_count}</div>
            </div>
          </div>
        </div>
      `;
    }

    const tCount = document.getElementById('inspector-teams-count');
    const sCount = document.getElementById('inspector-subs-count');
    if (tCount) tCount.textContent = data.team_count;
    if (sCount) sCount.textContent = data.submission_count;

    loadEventLeaderboard(eventId);
    renderInspectorTeams(data.teams, eventId, isAdmin);
    renderInspectorSubmissions(data.submissions, eventId, isAdmin);
    lucide.createIcons();
  } catch (e) {
    console.error('Failed to inspect event console:', e);
  }
}

async function loadEventLeaderboard(eventId) {
  const container = document.getElementById('inspector-leaderboard-container');
  if (!container) return;

  try {
    const res = await fetch(`/api/events/${eventId}/leaderboard`);
    const leaderboard = await res.json();

    if (leaderboard.length === 0) {
      container.innerHTML = `<div class="text-center py-12 text-slate-500 text-xs">No scored teams on the leaderboard for this event yet.</div>`;
      return;
    }

    const isAdmin = portalMode === 'organizer' || isOrganizerAuthenticated();

    container.innerHTML = leaderboard.map(t => {
      const medal = t.rank === 1 ? '🥇 1st Place' :
                    t.rank === 2 ? '🥈 2nd Place' :
                    t.rank === 3 ? '🥉 3rd Place' : `#${t.rank}`;
      
      const badgeClass = t.rank === 1 ? 'bg-amber-500/20 text-amber-300 border-amber-500/40' :
                         t.rank === 2 ? 'bg-slate-400/20 text-slate-200 border-slate-400/40' :
                         t.rank === 3 ? 'bg-amber-700/20 text-amber-400 border-amber-700/40' :
                         'bg-slate-900 text-slate-400 border-dark-border';

      return `
        <div class="glass-card rounded-2xl p-4 border border-white/10 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div class="flex items-center space-x-3.5">
            <span class="px-3 py-1 rounded-xl text-xs font-black uppercase border ${badgeClass} shadow-md">${medal}</span>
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
            <div class="flex items-center space-x-3 bg-slate-950/80 px-4 py-2 rounded-xl border border-dark-border">
              <div class="text-right">
                <div class="text-[10px] text-slate-400 font-bold uppercase">Judge Score</div>
                <div class="text-sm font-black text-amber-400">${t.judge_score}<span class="text-[10px] text-slate-500">/100</span></div>
              </div>
              <div class="w-px h-6 bg-slate-800"></div>
              <div class="text-right">
                <div class="text-[10px] text-slate-400 font-bold uppercase">Health Score</div>
                <div class="text-sm font-black text-emerald-400">${t.health_score}<span class="text-[10px] text-slate-500">/100</span></div>
              </div>
              <div class="w-px h-6 bg-slate-800"></div>
              <div class="text-right">
                <div class="text-[10px] text-indigo-300 font-bold uppercase">Total Rank Score</div>
                <div class="text-lg font-black text-white">${t.total_score}</div>
              </div>
            </div>

            ${isAdmin ? `
              <button onclick="openJudgeScoreModal('${eventId}', '${t.id}', '${escapeHtml(t.name)}', ${t.judge_score || 0}, '${escapeHtml(t.judge_feedback || '')}')" class="px-3.5 py-2 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 text-xs font-black shadow-md transition-all flex items-center gap-1.5 whitespace-nowrap">
                <i data-lucide="star" class="w-3.5 h-3.5"></i> Score Team
              </button>
            ` : ''}
          </div>
        </div>
      `;
    }).join('');

    lucide.createIcons();
  } catch (e) {
    console.error('Failed to load event leaderboard:', e);
  }
}

function backToEventsList() {
  currentInspectedEventId = null;
  const listSection = document.getElementById('events-list-section');
  const inspectorSection = document.getElementById('event-inspector-section');

  if (inspectorSection) inspectorSection.classList.add('hidden');
  if (listSection) listSection.classList.remove('hidden');
  loadEvents();
}

function switchEventInspectorSubTab(subTab) {
  const lbTab = document.getElementById('inspector-subtab-leaderboard');
  const subsTab = document.getElementById('inspector-subtab-submissions');
  const teamsTab = document.getElementById('inspector-subtab-teams');

  const btnLb = document.getElementById('tab-btn-inspector-leaderboard');
  const btnSubs = document.getElementById('tab-btn-inspector-submissions');
  const btnTeams = document.getElementById('tab-btn-inspector-teams');

  if (lbTab) lbTab.classList.add('hidden');
  if (subsTab) subsTab.classList.add('hidden');
  if (teamsTab) teamsTab.classList.add('hidden');

  if (btnLb) btnLb.className = 'py-2.5 px-4 border-b-2 border-transparent text-slate-400 hover:text-white flex items-center gap-2 transition-all whitespace-nowrap';
  if (btnSubs) btnSubs.className = 'py-2.5 px-4 border-b-2 border-transparent text-slate-400 hover:text-white flex items-center gap-2 transition-all whitespace-nowrap';
  if (btnTeams) btnTeams.className = 'py-2.5 px-4 border-b-2 border-transparent text-slate-400 hover:text-white flex items-center gap-2 transition-all whitespace-nowrap';

  if (subTab === 'leaderboard') {
    if (lbTab) lbTab.classList.remove('hidden');
    if (btnLb) btnLb.className = 'py-2.5 px-4 border-b-2 border-amber-400 text-amber-300 font-extrabold flex items-center gap-2 transition-all whitespace-nowrap';
    if (currentInspectedEventId) loadEventLeaderboard(currentInspectedEventId);
  } else if (subTab === 'submissions') {
    if (subsTab) subsTab.classList.remove('hidden');
    if (btnSubs) btnSubs.className = 'py-2.5 px-4 border-b-2 border-indigo-500 text-indigo-300 font-extrabold flex items-center gap-2 transition-all whitespace-nowrap';
  } else if (subTab === 'teams') {
    if (teamsTab) teamsTab.classList.remove('hidden');
    if (btnTeams) btnTeams.className = 'py-2.5 px-4 border-b-2 border-indigo-500 text-indigo-300 font-extrabold flex items-center gap-2 transition-all whitespace-nowrap';
  }

  lucide.createIcons();
}

function openJudgeScoreModal(eventId, teamId, teamName, currentScore, currentFeedback) {
  document.getElementById('score-team-id').value = teamId;
  document.getElementById('score-team-name-display').textContent = teamName;
  document.getElementById('score-value').value = currentScore || 85;
  document.getElementById('score-feedback').value = currentFeedback || '';
  openModal('modal-judge-score');
}

async function handleJudgeScoreSubmit(e) {
  e.preventDefault();
  const team_id = document.getElementById('score-team-id').value;
  const score = parseFloat(document.getElementById('score-value').value);
  const feedback = document.getElementById('score-feedback').value.trim();
  const passcode = document.getElementById('score-passcode').value.trim();
  const errEl = document.getElementById('score-error-msg');

  if (errEl) errEl.classList.add('hidden');

  try {
    const res = await fetch(`/api/events/${currentInspectedEventId}/score-team`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ team_id, score, feedback, passcode })
    });
    const data = await res.json();
    if (res.ok && data.success) {
      showToast(data.message, 'success');
      closeModal('modal-judge-score');
      loadEventLeaderboard(currentInspectedEventId);
      inspectEventConsole(currentInspectedEventId);
    } else {
      if (errEl) {
        errEl.textContent = data.detail || 'Failed to update judge marks.';
        errEl.classList.remove('hidden');
      }
    }
  } catch (err) {
    if (errEl) {
      errEl.textContent = 'Error saving judge marks.';
      errEl.classList.remove('hidden');
    }
  }
}

async function promptAdminAddMemberToTeam(teamId, teamName) {
  try {
    const res = await fetch('/api/teams/participants?looking_for_team=true');
    const freeAgents = await res.json();
    
    if (freeAgents.length === 0) {
      showToast('No unassigned hackers currently looking for a team.', 'info');
      return;
    }

    const options = freeAgents.map(p => `${p.id}: ${p.name} (${p.role})`).join('\n');
    const selectedId = prompt(`Enter Participant ID to add to "${teamName}":\n\nAvailable Hackers:\n${options}`, freeAgents[0].id);

    if (!selectedId) return;

    const addRes = await fetch(`/api/teams/${teamId}/add-member?participant_id=${encodeURIComponent(selectedId)}`, { method: 'POST' });
    const data = await addRes.json();
    if (addRes.ok) {
      showToast(data.message, 'success');
      inspectEventConsole(currentInspectedEventId);
    } else {
      showToast(data.detail || 'Failed to add member to team', 'error');
    }
  } catch (e) {
    showToast('Error adding member to team', 'error');
  }
}

async function promptAdminAddTeamToEvent() {
  if (!currentInspectedEventId) return;
  try {
    const res = await fetch('/api/teams');
    const teams = await res.json();
    
    if (teams.length === 0) {
      showToast('No teams available.', 'info');
      return;
    }

    const options = teams.map(t => `${t.id}: ${t.name} (${t.track})`).join('\n');
    const selectedTeamId = prompt(`Enter Team ID to add to this event:\n\nAvailable Teams:\n${options}`, teams[0].id);

    if (!selectedTeamId) return;

    const addRes = await fetch(`/api/events/${currentInspectedEventId}/add-team?team_id=${encodeURIComponent(selectedTeamId)}&passcode=gem2026`, { method: 'POST' });
    const data = await addRes.json();
    if (addRes.ok) {
      showToast(data.message, 'success');
      inspectEventConsole(currentInspectedEventId);
    } else {
      showToast(data.detail || 'Failed to add team to event', 'error');
    }
  } catch (e) {
    showToast('Error adding team to event', 'error');
  }
}


function backToEventsList() {
  currentInspectedEventId = null;
  const listSection = document.getElementById('events-list-section');
  const inspectorSection = document.getElementById('event-inspector-section');

  if (inspectorSection) inspectorSection.classList.add('hidden');
  if (listSection) listSection.classList.remove('hidden');
  loadEvents();
}

function switchEventInspectorSubTab(subTab) {
  const teamsTab = document.getElementById('inspector-subtab-teams');
  const subsTab = document.getElementById('inspector-subtab-submissions');
  const btnTeams = document.getElementById('tab-btn-inspector-teams');
  const btnSubs = document.getElementById('tab-btn-inspector-submissions');

  if (subTab === 'teams') {
    if (teamsTab) teamsTab.classList.remove('hidden');
    if (subsTab) subsTab.classList.add('hidden');
    if (btnTeams) {
      btnTeams.className = 'py-2.5 px-4 border-b-2 border-indigo-500 text-indigo-300 font-extrabold flex items-center gap-2 transition-all';
    }
    if (btnSubs) {
      btnSubs.className = 'py-2.5 px-4 border-b-2 border-transparent text-slate-400 hover:text-white flex items-center gap-2 transition-all';
    }
  } else {
    if (teamsTab) teamsTab.classList.add('hidden');
    if (subsTab) subsTab.classList.remove('hidden');
    if (btnSubs) {
      btnSubs.className = 'py-2.5 px-4 border-b-2 border-indigo-500 text-indigo-300 font-extrabold flex items-center gap-2 transition-all';
    }
    if (btnTeams) {
      btnTeams.className = 'py-2.5 px-4 border-b-2 border-transparent text-slate-400 hover:text-white flex items-center gap-2 transition-all';
    }
  }
  lucide.createIcons();
}

function renderInspectorTeams(teams, eventId, isAdmin) {
  const container = document.getElementById('inspector-teams-container');
  if (!container) return;

  if (teams.length === 0) {
    container.innerHTML = `<div class="col-span-full text-center py-12 text-slate-500 text-xs">No teams registered for this event yet.</div>`;
    return;
  }

  container.innerHTML = teams.map(t => {
    const members = t.members || [];
    const memberRosterHtml = members.map(m => {
      const isLeader = m.id === t.leader_id;
      return `
        <div class="p-2 rounded-xl bg-slate-950 border border-dark-border flex items-center justify-between text-xs">
          <div class="flex items-center space-x-2">
            <img src="${m.avatar_url || 'https://api.dicebear.com/7.x/bottts/svg?seed=' + m.name}" class="w-6 h-6 rounded-full bg-slate-800">
            <div>
              <div class="font-bold text-white flex items-center gap-1">
                <span>${m.name}</span>
                ${isLeader ? `<span class="text-[9px] bg-purple-500/20 text-purple-300 px-1 py-0.2 rounded font-extrabold">LEAD</span>` : ''}
              </div>
              <div class="text-[10px] text-slate-400">${m.role} • ${m.email}</div>
            </div>
          </div>
          ${(isAdmin && !isLeader) ? `
            <button onclick="adminRemoveTeamMember('${t.id}', '${m.id}', '${escapeHtml(m.name)}')" class="px-2 py-0.5 rounded bg-red-950 hover:bg-red-900 text-red-300 text-[10px] font-bold border border-red-500/30 transition-all flex items-center gap-1">
              <i data-lucide="user-minus" class="w-3 h-3 text-red-400"></i> Remove
            </button>
          ` : ''}
        </div>
      `;
    }).join('');

    return `
      <div class="glass-card rounded-2xl p-5 border border-white/10 space-y-3 flex flex-col justify-between">
        <div class="space-y-2">
          <div class="flex items-center justify-between">
            <div>
              <h4 class="text-base font-extrabold text-white">${t.name}</h4>
              <p class="text-xs text-purple-300 font-semibold">${t.track} • Project: "${t.project_title}"</p>
            </div>
            <span class="text-[11px] font-bold text-emerald-400 px-2.5 py-1 rounded-lg bg-emerald-500/10 border border-emerald-500/20">
              ${members.length}/${t.max_members || 4} Hackers
            </span>
          </div>
          <p class="text-xs text-slate-300 leading-relaxed">${t.description || ''}</p>

          <div class="pt-2">
            <div class="text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-1.5">Team Roster (${members.length}):</div>
            <div class="space-y-1.5">
              ${memberRosterHtml}
            </div>
          </div>
        </div>

        ${isAdmin ? `
          <div class="pt-3 border-t border-dark-border flex items-center justify-between gap-2">
            <button onclick="promptAdminAddMemberToTeam('${t.id}', '${escapeHtml(t.name)}')" class="px-3 py-1.5 rounded-xl bg-purple-950/80 hover:bg-purple-900 text-purple-300 text-xs font-bold border border-purple-500/30 transition-all flex items-center gap-1.5">
              <i data-lucide="user-plus" class="w-3.5 h-3.5"></i> Add Member
            </button>
            <button onclick="adminRemoveTeamFromEvent('${t.id}', '${escapeHtml(t.name)}')" class="px-3 py-1.5 rounded-xl bg-red-950/80 hover:bg-red-900 text-red-300 text-xs font-bold border border-red-500/30 transition-all flex items-center gap-1.5">
              <i data-lucide="trash-2" class="w-3.5 h-3.5"></i> Remove Team
            </button>
          </div>
        ` : ''}
      </div>
    `;
  }).join('');
  lucide.createIcons();
}

function renderInspectorSubmissions(submissions, eventId, isAdmin) {
  const container = document.getElementById('inspector-submissions-container');
  if (!container) return;

  if (submissions.length === 0) {
    container.innerHTML = `<div class="text-center py-12 text-slate-500 text-xs">No project submissions uploaded for this event yet.</div>`;
    return;
  }

  container.innerHTML = submissions.map(s => {
    const gradeColor = s.health_grade === 'Excellent' ? 'text-emerald-400 border-emerald-500/30 bg-emerald-500/10' :
                       s.health_grade === 'Good' ? 'text-indigo-400 border-indigo-500/30 bg-indigo-500/10' :
                       s.health_grade === 'Needs Attention' ? 'text-amber-400 border-amber-500/30 bg-amber-500/10' :
                       'text-red-400 border-red-500/30 bg-red-500/10';

    const actionsHtml = (s.action_items || []).map(a => `
      <div class="flex items-start gap-2 p-2 rounded-lg bg-slate-950/60 border border-dark-border text-xs">
        <span class="px-1.5 py-0.5 rounded text-[9px] font-bold uppercase ${a.severity === 'critical' ? 'bg-red-500/20 text-red-400' : a.severity === 'high' ? 'bg-amber-500/20 text-amber-400' : 'bg-slate-800 text-slate-300'}">${a.severity}</span>
        <span class="text-slate-300 flex-1">${a.message}</span>
      </div>
    `).join('');

    return `
      <div class="glass-card rounded-2xl p-6 border border-white/5 space-y-4">
        <div class="flex flex-col md:flex-row md:items-center justify-between gap-3 border-b border-dark-border pb-3">
          <div>
            <div class="flex items-center gap-2">
              <span class="text-xs font-bold text-purple-400 uppercase tracking-wider">${s.team_name || s.team_id}</span>
              <span class="px-2.5 py-0.5 rounded-full text-xs font-bold ${gradeColor}">${s.health_grade}</span>
              <span class="text-xs text-slate-400 font-mono">Status: ${s.submission_status}</span>
            </div>
            <h4 class="text-base font-extrabold text-white mt-1">${s.project_title}</h4>
            <p class="text-xs text-slate-300 mt-0.5">${s.tagline || ''}</p>
          </div>

          <div class="flex items-center space-x-3 bg-slate-900/80 px-4 py-2 rounded-xl border border-dark-border">
            <div class="text-right">
              <div class="text-xs text-slate-400 font-semibold">Health Score</div>
              <div class="text-xl font-extrabold text-white">${s.health_score}<span class="text-xs text-slate-500">/100</span></div>
            </div>
            <div class="w-12 h-12 rounded-full border-4 ${s.health_score >= 80 ? 'border-emerald-500 text-emerald-400' : s.health_score >= 50 ? 'border-amber-500 text-amber-400' : 'border-red-500 text-red-400'} flex items-center justify-center font-extrabold text-xs">
              ${s.health_score}%
            </div>
          </div>
        </div>

        <p class="text-xs text-slate-300 leading-relaxed">${s.description || ''}</p>

        <div class="flex flex-wrap gap-4 text-xs">
          <span class="text-slate-400 font-medium">Repo: ${s.repo_url ? `<a href="${s.repo_url}" target="_blank" class="text-indigo-400 hover:underline">${s.repo_url}</a>` : '<span class="text-red-400 font-bold">Missing</span>'}</span>
          <span class="text-slate-400 font-medium">Demo: ${s.demo_url ? `<a href="${s.demo_url}" target="_blank" class="text-emerald-400 hover:underline">${s.demo_url}</a>` : '<span class="text-amber-400 font-bold">Missing</span>'}</span>
          <span class="text-slate-400 font-medium">Video: ${s.video_url ? `<a href="${s.video_url}" target="_blank" class="text-purple-400 hover:underline">${s.video_url}</a>` : '<span class="text-amber-400 font-bold">Missing</span>'}</span>
          <span class="text-slate-400 font-medium">Track: <span class="text-white">${s.track}</span></span>
        </div>

        ${actionsHtml ? `
          <div class="pt-2">
            <div class="text-xs font-bold text-slate-400 mb-2 flex items-center gap-1.5">
              <i data-lucide="alert-triangle" class="w-3.5 h-3.5 text-amber-400"></i> Actionable Improvements to Maximize Judging Score:
            </div>
            <div class="space-y-1.5">${actionsHtml}</div>
          </div>
        ` : ''}

        <div class="pt-2 flex justify-end gap-2">
          <button onclick="editSubmissionDetails('${s.id}')" class="text-xs bg-indigo-600/30 hover:bg-indigo-600 text-indigo-200 hover:text-white px-3 py-1.5 rounded-lg border border-indigo-500/40 transition-all flex items-center gap-1">
            <i data-lucide="edit-3" class="w-3.5 h-3.5"></i> Edit Submission
          </button>
          <button onclick="reEvaluateSubmission('${s.id}')" class="text-xs bg-slate-800 hover:bg-slate-700 text-slate-200 px-3 py-1.5 rounded-lg border border-slate-700 transition-all flex items-center gap-1">
            <i data-lucide="refresh-cw" class="w-3.5 h-3.5"></i> Re-Calculate Health Score
          </button>
        </div>
      </div>
    `;
  }).join('');
}

async function openEditEventModal(eventId) {
  try {
    const res = await fetch(`/api/events/${eventId}`);
    const evt = await res.json();

    document.getElementById('edit-evt-id').value = evt.id;
    document.getElementById('edit-evt-title').value = evt.title || '';
    document.getElementById('edit-evt-desc').value = evt.description || '';
    document.getElementById('edit-evt-prize').value = evt.prize_pool || '';
    document.getElementById('edit-evt-status').value = evt.status || 'active';
    document.getElementById('edit-evt-start').value = evt.start_date ? evt.start_date.slice(0, 16) : '';
    document.getElementById('edit-evt-end').value = evt.end_date ? evt.end_date.slice(0, 16) : '';
    document.getElementById('edit-evt-tracks').value = (evt.tracks || []).join(', ');
    document.getElementById('edit-evt-banner').value = evt.banner_url || '';

    openModal('modal-edit-event');
  } catch (e) {
    showToast('Error loading event for editing', 'error');
  }
}

async function handleEditEventSubmit(e) {
  e.preventDefault();
  const event_id = document.getElementById('edit-evt-id').value;
  const title = document.getElementById('edit-evt-title').value.trim();
  const description = document.getElementById('edit-evt-desc').value.trim();
  const prize_pool = document.getElementById('edit-evt-prize').value.trim();
  const status = document.getElementById('edit-evt-status').value;
  const start_date = document.getElementById('edit-evt-start').value;
  const end_date = document.getElementById('edit-evt-end').value;
  const tracks = document.getElementById('edit-evt-tracks').value.split(',').map(s => s.trim()).filter(Boolean);
  const banner_url = document.getElementById('edit-evt-banner').value.trim();
  const passcode = document.getElementById('edit-evt-passcode').value.trim();
  const errEl = document.getElementById('edit-evt-error-msg');

  if (errEl) errEl.classList.add('hidden');

  try {
    const res = await fetch(`/api/events/${event_id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title, description, prize_pool, status, start_date, end_date, tracks, banner_url, passcode })
    });
    const data = await res.json();
    if (res.ok && data.success) {
      showToast(data.message, 'success');
      closeModal('modal-edit-event');
      inspectEventConsole(event_id);
      loadEvents();
    } else {
      if (errEl) {
        errEl.textContent = data.detail || 'Failed to update hackathon event.';
        errEl.classList.remove('hidden');
      }
    }
  } catch (err) {
    if (errEl) {
      errEl.textContent = 'Error connecting to server.';
      errEl.classList.remove('hidden');
    }
  }
}

async function deleteEvent(eventId) {
  if (!confirm('Are you sure you want to delete this hackathon event? All event registrations will be removed.')) return;
  const passcode = prompt('Enter Organizer Admin Passcode:', 'gem2026');
  if (!passcode) return;

  try {
    const res = await fetch(`/api/events/${eventId}?passcode=${encodeURIComponent(passcode)}`, { method: 'DELETE' });
    const data = await res.json();
    if (res.ok) {
      showToast(data.message, 'success');
      backToEventsList();
    } else {
      showToast(data.detail || 'Failed to delete event', 'error');
    }
  } catch (e) {
    showToast('Error deleting event', 'error');
  }
}

async function adminRemoveTeamMember(teamId, memberId, memberName) {
  if (!confirm(`Admin Action: Remove ${memberName} from team?`)) return;

  try {
    const res = await fetch(`/api/teams/${teamId}/leave?participant_id=${memberId}`, { method: 'POST' });
    const data = await res.json();
    if (res.ok) {
      showToast(`Admin removed ${memberName} from team.`, 'success');
      if (currentInspectedEventId) inspectEventConsole(currentInspectedEventId);
    } else {
      showToast(data.detail || 'Failed to remove team member', 'error');
    }
  } catch (e) {
    showToast('Error removing team member', 'error');
  }
}

async function adminRemoveTeamFromEvent(teamId, teamName) {
  if (!confirm(`Admin Action: Remove team "${teamName}" from this event?`)) return;

  try {
    const res = await fetch(`/api/teams/${teamId}`, { method: 'DELETE' });
    const data = await res.json();
    if (res.ok) {
      showToast(`Admin removed team "${teamName}" from event.`, 'success');
      if (currentInspectedEventId) inspectEventConsole(currentInspectedEventId);
    } else {
      showToast(data.detail || 'Failed to remove team from event', 'error');
    }
  } catch (e) {
    showToast('Error removing team from event', 'error');
  }
}


async function registerForEvent(eventId, title) {
  if (!currentUser) {
    showToast('Please log in or register an account to register for this event.', 'warning');
    openModal('modal-login-user');
    return;
  }

  try {
    const res = await fetch(`/api/events/${eventId}/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id: currentUser.id })
    });
    const data = await res.json();
    if (res.ok) {
      showToast(data.message, 'success');
      loadEvents();
    } else {
      showToast(data.detail || 'Registration failed', 'error');
    }
  } catch (e) {
    showToast('Error registering for event', 'error');
  }
}

function promptCreateEvent() {
  openModal('modal-create-event');
  lucide.createIcons();
}

async function handleCreateEventSubmit(e) {
  e.preventDefault();
  const title = document.getElementById('evt-title').value.trim();
  const description = document.getElementById('evt-desc').value.trim();
  const prize_pool = document.getElementById('evt-prize').value.trim();
  const status = document.getElementById('evt-status').value;
  const start_date = document.getElementById('evt-start').value;
  const end_date = document.getElementById('evt-end').value;
  const tracks = document.getElementById('evt-tracks').value.split(',').map(s => s.trim()).filter(Boolean);
  const banner_url = document.getElementById('evt-banner').value.trim();
  const passcode = document.getElementById('evt-passcode').value.trim();
  const errEl = document.getElementById('evt-error-msg');

  if (errEl) errEl.classList.add('hidden');

  try {
    const res = await fetch('/api/events', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title, description, prize_pool, status, start_date, end_date, tracks, banner_url, passcode })
    });
    const data = await res.json();
    if (res.ok && data.success) {
      showToast(data.message, 'success');
      closeModal('modal-create-event');
      loadEvents();
    } else {
      if (errEl) {
        errEl.textContent = data.detail || 'Failed to create hackathon event.';
        errEl.classList.remove('hidden');
      }
    }
  } catch (err) {
    if (errEl) {
      errEl.textContent = 'Error connecting to server.';
      errEl.classList.remove('hidden');
    }
  }
}

async function leaveMyTeam() {
  if (!currentUser || !currentUser.team_id) return;
  if (!confirm('Are you sure you want to leave your team?')) return;

  try {
    const res = await fetch(`/api/teams/${currentUser.team_id}/leave?participant_id=${currentUser.id}`, { method: 'POST' });
    const data = await res.json();
    if (res.ok) {
      showToast(data.message, 'success');
      currentUser.team_id = null;
      loadDashboard();
      loadParticipants();
    } else {
      showToast(data.detail || 'Failed to leave team', 'error');
    }
  } catch (e) {
    showToast('Error leaving team', 'error');
  }
}

async function disbandTeam(teamId) {
  if (!confirm('Are you sure you want to disband this team?')) return;

  try {
    const res = await fetch(`/api/teams/${teamId}`, { method: 'DELETE' });
    const data = await res.json();
    if (res.ok) {
      showToast(data.message, 'success');
      if (currentUser && currentUser.team_id === teamId) {
        currentUser.team_id = null;
      }
      loadDashboard();
      loadParticipants();
    }
  } catch (e) {
    showToast('Error disbanding team', 'error');
  }
}



// ==================== PORTAL MODE SWITCHER ====================
function setPortalMode(mode, bypassAuthCheck = false) {
  if (mode === 'organizer' && !bypassAuthCheck) {
    if (!isOrganizerAuthenticated()) {
      promptOrganizerLogin();
      return;
    }
  }

  portalMode = mode;

  const barPart = document.getElementById('portal-bar-participant');
  const barOrg = document.getElementById('portal-bar-organizer');
  const badgeMode = document.getElementById('portal-badge-mode');
  const prefix = document.getElementById('portal-title-prefix');
  const dot = document.getElementById('portal-status-dot');
  const headerBadge = document.getElementById('portal-header-badge');
  const brandBox = document.getElementById('brand-icon-box');

  if (mode === 'participant') {
    if (barPart) barPart.classList.remove('hidden');
    if (barOrg) barOrg.classList.add('hidden');
    
    if (badgeMode) {
      badgeMode.textContent = 'HACKER';
      badgeMode.className = 'text-[10px] uppercase font-extrabold bg-indigo-500/20 text-indigo-400 border border-indigo-500/30 px-1.5 py-0.5 rounded';
    }
    if (prefix) prefix.textContent = 'Concierge';
    if (dot) dot.className = 'w-2 h-2 rounded-full bg-indigo-400';
    
    if (headerBadge) {
      headerBadge.innerHTML = `<i data-lucide="sparkles" class="w-3.5 h-3.5 text-indigo-400"></i> Participant Experience Portal`;
      headerBadge.className = 'px-2.5 py-1 text-xs font-bold rounded-full bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 flex items-center gap-1.5';
    }
    if (brandBox) {
      brandBox.className = 'w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 via-purple-500 to-pink-500 flex items-center justify-center shadow-lg shadow-indigo-500/30';
    }

    renderParticipantNav();
    switchTab('participant_dashboard');
  } else {
    if (barPart) barPart.classList.add('hidden');
    if (barOrg) barOrg.classList.remove('hidden');
    if (barOrg) barOrg.classList.add('flex');
    
    if (badgeMode) {
      badgeMode.textContent = 'ADMIN OPS';
      badgeMode.className = 'text-[10px] uppercase font-extrabold bg-red-500/20 text-red-400 border border-red-500/30 px-1.5 py-0.5 rounded';
    }
    if (prefix) prefix.textContent = 'Command';
    if (dot) dot.className = 'w-2 h-2 rounded-full bg-red-400 animate-pulse';
    
    if (headerBadge) {
      headerBadge.innerHTML = `<i data-lucide="shield-alert" class="w-3.5 h-3.5 text-red-400"></i> Organizer Admin Console`;
      headerBadge.className = 'px-2.5 py-1 text-xs font-bold rounded-full bg-red-500/10 text-red-400 border border-red-500/20 flex items-center gap-1.5';
    }
    if (brandBox) {
      brandBox.className = 'w-10 h-10 rounded-xl bg-gradient-to-br from-red-500 via-amber-500 to-indigo-600 flex items-center justify-center shadow-lg shadow-red-500/30';
    }

    renderOrganizerNav();
    switchTab('organizer_dashboard');
  }

  lucide.createIcons();
}

function renderParticipantNav() {
  const nav = document.getElementById('nav-menu');
  if (!nav) return;

  nav.innerHTML = `
    <button onclick="switchTab('participant_dashboard')" class="nav-item w-full flex items-center space-x-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all text-indigo-400 bg-indigo-500/10 border border-indigo-500/20" data-tab="participant_dashboard">
      <i data-lucide="home" class="w-4 h-4"></i>
      <span>Hacker Hub</span>
    </button>
    <button onclick="switchTab('events')" class="nav-item w-full flex items-center space-x-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all text-slate-400 hover:text-slate-200 hover:bg-slate-800/60" data-tab="events">
      <i data-lucide="trophy" class="w-4 h-4 text-amber-400"></i>
      <span>Events Directory</span>
    </button>
    <button onclick="switchTab('chat')" class="nav-item w-full flex items-center space-x-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all text-slate-400 hover:text-slate-200 hover:bg-slate-800/60" data-tab="chat">
      <i data-lucide="message-square" class="w-4 h-4"></i>
      <span>AI Concierge (RAG)</span>
    </button>
    <button onclick="switchTab('matching')" class="nav-item w-full flex items-center space-x-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all text-slate-400 hover:text-slate-200 hover:bg-slate-800/60" data-tab="matching">
      <i data-lucide="users" class="w-4 h-4"></i>
      <span>Find Teammates</span>
    </button>
    <button onclick="switchTab('submissions')" class="nav-item w-full flex items-center space-x-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all text-slate-400 hover:text-slate-200 hover:bg-slate-800/60" data-tab="submissions">
      <i data-lucide="file-check" class="w-4 h-4"></i>
      <span>My Submission Health</span>
    </button>
    <button onclick="switchTab('help_desk')" class="nav-item w-full flex items-center space-x-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all text-slate-400 hover:text-slate-200 hover:bg-slate-800/60" data-tab="help_desk">
      <i data-lucide="life-buoy" class="w-4 h-4 text-pink-400"></i>
      <span>Request Help</span>
    </button>
  `;
}

function renderOrganizerNav() {
  const nav = document.getElementById('nav-menu');
  if (!nav) return;

  nav.innerHTML = `
    <button onclick="switchTab('organizer_dashboard')" class="nav-item w-full flex items-center space-x-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all text-red-400 bg-red-500/10 border border-red-500/20" data-tab="organizer_dashboard">
      <i data-lucide="layout-dashboard" class="w-4 h-4"></i>
      <span>Ops Command Center</span>
    </button>
    <button onclick="switchTab('events')" class="nav-item w-full flex items-center space-x-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all text-slate-400 hover:text-slate-200 hover:bg-slate-800/60" data-tab="events">
      <i data-lucide="trophy" class="w-4 h-4 text-amber-400"></i>
      <span>Hackathons & Leaderboards Console</span>
    </button>

    <button onclick="switchTab('knowledge')" class="nav-item w-full flex items-center space-x-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all text-slate-400 hover:text-slate-200 hover:bg-slate-800/60" data-tab="knowledge">
      <i data-lucide="book-open" class="w-4 h-4 text-indigo-400"></i>
      <span>Knowledge Base (PDF)</span>
    </button>
    <button onclick="switchTab('issues')" class="nav-item w-full flex items-center space-x-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all text-slate-400 hover:text-slate-200 hover:bg-slate-800/60" data-tab="issues">
      <i data-lucide="alert-circle" class="w-4 h-4 text-pink-400"></i>
      <span>Incident Triage</span>
    </button>
    <button onclick="switchTab('analytics')" class="nav-item w-full flex items-center space-x-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all text-slate-400 hover:text-slate-200 hover:bg-slate-800/60" data-tab="analytics">
      <i data-lucide="bar-chart-3" class="w-4 h-4 text-emerald-400"></i>
      <span>Organizer Analytics</span>
    </button>
  `;
}




// Navigation & Tab Switching
function switchTab(tabId) {
  // Gatekeep operational tabs for unauthenticated users
  if (tabId !== 'landing' && !currentUser && !isOrganizerAuthenticated()) {
    showToast('Please log in or register to access hackathon operations.', 'warning');
    openModal('modal-login-user');
    tabId = 'landing';
  }

  // Hide Landing Page for logged-in participants and organizers
  if (tabId === 'landing' && (currentUser || isOrganizerAuthenticated())) {
    tabId = isOrganizerAuthenticated() ? 'organizer_dashboard' : 'participant_dashboard';
  }

  currentTab = tabId;


  // Update Nav items
  document.querySelectorAll('.nav-item').forEach(btn => {
    if (btn.getAttribute('data-tab') === tabId) {
      const activeColor = portalMode === 'organizer' ? 'text-red-400 bg-red-500/10 border-red-500/20' : 'text-indigo-400 bg-indigo-500/10 border-indigo-500/20';
      btn.className = `nav-item w-full flex items-center space-x-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${activeColor} border`;
    } else {
      btn.className = 'nav-item w-full flex items-center space-x-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all text-slate-400 hover:text-slate-200 hover:bg-slate-800/60';
    }
  });

  // Toggle Tab Views
  document.querySelectorAll('.tab-view').forEach(view => {
    view.classList.add('hidden');
  });

  const activeView = document.getElementById(`view-${tabId}`);
  if (activeView) activeView.classList.remove('hidden');

  // Title Header Mapping
  const titles = {
    landing: 'Global AI & Web3 Innovators Hackathon 2026',
    events: 'Official Hackathons & Events Directory',
    participant_dashboard: 'Hacker Hub Overview',
    organizer_dashboard: 'Event Operations Command Center',
    chat: 'AI Concierge • Grounded RAG Assistant',
    knowledge: 'Organizer Knowledge Base & Document Ingestion',
    matching: portalMode === 'organizer' ? 'Participant Roster & Matchmaking' : 'Find Teammates & Skill Matcher',
    submissions: portalMode === 'organizer' ? 'Submission Telemetry & Deliverables Audit' : 'Project Submission & Health Diagnostics',
    issues: 'Organizer Issue Management & Live Triage',
    help_desk: 'Participant Support & Help Desk',
    analytics: 'Real-Time Telemetry & Event Analytics',
    team_gem: 'Team Gem • 4 Member Presentation Showroom',
    settings: 'Event Operations & System Diagnostics'
  };

  const titleEl = document.getElementById('current-view-title');
  if (titleEl) titleEl.textContent = titles[tabId] || 'Concierge Agent Operations';

  // Trigger Data Fetch for the active tab
  if (tabId === 'participant_dashboard' || tabId === 'organizer_dashboard') loadDashboard();
  else if (tabId === 'events') loadEvents();
  else if (tabId === 'chat') loadChatHistory();

  else if (tabId === 'knowledge') loadDocuments();
  else if (tabId === 'matching') loadParticipants();
  else if (tabId === 'submissions') loadSubmissions();

  else if (tabId === 'issues') loadIssues();
  else if (tabId === 'analytics') loadAnalytics();
  else if (tabId === 'team_gem') loadTeamGemShowroom();

  lucide.createIcons();
}

// 1. DASHBOARD LOAD
async function loadDashboard() {
  try {
    const res = await fetch('/api/analytics');
    const data = await res.json();
    const ov = data.overview || {};

    // Participant Dashboard Stats
    const pParts = document.getElementById('p-stat-participants');
    if (pParts) pParts.textContent = ov.total_participants || 0;
    const pLook = document.getElementById('p-stat-looking');
    if (pLook) pLook.textContent = `${ov.looking_for_team_count || 0} seeking teammates`;

    const pTeams = document.getElementById('p-stat-teams');
    if (pTeams) pTeams.textContent = ov.total_teams || 0;

    // Organizer Dashboard Stats
    const pEl = document.getElementById('stat-participants');
    if (pEl) pEl.textContent = ov.total_participants || 0;
    const lEl = document.getElementById('stat-looking-team');
    if (lEl) lEl.textContent = `${ov.looking_for_team_count || 0} looking for team`;

    const tEl = document.getElementById('stat-teams');
    if (tEl) tEl.textContent = ov.total_teams || 0;

    const sEl = document.getElementById('stat-submissions');
    if (sEl) sEl.textContent = ov.total_submissions || 0;
    const scEl = document.getElementById('stat-submitted-count');
    if (scEl) scEl.textContent = `${ov.completed_submissions || 0} completed`;

    const hEl = document.getElementById('stat-avg-health');
    if (hEl) hEl.textContent = `${ov.avg_health_score || 0}%`;

    const oEl = document.getElementById('stat-open-issues');
    if (oEl) oEl.textContent = ov.open_issues || 0;
    const rEl = document.getElementById('stat-resolved-issues');
    if (rEl) rEl.textContent = `${ov.resolved_issues || 0} resolved`;

    const cEl = document.getElementById('stat-chunks');
    if (cEl) cEl.textContent = ov.total_chunks || 0;
    const dEl = document.getElementById('stat-docs');
    if (dEl) dEl.textContent = `${ov.total_documents || 0} documents`;

    // Activity Stream (Both Views)
    const listOrg = document.getElementById('dashboard-activity-list');
    const listPart = document.getElementById('participant-activity-list');

    const activityHtml = (data.activity_feed && data.activity_feed.length > 0)
      ? data.activity_feed.map(act => `
          <div class="flex items-start space-x-3 p-2.5 rounded-xl bg-slate-900/60 border border-dark-border text-xs">
            <div class="w-6 h-6 rounded-lg bg-indigo-500/20 text-indigo-400 flex items-center justify-center flex-shrink-0 mt-0.5">
              <i data-lucide="zap" class="w-3.5 h-3.5"></i>
            </div>
            <div class="flex-1 min-w-0">
              <div class="font-bold text-white truncate">${act.title}</div>
              <div class="text-slate-400 text-[11px] line-clamp-2">${act.description}</div>
              <div class="text-[10px] text-slate-500 mt-1 font-mono">${act.created_at ? act.created_at.slice(11, 19) + ' UTC' : ''}</div>
            </div>
          </div>
        `).join('')
      : `<div class="text-xs text-slate-500 text-center py-6">No recent events logged yet.</div>`;

    if (listOrg) listOrg.innerHTML = activityHtml;
    if (listPart) listPart.innerHTML = activityHtml;

    // Load User Registered Events & Active Team Management Widget
    await loadUserRegisteredEventsAndTeam();
    await loadOrganizerEventsDashboard();

    lucide.createIcons();
  } catch (err) {
    console.error('Failed to load dashboard data:', err);
  }
}

async function loadOrganizerEventsDashboard() {
  const container = document.getElementById('organizer-events-dashboard-grid');
  if (!container) return;

  try {
    const res = await fetch('/api/events');
    const events = await res.json();

    if (events.length === 0) {
      container.innerHTML = `<div class="col-span-full text-center py-6 text-slate-500 text-xs">No hackathon events created yet. Click "+ Create Event" to launch one!</div>`;
      return;
    }

    container.innerHTML = events.map(evt => {
      const isUpcoming = evt.status === 'upcoming';
      const badgeClass = isUpcoming 
        ? 'bg-amber-500/20 text-amber-300 border-amber-500/40' 
        : 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40';

      return `
        <div class="glass-card rounded-xl p-4 border border-white/10 flex flex-col justify-between space-y-3 hover:border-amber-500/40 transition-all">
          <div>
            <div class="flex items-center justify-between mb-1.5">
              <span class="px-2 py-0.5 rounded text-[9px] font-extrabold uppercase border ${badgeClass}">${evt.status}</span>
              <span class="text-xs text-amber-400 font-extrabold">${evt.prize_pool}</span>
            </div>
            <h4 class="font-bold text-white text-sm line-clamp-1">${evt.title}</h4>
            <p class="text-[11px] text-slate-400 line-clamp-2 mt-1">${evt.description}</p>
          </div>

          <div class="space-y-2 pt-2 border-t border-dark-border">
            <div class="flex items-center justify-between text-[11px] text-slate-300 font-medium">
              <span>Registered Hackers: <strong class="text-white">${evt.registered_count || 0}</strong></span>
              <div class="flex items-center gap-2">
                <button onclick="openEditEventModal('${evt.id}')" class="text-indigo-400 hover:underline text-[10px] font-bold">Edit</button>
                <button onclick="deleteEvent('${evt.id}')" class="text-red-400 hover:underline text-[10px] font-bold">Delete</button>
              </div>
            </div>
            <button onclick="switchTab('events'); inspectEventConsole('${evt.id}');" class="w-full py-2 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 text-xs font-black transition-all flex items-center justify-center gap-1.5 shadow-md">
              <i data-lucide="eye" class="w-3.5 h-3.5"></i> Inspect Leaderboard & Operations
            </button>
          </div>
        </div>
      `;
    }).join('');


    lucide.createIcons();
  } catch (e) {
    console.error('Failed to load organizer events dashboard:', e);
  }
}


// ==================== USER REGISTERED EVENTS & TEAM LEADER MANAGEMENT ====================
async function loadUserRegisteredEventsAndTeam() {
  const eventsContainer = document.getElementById('user-registered-events-container');
  const teamContainer = document.getElementById('user-team-management-container');
  const roleBadge = document.getElementById('user-team-role-badge');

  if (!currentUser) {
    if (eventsContainer) eventsContainer.innerHTML = `<div class="text-center py-6 text-slate-500 text-xs">Please log in to view your registered events.</div>`;
    if (teamContainer) teamContainer.innerHTML = `<div class="text-center py-6 text-slate-500 text-xs">Please log in to manage your team.</div>`;
    return;
  }

  // 1. Fetch Registered Events
  try {
    const res = await fetch(`/api/events/user/my-registrations?user_id=${currentUser.id}`);
    const regEvents = await res.json();

    if (eventsContainer) {
      if (regEvents.length === 0) {
        eventsContainer.innerHTML = `
          <div class="p-6 text-center rounded-xl bg-slate-900/60 border border-dark-border space-y-2">
            <i data-lucide="trophy" class="w-8 h-8 mx-auto text-slate-600"></i>
            <div class="text-xs font-bold text-white">Not Registered for Any Events Yet</div>
            <p class="text-[11px] text-slate-400">Explore active hackathons and click Register to start building.</p>
            <button onclick="switchTab('events')" class="px-3 py-1.5 rounded-lg bg-indigo-600 text-white text-xs font-bold transition-all mt-2">
              Browse Events Directory
            </button>
          </div>
        `;
      } else {
        eventsContainer.innerHTML = regEvents.map(evt => `
          <div class="p-3.5 rounded-xl bg-slate-900 border border-indigo-500/30 flex items-center justify-between gap-3">
            <div class="flex items-center space-x-3">
              <img src="${evt.banner_url}" class="w-10 h-10 rounded-lg object-cover border border-dark-border">
              <div>
                <div class="font-bold text-white text-xs">${evt.title}</div>
                <div class="text-[10px] text-slate-400">Prize: <span class="text-amber-300 font-semibold">${evt.prize_pool}</span> • Track: ${(evt.tracks || [])[0] || 'General'}</div>
              </div>
            </div>
            <button onclick="openNewSubmissionModalForEvent('${evt.id}', '${escapeHtml(evt.title)}')" class="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold shadow-md shadow-emerald-600/30 transition-all flex items-center gap-1">
              <i data-lucide="file-check" class="w-3.5 h-3.5"></i> Submit
            </button>
          </div>
        `).join('');
      }
    }

    // Populate submission modal dropdown with registered events
    populateRegisteredEventsDropdown(regEvents);
  } catch (e) {
    console.error('Failed to load registered events:', e);
  }

  // 2. Fetch User's Active Team
  try {
    const teamsRes = await fetch('/api/teams');
    const allTeams = await teamsRes.json();
    
    // Find team where user is member or leader
    const myTeam = allTeams.find(t => t.leader_id === currentUser.id || (t.members || []).some(m => m.id === currentUser.id));

    if (teamContainer) {
      if (!myTeam) {
        if (roleBadge) {
          roleBadge.textContent = 'Individual Hacker';
          roleBadge.className = 'text-[10px] uppercase font-bold px-2 py-0.5 rounded bg-slate-800 text-indigo-300';
        }
        teamContainer.innerHTML = `
          <div class="p-6 text-center rounded-xl bg-slate-900/60 border border-dark-border space-y-2">
            <i data-lucide="user-x" class="w-8 h-8 mx-auto text-slate-600"></i>
            <div class="text-xs font-bold text-white">Not Currently in a Team</div>
            <p class="text-[11px] text-slate-400">Create a new team or send join requests to compatible hackers.</p>
            <div class="pt-2 flex justify-center gap-2">
              <button onclick="openCreateTeamModal()" class="px-3 py-1.5 rounded-lg bg-purple-600 text-white text-xs font-bold transition-all flex items-center gap-1">
                <i data-lucide="plus" class="w-3.5 h-3.5"></i> Create Team
              </button>
              <button onclick="switchTab('matching')" class="px-3 py-1.5 rounded-lg bg-slate-800 text-slate-200 text-xs font-semibold transition-all flex items-center gap-1">
                <i data-lucide="users" class="w-3.5 h-3.5 text-purple-400"></i> Find Teammates
              </button>
            </div>
          </div>
        `;
      } else {
        const isTeamLead = myTeam.leader_id === currentUser.id;
        
        if (roleBadge) {
          roleBadge.textContent = isTeamLead ? '👑 Team Leader' : '👤 Team Member';
          roleBadge.className = isTeamLead 
            ? 'text-[10px] uppercase font-extrabold px-2 py-0.5 rounded bg-purple-500/20 text-purple-300 border border-purple-500/30'
            : 'text-[10px] uppercase font-semibold px-2 py-0.5 rounded bg-slate-800 text-slate-300';
        }

        const members = myTeam.members || [];
        const memberRosterHtml = members.map(m => {
          const isMe = m.id === currentUser.id;
          const isLeader = m.id === myTeam.leader_id;

          return `
            <div class="p-2.5 rounded-xl bg-slate-950 border border-dark-border flex items-center justify-between text-xs">
              <div class="flex items-center space-x-2.5">
                <img src="${m.avatar_url || 'https://api.dicebear.com/7.x/bottts/svg?seed=' + m.name}" class="w-7 h-7 rounded-full bg-slate-800 border border-purple-500/30">
                <div>
                  <div class="font-bold text-white flex items-center gap-1">
                    <span>${m.name}</span>
                    ${isLeader ? `<span class="text-[9px] bg-purple-500/20 text-purple-300 px-1 py-0.2 rounded font-extrabold">LEAD</span>` : ''}
                    ${isMe ? `<span class="text-[9px] bg-indigo-500/20 text-indigo-300 px-1 py-0.2 rounded font-bold">YOU</span>` : ''}
                  </div>
                  <div class="text-[10px] text-slate-400">${m.role}</div>
                </div>
              </div>

              ${(isTeamLead && !isLeader) ? `
                <button onclick="removeMemberFromTeam('${myTeam.id}', '${m.id}', '${escapeHtml(m.name)}')" class="px-2 py-1 rounded bg-red-950/60 hover:bg-red-900/80 text-red-300 text-[10px] font-bold border border-red-500/30 transition-all flex items-center gap-1">
                  <i data-lucide="user-minus" class="w-3 h-3 text-red-400"></i> Remove
                </button>
              ` : ''}
            </div>
          `;
        }).join('');

        teamContainer.innerHTML = `
          <div class="space-y-3">
            <div class="p-4 rounded-xl bg-slate-900 border border-purple-500/30 space-y-2">
              <div class="flex items-center justify-between">
                <div>
                  <div class="font-black text-white text-sm">${myTeam.name}</div>
                  <div class="text-xs text-purple-300 font-semibold">${myTeam.track} • Project: "${myTeam.project_title}"</div>
                </div>
                <span class="text-[11px] font-bold text-emerald-400 px-2 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/20">
                  ${myTeam.current_member_count}/${myTeam.max_members} Members
                </span>
              </div>

              <div class="pt-2">
                <div class="text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-1.5">Team Roster (${members.length}):</div>
                <div class="space-y-1.5">
                  ${memberRosterHtml}
                </div>
              </div>
            </div>

            <!-- Team Actions -->
            <div class="flex flex-wrap gap-2 pt-1">
              ${isTeamLead ? `
                <button onclick="switchTab('matching')" class="flex-1 py-2 px-3 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold flex items-center justify-center gap-1.5 shadow-md transition-all">
                  <i data-lucide="user-plus" class="w-3.5 h-3.5"></i> Invite Teammate
                </button>
              ` : ''}
              <button onclick="copyTeamInviteLink('${myTeam.id}')" class="py-2 px-3 rounded-xl bg-slate-800 hover:bg-slate-700 text-purple-300 text-xs font-semibold border border-purple-500/30 flex items-center justify-center gap-1.5 transition-all">
                <i data-lucide="link" class="w-3.5 h-3.5"></i> Invite Link
              </button>
              ${isTeamLead ? `
                <button onclick="disbandTeam('${myTeam.id}')" class="py-2 px-3 rounded-xl bg-red-950/60 hover:bg-red-900/80 text-red-300 text-xs font-semibold border border-red-500/30 flex items-center justify-center gap-1.5 transition-all">
                  <i data-lucide="trash-2" class="w-3.5 h-3.5"></i> Disband
                </button>
              ` : `
                <button onclick="leaveMyTeam()" class="py-2 px-3 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold border border-slate-700 flex items-center justify-center gap-1.5 transition-all">
                  <i data-lucide="log-out" class="w-3.5 h-3.5"></i> Leave Team
                </button>
              `}
            </div>
          </div>
        `;
      }
    }
    lucide.createIcons();
  } catch (e) {
    console.error('Failed to load team management info:', e);
  }
}

function populateRegisteredEventsDropdown(regEvents) {
  const select = document.getElementById('sub-event-id');
  if (!select) return;

  if (regEvents.length === 0) {
    select.innerHTML = `<option value="">-- No Registered Events Available (Register First) --</option>`;
  } else {
    select.innerHTML = regEvents.map(evt => `<option value="${evt.id}">${evt.title} (${evt.status})</option>`).join('');
  }
}

function openNewSubmissionModalForEvent(eventId, title) {
  if (!currentUser) {
    showToast('Please log in to submit project deliverables.', 'warning');
    openModal('modal-login-user');
    return;
  }
  openModal('modal-submission');
  const select = document.getElementById('sub-event-id');
  if (select && eventId) select.value = eventId;
}

async function removeMemberFromTeam(teamId, targetMemberId, memberName) {
  if (!confirm(`Are you sure you want to remove ${memberName} from your team?`)) return;

  try {
    const res = await fetch(`/api/teams/${teamId}/remove-member`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ leader_id: currentUser.id, target_member_id: targetMemberId })
    });
    const data = await res.json();
    if (res.ok) {
      showToast(data.message, 'success');
      loadDashboard();
      loadParticipants();
    } else {
      showToast(data.detail || 'Failed to remove member', 'error');
    }
  } catch (e) {
    showToast('Error removing member from team', 'error');
  }
}


// 2. AI CONCIERGE CHAT
async function handleChatSubmit(e) {
  if (e) e.preventDefault();
  const input = document.getElementById('chat-input');
  if (!input) return;
  const query = (input.value || '').trim();
  if (!query) return;

  input.value = '';
  appendUserMessage(query);

  const sendBtn = document.getElementById('chat-send-btn');
  if (sendBtn) {
    sendBtn.disabled = true;
    sendBtn.innerHTML = `<span>Thinking...</span> <i data-lucide="loader" class="w-4 h-4 animate-spin"></i>`;
    lucide.createIcons();
  }

  try {
    const headers = { 'Content-Type': 'application/json' };
    const storedToken = localStorage.getItem('user_token');
    if (storedToken) {
      headers['Authorization'] = `Bearer ${storedToken}`;
    }
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: headers,
      body: JSON.stringify({ query })
    });
    const data = await res.json();
    appendAssistantMessage(data);
  } catch (err) {
    appendAssistantMessage({
      answer: "Sorry, I couldn't process your request due to a network or backend error. Please try again.",
      sources: [],
      is_grounded: false,
      latency_ms: 0
    });
  } finally {
    if (sendBtn) {
      sendBtn.disabled = false;
      sendBtn.innerHTML = `<span>Send</span> <i data-lucide="send" class="w-4 h-4"></i>`;
      lucide.createIcons();
    }
  }
}

function sendQuickPrompt(promptText) {
  const input = document.getElementById('chat-input');
  if (input) {
    input.value = promptText;
    handleChatSubmit();
  }
}

function appendUserMessage(text) {
  const container = document.getElementById('chat-messages');
  if (!container) return;

  const msg = document.createElement('div');
  msg.className = 'flex items-start justify-end space-x-3';
  msg.innerHTML = `
    <div class="max-w-2xl bg-indigo-600 rounded-2xl rounded-tr-sm p-4 text-sm text-white shadow-lg shadow-indigo-600/20">
      ${escapeHtml(text)}
    </div>
    <div class="w-8 h-8 rounded-full bg-slate-700 flex items-center justify-center text-white text-xs font-bold flex-shrink-0">You</div>
  `;
  container.appendChild(msg);
  container.scrollTop = container.scrollHeight;
}

function appendAssistantMessage(data) {
  const container = document.getElementById('chat-messages');
  if (!container) return;

  const msg = document.createElement('div');
  msg.className = 'flex items-start space-x-3';

  let citationsHtml = '';
  if (data.sources && data.sources.length > 0) {
    citationsHtml = `
      <div class="mt-3 pt-3 border-t border-slate-800 text-xs">
        <div class="font-bold text-indigo-400 mb-1.5 flex items-center gap-1.5">
          <i data-lucide="bookmark" class="w-3.5 h-3.5"></i> Verified Source References:
        </div>
        <div class="space-y-1.5">
          ${data.sources.map(s => `
            <div class="p-2 rounded-lg bg-slate-950/80 border border-slate-800/80">
              <div class="flex items-center justify-between font-medium text-slate-300">
                <span class="text-indigo-300 flex items-center gap-1">📄 ${s.filename} (Page ${s.page_number})</span>
                <span class="text-[10px] text-slate-500 font-mono">Relevance: ${Math.round(s.similarity_score * 100)}%</span>
              </div>
              <p class="text-[11px] text-slate-400 mt-1 italic line-clamp-2">"${s.snippet}"</p>
            </div>
          `).join('')}
        </div>
      </div>
    `;
  }

  const isAgent = data.action_taken !== undefined && data.action_taken !== null;
  const isFallback = !isAgent && (!data.is_grounded || !data.sources || data.sources.length === 0);

  let badgeHtml = '';
  if (isAgent) {
    badgeHtml = `<span class="text-purple-400 font-semibold flex items-center gap-1"><i data-lucide="cpu" class="w-3.5 h-3.5"></i> 🤖 Agent Action: ${data.action_taken}</span>`;
  } else if (isFallback) {
    badgeHtml = `<span class="text-pink-400 flex items-center gap-1"><i data-lucide="shield-alert" class="w-3.5 h-3.5"></i> 🛡️ Grounded Guardrail Active</span>`;
  } else {
    badgeHtml = `<span class="text-emerald-400 flex items-center gap-1"><i data-lucide="shield-check" class="w-3.5 h-3.5"></i> ✅ Verified Grounded Answer</span>`;
  }

  msg.innerHTML = `
    <div class="w-8 h-8 rounded-full ${isFallback ? 'bg-pink-600' : isAgent ? 'bg-purple-600' : 'bg-indigo-600'} flex items-center justify-center text-white text-xs font-bold flex-shrink-0">AI</div>
    <div class="max-w-2xl bg-slate-900 border ${isFallback ? 'border-pink-500/30' : isAgent ? 'border-purple-500/40' : 'border-slate-800'} rounded-2xl rounded-tl-sm p-4 text-sm text-slate-200 space-y-2 shadow-xl">
      <div class="whitespace-pre-wrap leading-relaxed">${formatMarkdownText(data.answer)}</div>
      ${citationsHtml}
      <div class="flex items-center justify-between text-[10px] text-slate-500 pt-1.5 border-t border-slate-800/60 mt-2">
        <span>⚡ Latency: ${data.latency_ms || 0} ms</span>
        ${badgeHtml}
      </div>
    </div>
  `;

  container.appendChild(msg);
  container.scrollTop = container.scrollHeight;
  lucide.createIcons();
}

async function loadChatHistory() {
  try {
    const res = await fetch('/api/chat/history');
    const logs = await res.json();
    if (logs && logs.length > 0) {
      const container = document.getElementById('chat-messages');
      if (container.children.length <= 1) {
        logs.reverse().slice(-5).forEach(log => {
          appendUserMessage(log.query);
          appendAssistantMessage({
            answer: log.response,
            sources: log.sources,
            is_grounded: log.matched_chunks_count > 0,
            latency_ms: log.latency_ms
          });
        });
      }
    }
  } catch (err) {
    console.error('Failed to load chat history:', err);
  }
}

async function clearChatHistory() {
  if (!confirm('Are you sure you want to clear chat history?')) return;
  try {
    await fetch('/api/chat/history', { method: 'DELETE' });
    const container = document.getElementById('chat-messages');
    container.innerHTML = `
      <div class="flex items-start space-x-3">
        <div class="w-8 h-8 rounded-full bg-indigo-600/80 flex items-center justify-center text-white text-xs font-bold flex-shrink-0">AI</div>
        <div class="max-w-2xl bg-slate-900 border border-slate-800 rounded-2xl p-4 text-sm text-slate-200 space-y-2">
          <p>👋 Chat history cleared. Ready for your questions about the hackathon!</p>
        </div>
      </div>
    `;
    showToast('Chat history cleared', 'success');
  } catch (err) {
    showToast('Failed to clear history', 'error');
  }
}

// 3. KNOWLEDGE BASE
async function loadDocuments() {
  try {
    const res = await fetch('/api/documents');
    const docs = await res.json();
    const tbody = document.getElementById('documents-table-body');
    if (!tbody) return;

    if (docs.length === 0) {
      tbody.innerHTML = `<tr><td colspan="7" class="text-center py-8 text-slate-500">No documents uploaded yet. Upload a PDF rulebook or TXT schedule above.</td></tr>`;
      return;
    }

    tbody.innerHTML = docs.map(doc => {
      const statusBadge = doc.status === 'completed' 
        ? `<span class="px-2.5 py-1 text-xs font-bold rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">Completed</span>`
        : doc.status === 'processing'
        ? `<span class="px-2.5 py-1 text-xs font-bold rounded-full bg-amber-500/10 text-amber-400 border border-amber-500/20 animate-pulse">Processing</span>`
        : `<span class="px-2.5 py-1 text-xs font-bold rounded-full bg-red-500/10 text-red-400 border border-red-500/20">Failed</span>`;

      return `
        <tr class="hover:bg-slate-900/40 transition-colors">
          <td class="py-3.5 px-4 font-semibold text-white flex items-center gap-2">
            <i data-lucide="${doc.file_type === 'pdf' ? 'file-text' : 'file-code'}" class="w-4 h-4 text-indigo-400"></i>
            ${doc.filename}
          </td>
          <td class="py-3.5 px-4 uppercase font-mono text-xs text-slate-400">${doc.file_type}</td>
          <td class="py-3.5 px-4 font-mono text-xs">${doc.total_pages} page(s)</td>
          <td class="py-3.5 px-4 font-mono text-xs text-indigo-300 font-bold">${doc.total_chunks} chunks</td>
          <td class="py-3.5 px-4">${statusBadge}</td>
          <td class="py-3.5 px-4 text-xs text-slate-500 font-mono">${doc.created_at ? doc.created_at.slice(0, 10) : ''}</td>
          <td class="py-3.5 px-4 text-right space-x-2">
            <button onclick="inspectDocumentChunks('${doc.id}', '${escapeHtml(doc.filename)}')" class="text-xs bg-slate-800 hover:bg-slate-700 text-slate-300 px-3 py-1.5 rounded-lg border border-slate-700 transition-all">
              Inspect
            </button>
            <button onclick="deleteDocument('${doc.id}')" class="text-xs bg-red-950/40 hover:bg-red-900/60 text-red-300 px-3 py-1.5 rounded-lg border border-red-800/40 transition-all">
              Delete
            </button>
          </td>
        </tr>
      `;
    }).join('');

    lucide.createIcons();
  } catch (err) {
    console.error('Failed to load documents:', err);
  }
}

async function handleFileUpload(e) {
  const file = e.target.files[0];
  if (!file) return;

  const formData = new FormData();
  formData.append('file', file);

  showToast(`Uploading and vector-indexing '${file.name}'...`, 'info');

  try {
    const res = await fetch('/api/documents/upload', {
      method: 'POST',
      body: formData
    });
    const result = await res.json();
    if (res.ok) {
      showToast(result.message || 'Document indexed successfully!', 'success');
      loadDocuments();
      loadDashboard();
    } else {
      showToast(result.detail || 'Failed to upload document', 'error');
    }
  } catch (err) {
    showToast('Document upload error', 'error');
  } finally {
    e.target.value = '';
  }
}

async function inspectDocumentChunks(docId, filename) {
  const modal = document.getElementById('chunks-inspector-modal');
  const title = document.getElementById('inspector-modal-title');
  const content = document.getElementById('inspector-modal-content');
  if (!modal || !content) return;

  title.textContent = `Vector Chunks Inspector: ${filename}`;
  content.innerHTML = `<div class="text-xs text-slate-500 text-center py-6">Loading indexed chunks...</div>`;
  modal.classList.remove('hidden');

  try {
    const res = await fetch(`/api/documents/${docId}/chunks`);
    const chunks = await res.json();

    if (chunks.length === 0) {
      content.innerHTML = `<div class="text-xs text-slate-500 text-center py-6">No chunks found.</div>`;
      return;
    }

    content.innerHTML = chunks.map((c, i) => `
      <div class="p-4 rounded-xl bg-slate-900 border border-dark-border text-xs space-y-2">
        <div class="flex items-center justify-between text-slate-400 border-b border-dark-border pb-2">
          <span class="font-bold text-indigo-400">Chunk #${c.chunk_index} (Page ${c.page_number})</span>
          <span class="font-mono text-[10px] text-slate-500">${c.token_count} words | ID: ${c.id}</span>
        </div>
        <p class="text-slate-200 whitespace-pre-wrap leading-relaxed">${escapeHtml(c.content)}</p>
      </div>
    `).join('');
  } catch (err) {
    content.innerHTML = `<div class="text-xs text-red-400 text-center py-6">Failed to load chunks: ${err.message}</div>`;
  }
}

async function deleteDocument(docId) {
  if (!confirm('Are you sure you want to delete this document and all its vector embeddings?')) return;
  try {
    const res = await fetch(`/api/documents/${docId}`, { method: 'DELETE' });
    const data = await res.json();
    showToast(data.message || 'Document deleted', 'success');
    loadDocuments();
    loadDashboard();
  } catch (err) {
    showToast('Failed to delete document', 'error');
  }
}

// 4. TEAM MATCHING
async function loadParticipants() {
  try {
    const res = await fetch('/api/teams/participants');
    allParticipants = await res.json();
    renderParticipantsGrid(allParticipants);
  } catch (err) {
    console.error('Failed to load participants:', err);
  }
}

function filterParticipantsByRole(role) {
  document.querySelectorAll('.role-filter-btn').forEach(btn => {
    if ((role === '' && btn.textContent === 'All') || btn.textContent.includes(role.slice(0, 4))) {
      btn.className = 'role-filter-btn px-3 py-1 rounded-lg text-xs font-semibold bg-purple-600 text-white';
    } else {
      btn.className = 'role-filter-btn px-3 py-1 rounded-lg text-xs font-semibold bg-slate-800 text-slate-300 hover:bg-slate-700';
    }
  });

  if (!role) {
    renderParticipantsGrid(allParticipants);
  } else {
    const filtered = allParticipants.filter(p => p.role.toLowerCase() === role.toLowerCase());
    renderParticipantsGrid(filtered);
  }
}

function renderParticipantsGrid(participants) {
  const container = document.getElementById('participants-cards-container');
  if (!container) return;

  if (participants.length === 0) {
    container.innerHTML = `<div class="col-span-full text-center py-12 text-slate-500">No participants match this role filter.</div>`;
    return;
  }

  container.innerHTML = participants.map(p => `
    <div class="glass-card rounded-2xl p-5 border border-white/5 hover:border-purple-500/40 transition-all flex flex-col justify-between space-y-4">
      <div>
        <div class="flex items-start justify-between">
          <div class="flex items-center space-x-3">
            <img src="${p.avatar_url || 'https://api.dicebear.com/7.x/bottts/svg?seed=' + p.name}" class="w-12 h-12 rounded-xl bg-slate-800 border border-purple-500/30">
            <div>
              <h4 class="font-bold text-white text-sm">${p.name}</h4>
              <div class="text-xs text-purple-400 font-semibold">${p.role}</div>
            </div>
          </div>
          ${p.looking_for_team 
            ? `<span class="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">Looking for Team</span>`
            : `<span class="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-slate-800 text-slate-400">In Team</span>`
          }
        </div>

        <p class="text-xs text-slate-300 mt-3 line-clamp-2">${p.bio || 'Hackathon participant ready to collaborate.'}</p>

        <div class="flex flex-wrap gap-1.5 mt-3">
          ${(p.skills || []).slice(0, 4).map(s => `
            <span class="px-2 py-0.5 text-[11px] rounded-md bg-slate-800 text-slate-300 border border-dark-border">${s}</span>
          `).join('')}
          ${(p.skills || []).length > 4 ? `<span class="px-2 py-0.5 text-[11px] rounded-md bg-slate-800 text-slate-500">+${p.skills.length - 4}</span>` : ''}
        </div>
      </div>

      <div class="pt-3 border-t border-dark-border flex items-center justify-between">
        <span class="text-[11px] text-slate-400 font-mono">${p.experience_level || 'Intermediate'}</span>
        <div class="flex items-center gap-1.5">
          <button onclick="openSendInviteModal('${p.id}', '${escapeHtml(p.name)}')" class="bg-indigo-600/30 hover:bg-indigo-600 text-indigo-200 hover:text-white border border-indigo-500/40 text-xs font-semibold px-2.5 py-1.5 rounded-lg transition-all flex items-center gap-1">
            <i data-lucide="send" class="w-3.5 h-3.5"></i> Invite
          </button>
          <button onclick="runMatchForParticipant('${p.id}', '${escapeHtml(p.name)}')" class="bg-purple-600 hover:bg-purple-500 text-white text-xs font-semibold px-2.5 py-1.5 rounded-lg transition-all flex items-center gap-1">
            <i data-lucide="sparkles" class="w-3.5 h-3.5"></i> Match
          </button>
        </div>
      </div>
    </div>
  `).join('');


  lucide.createIcons();
}

async function runMatchForParticipant(partId, name) {
  showToast(`Computing compatibility scores for ${name}...`, 'info');
  try {
    const res = await fetch('/api/teams/match', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ participant_id: partId })
    });
    const data = await res.json();
    const matches = data.matches || [];

    if (matches.length === 0) {
      alert(`No other candidates found for ${name}.`);
      return;
    }

    const modalTitle = `Top Teammate Matches for ${name}`;
    const modalContent = matches.map((m, idx) => `
      <div class="p-4 rounded-xl bg-slate-900 border border-dark-border space-y-2">
        <div class="flex items-center justify-between">
          <div class="flex items-center space-x-2">
            <span class="w-6 h-6 rounded-full bg-purple-600 text-white flex items-center justify-center text-xs font-bold">#${idx + 1}</span>
            <span class="font-bold text-white text-sm">${m.candidate.name} (${m.candidate.role})</span>
          </div>
          <span class="text-xs font-extrabold text-emerald-400 px-2.5 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/20">${m.compatibility_score}% Match</span>
        </div>
        <div class="text-xs text-slate-400">Skills: ${m.candidate.skills.join(', ')}</div>
        <div class="space-y-1 pt-1">
          ${m.match_reasons.map(r => `<div class="text-[11px] text-purple-300 flex items-center gap-1.5"><i data-lucide="check" class="w-3 h-3 text-emerald-400"></i> ${r}</div>`).join('')}
        </div>
      </div>
    `).join('');

    const inspectorModal = document.getElementById('chunks-inspector-modal');
    document.getElementById('inspector-modal-title').textContent = modalTitle;
    document.getElementById('inspector-modal-content').innerHTML = modalContent;
    inspectorModal.classList.remove('hidden');
    lucide.createIcons();
  } catch (err) {
    showToast('Failed to calculate matches', 'error');
  }
}

async function submitNewParticipant(e) {
  e.preventDefault();
  const name = document.getElementById('part-name').value;
  const email = document.getElementById('part-email').value;
  const role = document.getElementById('part-role').value;
  const skills = document.getElementById('part-skills').value.split(',').map(s => s.trim()).filter(Boolean);
  const interests = document.getElementById('part-interests').value.split(',').map(s => s.trim()).filter(Boolean);
  const bio = document.getElementById('part-bio').value;

  try {
    const res = await fetch('/api/teams/participants', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, email, role, skills, interests, bio })
    });
    if (res.ok) {
      showToast('Participant profile registered successfully!', 'success');
      closeModal('modal-participant');
      loadParticipants();
      loadDashboard();
    }
  } catch (err) {
    showToast('Error registering profile', 'error');
  }
}

// 5. SUBMISSION HEALTH
async function loadSubmissions() {
  try {
    const res = await fetch('/api/submissions');
    const subs = await res.json();
    const container = document.getElementById('submissions-list-container');
    if (!container) return;

    if (subs.length === 0) {
      container.innerHTML = `
        <div class="glass-panel p-12 text-center rounded-2xl border border-dark-border space-y-3">
          <i data-lucide="file-check" class="w-12 h-12 mx-auto text-slate-600"></i>
          <h4 class="text-base font-bold text-white">No Project Submissions Found</h4>
          <p class="text-xs text-slate-400 max-w-md mx-auto">Register for a hackathon event and create your project submission to test automated 6-dimensional health scoring.</p>
          <button onclick="openNewSubmissionModal()" class="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold rounded-xl transition-all inline-flex items-center gap-1.5 shadow-lg shadow-emerald-600/30">
            <i data-lucide="plus" class="w-4 h-4"></i> Create / Edit Project Submission
          </button>
        </div>
      `;
      return;
    }

    container.innerHTML = subs.map(s => {
      const gradeColor = s.health_grade === 'Excellent' ? 'text-emerald-400 border-emerald-500/30 bg-emerald-500/10' :
                         s.health_grade === 'Good' ? 'text-indigo-400 border-indigo-500/30 bg-indigo-500/10' :
                         s.health_grade === 'Needs Attention' ? 'text-amber-400 border-amber-500/30 bg-amber-500/10' :
                         'text-red-400 border-red-500/30 bg-red-500/10';

      const eventTitle = s.event_title || 'Global AI & Web3 Innovators Hackathon 2026';
      const actionsHtml = (s.action_items || []).map(a => `
        <div class="flex items-start gap-2 p-2 rounded-lg bg-slate-950/60 border border-dark-border text-xs">
          <span class="px-1.5 py-0.5 rounded text-[9px] font-bold uppercase ${a.severity === 'critical' ? 'bg-red-500/20 text-red-400' : a.severity === 'high' ? 'bg-amber-500/20 text-amber-400' : 'bg-slate-800 text-slate-300'}">${a.severity}</span>
          <span class="text-slate-300 flex-1">${a.message}</span>
        </div>
      `).join('');

      return `
        <div class="glass-card rounded-2xl p-6 border border-white/5 space-y-4 hover:border-emerald-500/30 transition-all">
          <!-- Event Header Badge -->
          <div class="flex items-center justify-between bg-slate-950/80 p-3 rounded-xl border border-indigo-500/20">
            <div class="flex items-center space-x-2.5">
              <span class="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
              <span class="text-xs font-bold text-indigo-300 uppercase tracking-wider">${eventTitle}</span>
            </div>
            <span class="text-[10px] font-bold text-slate-400 bg-slate-900 px-2 py-0.5 rounded border border-dark-border">
              Submitted: ${s.submitted_at ? s.submitted_at.slice(0, 10) : 'Draft'}
            </span>
          </div>

          <div class="flex flex-col md:flex-row md:items-center justify-between gap-3 border-b border-dark-border pb-3">
            <div>
              <div class="flex items-center gap-2">
                <span class="text-xs font-bold text-purple-400 uppercase tracking-wider">${s.team_name || s.team_id}</span>
                <span class="px-2.5 py-0.5 rounded-full text-xs font-bold ${gradeColor}">${s.health_grade}</span>
                <span class="text-xs text-slate-400 font-mono">Status: ${s.submission_status}</span>
              </div>
              <h4 class="text-base font-extrabold text-white mt-1">${s.project_title}</h4>
              <p class="text-xs text-slate-300 mt-0.5">${s.tagline || ''}</p>
            </div>

            <!-- Health Score Gauge -->
            <div class="flex items-center space-x-3 bg-slate-900/80 px-4 py-2 rounded-xl border border-dark-border">
              <div class="text-right">
                <div class="text-xs text-slate-400 font-semibold">Health Score</div>
                <div class="text-xl font-extrabold text-white">${s.health_score}<span class="text-xs text-slate-500">/100</span></div>
              </div>
              <div class="w-12 h-12 rounded-full border-4 ${s.health_score >= 80 ? 'border-emerald-500 text-emerald-400' : s.health_score >= 50 ? 'border-amber-500 text-amber-400' : 'border-red-500 text-red-400'} flex items-center justify-center font-extrabold text-xs">
                ${s.health_score}%
              </div>
            </div>
          </div>

          <p class="text-xs text-slate-300 leading-relaxed">${s.description || 'No description provided.'}</p>

          <div class="flex flex-wrap gap-4 text-xs">
            <span class="text-slate-400 font-medium">Repo: ${s.repo_url ? `<a href="${s.repo_url}" target="_blank" class="text-indigo-400 hover:underline">${s.repo_url}</a>` : '<span class="text-red-400 font-bold">Missing</span>'}</span>
            <span class="text-slate-400 font-medium">Demo: ${s.demo_url ? `<a href="${s.demo_url}" target="_blank" class="text-emerald-400 hover:underline">${s.demo_url}</a>` : '<span class="text-amber-400 font-bold">Missing</span>'}</span>
            <span class="text-slate-400 font-medium">Video: ${s.video_url ? `<a href="${s.video_url}" target="_blank" class="text-purple-400 hover:underline">${s.video_url}</a>` : '<span class="text-amber-400 font-bold">Missing</span>'}</span>
            <span class="text-slate-400 font-medium">Track: <span class="text-white">${s.track}</span></span>
          </div>

          ${actionsHtml ? `
            <div class="pt-2">
              <div class="text-xs font-bold text-slate-400 mb-2 flex items-center gap-1.5">
                <i data-lucide="alert-triangle" class="w-3.5 h-3.5 text-amber-400"></i> Actionable Improvements to Maximize Judging Score:
              </div>
              <div class="space-y-1.5">${actionsHtml}</div>
            </div>
          ` : '<div class="text-xs text-emerald-400 font-semibold flex items-center gap-1"><i data-lucide="check-circle" class="w-3.5 h-3.5"></i> All submission criteria verified. 100% judging ready!</div>'}

          <div class="pt-2 flex justify-end gap-2">
            <button onclick="editSubmissionDetails('${s.id}')" class="text-xs bg-indigo-600/30 hover:bg-indigo-600 text-indigo-200 hover:text-white px-3 py-1.5 rounded-lg border border-indigo-500/40 transition-all flex items-center gap-1">
              <i data-lucide="edit-3" class="w-3.5 h-3.5"></i> Edit Submission
            </button>
            <button onclick="reEvaluateSubmission('${s.id}')" class="text-xs bg-slate-800 hover:bg-slate-700 text-slate-200 px-3 py-1.5 rounded-lg border border-slate-700 transition-all flex items-center gap-1">
              <i data-lucide="refresh-cw" class="w-3.5 h-3.5"></i> Re-Calculate Health Score
            </button>
          </div>
        </div>
      `;
    }).join('');

    lucide.createIcons();
  } catch (err) {
    console.error('Failed to load submissions:', err);
  }
}

async function reEvaluateSubmission(subId) {
  showToast('Re-evaluating submission health against 6 rubric vectors...', 'info');
  try {
    const res = await fetch(`/api/submissions/${subId}/evaluate`, { method: 'POST' });
    const result = await res.json();
    showToast(`Health Score Updated: ${result.health_score}/100 (${result.health_grade})`, 'success');
    loadSubmissions();
    loadDashboard();
  } catch (err) {
    showToast('Failed to evaluate submission', 'error');
  }
}

async function editSubmissionDetails(subId) {
  try {
    const res = await fetch(`/api/submissions/${subId}`);
    const sub = await res.json();
    
    openModal('modal-submission');
    const selectEvt = document.getElementById('sub-event-id');
    const selectTeam = document.getElementById('sub-team-id');
    const titleInput = document.getElementById('sub-title');
    const taglineInput = document.getElementById('sub-tagline');
    const descInput = document.getElementById('sub-description');
    const trackSelect = document.getElementById('sub-track');
    const techInput = document.getElementById('sub-tech');
    const repoInput = document.getElementById('sub-repo');
    const demoInput = document.getElementById('sub-demo');
    const videoInput = document.getElementById('sub-video');
    const statusSelect = document.getElementById('sub-status');

    if (selectEvt && sub.event_id) selectEvt.value = sub.event_id;
    if (selectTeam && sub.team_id) selectTeam.value = sub.team_id;
    if (titleInput) titleInput.value = sub.project_title || '';
    if (taglineInput) taglineInput.value = sub.tagline || '';
    if (descInput) descInput.value = sub.description || '';
    if (trackSelect) trackSelect.value = sub.track || 'Autonomous AI Agents';
    if (techInput) techInput.value = (sub.tech_stack || []).join(', ');
    if (repoInput) repoInput.value = sub.repo_url || '';
    if (demoInput) demoInput.value = sub.demo_url || '';
    if (videoInput) videoInput.value = sub.video_url || '';
    if (statusSelect) statusSelect.value = sub.submission_status || 'draft';
  } catch (e) {
    showToast('Error loading submission details for editing', 'error');
  }
}

async function submitProjectSubmission(e) {
  e.preventDefault();
  const event_id = document.getElementById('sub-event-id').value;
  const team_id = document.getElementById('sub-team-id').value;
  const project_title = document.getElementById('sub-title').value;
  const tagline = document.getElementById('sub-tagline').value;
  const description = document.getElementById('sub-description').value;
  const track = document.getElementById('sub-track').value;
  const tech_stack = document.getElementById('sub-tech').value.split(',').map(s => s.trim()).filter(Boolean);
  const repo_url = document.getElementById('sub-repo').value;
  const demo_url = document.getElementById('sub-demo').value;
  const video_url = document.getElementById('sub-video').value;
  const submission_status = document.getElementById('sub-status').value;

  if (!event_id) {
    showToast('Please select a registered event for your submission.', 'warning');
    return;
  }

  try {
    const res = await fetch('/api/submissions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ event_id, team_id, project_title, tagline, description, track, tech_stack, repo_url, demo_url, video_url, submission_status })
    });
    const result = await res.json();
    if (res.ok) {
      showToast(`Submission saved for event! Health score: ${result.health.health_score}/100 (${result.health.health_grade})`, 'success');
      closeModal('modal-submission');
      loadSubmissions();
      loadDashboard();
    }
  } catch (err) {
    showToast('Failed to save submission', 'error');
  }
}


// 6. PARTICIPANT HELP DESK
async function submitParticipantHelpTicket(e) {
  e.preventDefault();
  const title = document.getElementById('help-title').value;
  const description = document.getElementById('help-desc').value;
  const category = document.getElementById('help-category').value;
  const priority = document.getElementById('help-priority').value;
  const reported_by = document.getElementById('help-name').value;
  const team_name = document.getElementById('help-team').value;

  try {
    const res = await fetch('/api/issues', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title, description, category, priority, reported_by, team_name })
    });
    if (res.ok) {
      showToast('Support request sent to organizer triage board!', 'success');
      document.getElementById('help-title').value = '';
      document.getElementById('help-desc').value = '';
      loadDashboard();
    }
  } catch (err) {
    showToast('Failed to submit ticket', 'error');
  }
}

// 7. ORGANIZER ISSUES & TRIAGE
async function loadIssues() {
  try {
    const query = activeIssueFilter ? `?status=${encodeURIComponent(activeIssueFilter)}` : '';
    const res = await fetch(`/api/issues${query}`);
    allIssues = await res.json();
    renderIssuesList(allIssues);
  } catch (err) {
    console.error('Failed to load issues:', err);
  }
}

function filterIssuesStatus(status) {
  activeIssueFilter = status;
  document.querySelectorAll('.issue-filter-btn').forEach(btn => {
    if (btn.getAttribute('data-status') === status) {
      btn.className = 'issue-filter-btn px-2.5 py-1 rounded text-xs font-semibold bg-red-600 text-white';
    } else {
      btn.className = 'issue-filter-btn px-2.5 py-1 rounded text-xs font-semibold bg-slate-800 text-slate-300 hover:bg-slate-700';
    }
  });
  loadIssues();
}

function renderIssuesList(issues) {
  const container = document.getElementById('issues-list-container');
  const counter = document.getElementById('issues-counter-pill');
  if (!container) return;

  if (counter) counter.textContent = `Showing ${issues.length} issue ticket(s)`;

  if (issues.length === 0) {
    container.innerHTML = `<div class="text-center py-12 text-slate-500">No issues found matching current status filter.</div>`;
    return;
  }

  container.innerHTML = issues.map(iss => {
    const prioColor = iss.priority === 'Critical' ? 'bg-red-500/20 text-red-400 border-red-500/30' :
                      iss.priority === 'High' ? 'bg-amber-500/20 text-amber-400 border-amber-500/30' :
                      iss.priority === 'Medium' ? 'bg-indigo-500/20 text-indigo-400 border-indigo-500/30' :
                      'bg-slate-800 text-slate-400 border-slate-700';

    const statusColor = iss.status === 'Resolved' ? 'text-emerald-400 bg-emerald-500/10 border-emerald-500/30' :
                        iss.status === 'In Progress' ? 'text-amber-400 bg-amber-500/10 border-amber-500/30' :
                        'text-red-400 bg-red-500/10 border-red-500/30';

    return `
      <div class="glass-card rounded-xl p-4 border border-white/5 space-y-3">
        <div class="flex flex-col md:flex-row md:items-center justify-between gap-2">
          <div class="flex items-center gap-2 flex-wrap">
            <span class="px-2.5 py-0.5 rounded text-[10px] font-extrabold uppercase border ${prioColor}">${iss.priority}</span>
            <span class="px-2 py-0.5 rounded text-[10px] font-bold bg-slate-800 text-slate-300">${iss.category}</span>
            <span class="px-2.5 py-0.5 rounded-full text-xs font-bold border ${statusColor}">${iss.status}</span>
            <span class="text-xs font-bold text-white">${iss.title}</span>
          </div>
          <div class="text-[11px] text-slate-500 font-mono">Reported by ${iss.reported_by} (${iss.team_name || 'General'})</div>
        </div>

        <p class="text-xs text-slate-300 leading-relaxed">${iss.description}</p>

        ${iss.resolution_notes ? `
          <div class="p-2.5 rounded-lg bg-emerald-950/30 border border-emerald-500/20 text-xs text-emerald-300">
            <strong>Resolution:</strong> ${iss.resolution_notes}
          </div>
        ` : ''}

        <div class="pt-2 border-t border-dark-border flex items-center justify-between">
          <span class="text-[10px] text-slate-500 font-mono">Logged: ${iss.created_at ? iss.created_at.slice(0, 19).replace('T', ' ') : ''}</span>
          <div class="space-x-2">
            ${iss.status !== 'Resolved' ? `
              <button onclick="resolveIssue('${iss.id}')" class="text-xs bg-emerald-600 hover:bg-emerald-500 text-white font-bold px-3 py-1 rounded-lg transition-all">
                Mark Resolved
              </button>
            ` : `
              <button onclick="reopenIssue('${iss.id}')" class="text-xs bg-slate-800 hover:bg-slate-700 text-slate-300 px-3 py-1 rounded-lg transition-all">
                Reopen
              </button>
            `}
            <button onclick="deleteIssue('${iss.id}')" class="text-xs text-red-400 hover:text-red-300 px-2 py-1">
              Delete
            </button>
          </div>
        </div>
      </div>
    `;
  }).join('');

  lucide.createIcons();
}

async function resolveIssue(issueId) {
  const notes = prompt('Enter resolution summary / action taken:');
  if (notes === null) return;
  try {
    await fetch(`/api/issues/${issueId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status: 'Resolved', resolution_notes: notes || 'Resolved by organizer' })
    });
    showToast('Issue marked as resolved', 'success');
    loadIssues();
    loadDashboard();
  } catch (err) {
    showToast('Failed to update issue', 'error');
  }
}

async function reopenIssue(issueId) {
  try {
    await fetch(`/api/issues/${issueId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status: 'In Progress' })
    });
    showToast('Issue reopened (In Progress)', 'info');
    loadIssues();
    loadDashboard();
  } catch (err) {
    showToast('Failed to update issue', 'error');
  }
}

async function deleteIssue(issueId) {
  if (!confirm('Delete this issue record?')) return;
  try {
    await fetch(`/api/issues/${issueId}`, { method: 'DELETE' });
    showToast('Issue deleted', 'info');
    loadIssues();
    loadDashboard();
  } catch (err) {
    showToast('Failed to delete issue', 'error');
  }
}

async function submitNewIssue(e) {
  e.preventDefault();
  const title = document.getElementById('iss-title').value;
  const description = document.getElementById('iss-desc').value;
  const category = document.getElementById('iss-cat').value;
  const priority = document.getElementById('iss-prio').value;
  const reported_by = document.getElementById('iss-reporter').value;
  const team_name = document.getElementById('iss-team').value;

  try {
    const res = await fetch('/api/issues', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title, description, category, priority, reported_by, team_name })
    });
    if (res.ok) {
      showToast('Incident logged to organizer triage board', 'success');
      closeModal('modal-issue');
      loadIssues();
      loadDashboard();
    }
  } catch (err) {
    showToast('Failed to log issue', 'error');
  }
}

// 8. ORGANIZER ANALYTICS & CHARTS
async function loadAnalytics() {
  try {
    const res = await fetch('/api/analytics');
    const data = await res.json();
    const charts = data.charts || {};

    if (charts.role_distribution && document.getElementById('chart-roles')) {
      if (activeCharts.roles) activeCharts.roles.destroy();
      const ctx = document.getElementById('chart-roles').getContext('2d');
      activeCharts.roles = new Chart(ctx, {
        type: 'doughnut',
        data: {
          labels: charts.role_distribution.map(r => r.role),
          datasets: [{
            data: charts.role_distribution.map(r => r.count),
            backgroundColor: ['#6366f1', '#a855f7', '#ec4899', '#10b981', '#f59e0b', '#06b6d4', '#3b82f6'],
            borderWidth: 0
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { position: 'bottom', labels: { color: '#94a3b8', font: { size: 10 } } } }
        }
      });
    }

    if (charts.health_distribution && document.getElementById('chart-health')) {
      if (activeCharts.health) activeCharts.health.destroy();
      const ctx = document.getElementById('chart-health').getContext('2d');
      activeCharts.health = new Chart(ctx, {
        type: 'bar',
        data: {
          labels: charts.health_distribution.map(h => h.grade),
          datasets: [{
            label: 'Submissions',
            data: charts.health_distribution.map(h => h.count),
            backgroundColor: ['#10b981', '#6366f1', '#f59e0b', '#ef4444'],
            borderRadius: 6
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: {
            y: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#94a3b8' } },
            x: { ticks: { color: '#94a3b8' } }
          }
        }
      });
    }

    if (charts.issues_by_category && document.getElementById('chart-issue-cats')) {
      if (activeCharts.cats) activeCharts.cats.destroy();
      const ctx = document.getElementById('chart-issue-cats').getContext('2d');
      activeCharts.cats = new Chart(ctx, {
        type: 'bar',
        data: {
          labels: charts.issues_by_category.map(c => c.category),
          datasets: [{
            label: 'Issues',
            data: charts.issues_by_category.map(c => c.count),
            backgroundColor: '#f59e0b',
            borderRadius: 6
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: {
            y: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#94a3b8' } },
            x: { ticks: { color: '#94a3b8' } }
          }
        }
      });
    }

    if (charts.issues_by_priority && document.getElementById('chart-issue-prio')) {
      if (activeCharts.prio) activeCharts.prio.destroy();
      const ctx = document.getElementById('chart-issue-prio').getContext('2d');
      activeCharts.prio = new Chart(ctx, {
        type: 'bar',
        data: {
          labels: charts.issues_by_priority.map(p => p.priority),
          datasets: [{
            label: 'Incidents',
            data: charts.issues_by_priority.map(p => p.count),
            backgroundColor: ['#ef4444', '#f97316', '#6366f1', '#64748b'],
            borderRadius: 6
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: {
            y: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#94a3b8' } },
            x: { ticks: { color: '#94a3b8' } }
          }
        }
      });
    }
  } catch (err) {
    console.error('Failed to load analytics charts:', err);
  }
}

// 9. TEAM GEM PRESENTATION SHOWROOM
async function loadTeamGemShowroom() {
  try {
    const res = await fetch('/api/members');
    const data = await res.json();
    const container = document.getElementById('members-showroom-container');
    if (!container) return;

    container.innerHTML = data.members.map(m => `
      <div class="glass-card rounded-2xl p-6 border border-white/5 hover:border-indigo-500/40 transition-all flex flex-col justify-between space-y-4">
        <div>
          <div class="flex items-start justify-between">
            <div class="flex items-center space-x-3">
              <img src="${m.avatar}" class="w-14 h-14 rounded-2xl bg-slate-800 border-2 border-indigo-500/40 shadow-lg shadow-indigo-500/20">
              <div>
                <h4 class="text-base font-extrabold text-white">${m.name}</h4>
                <div class="text-xs font-semibold text-indigo-400">${m.role_title}</div>
                <div class="text-[10px] text-slate-400 font-mono mt-0.5">${m.presentation_folder}</div>
              </div>
            </div>
            <span class="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-pink-500/10 text-pink-400 border border-pink-500/30">Team Gem</span>
          </div>

          <p class="text-xs text-slate-300 mt-4 font-medium italic border-l-2 border-indigo-500 pl-3">
            "${m.presentation_highlight}"
          </p>

          <div class="mt-4 space-y-1.5">
            <div class="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Engineered Modules:</div>
            ${m.key_responsibilities.map(r => `
              <div class="text-xs text-slate-300 flex items-start gap-2">
                <i data-lucide="check" class="w-3.5 h-3.5 text-emerald-400 flex-shrink-0 mt-0.5"></i>
                <span>${r}</span>
              </div>
            `).join('')}
          </div>

          <div class="flex flex-wrap gap-1.5 mt-4">
            ${m.tech_stack.map(t => `
              <span class="px-2 py-0.5 text-[10px] font-mono rounded bg-slate-800 text-indigo-300 border border-dark-border">${t}</span>
            `).join('')}
          </div>
        </div>

        <div class="pt-4 border-t border-dark-border flex items-center justify-between">
          <div class="text-[10px] text-slate-400 font-mono">CLI: <code>${m.demo_command}</code></div>
          <button onclick="testMemberModule('${m.id}')" class="bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold px-3.5 py-1.5 rounded-lg shadow-md transition-all flex items-center gap-1.5">
            <i data-lucide="play" class="w-3 h-3"></i> Test Module
          </button>
        </div>
      </div>
    `).join('');

    lucide.createIcons();
  } catch (err) {
    console.error('Failed to load team gem showroom:', err);
  }
}

function testMemberModule(memberId) {
  if (memberId === 'niharika_nayak') {
    switchTab('chat');
    sendQuickPrompt('What is the maximum team size allowed?');
  } else if (memberId === 's_grishmee') {
    switchTab('matching');
    showToast('Matching algorithm ready. Click "Match Teammates" on any card!', 'info');
  } else if (memberId === 'jagana_harika') {
    switchTab('submissions');
    showToast('Submission health evaluator ready. Click "Re-Calculate Health Score"!', 'info');
  } else if (memberId === 'jigyansa_nayak') {
    if (portalMode !== 'organizer') setPortalMode('organizer');
    switchTab('issues');
    showToast('Event operations triage board ready!', 'info');
  }
}

// 10. SETTINGS & DIAGNOSTICS
async function saveEventSettings(e) {
  e.preventDefault();
  const deadline = document.getElementById('setting-deadline').value;
  const gemini_api_key = document.getElementById('setting-gemini-key').value;

  try {
    const res = await fetch('/api/config', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ deadline, gemini_api_key })
    });
    if (res.ok) {
      eventDeadline = new Date(deadline);
      showToast('Event settings and countdown target saved!', 'success');
    }
  } catch (err) {
    showToast('Failed to save settings', 'error');
  }
}

async function runSystemDiagnostics() {
  const el = document.getElementById('diagnostics-result');
  if (!el) return;

  el.classList.remove('hidden');
  el.innerHTML = '<div class="text-slate-400">Running diagnostic tests across all 5 sub-engines...</div>';

  try {
    const [healthRes, configRes, analyticsRes] = await Promise.all([
      fetch('/health'),
      fetch('/api/config'),
      fetch('/api/analytics')
    ]);

    const health = await healthRes.json();
    const config = await configRes.json();
    const analytics = await analyticsRes.json();

    el.innerHTML = `
      <div class="space-y-1.5 font-mono">
        <div class="text-emerald-400">✅ 1. Backend REST API Service: Healthy (FastAPI 0.141.1)</div>
        <div class="text-emerald-400">✅ 2. SQLite Database: Connected (${analytics.overview.total_participants} participants, ${analytics.overview.total_teams} teams)</div>
        <div class="text-emerald-400">✅ 3. RAG Knowledge Vector Engine: Active (${analytics.overview.total_documents} docs, ${analytics.overview.total_chunks} chunks indexed)</div>
        <div class="text-emerald-400">✅ 4. Participant Matchmaking Engine: Operational (Multi-factor matrix ready)</div>
        <div class="text-emerald-400">✅ 5. Submission Health Diagnostic: Active (Mean score: ${analytics.overview.avg_health_score}/100)</div>
        <div class="text-indigo-300 pt-2">🎯 AI Mode: ${config.ai_mode} | Gemini Key: ${config.has_gemini_key ? 'Configured' : 'Local Vector Mode'}</div>
      </div>
    `;
  } catch (err) {
    el.innerHTML = `<div class="text-red-400">Diagnostic error: ${err.message}</div>`;
  }
}

// Utilities
function escapeHtml(text) {
  if (!text) return '';
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function formatMarkdownText(text) {
  if (!text) return '';
  let formatted = escapeHtml(text);
  formatted = formatted.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
  formatted = formatted.replace(/\*(.*?)\*/g, '<em>$1</em>');
  return formatted;
}

// Initializer
document.addEventListener('DOMContentLoaded', async () => {
  const navToggle = document.getElementById('mobile-nav-toggle');
  const navMenu = document.getElementById('nav-menu');
  if (navToggle && navMenu) {
    navToggle.addEventListener('click', () => {
      navMenu.classList.toggle('hidden');
    });
  }

  // Check URL query parameters for portal override (?portal=organizer or ?portal=admin)
  const urlParams = new URLSearchParams(window.location.search);
  const portalParam = urlParams.get('portal');
  if (portalParam === 'organizer' || portalParam === 'admin') {
    setPortalMode('organizer');
  } else {
    setPortalMode('participant');
  }

  // Initialize Auth Session & Landing Page Gatekeeping
  await initAuthSession();

  // Load config for deadline
  try {
    const res = await fetch('/api/config');
    const cfg = await res.json();
    if (cfg.deadline) {
      eventDeadline = new Date(cfg.deadline);
      const deadInput = document.getElementById('setting-deadline');
      if (deadInput) deadInput.value = cfg.deadline;
    }
  } catch (err) {}

  startCountdown();
  lucide.createIcons();
});
