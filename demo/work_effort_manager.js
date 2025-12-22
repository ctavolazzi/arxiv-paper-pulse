// Nova Process - Work Effort Manager
// Complete Event Loop with Signals, Verification, Handoff, and Confirmation

// ============================================================================
// STATE MANAGEMENT
// ============================================================================

const State = {
    efforts: [],
    events: [],
    signals: [],
    currentEffortId: null,
    eventLoop: null,

    // Storage keys
    STORAGE_KEYS: {
        efforts: 'nova_work_efforts',
        events: 'nova_events',
        signals: 'nova_signals'
    }
};

// ============================================================================
// INITIALIZATION
// ============================================================================

document.addEventListener('DOMContentLoaded', () => {
    loadFromStorage();
    render();
    startEventLoop();

    // Set up drag and drop
    setupDragAndDrop();
});

function loadFromStorage() {
    State.efforts = JSON.parse(localStorage.getItem(State.STORAGE_KEYS.efforts)) || [];
    State.events = JSON.parse(localStorage.getItem(State.STORAGE_KEYS.events)) || [];
    State.signals = JSON.parse(localStorage.getItem(State.STORAGE_KEYS.signals)) || [];
}

function saveToStorage() {
    localStorage.setItem(State.STORAGE_KEYS.efforts, JSON.stringify(State.efforts));
    localStorage.setItem(State.STORAGE_KEYS.events, JSON.stringify(State.events));
    localStorage.setItem(State.STORAGE_KEYS.signals, JSON.stringify(State.signals));
}

// ============================================================================
// EVENT LOOP - Heart of the system
// ============================================================================

function startEventLoop() {
    // Process signals every 100ms
    State.eventLoop = setInterval(() => {
        processSignalQueue();
        updateSignalIndicator();
    }, 100);
}

function processSignalQueue() {
    const pendingSignals = State.signals.filter(s => s.status === 'pending');

    pendingSignals.forEach(signal => {
        // Emit signal event
        emitEvent('signal-sent', {
            type: signal.type,
            effortId: signal.effortId,
            recipient: signal.recipient
        });

        // Process based on type
        switch (signal.type) {
            case 'handoff':
                handleHandoffSignal(signal);
                break;
            case 'verification':
                handleVerificationSignal(signal);
                break;
            case 'confirmation':
                handleConfirmationSignal(signal);
                break;
            case 'status-change':
                handleStatusChangeSignal(signal);
                break;
        }

        // Mark as processed
        signal.status = 'processed';
        signal.processedAt = new Date().toISOString();
    });

    saveToStorage();
}

function handleHandoffSignal(signal) {
    const effort = State.efforts.find(e => e.id === signal.effortId);
    if (!effort) return;

    // Create handoff event
    emitEvent('handoff-initiated', {
        effortId: effort.id,
        from: effort.assignee,
        to: signal.recipient,
        message: signal.message
    });

    // Wait for confirmation (simulated - in real system would be async)
    setTimeout(() => {
        effort.assignee = signal.recipient;
        effort.updatedAt = new Date().toISOString();

        emitEvent('handoff-confirmed', {
            effortId: effort.id,
            newAssignee: signal.recipient
        });

        render();
    }, 500);
}

function handleVerificationSignal(signal) {
    const effort = State.efforts.find(e => e.id === signal.effortId);
    if (!effort) return;

    effort.pendingVerification = true;
    effort.verificationRequested = new Date().toISOString();

    emitEvent('verification-requested', {
        effortId: effort.id,
        recipient: signal.recipient,
        message: signal.message
    });

    // Simulate verification response
    setTimeout(() => {
        effort.pendingVerification = false;
        effort.verified = true;
        effort.verifiedAt = new Date().toISOString();

        emitEvent('verification-confirmed', {
            effortId: effort.id,
            verifiedBy: signal.recipient
        });

        render();
    }, 1000);
}

function handleConfirmationSignal(signal) {
    const effort = State.efforts.find(e => e.id === signal.effortId);
    if (!effort) return;

    emitEvent('confirmation-sent', {
        effortId: effort.id,
        recipient: signal.recipient,
        message: signal.message
    });

    effort.lastConfirmation = new Date().toISOString();
    render();
}

function handleStatusChangeSignal(signal) {
    const effort = State.efforts.find(e => e.id === signal.effortId);
    if (!effort) return;

    const oldStatus = effort.status;
    effort.status = signal.newStatus;
    effort.updatedAt = new Date().toISOString();

    emitEvent('status-changed', {
        effortId: effort.id,
        from: oldStatus,
        to: signal.newStatus
    });

    render();
}

// ============================================================================
// EVENT SYSTEM
// ============================================================================

function emitEvent(type, data) {
    const event = {
        id: generateId(),
        type,
        data,
        timestamp: new Date().toISOString()
    };

    State.events.unshift(event);

    // Keep only last 100 events
    if (State.events.length > 100) {
        State.events = State.events.slice(0, 100);
    }

    saveToStorage();
    updateEventLog();
    updateSignalFlow();
}

// ============================================================================
// WORK EFFORT CRUD
// ============================================================================

function openCreateModal() {
    document.getElementById('modal-title').textContent = 'Create Work Effort';
    document.getElementById('effort-form').reset();
    document.getElementById('effort-id').value = '';
    showModal('effort-modal');
}

function saveEffort() {
    const id = document.getElementById('effort-id').value;
    const isEdit = !!id;

    const effort = {
        id: id || generateId(),
        title: document.getElementById('effort-title').value,
        description: document.getElementById('effort-description').value,
        status: document.getElementById('effort-status').value,
        priority: document.getElementById('effort-priority').value,
        assignee: document.getElementById('effort-assignee').value,
        dueDate: document.getElementById('effort-due-date').value,
        tags: document.getElementById('effort-tags').value
            .split(',')
            .map(t => t.trim())
            .filter(t => t),
        requiresVerification: document.getElementById('effort-requires-verification').checked,
        requiresHandoff: document.getElementById('effort-requires-handoff').checked,
        createdAt: isEdit ? State.efforts.find(e => e.id === id).createdAt : new Date().toISOString(),
        updatedAt: new Date().toISOString()
    };

    if (isEdit) {
        const index = State.efforts.findIndex(e => e.id === id);
        State.efforts[index] = effort;
        emitEvent('effort-updated', { effortId: effort.id });
    } else {
        State.efforts.push(effort);
        emitEvent('effort-created', { effortId: effort.id });
    }

    saveToStorage();
    closeModal();
    render();
}

function deleteEffort(id) {
    if (!confirm('Are you sure you want to delete this work effort?')) return;

    State.efforts = State.efforts.filter(e => e.id !== id);
    emitEvent('effort-deleted', { effortId: id });
    saveToStorage();
    render();
}

function openEditModal(id) {
    const effort = State.efforts.find(e => e.id === id);
    if (!effort) return;

    document.getElementById('modal-title').textContent = 'Edit Work Effort';
    document.getElementById('effort-id').value = effort.id;
    document.getElementById('effort-title').value = effort.title;
    document.getElementById('effort-description').value = effort.description || '';
    document.getElementById('effort-status').value = effort.status;
    document.getElementById('effort-priority').value = effort.priority;
    document.getElementById('effort-assignee').value = effort.assignee || '';
    document.getElementById('effort-due-date').value = effort.dueDate || '';
    document.getElementById('effort-tags').value = effort.tags?.join(', ') || '';
    document.getElementById('effort-requires-verification').checked = effort.requiresVerification || false;
    document.getElementById('effort-requires-handoff').checked = effort.requiresHandoff || false;

    showModal('effort-modal');
}

function viewEffortDetails(id) {
    const effort = State.efforts.find(e => e.id === id);
    if (!effort) return;

    State.currentEffortId = id;

    document.getElementById('detail-title').textContent = effort.title;

    const html = `
        <div class="detail-section">
            <h3>Information</h3>
            <p><strong>ID:</strong> ${effort.id}</p>
            <p><strong>Status:</strong> <span class="status-badge ${effort.status}">${formatStatus(effort.status)}</span></p>
            <p><strong>Priority:</strong> <span class="priority-badge ${effort.priority}">${effort.priority}</span></p>
            <p><strong>Assignee:</strong> ${effort.assignee || 'Unassigned'}</p>
            <p><strong>Due Date:</strong> ${effort.dueDate || 'Not set'}</p>
            <p><strong>Created:</strong> ${formatDateTime(effort.createdAt)}</p>
            <p><strong>Updated:</strong> ${formatDateTime(effort.updatedAt)}</p>
        </div>

        <div class="detail-section">
            <h3>Description</h3>
            <p>${effort.description || 'No description provided'}</p>
        </div>

        ${effort.tags && effort.tags.length ? `
            <div class="detail-section">
                <h3>Tags</h3>
                <div class="effort-tags">
                    ${effort.tags.map(tag => `<span class="tag">${tag}</span>`).join('')}
                </div>
            </div>
        ` : ''}

        <div class="detail-section">
            <h3>Signals & Verification</h3>
            <p><strong>Requires Verification:</strong> ${effort.requiresVerification ? '✅ Yes' : '❌ No'}</p>
            <p><strong>Requires Handoff:</strong> ${effort.requiresHandoff ? '✅ Yes' : '❌ No'}</p>
            ${effort.verified ? `<p><strong>Verified:</strong> ✅ ${formatDateTime(effort.verifiedAt)}</p>` : ''}
            ${effort.pendingVerification ? '<p><strong>Status:</strong> ⏳ Pending Verification</p>' : ''}
        </div>

        <div class="detail-section">
            <h3>Actions</h3>
            <button class="btn btn-primary" onclick="openSignalModal('${effort.id}')">Send Signal</button>
            <button class="btn btn-secondary" onclick="openEditModal('${effort.id}'); closeDetailModal();">Edit</button>
            <button class="btn btn-danger" onclick="deleteEffort('${effort.id}'); closeDetailModal();">Delete</button>
        </div>
    `;

    document.getElementById('detail-content').innerHTML = html;
    showModal('detail-modal');
}

// ============================================================================
// SIGNAL MANAGEMENT
// ============================================================================

function openSignalModal(effortId) {
    State.currentEffortId = effortId;
    document.getElementById('signal-effort-id').value = effortId;
    document.getElementById('signal-form').reset();
    showModal('signal-modal');
}

function sendSignal() {
    const effortId = document.getElementById('signal-effort-id').value;
    const type = document.getElementById('signal-type').value;
    const recipient = document.getElementById('signal-recipient').value;
    const message = document.getElementById('signal-message').value;

    const signal = {
        id: generateId(),
        type,
        effortId,
        recipient,
        message,
        status: 'pending',
        createdAt: new Date().toISOString()
    };

    State.signals.push(signal);

    // Handle status change immediately
    if (type === 'status-change') {
        const effort = State.efforts.find(e => e.id === effortId);
        if (effort) {
            signal.newStatus = 'review'; // Default to review for demo
        }
    }

    emitEvent('signal-created', {
        signalId: signal.id,
        type: signal.type,
        effortId
    });

    saveToStorage();
    closeSignalModal();
    updateSignalIndicator();
}

function closeSignalModal() {
    document.getElementById('signal-modal').classList.remove('show');
}

// ============================================================================
// RENDERING
// ============================================================================

function render() {
    renderBoard();
    renderList();
    renderTimeline();
    updateStats();
    updateEventLog();
    updateSignalFlow();
}

function renderBoard() {
    const statuses = ['backlog', 'todo', 'in-progress', 'review', 'done'];

    statuses.forEach(status => {
        const column = document.getElementById(`${status}-column`);
        const efforts = State.efforts.filter(e => e.status === status);

        column.innerHTML = efforts.map(effort => createEffortCard(effort)).join('');

        // Update count
        document.getElementById(`${status}-count`).textContent = efforts.length;
    });
}

function createEffortCard(effort) {
    const signals = State.signals.filter(s => s.effortId === effort.id && s.status === 'pending');

    return `
        <div class="effort-card" draggable="true" data-id="${effort.id}" onclick="viewEffortDetails('${effort.id}')">
            <div class="effort-card-header">
                <span class="effort-id">${effort.id}</span>
                <span class="priority-badge ${effort.priority}">${effort.priority}</span>
            </div>
            <div class="effort-title">${escapeHtml(effort.title)}</div>
            ${effort.tags && effort.tags.length ? `
                <div class="effort-tags">
                    ${effort.tags.slice(0, 3).map(tag => `<span class="tag">${tag}</span>`).join('')}
                </div>
            ` : ''}
            <div class="effort-meta">
                <span class="effort-assignee">
                    ${effort.assignee ? '👤 ' + effort.assignee : ''}
                </span>
                <span class="effort-signals">
                    ${signals.length > 0 ? `<span class="signal-badge">${signals.length} 📡</span>` : ''}
                    ${effort.pendingVerification ? '⏳' : ''}
                    ${effort.verified ? '✅' : ''}
                </span>
            </div>
        </div>
    `;
}

function renderList() {
    const tbody = document.getElementById('list-table-body');

    tbody.innerHTML = State.efforts.map(effort => {
        const signals = State.signals.filter(s => s.effortId === effort.id && s.status === 'pending');

        return `
            <tr onclick="viewEffortDetails('${effort.id}')">
                <td>${effort.id}</td>
                <td>${escapeHtml(effort.title)}</td>
                <td><span class="status-badge ${effort.status}">${formatStatus(effort.status)}</span></td>
                <td><span class="priority-badge ${effort.priority}">${effort.priority}</span></td>
                <td>${effort.assignee || '-'}</td>
                <td>${signals.length > 0 ? `${signals.length} pending` : '-'}</td>
                <td>${formatDateTime(effort.updatedAt)}</td>
                <td>
                    <button class="btn btn-secondary" onclick="event.stopPropagation(); openEditModal('${effort.id}')">Edit</button>
                </td>
            </tr>
        `;
    }).join('');
}

function renderTimeline() {
    const container = document.getElementById('timeline-container');

    // Sort by updated date
    const sorted = [...State.efforts].sort((a, b) =>
        new Date(b.updatedAt) - new Date(a.updatedAt)
    );

    container.innerHTML = sorted.map(effort => `
        <div class="timeline-item">
            <div class="timeline-marker">${getStatusIcon(effort.status)}</div>
            <div class="timeline-content">
                <div class="timeline-date">${formatDateTime(effort.updatedAt)}</div>
                <div class="timeline-title">${escapeHtml(effort.title)}</div>
                <p>Status: <span class="status-badge ${effort.status}">${formatStatus(effort.status)}</span></p>
                <p>${effort.assignee ? 'Assigned to: ' + effort.assignee : 'Unassigned'}</p>
            </div>
        </div>
    `).join('');
}

function updateEventLog() {
    const container = document.getElementById('event-log');

    if (State.events.length === 0) {
        container.innerHTML = '<p style="text-align: center; color: #5E6C84; padding: 2rem;">No events yet</p>';
        return;
    }

    container.innerHTML = State.events.map(event => `
        <div class="event-item ${event.type}">
            <div class="event-content">
                <div class="event-type">${event.type.replace(/-/g, ' ')}</div>
                <div class="event-message">${formatEventData(event.data)}</div>
            </div>
            <div class="event-time">${formatTime(event.timestamp)}</div>
        </div>
    `).join('');

    document.getElementById('event-count').textContent = State.events.length;
}

function updateSignalFlow() {
    const container = document.getElementById('signal-flow');

    // Get recent signals
    const recentSignals = [...State.signals]
        .sort((a, b) => new Date(b.createdAt) - new Date(a.createdAt))
        .slice(0, 10);

    if (recentSignals.length === 0) {
        container.innerHTML = '<p style="text-align: center; color: #5E6C84;">No signals yet</p>';
        return;
    }

    container.innerHTML = recentSignals.map(signal => {
        const effort = State.efforts.find(e => e.id === signal.effortId);

        return `
            <div class="signal-node">
                <div style="display: flex; justify-content: space-between; margin-bottom: 0.5rem;">
                    <span class="legend-dot signal-${signal.type}"></span>
                    <span style="font-size: 0.75rem; color: #5E6C84;">${formatTime(signal.createdAt)}</span>
                </div>
                <div style="font-weight: 600; margin-bottom: 0.25rem;">${signal.type.toUpperCase()}</div>
                <div style="font-size: 0.875rem; color: #5E6C84;">
                    Effort: ${effort ? effort.title : signal.effortId}<br>
                    ${signal.recipient ? 'To: ' + signal.recipient : ''}
                    ${signal.message ? '<br>' + signal.message : ''}
                </div>
                <div style="margin-top: 0.5rem;">
                    <span class="status-badge ${signal.status === 'pending' ? 'todo' : 'done'}">
                        ${signal.status}
                    </span>
                </div>
            </div>
        `;
    }).join('');
}

function updateStats() {
    document.getElementById('total-efforts').textContent = State.efforts.length;
    document.getElementById('in-progress').textContent =
        State.efforts.filter(e => e.status === 'in-progress').length;
    document.getElementById('pending-signals').textContent =
        State.signals.filter(s => s.status === 'pending').length;
    document.getElementById('completed').textContent =
        State.efforts.filter(e => e.status === 'done').length;
}

function updateSignalIndicator() {
    const pending = State.signals.filter(s => s.status === 'pending').length;
    const dot = document.querySelector('.signal-dot');
    const status = document.getElementById('signal-status');

    if (pending > 0) {
        dot.classList.add('active');
        status.textContent = `${pending} signals processing`;
    } else {
        dot.classList.remove('active');
        status.textContent = 'Idle';
    }
}

// ============================================================================
// DRAG AND DROP
// ============================================================================

function setupDragAndDrop() {
    document.addEventListener('dragstart', (e) => {
        if (e.target.classList.contains('effort-card')) {
            e.target.classList.add('dragging');
            e.dataTransfer.effectAllowed = 'move';
            e.dataTransfer.setData('text/html', e.target.innerHTML);
        }
    });

    document.addEventListener('dragend', (e) => {
        if (e.target.classList.contains('effort-card')) {
            e.target.classList.remove('dragging');
        }
    });

    document.querySelectorAll('.column-content').forEach(column => {
        column.addEventListener('dragover', (e) => {
            e.preventDefault();
            e.dataTransfer.dropEffect = 'move';
        });

        column.addEventListener('drop', (e) => {
            e.preventDefault();
            const dragging = document.querySelector('.dragging');
            if (!dragging) return;

            const id = dragging.dataset.id;
            const newStatus = column.closest('.kanban-column').dataset.status;

            changeEffortStatus(id, newStatus);
        });
    });
}

function changeEffortStatus(id, newStatus) {
    const effort = State.efforts.find(e => e.id === id);
    if (!effort || effort.status === newStatus) return;

    const oldStatus = effort.status;
    effort.status = newStatus;
    effort.updatedAt = new Date().toISOString();

    // Create signal for status change
    const signal = {
        id: generateId(),
        type: 'status-change',
        effortId: id,
        newStatus,
        status: 'pending',
        createdAt: new Date().toISOString()
    };

    State.signals.push(signal);

    emitEvent('status-changed', {
        effortId: id,
        from: oldStatus,
        to: newStatus
    });

    saveToStorage();
    render();
}

// ============================================================================
// MARKDOWN EXPORT/IMPORT
// ============================================================================

function exportAllToMarkdown() {
    let md = '# Nova Process - Work Efforts\n\n';
    md += `Generated: ${new Date().toLocaleString()}\n\n`;
    md += '---\n\n';

    // Statistics
    md += '## Statistics\n\n';
    md += `- Total Efforts: ${State.efforts.length}\n`;
    md += `- In Progress: ${State.efforts.filter(e => e.status === 'in-progress').length}\n`;
    md += `- Completed: ${State.efforts.filter(e => e.status === 'done').length}\n`;
    md += `- Pending Signals: ${State.signals.filter(s => s.status === 'pending').length}\n\n`;

    // Efforts by status
    const statuses = ['backlog', 'todo', 'in-progress', 'review', 'done'];

    statuses.forEach(status => {
        const efforts = State.efforts.filter(e => e.status === status);
        if (efforts.length === 0) return;

        md += `## ${formatStatus(status)} (${efforts.length})\n\n`;

        efforts.forEach(effort => {
            md += `### ${effort.id}: ${effort.title}\n\n`;
            md += `- **Priority**: ${effort.priority}\n`;
            md += `- **Assignee**: ${effort.assignee || 'Unassigned'}\n`;
            md += `- **Due Date**: ${effort.dueDate || 'Not set'}\n`;
            md += `- **Created**: ${effort.createdAt}\n`;
            md += `- **Updated**: ${effort.updatedAt}\n`;

            if (effort.description) {
                md += `\n**Description**:\n${effort.description}\n`;
            }

            if (effort.tags && effort.tags.length) {
                md += `\n**Tags**: ${effort.tags.join(', ')}\n`;
            }

            md += '\n---\n\n';
        });
    });

    // Events
    md += '## Recent Events\n\n';
    State.events.slice(0, 20).forEach(event => {
        md += `- **${event.type}** (${formatDateTime(event.timestamp)}): ${formatEventData(event.data)}\n`;
    });

    // Download
    const blob = new Blob([md], { type: 'text/markdown' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `nova-work-efforts-${Date.now()}.md`;
    a.click();
    URL.revokeObjectURL(url);
}

function importFromMarkdown() {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = '.md,.txt';

    input.onchange = (e) => {
        const file = e.target.files[0];
        if (!file) return;

        const reader = new FileReader();
        reader.onload = (e) => {
            try {
                parseMarkdownImport(e.target.result);
                alert('Import successful!');
            } catch (error) {
                alert('Import failed: ' + error.message);
            }
        };
        reader.readAsText(file);
    };

    input.click();
}

function parseMarkdownImport(markdown) {
    // Basic parsing - can be enhanced
    const lines = markdown.split('\n');
    let currentEffort = null;

    lines.forEach(line => {
        // Parse effort headers
        if (line.startsWith('### ') && line.includes(':')) {
            if (currentEffort) {
                State.efforts.push(currentEffort);
            }

            const [id, ...titleParts] = line.substring(4).split(':');
            currentEffort = {
                id: id.trim(),
                title: titleParts.join(':').trim(),
                status: 'backlog',
                priority: 'medium',
                createdAt: new Date().toISOString(),
                updatedAt: new Date().toISOString()
            };
        }

        // Parse properties
        if (currentEffort && line.startsWith('- **')) {
            const match = line.match(/- \*\*(.+?)\*\*: (.+)/);
            if (match) {
                const [, key, value] = match;
                switch (key.toLowerCase()) {
                    case 'priority':
                        currentEffort.priority = value.toLowerCase();
                        break;
                    case 'assignee':
                        if (value !== 'Unassigned') currentEffort.assignee = value;
                        break;
                    case 'due date':
                        if (value !== 'Not set') currentEffort.dueDate = value;
                        break;
                }
            }
        }
    });

    if (currentEffort) {
        State.efforts.push(currentEffort);
    }

    saveToStorage();
    render();
}

// ============================================================================
// UTILITY FUNCTIONS
// ============================================================================

function generateId() {
    return 'WE-' + Date.now().toString(36).toUpperCase();
}

function formatStatus(status) {
    return status.split('-').map(word =>
        word.charAt(0).toUpperCase() + word.slice(1)
    ).join(' ');
}

function formatDateTime(iso) {
    if (!iso) return '';
    const date = new Date(iso);
    return date.toLocaleString();
}

function formatTime(iso) {
    if (!iso) return '';
    const date = new Date(iso);
    return date.toLocaleTimeString();
}

function formatEventData(data) {
    if (!data) return '';
    return Object.entries(data)
        .map(([key, value]) => `${key}: ${value}`)
        .join(', ');
}

function getStatusIcon(status) {
    const icons = {
        'backlog': '📥',
        'todo': '📋',
        'in-progress': '🔄',
        'review': '👀',
        'done': '✅'
    };
    return icons[status] || '📌';
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ============================================================================
// VIEW SWITCHING
// ============================================================================

function switchView(view) {
    // Update nav
    document.querySelectorAll('.nav-item').forEach(item => {
        item.classList.remove('active');
    });
    document.querySelector(`[data-view="${view}"]`).classList.add('active');

    // Update content
    document.querySelectorAll('.view-container').forEach(container => {
        container.classList.remove('active');
    });
    document.getElementById(`${view}-view`).classList.add('active');
}

// ============================================================================
// MODAL CONTROLS
// ============================================================================

function showModal(id) {
    document.getElementById(id).classList.add('show');
}

function closeModal() {
    document.getElementById('effort-modal').classList.remove('show');
}

function closeDetailModal() {
    document.getElementById('detail-modal').classList.remove('show');
}

function editFromDetail() {
    if (State.currentEffortId) {
        closeDetailModal();
        openEditModal(State.currentEffortId);
    }
}

// ============================================================================
// FILTERS
// ============================================================================

function filterBoard() {
    const searchTerm = document.getElementById('search-input').value.toLowerCase();
    const priorityFilter = document.getElementById('filter-select').value;

    document.querySelectorAll('.effort-card').forEach(card => {
        const effort = State.efforts.find(e => e.id === card.dataset.id);
        if (!effort) return;

        const matchesSearch = !searchTerm ||
            effort.title.toLowerCase().includes(searchTerm) ||
            (effort.description && effort.description.toLowerCase().includes(searchTerm));

        const matchesPriority = !priorityFilter || effort.priority === priorityFilter;

        card.style.display = (matchesSearch && matchesPriority) ? 'block' : 'none';
    });
}

function clearEventLog() {
    if (!confirm('Are you sure you want to clear the event log?')) return;
    State.events = [];
    saveToStorage();
    updateEventLog();
}

// ============================================================================
// STATUS CHANGE HANDLER
// ============================================================================

function handleStatusChange() {
    // Can add additional logic when status changes in form
}

