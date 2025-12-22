// ====================================================================
// NAVIGATION & MODULE SWITCHING
// ====================================================================

function showModule(moduleId) {
    // Hide all modules
    document.querySelectorAll('.module').forEach(m => m.classList.remove('active'));

    // Show selected module
    document.getElementById(moduleId).classList.add('active');

    // Update sidebar links
    document.querySelectorAll('.sidebar-link').forEach(link => {
        link.classList.remove('active');
        if (link.getAttribute('onclick')?.includes(moduleId)) {
            link.classList.add('active');
        }
    });

    // Update stats
    updateStats();
}

function activateTab(tab, moduleId) {
    // Update tabs
    document.querySelectorAll('.nav-tab').forEach(t => t.classList.remove('active'));
    tab.classList.add('active');

    // Show module
    showModule(moduleId);
}

// ====================================================================
// SEARCH FUNCTIONALITY
// ====================================================================

const searchIndex = {
    'bot demo': { module: 'bot', description: 'AI agent with memory and context' },
    'memory': { module: 'bot', description: 'Store and retrieve information' },
    'context': { module: 'bot', description: 'Persistent notepad for the bot' },
    'thoughts': { module: 'bot', description: 'Thought journal and reasoning' },
    'work effort': { module: 'manager', description: 'Jira-style tickets' },
    'signals': { module: 'manager', description: 'Event system and verification' },
    'kanban': { module: 'manager', description: 'Board view with drag-and-drop' },
    'tests': { module: 'tests', description: 'Run automated tests' },
    'test suite': { module: 'tests', description: 'Google Colab-style testing' },
    'debug': { module: 'debug', description: 'Inspect file and storage operations' },
    'admin': { module: 'admin', description: 'Data visualization and export' },
    'export': { module: 'settings', description: 'Export system data' }
};

function performSearch() {
    const query = document.getElementById('global-search').value.toLowerCase();
    const resultsDiv = document.getElementById('search-results');

    if (query.length < 2) {
        resultsDiv.classList.remove('show');
        return;
    }

    const results = Object.entries(searchIndex)
        .filter(([key]) => key.includes(query))
        .slice(0, 5);

    if (results.length === 0) {
        resultsDiv.innerHTML = '<div class="search-result-item">No results found</div>';
    } else {
        resultsDiv.innerHTML = results.map(([key, data]) => `
            <div class="search-result-item" onclick="showModule('${data.module}'); document.getElementById('global-search').value = ''; document.getElementById('search-results').classList.remove('show');">
                <div class="result-title">${key}</div>
                <div class="result-snippet">${data.description}</div>
            </div>
        `).join('');
    }

    resultsDiv.classList.add('show');
}

// Close search results when clicking outside
document.addEventListener('click', (e) => {
    if (!e.target.closest('.search-container')) {
        document.getElementById('search-results').classList.remove('show');
    }
});

// ====================================================================
// STATISTICS & DATA
// ====================================================================

function updateStats() {
    // Update right sidebar stats
    const efforts = JSON.parse(localStorage.getItem('nova_work_efforts') || '[]');
    const signals = JSON.parse(localStorage.getItem('nova_signals') || '[]');

    const effortsEl = document.getElementById('stat-efforts');
    const signalsEl = document.getElementById('stat-signals');
    const storageEl = document.getElementById('stat-storage');

    if (effortsEl) effortsEl.textContent = efforts.length;
    if (signalsEl) signalsEl.textContent = signals.length;

    // Calculate storage
    let totalSize = 0;
    for (let key in localStorage) {
        if (localStorage.hasOwnProperty(key)) {
            totalSize += localStorage[key].length;
        }
    }
    if (storageEl) storageEl.textContent = Math.round(totalSize / 1024) + ' KB';
}

function exportAllData() {
    const data = {};
    for (let key in localStorage) {
        if (localStorage.hasOwnProperty(key)) {
            data[key] = localStorage[key];
        }
    }

    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `nova-export-${Date.now()}.json`;
    a.click();
    URL.revokeObjectURL(url);
}

function importData() {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = '.json';
    input.onchange = (e) => {
        const file = e.target.files[0];
        const reader = new FileReader();
        reader.onload = (e) => {
            try {
                const data = JSON.parse(e.target.result);
                Object.entries(data).forEach(([key, value]) => {
                    localStorage.setItem(key, value);
                });
                alert('Data imported successfully!');
                location.reload();
            } catch (error) {
                alert('Error importing data: ' + error.message);
            }
        };
        reader.readAsText(file);
    };
    input.click();
}

function clearAllData() {
    if (confirm('⚠️ This will delete ALL data. Are you sure?')) {
        localStorage.clear();
        alert('All data cleared!');
        location.reload();
    }
}

function showDocs(doc) {
    showModule('docs');
}

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    updateStats();
    setInterval(updateStats, 5000); // Update every 5 seconds
});

