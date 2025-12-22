// Bot Debug Inspector - Command System
// Tracks all bot file system, storage, and API access

// ============================================================================
// DATA TRACKING
// ============================================================================

const DebugTracker = {
    fileOperations: [],
    storageOperations: [],
    apiCalls: [],

    trackFileRead: (path, content, size) => {
        DebugTracker.fileOperations.push({
            type: 'read',
            path,
            size,
            timestamp: new Date().toISOString(),
            preview: content?.substring(0, 100)
        });
    },

    trackFileWrite: (path, content, size) => {
        DebugTracker.fileOperations.push({
            type: 'write',
            path,
            size,
            timestamp: new Date().toISOString(),
            preview: content?.substring(0, 100)
        });
    },

    trackStorageAccess: (operation, key, value) => {
        DebugTracker.storageOperations.push({
            operation,
            key,
            size: value ? JSON.stringify(value).length : 0,
            timestamp: new Date().toISOString()
        });
    },

    trackAPICall: (url, method, status, duration) => {
        DebugTracker.apiCalls.push({
            url,
            method,
            status,
            duration,
            timestamp: new Date().toISOString()
        });
    }
};

// ============================================================================
// COMMAND HANDLERS
// ============================================================================

const Commands = {
    'fs.list': () => {
        const html = `
            <div class="info-card">
                <div class="card-header">
                    <div class="card-title">📂 File System Operations</div>
                    <div class="card-badge">${DebugTracker.fileOperations.length} ops</div>
                </div>

                ${DebugTracker.fileOperations.length === 0 ? `
                    <p style="color: #888; text-align: center; padding: 2rem;">
                        No file operations tracked yet. Operations will appear here as the bot runs.
                    </p>
                ` : DebugTracker.fileOperations.slice(-20).reverse().map(op => `
                    <div class="log-entry">
                        <div class="log-timestamp">${new Date(op.timestamp).toLocaleTimeString()}</div>
                        <span class="log-type ${op.type}">${op.type.toUpperCase()}</span>
                        <div class="path-display">${op.path}</div>
                        ${op.size ? `<div class="tree-meta">Size: ${formatBytes(op.size)}</div>` : ''}
                    </div>
                `).join('')}
            </div>
        `;

        updateDisplay('File Operations', html);
    },

    'fs.reads': () => {
        const reads = DebugTracker.fileOperations.filter(op => op.type === 'read');
        const html = `
            <div class="info-card">
                <div class="card-header">
                    <div class="card-title">📖 Read Operations</div>
                    <div class="card-badge">${reads.length} reads</div>
                </div>

                ${reads.length === 0 ? `
                    <p style="color: #888; text-align: center; padding: 2rem;">No read operations yet</p>
                ` : reads.slice(-20).reverse().map(op => `
                    <div class="log-entry">
                        <div class="log-timestamp">${new Date(op.timestamp).toLocaleTimeString()}</div>
                        <div class="path-display">${op.path}</div>
                        <div class="tree-meta">Size: ${formatBytes(op.size)}</div>
                        ${op.preview ? `<div style="margin-top: 0.5rem; color: #888;">${escapeHtml(op.preview)}...</div>` : ''}
                    </div>
                `).join('')}
            </div>
        `;

        updateDisplay('Read Operations', html);
    },

    'fs.writes': () => {
        const writes = DebugTracker.fileOperations.filter(op => op.type === 'write');
        const html = `
            <div class="info-card">
                <div class="card-header">
                    <div class="card-title">✍️ Write Operations</div>
                    <div class="card-badge">${writes.length} writes</div>
                </div>

                ${writes.length === 0 ? `
                    <p style="color: #888; text-align: center; padding: 2rem;">No write operations yet</p>
                ` : writes.slice(-20).reverse().map(op => `
                    <div class="log-entry">
                        <div class="log-timestamp">${new Date(op.timestamp).toLocaleTimeString()}</div>
                        <div class="path-display">${op.path}</div>
                        <div class="tree-meta">Size: ${formatBytes(op.size)}</div>
                    </div>
                `).join('')}
            </div>
        `;

        updateDisplay('Write Operations', html);
    },

    'fs.paths': () => {
        const paths = [...new Set(DebugTracker.fileOperations.map(op => op.path))];
        const html = `
            <div class="info-card">
                <div class="card-header">
                    <div class="card-title">🗂️ All File Paths</div>
                    <div class="card-badge">${paths.length} unique</div>
                </div>

                <div class="tree-view">
                    ${paths.map(path => {
                        const ops = DebugTracker.fileOperations.filter(op => op.path === path);
                        const reads = ops.filter(op => op.type === 'read').length;
                        const writes = ops.filter(op => op.type === 'write').length;

                        return `
                            <div class="tree-item">
                                <span class="tree-icon">📄</span>
                                <span class="tree-name">${path}</span>
                                <div class="tree-meta">${reads} reads, ${writes} writes</div>
                            </div>
                        `;
                    }).join('')}
                </div>
            </div>
        `;

        updateDisplay('File Paths', html);
    },

    'storage.list': () => {
        const keys = Object.keys(localStorage);
        const html = `
            <div class="info-card">
                <div class="card-header">
                    <div class="card-title">💾 localStorage Contents</div>
                    <div class="card-badge">${keys.length} keys</div>
                </div>

                ${keys.length === 0 ? `
                    <p style="color: #888; text-align: center; padding: 2rem;">localStorage is empty</p>
                ` : `
                    <div class="tree-view">
                        ${keys.map(key => {
                            const value = localStorage.getItem(key);
                            const size = new Blob([value]).size;

                            return `
                                <div class="expandable" onclick="toggleExpand(this)">
                                    <span class="tree-icon">🔑</span>
                                    <span class="tree-name">${key}</span>
                                    <span class="tree-meta" style="display: inline; margin-left: 1rem;">${formatBytes(size)}</span>
                                </div>
                                <div class="nested">
                                    <div class="json-viewer">${syntaxHighlight(value)}</div>
                                </div>
                            `;
                        }).join('')}
                    </div>
                `}
            </div>
        `;

        updateDisplay('localStorage', html);
    },

    'storage.size': () => {
        let totalSize = 0;
        const keys = Object.keys(localStorage);
        const sizes = keys.map(key => {
            const value = localStorage.getItem(key);
            const size = new Blob([value]).size;
            totalSize += size;
            return { key, size };
        }).sort((a, b) => b.size - a.size);

        const html = `
            <div class="info-card">
                <div class="card-header">
                    <div class="card-title">📊 Storage Usage</div>
                    <div class="card-badge">${formatBytes(totalSize)}</div>
                </div>

                <div class="stats-grid">
                    <div class="stat-box">
                        <div class="stat-value">${keys.length}</div>
                        <div class="stat-label">Keys</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-value">${formatBytes(totalSize)}</div>
                        <div class="stat-label">Total Size</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-value">${formatBytes(totalSize / keys.length)}</div>
                        <div class="stat-label">Avg Size</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-value">${formatBytes(sizes[0]?.size || 0)}</div>
                        <div class="stat-label">Largest</div>
                    </div>
                </div>

                <div style="margin-top: 1rem;">
                    <div class="group-title">Top Items by Size</div>
                    ${sizes.slice(0, 10).map(item => `
                        <div class="tree-item">
                            <span class="tree-name">${item.key}</span>
                            <div class="tree-meta">${formatBytes(item.size)}</div>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;

        updateDisplay('Storage Usage', html);
    },

    'storage.inspect': () => {
        const data = {
            efforts: JSON.parse(localStorage.getItem('nova_work_efforts') || '[]'),
            signals: JSON.parse(localStorage.getItem('nova_signals') || '[]'),
            events: JSON.parse(localStorage.getItem('nova_events') || '[]'),
            botThoughts: JSON.parse(localStorage.getItem('bot_thoughts') || '[]'),
            botMemory: JSON.parse(localStorage.getItem('bot_internal_memory') || '{}')
        };

        const html = `
            <div class="info-card">
                <div class="card-header">
                    <div class="card-title">🔍 Deep Data Inspector</div>
                </div>

                ${Object.entries(data).map(([key, value]) => `
                    <div style="margin-bottom: 1.5rem;">
                        <div class="expandable" onclick="toggleExpand(this)">
                            <span class="card-title" style="font-size: 1rem;">${key}</span>
                            <span class="card-badge" style="margin-left: 1rem;">${Array.isArray(value) ? value.length + ' items' : Object.keys(value).length + ' keys'}</span>
                        </div>
                        <div class="nested">
                            <div class="json-viewer">${syntaxHighlight(JSON.stringify(value, null, 2))}</div>
                        </div>
                    </div>
                `).join('')}
            </div>
        `;

        updateDisplay('Data Inspector', html);
    },

    'bot.status': () => {
        const data = {
            efforts: JSON.parse(localStorage.getItem('nova_work_efforts') || '[]'),
            signals: JSON.parse(localStorage.getItem('nova_signals') || '[]'),
            events: JSON.parse(localStorage.getItem('nova_events') || '[]'),
            thoughts: JSON.parse(localStorage.getItem('bot_thoughts') || '[]'),
            actions: JSON.parse(localStorage.getItem('bot_actions') || '[]')
        };

        const html = `
            <div class="info-card">
                <div class="card-header">
                    <div class="card-title">🤖 Bot Status</div>
                </div>

                <table class="data-table">
                    <tr>
                        <td>Status</td>
                        <td><span style="color: #81c784;">● Online</span></td>
                    </tr>
                    <tr>
                        <td>Work Efforts</td>
                        <td>${data.efforts.length}</td>
                    </tr>
                    <tr>
                        <td>Pending Signals</td>
                        <td>${data.signals.filter(s => s.status === 'pending').length}</td>
                    </tr>
                    <tr>
                        <td>Total Events</td>
                        <td>${data.events.length}</td>
                    </tr>
                    <tr>
                        <td>Thoughts Recorded</td>
                        <td>${data.thoughts.length}</td>
                    </tr>
                    <tr>
                        <td>Actions Logged</td>
                        <td>${data.actions.length}</td>
                    </tr>
                    <tr>
                        <td>Last Activity</td>
                        <td>${data.events[0] ? new Date(data.events[0].timestamp).toLocaleString() : 'Never'}</td>
                    </tr>
                </table>
            </div>
        `;

        updateDisplay('Bot Status', html);
    },

    'bot.memory': () => {
        const internal = JSON.parse(localStorage.getItem('bot_internal_memory') || '{}');
        const external = JSON.parse(localStorage.getItem('bot_external_memory') || '{}');

        const html = `
            <div class="info-card">
                <div class="card-header">
                    <div class="card-title">🧠 Bot Memory</div>
                    <div class="card-badge">${Object.keys(internal).length + Object.keys(external).length} items</div>
                </div>

                <div style="margin-bottom: 1.5rem;">
                    <div class="group-title">Internal Memory (Permanent)</div>
                    ${Object.keys(internal).length === 0 ? `
                        <p style="color: #888;">Empty</p>
                    ` : `
                        <div class="json-viewer">${syntaxHighlight(JSON.stringify(internal, null, 2))}</div>
                    `}
                </div>

                <div>
                    <div class="group-title">External Memory (Modular)</div>
                    ${Object.keys(external).length === 0 ? `
                        <p style="color: #888;">Empty</p>
                    ` : `
                        <div class="json-viewer">${syntaxHighlight(JSON.stringify(external, null, 2))}</div>
                    `}
                </div>
            </div>
        `;

        updateDisplay('Bot Memory', html);
    },

    'bot.context': () => {
        const context = localStorage.getItem('bot_context') || '';
        const size = new Blob([context]).size;

        const html = `
            <div class="info-card">
                <div class="card-header">
                    <div class="card-title">📝 Current Context</div>
                    <div class="card-badge">${formatBytes(size)}</div>
                </div>

                ${context ? `
                    <div class="json-viewer" style="white-space: pre-wrap;">${escapeHtml(context)}</div>
                ` : `
                    <p style="color: #888; text-align: center; padding: 2rem;">No context file</p>
                `}
            </div>
        `;

        updateDisplay('Bot Context', html);
    },

    'bot.actions': () => {
        const actions = JSON.parse(localStorage.getItem('bot_actions') || '[]');

        const html = `
            <div class="info-card">
                <div class="card-header">
                    <div class="card-title">📜 Action History</div>
                    <div class="card-badge">${actions.length} actions</div>
                </div>

                ${actions.length === 0 ? `
                    <p style="color: #888; text-align: center; padding: 2rem;">No actions logged yet</p>
                ` : actions.slice(-20).reverse().map(action => `
                    <div class="log-entry">
                        <div class="log-timestamp">${new Date(action.timestamp).toLocaleString()}</div>
                        <span class="log-type api">${action.action_type}</span>
                        <div class="json-viewer" style="margin-top: 0.5rem;">${syntaxHighlight(JSON.stringify(action.details, null, 2))}</div>
                    </div>
                `).join('')}
            </div>
        `;

        updateDisplay('Action History', html);
    },

    'api.calls': () => {
        const html = `
            <div class="info-card">
                <div class="card-header">
                    <div class="card-title">📡 API Calls</div>
                    <div class="card-badge">${DebugTracker.apiCalls.length} calls</div>
                </div>

                ${DebugTracker.apiCalls.length === 0 ? `
                    <p style="color: #888; text-align: center; padding: 2rem;">No API calls tracked yet</p>
                ` : DebugTracker.apiCalls.slice(-20).reverse().map(call => `
                    <div class="log-entry">
                        <div class="log-timestamp">${new Date(call.timestamp).toLocaleTimeString()}</div>
                        <span class="log-type api">${call.method}</span>
                        <div class="path-display">${call.url}</div>
                        <div class="tree-meta">Status: ${call.status} • Duration: ${call.duration}ms</div>
                    </div>
                `).join('')}
            </div>
        `;

        updateDisplay('API Calls', html);
    },

    'api.stats': () => {
        const calls = DebugTracker.apiCalls;
        const totalDuration = calls.reduce((sum, c) => sum + c.duration, 0);
        const avgDuration = calls.length > 0 ? totalDuration / calls.length : 0;
        const successRate = calls.length > 0 ? (calls.filter(c => c.status === 200).length / calls.length) * 100 : 0;

        const html = `
            <div class="info-card">
                <div class="card-header">
                    <div class="card-title">📊 API Statistics</div>
                </div>

                <div class="stats-grid">
                    <div class="stat-box">
                        <div class="stat-value">${calls.length}</div>
                        <div class="stat-label">Total Calls</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-value">${avgDuration.toFixed(0)}ms</div>
                        <div class="stat-label">Avg Duration</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-value">${successRate.toFixed(1)}%</div>
                        <div class="stat-label">Success Rate</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-value">${Math.min(...calls.map(c => c.duration))}ms</div>
                        <div class="stat-label">Fastest</div>
                    </div>
                </div>
            </div>
        `;

        updateDisplay('API Statistics', html);
    },

    'help': () => {
        const html = `
            <div class="info-card">
                <div class="card-header">
                    <div class="card-title">📖 Command Reference</div>
                </div>

                <div class="help-text">
                    <h3 style="margin-bottom: 1rem;">Available Commands</h3>

                    <div style="margin-bottom: 1.5rem;">
                        <div class="group-title">File System</div>
                        <p><code>fs.list</code> - Show all file operations</p>
                        <p><code>fs.reads</code> - Show only read operations</p>
                        <p><code>fs.writes</code> - Show only write operations</p>
                        <p><code>fs.paths</code> - List all file paths accessed</p>
                    </div>

                    <div style="margin-bottom: 1.5rem;">
                        <div class="group-title">Storage</div>
                        <p><code>storage.list</code> - List all localStorage keys</p>
                        <p><code>storage.size</code> - Show storage usage statistics</p>
                        <p><code>storage.inspect</code> - Deep dive into stored data</p>
                    </div>

                    <div style="margin-bottom: 1.5rem;">
                        <div class="group-title">Bot State</div>
                        <p><code>bot.status</code> - Show current bot status</p>
                        <p><code>bot.memory</code> - View memory contents</p>
                        <p><code>bot.context</code> - Show context file</p>
                        <p><code>bot.actions</code> - View action history</p>
                    </div>

                    <div style="margin-bottom: 1.5rem;">
                        <div class="group-title">API</div>
                        <p><code>api.calls</code> - Show API call log</p>
                        <p><code>api.stats</code> - Show API statistics</p>
                    </div>

                    <div>
                        <div class="group-title">Utilities</div>
                        <p><code>help</code> - Show this help</p>
                        <p><code>clear</code> - Clear the display</p>
                        <p><code>export</code> - Export all debug data</p>
                    </div>
                </div>
            </div>
        `;

        updateDisplay('Help', html);
    },

    'clear': () => {
        updateDisplay('Bot Inspector', `
            <div class="info-card">
                <div class="card-header">
                    <div class="card-title">👋 Display Cleared</div>
                </div>
                <p style="color: #888; text-align: center; padding: 2rem;">
                    Run a command to see information
                </p>
            </div>
        `);
    },

    'export': () => {
        const debugData = {
            timestamp: new Date().toISOString(),
            fileOperations: DebugTracker.fileOperations,
            storageOperations: DebugTracker.storageOperations,
            apiCalls: DebugTracker.apiCalls,
            localStorage: Object.fromEntries(Object.entries(localStorage)),
            botState: {
                efforts: JSON.parse(localStorage.getItem('nova_work_efforts') || '[]'),
                signals: JSON.parse(localStorage.getItem('nova_signals') || '[]'),
                events: JSON.parse(localStorage.getItem('nova_events') || '[]'),
                thoughts: JSON.parse(localStorage.getItem('bot_thoughts') || '[]')
            }
        };

        const blob = new Blob([JSON.stringify(debugData, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `bot-debug-${Date.now()}.json`;
        a.click();
        URL.revokeObjectURL(url);

        updateDisplay('Export', `
            <div class="info-card">
                <div class="card-header">
                    <div class="card-title">✅ Export Complete</div>
                </div>
                <p style="text-align: center; padding: 2rem;">
                    Debug data exported successfully!
                </p>
            </div>
        `);
    }
};

// ============================================================================
// UI FUNCTIONS
// ============================================================================

function runCommand(cmd) {
    if (!cmd) return;

    cmd = cmd.trim().toLowerCase();

    const handler = Commands[cmd];
    if (handler) {
        handler();
    } else {
        updateDisplay('Error', `
            <div class="info-card">
                <div class="card-header">
                    <div class="card-title">❌ Unknown Command</div>
                </div>
                <p style="text-align: center; padding: 2rem; color: #f44336;">
                    Command "${cmd}" not found. Type <code>help</code> for available commands.
                </p>
            </div>
        `);
    }

    document.getElementById('command-input').value = '';
}

function updateDisplay(title, html) {
    document.getElementById('breadcrumb').textContent = `Bot Inspector > ${title}`;
    document.getElementById('inspector-content').innerHTML = html;
}

function toggleExpand(element) {
    element.classList.toggle('expanded');
    const nested = element.nextElementSibling;
    if (nested && nested.classList.contains('nested')) {
        nested.classList.toggle('show');
    }
}

function refreshData() {
    const current = document.getElementById('breadcrumb').textContent.split(' > ')[1];
    if (current && Commands[current.toLowerCase().replace(' ', '.')]) {
        Commands[current.toLowerCase().replace(' ', '.')]();
    }
}

function clearData() {
    if (confirm('⚠️ Clear all localStorage data? This cannot be undone.')) {
        localStorage.clear();
        alert('All data cleared!');
        location.reload();
    }
}

// ============================================================================
// UTILITY FUNCTIONS
// ============================================================================

function formatBytes(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
}

function syntaxHighlight(json) {
    if (typeof json !== 'string') {
        json = JSON.stringify(json, null, 2);
    }

    json = json.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

    return json.replace(/("(\\u[a-zA-Z0-9]{4}|\\[^u]|[^\\"])*"(\s*:)?|\b(true|false|null)\b|-?\d+(?:\.\d*)?(?:[eE][+\-]?\d+)?)/g, (match) => {
        let cls = 'json-number';
        if (/^"/.test(match)) {
            if (/:$/.test(match)) {
                cls = 'json-key';
            } else {
                cls = 'json-string';
            }
        } else if (/true|false/.test(match)) {
            cls = 'json-boolean';
        } else if (/null/.test(match)) {
            cls = 'json-null';
        }
        return '<span class="' + cls + '">' + match + '</span>';
    });
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ============================================================================
// INITIALIZATION
// ============================================================================

document.addEventListener('DOMContentLoaded', () => {
    // Auto-run help command
    Commands['help']();

    // Monitor localStorage changes
    window.addEventListener('storage', (e) => {
        DebugTracker.trackStorageAccess(
            e.newValue ? 'write' : 'delete',
            e.key,
            e.newValue
        );
    });
});

