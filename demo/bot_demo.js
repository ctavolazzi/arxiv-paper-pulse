// Bot Demo - Vanilla JavaScript
// Simulates Bot class behavior using localStorage

// Initialize demo state
const DemoBot = {
    name: 'DemoBot',
    role: 'Assistant',
    status: 'online',

    // Statistics
    stats: {
        requests: 0,
        thoughts: 0,
        memoryItems: 0,
        actions: 0
    },

    // Storage keys
    keys: {
        requests: 'bot_requests',
        responses: 'bot_responses',
        thoughts: 'bot_thoughts',
        internalMemory: 'bot_internal_memory',
        externalMemory: 'bot_external_memory',
        context: 'bot_context',
        contextHistory: 'bot_context_history',
        actions: 'bot_actions'
    }
};

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    initializeDemo();
    loadStats();
    updateSidebar();

    // Set up keyboard shortcuts
    document.getElementById('chat-input').addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
            sendMessage();
        }
    });
});

// Initialize demo with default data
function initializeDemo() {
    // Initialize storage if empty
    if (!localStorage.getItem(DemoBot.keys.context)) {
        const defaultContext = `# Current Context

## Current Status
- Demo initialized
- All systems operational

## Current Awareness
- Running in browser demonstration mode
- Using localStorage for persistence
- Simulating Bot class behavior

## Pending Items / Todos
- Explore memory system
- Record some thoughts
- Test context management

## Notes
- This is a demonstration of the Bot class capabilities
- All data is stored locally in your browser
`;
        localStorage.setItem(DemoBot.keys.context, defaultContext);
        localStorage.setItem(DemoBot.keys.actions, JSON.stringify([]));

        // Add initial action
        logAction('initialization', { status: 'Demo initialized' });
    }

    // Load context
    document.getElementById('context-content').value = getContext();
    updateContextMeta();

    // Load existing data
    loadMemoryLists();
    loadThoughts();
    loadActions();
    loadRequestHistory();
}

// Navigation
document.querySelectorAll('.nav-link').forEach(link => {
    link.addEventListener('click', (e) => {
        e.preventDefault();
        const section = link.dataset.section;
        showSection(section);

        // Update active nav
        document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
        link.classList.add('active');
    });
});

function showSection(sectionId) {
    document.querySelectorAll('.content-section').forEach(section => {
        section.classList.remove('active');
    });
    document.getElementById(sectionId).classList.add('active');
}

// Chat Interface
function sendMessage() {
    const input = document.getElementById('chat-input');
    const message = input.value.trim();

    if (!message) return;

    const includeContext = document.getElementById('include-context').checked;

    // Add user message to chat
    addMessageToChat('user', message);

    // Record request
    recordRequest(message);

    // Simulate bot processing
    setTimeout(() => {
        const response = generateBotResponse(message, includeContext);
        addMessageToChat('bot', response);

        // Record response
        recordResponse(message, response);

        // Log action
        logAction('api_call', {
            prompt: message.substring(0, 50) + '...',
            includeContext
        });
    }, 500);

    // Clear input
    input.value = '';

    DemoBot.stats.requests++;
    updateSidebar();
}

function addMessageToChat(sender, content) {
    const messagesContainer = document.getElementById('chat-messages');
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${sender}-message`;

    const timestamp = new Date().toLocaleTimeString();

    messageDiv.innerHTML = `
        <div class="message-header">
            <strong>${sender === 'user' ? 'You' : DemoBot.name}</strong>
            <span class="timestamp">${timestamp}</span>
        </div>
        <div class="message-content">${escapeHtml(content)}</div>
    `;

    messagesContainer.appendChild(messageDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function generateBotResponse(message, includeContext) {
    // Simulate intelligent responses based on message content
    const lowerMessage = message.toLowerCase();

    if (lowerMessage.includes('memory') || lowerMessage.includes('remember')) {
        return "I have two types of memory: internal (permanent) and external (modular). You can store information in either system using the Memory tab. Each memory item is a key-value pair that I can retrieve later.";
    }

    if (lowerMessage.includes('thought') || lowerMessage.includes('think')) {
        return "I maintain a thought journal where I record my reasoning process. Each thought has a type (reasoning, decision, planning, etc.) and can be tagged for easy retrieval. Thoughts can form chains representing my decision-making path.";
    }

    if (lowerMessage.includes('context')) {
        const context = includeContext ? getContext() : null;
        if (context) {
            return `I'm currently aware of my context, which includes ${context.split('\n').length} lines of information. This context is automatically included in my prompts unless you disable it. You can edit my context in the Context tab.`;
        }
        return "My context file acts like a persistent notepad. It contains my current status, awareness, todos, and notes. You can view and edit it in the Context tab.";
    }

    if (lowerMessage.includes('action') || lowerMessage.includes('log')) {
        return "Every operation I perform is logged in my action log. This includes API calls, memory operations, thoughts, and context updates. You can view my complete audit trail in the Action Log tab.";
    }

    if (lowerMessage.includes('hello') || lowerMessage.includes('hi')) {
        return "Hello! I'm demonstrating the capabilities of the Bot class. I have memory, context awareness, thought journaling, and complete action logging. What would you like to explore?";
    }

    if (lowerMessage.includes('help')) {
        return "I can help you understand my capabilities:\n\n• Memory: Store and retrieve information\n• Thoughts: Track my reasoning process\n• Context: Maintain persistent awareness\n• Actions: Complete audit trail\n\nTry asking about any of these features!";
    }

    // Default response
    return `I received your message: "${message}". ${includeContext ? 'I considered my current context when processing this.' : 'I processed this without additional context.'} Try asking me about my memory, thoughts, or context capabilities!`;
}

// Memory System
function storeInternalMemory() {
    const key = document.getElementById('internal-key').value.trim();
    const value = document.getElementById('internal-value').value.trim();

    if (!key || !value) {
        alert('Please enter both key and value');
        return;
    }

    const memory = getStorage(DemoBot.keys.internalMemory) || {};
    memory[key] = value;
    setStorage(DemoBot.keys.internalMemory, memory);

    logAction('memory_write', { type: 'internal', key });

    document.getElementById('internal-key').value = '';
    document.getElementById('internal-value').value = '';

    loadMemoryLists();
    updateMemoryCount();
}

function retrieveInternalMemory() {
    const key = document.getElementById('internal-key').value.trim();

    if (!key) {
        alert('Please enter a key to retrieve');
        return;
    }

    const memory = getStorage(DemoBot.keys.internalMemory) || {};
    const value = memory[key];

    if (value) {
        document.getElementById('internal-value').value = value;
        logAction('memory_read', { type: 'internal', key, found: true });
    } else {
        alert(`No value found for key: ${key}`);
        logAction('memory_read', { type: 'internal', key, found: false });
    }
}

function storeExternalMemory() {
    const key = document.getElementById('external-key').value.trim();
    const value = document.getElementById('external-value').value.trim();

    if (!key || !value) {
        alert('Please enter both key and value');
        return;
    }

    const memory = getStorage(DemoBot.keys.externalMemory) || {};
    memory[key] = value;
    setStorage(DemoBot.keys.externalMemory, memory);

    logAction('memory_write', { type: 'external', key });

    document.getElementById('external-key').value = '';
    document.getElementById('external-value').value = '';

    loadMemoryLists();
    updateMemoryCount();
}

function retrieveExternalMemory() {
    const key = document.getElementById('external-key').value.trim();

    if (!key) {
        alert('Please enter a key to retrieve');
        return;
    }

    const memory = getStorage(DemoBot.keys.externalMemory) || {};
    const value = memory[key];

    if (value) {
        document.getElementById('external-value').value = value;
        logAction('memory_read', { type: 'external', key, found: true });
    } else {
        alert(`No value found for key: ${key}`);
        logAction('memory_read', { type: 'external', key, found: false });
    }
}

function loadMemoryLists() {
    loadInternalMemoryList();
    loadExternalMemoryList();
}

function loadInternalMemoryList() {
    const container = document.getElementById('internal-memory-list');
    const memory = getStorage(DemoBot.keys.internalMemory) || {};

    if (Object.keys(memory).length === 0) {
        container.innerHTML = '<p class="empty-state">No internal memory items yet.</p>';
        return;
    }

    let html = '';
    for (const [key, value] of Object.entries(memory)) {
        html += `
            <div class="memory-item">
                <div class="memory-item-key">${escapeHtml(key)}</div>
                <div class="memory-item-value">${escapeHtml(value.substring(0, 100))}${value.length > 100 ? '...' : ''}</div>
            </div>
        `;
    }

    container.innerHTML = html;
}

function loadExternalMemoryList() {
    const container = document.getElementById('external-memory-list');
    const memory = getStorage(DemoBot.keys.externalMemory) || {};

    if (Object.keys(memory).length === 0) {
        container.innerHTML = '<p class="empty-state">No external memory items yet.</p>';
        return;
    }

    let html = '';
    for (const [key, value] of Object.entries(memory)) {
        html += `
            <div class="memory-item">
                <div class="memory-item-key">${escapeHtml(key)}</div>
                <div class="memory-item-value">${escapeHtml(value.substring(0, 100))}${value.length > 100 ? '...' : ''}</div>
            </div>
        `;
    }

    container.innerHTML = html;
}

function updateMemoryCount() {
    const internal = getStorage(DemoBot.keys.internalMemory) || {};
    const external = getStorage(DemoBot.keys.externalMemory) || {};
    DemoBot.stats.memoryItems = Object.keys(internal).length + Object.keys(external).length;
    updateSidebar();
}

// Thought Journal
function recordThought() {
    const type = document.getElementById('thought-type').value;
    const content = document.getElementById('thought-content').value.trim();
    const tagsInput = document.getElementById('thought-tags').value.trim();

    if (!content) {
        alert('Please enter thought content');
        return;
    }

    const tags = tagsInput ? tagsInput.split(',').map(t => t.trim()) : [];

    const thought = {
        id: Date.now(),
        type,
        content,
        tags,
        timestamp: new Date().toISOString()
    };

    const thoughts = getStorage(DemoBot.keys.thoughts) || [];
    thoughts.push(thought);
    setStorage(DemoBot.keys.thoughts, thoughts);

    logAction('thought', { type, tags: tags.join(', ') });

    document.getElementById('thought-content').value = '';
    document.getElementById('thought-tags').value = '';

    DemoBot.stats.thoughts++;
    updateSidebar();
    loadThoughts();
}

function loadThoughts() {
    const container = document.getElementById('thought-list');
    const thoughts = getStorage(DemoBot.keys.thoughts) || [];

    if (thoughts.length === 0) {
        container.innerHTML = '<p class="empty-state">No thoughts recorded yet.</p>';
        return;
    }

    // Sort by timestamp (newest first)
    thoughts.sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp));

    let html = '';
    for (const thought of thoughts) {
        const time = new Date(thought.timestamp).toLocaleString();
        const tagsHtml = thought.tags.map(tag =>
            `<span class="thought-tag">${escapeHtml(tag)}</span>`
        ).join('');

        html += `
            <div class="thought-item" data-type="${thought.type}" data-tags="${thought.tags.join(',')}">
                <div class="thought-header">
                    <span class="thought-type">${thought.type}</span>
                    <span class="timestamp">${time}</span>
                </div>
                <div class="message-content">${escapeHtml(thought.content)}</div>
                ${tagsHtml ? `<div class="thought-tags">${tagsHtml}</div>` : ''}
            </div>
        `;
    }

    container.innerHTML = html;
}

function filterThoughts() {
    const filterType = document.getElementById('filter-type').value;
    const filterTag = document.getElementById('filter-tag').value.toLowerCase();

    const thoughts = document.querySelectorAll('.thought-item');

    thoughts.forEach(thought => {
        const type = thought.dataset.type;
        const tags = thought.dataset.tags.toLowerCase();

        const typeMatch = !filterType || type === filterType;
        const tagMatch = !filterTag || tags.includes(filterTag);

        thought.style.display = (typeMatch && tagMatch) ? 'block' : 'none';
    });
}

// Context Management
function getContext() {
    return localStorage.getItem(DemoBot.keys.context) || '';
}

function updateContext() {
    const content = document.getElementById('context-content').value;
    localStorage.setItem(DemoBot.keys.context, content);

    // Save snapshot
    saveContextSnapshot();

    logAction('context_update', { size: content.length });
    updateContextMeta();
}

function appendToContext() {
    const current = document.getElementById('context-content').value;
    const newContent = prompt('Enter content to append:');

    if (newContent) {
        const updated = current + '\n\n' + newContent;
        document.getElementById('context-content').value = updated;
        updateContext();
    }
}

function saveContextSnapshot() {
    const content = getContext();
    const history = getStorage(DemoBot.keys.contextHistory) || [];

    const snapshot = {
        id: Date.now(),
        content,
        timestamp: new Date().toISOString(),
        size: content.length
    };

    history.push(snapshot);

    // Keep only last 10 snapshots
    if (history.length > 10) {
        history.shift();
    }

    setStorage(DemoBot.keys.contextHistory, history);
}

function viewContextHistory() {
    const historyDiv = document.getElementById('context-history');
    const visible = historyDiv.style.display !== 'none';

    if (visible) {
        historyDiv.style.display = 'none';
        return;
    }

    const history = getStorage(DemoBot.keys.contextHistory) || [];
    const container = document.getElementById('context-snapshots');

    if (history.length === 0) {
        container.innerHTML = '<p class="empty-state">No snapshots yet.</p>';
    } else {
        let html = '';
        history.reverse().forEach(snapshot => {
            const time = new Date(snapshot.timestamp).toLocaleString();
            html += `
                <div class="list-item">
                    <strong>${time}</strong> - ${snapshot.size} bytes
                    <button class="btn btn-secondary" onclick="loadSnapshot(${snapshot.id})">Load</button>
                </div>
            `;
        });
        container.innerHTML = html;
    }

    historyDiv.style.display = 'block';
}

function loadSnapshot(id) {
    const history = getStorage(DemoBot.keys.contextHistory) || [];
    const snapshot = history.find(s => s.id === id);

    if (snapshot) {
        document.getElementById('context-content').value = snapshot.content;
        updateContextMeta();
        alert('Snapshot loaded! Click "Update Context" to save.');
    }
}

function updateContextMeta() {
    const content = getContext();
    const size = new Blob([content]).size;
    const updated = new Date().toLocaleString();

    document.getElementById('context-size').textContent = size;
    document.getElementById('context-updated').textContent = updated;
}

// Action Log
function logAction(type, details) {
    const actions = getStorage(DemoBot.keys.actions) || [];

    const action = {
        id: Date.now(),
        type,
        details,
        timestamp: new Date().toISOString()
    };

    actions.push(action);
    setStorage(DemoBot.keys.actions, actions);

    DemoBot.stats.actions++;
}

function loadActions() {
    const container = document.getElementById('action-log');
    const actions = getStorage(DemoBot.keys.actions) || [];

    if (actions.length === 0) {
        container.innerHTML = '<p class="empty-state">No actions logged yet.</p>';
        return;
    }

    // Sort by timestamp (newest first)
    actions.sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp));

    // Get limit
    const limit = parseInt(document.getElementById('action-limit').value) || 50;
    const filtered = actions.slice(0, limit);

    let html = '';
    for (const action of filtered) {
        const time = new Date(action.timestamp).toLocaleString();
        const detailsStr = JSON.stringify(action.details, null, 2);

        html += `
            <div class="action-item" data-type="${action.type}">
                <div class="action-header">
                    <span class="action-type">${action.type}</span>
                    <span class="timestamp">${time}</span>
                </div>
                <div class="action-details">${escapeHtml(detailsStr)}</div>
            </div>
        `;
    }

    container.innerHTML = html;
}

function filterActions() {
    const filterType = document.getElementById('action-filter').value;
    loadActions(); // Reload with filter

    if (filterType) {
        const actions = document.querySelectorAll('.action-item');
        actions.forEach(action => {
            const type = action.dataset.type;
            action.style.display = type === filterType ? 'block' : 'none';
        });
    }
}

// Request/Response tracking
function recordRequest(text) {
    const requests = getStorage(DemoBot.keys.requests) || [];
    requests.push({
        id: Date.now(),
        text,
        timestamp: new Date().toISOString()
    });
    setStorage(DemoBot.keys.requests, requests);
    loadRequestHistory();
}

function recordResponse(request, response) {
    const responses = getStorage(DemoBot.keys.responses) || [];
    responses.push({
        id: Date.now(),
        request,
        response,
        timestamp: new Date().toISOString()
    });
    setStorage(DemoBot.keys.responses, responses);
}

function loadRequestHistory() {
    const container = document.getElementById('request-list');
    const requests = getStorage(DemoBot.keys.requests) || [];

    if (requests.length === 0) {
        container.innerHTML = '<p class="empty-state">No requests yet. Send a message to get started!</p>';
        return;
    }

    requests.sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp));

    let html = '';
    requests.slice(0, 10).forEach(req => {
        const time = new Date(req.timestamp).toLocaleString();
        html += `
            <div class="list-item">
                <strong>${time}</strong><br>
                ${escapeHtml(req.text.substring(0, 100))}${req.text.length > 100 ? '...' : ''}
            </div>
        `;
    });

    container.innerHTML = html;
}

// Sidebar updates
function updateSidebar() {
    document.getElementById('bot-requests').textContent = DemoBot.stats.requests;
    document.getElementById('bot-thoughts').textContent = DemoBot.stats.thoughts;
    document.getElementById('bot-memory').textContent = DemoBot.stats.memoryItems;
}

function loadStats() {
    const requests = getStorage(DemoBot.keys.requests) || [];
    const thoughts = getStorage(DemoBot.keys.thoughts) || [];
    const internal = getStorage(DemoBot.keys.internalMemory) || {};
    const external = getStorage(DemoBot.keys.externalMemory) || {};

    DemoBot.stats.requests = requests.length;
    DemoBot.stats.thoughts = thoughts.length;
    DemoBot.stats.memoryItems = Object.keys(internal).length + Object.keys(external).length;
}

// Utility functions
function clearAllData() {
    if (confirm('Are you sure you want to clear all demo data? This cannot be undone.')) {
        Object.values(DemoBot.keys).forEach(key => {
            localStorage.removeItem(key);
        });

        location.reload();
    }
}

function exportData() {
    const data = {};
    Object.entries(DemoBot.keys).forEach(([name, key]) => {
        data[name] = getStorage(key);
    });

    const json = JSON.stringify(data, null, 2);
    const blob = new Blob([json], { type: 'application/json' });
    const url = URL.createObjectURL(blob);

    const a = document.createElement('a');
    a.href = url;
    a.download = `bot-demo-export-${Date.now()}.json`;
    a.click();

    URL.revokeObjectURL(url);
}

function showHelp() {
    document.getElementById('help-modal').classList.add('show');
}

function closeHelp() {
    document.getElementById('help-modal').classList.remove('show');
}

function getStorage(key) {
    const item = localStorage.getItem(key);
    return item ? JSON.parse(item) : null;
}

function setStorage(key, value) {
    localStorage.setItem(key, JSON.stringify(value));
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

