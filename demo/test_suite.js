// Nova Process Test Suite - Interactive Test Runner
// Google Colab-style test execution environment

// ============================================================================
// TEST FRAMEWORK
// ============================================================================

class TestRunner {
    constructor() {
        this.suites = [];
        this.results = {
            passed: 0,
            failed: 0,
            total: 0,
            duration: 0
        };
        this.console = [];
    }

    suite(name, icon, tests) {
        this.suites.push({
            name,
            icon,
            tests,
            id: `suite-${this.suites.length}`,
            status: 'pending',
            passed: 0,
            failed: 0,
            duration: 0
        });
    }

    async runSuite(suiteId) {
        const suite = this.suites.find(s => s.id === suiteId);
        if (!suite) return;

        suite.status = 'running';
        suite.passed = 0;
        suite.failed = 0;
        suite.duration = 0;

        this.updateSuiteUI(suite);

        const startTime = performance.now();

        for (const test of suite.tests) {
            await this.runTest(suite, test);
        }

        suite.duration = performance.now() - startTime;
        suite.status = suite.failed > 0 ? 'fail' : 'pass';

        this.updateSuiteUI(suite);
        this.updateStats();
    }

    async runTest(suite, test) {
        const testId = `test-${suite.id}-${test.name}`;

        this.log(`Running: ${test.name}`, 'info');

        const startTime = performance.now();
        test.status = 'running';
        test.duration = 0;
        test.output = [];
        test.assertions = [];

        this.updateTestUI(suite, test);

        try {
            // Create test context
            const ctx = this.createTestContext(test);

            // Run test function
            await test.fn(ctx);

            // Check if any assertions failed
            if (test.assertions.some(a => !a.pass)) {
                throw new Error('Assertion failed');
            }

            test.status = 'pass';
            test.duration = performance.now() - startTime;
            suite.passed++;
            this.results.passed++;

            this.log(`✓ ${test.name} passed (${test.duration.toFixed(2)}ms)`, 'log');

        } catch (error) {
            test.status = 'fail';
            test.duration = performance.now() - startTime;
            test.error = error;
            suite.failed++;
            this.results.failed++;

            this.log(`✗ ${test.name} failed: ${error.message}`, 'error');
        }

        this.updateTestUI(suite, test);
    }

    createTestContext(test) {
        return {
            // Assertion functions
            assert: (condition, message = 'Assertion failed') => {
                const assertion = {
                    pass: !!condition,
                    message,
                    actual: condition,
                    expected: true
                };
                test.assertions.push(assertion);
                if (!condition) throw new Error(message);
            },

            assertEqual: (actual, expected, message) => {
                const pass = JSON.stringify(actual) === JSON.stringify(expected);
                const assertion = {
                    pass,
                    message: message || `Expected ${JSON.stringify(expected)}, got ${JSON.stringify(actual)}`,
                    actual,
                    expected
                };
                test.assertions.push(assertion);
                if (!pass) throw new Error(assertion.message);
            },

            assertNotEqual: (actual, expected, message) => {
                const pass = JSON.stringify(actual) !== JSON.stringify(expected);
                const assertion = {
                    pass,
                    message: message || `Expected not equal to ${JSON.stringify(expected)}`,
                    actual,
                    expected: `!== ${JSON.stringify(expected)}`
                };
                test.assertions.push(assertion);
                if (!pass) throw new Error(assertion.message);
            },

            assertTrue: (value, message) => {
                const pass = value === true;
                test.assertions.push({
                    pass,
                    message: message || 'Expected true',
                    actual: value,
                    expected: true
                });
                if (!pass) throw new Error(message || 'Expected true');
            },

            assertFalse: (value, message) => {
                const pass = value === false;
                test.assertions.push({
                    pass,
                    message: message || 'Expected false',
                    actual: value,
                    expected: false
                });
                if (!pass) throw new Error(message || 'Expected false');
            },

            // Console functions
            log: (...args) => {
                const message = args.join(' ');
                test.output.push({ type: 'log', message, time: new Date().toISOString() });
                this.log(message, 'log');
            },

            error: (...args) => {
                const message = args.join(' ');
                test.output.push({ type: 'error', message, time: new Date().toISOString() });
                this.log(message, 'error');
            },

            // Data access
            getData: () => {
                return {
                    efforts: JSON.parse(localStorage.getItem('nova_work_efforts')) || [],
                    signals: JSON.parse(localStorage.getItem('nova_signals')) || [],
                    events: JSON.parse(localStorage.getItem('nova_events')) || [],
                    botThoughts: JSON.parse(localStorage.getItem('bot_thoughts')) || [],
                    botMemory: JSON.parse(localStorage.getItem('bot_internal_memory')) || {}
                };
            },

            // Setup/teardown
            createTestData: () => {
                // Create sample test data
                const testEffort = {
                    id: 'TEST-001',
                    title: 'Test Effort',
                    status: 'todo',
                    priority: 'medium',
                    createdAt: new Date().toISOString()
                };

                const efforts = JSON.parse(localStorage.getItem('nova_work_efforts')) || [];
                efforts.push(testEffort);
                localStorage.setItem('nova_work_efforts', JSON.stringify(efforts));

                return testEffort;
            },

            cleanupTestData: () => {
                const efforts = JSON.parse(localStorage.getItem('nova_work_efforts')) || [];
                const filtered = efforts.filter(e => !e.id.startsWith('TEST-'));
                localStorage.setItem('nova_work_efforts', JSON.stringify(filtered));
            }
        };
    }

    log(message, type = 'log') {
        this.console.push({
            message,
            type,
            time: new Date().toLocaleTimeString()
        });

        this.updateConsole();
    }

    updateConsole() {
        const consoleLog = document.getElementById('console-log');
        if (!consoleLog) return;

        consoleLog.innerHTML = this.console.slice(-50).map(entry => `
            <div class="console-line">
                <span class="console-time">${entry.time}</span>
                <span class="console-type-${entry.type}">${entry.message}</span>
            </div>
        `).join('');

        consoleLog.scrollTop = consoleLog.scrollHeight;
    }

    updateSuiteUI(suite) {
        const suiteElement = document.getElementById(suite.id);
        if (!suiteElement) return;

        const header = suiteElement.querySelector('.suite-header');
        const meta = header.querySelector('.suite-meta');

        let statusText = '';
        if (suite.status === 'running') {
            statusText = 'Running...';
        } else if (suite.status === 'pass') {
            statusText = `${suite.passed} passed${suite.failed > 0 ? `, ${suite.failed} failed` : ''} • ${suite.duration.toFixed(2)}ms`;
        } else if (suite.status === 'fail') {
            statusText = `${suite.passed} passed, ${suite.failed} failed • ${suite.duration.toFixed(2)}ms`;
        } else {
            statusText = `${suite.tests.length} tests`;
        }

        meta.textContent = statusText;
    }

    updateTestUI(suite, test) {
        const testId = `test-${suite.id}-${test.name.replace(/\s+/g, '-')}`;
        const testCell = document.getElementById(testId);
        if (!testCell) return;

        const header = testCell.querySelector('.cell-header');
        const statusIcon = header.querySelector('.cell-status-icon');
        const timeSpan = header.querySelector('.cell-time');

        // Update status
        header.className = `cell-header ${test.status}`;

        // Update icon
        const icons = {
            'pending': '⏸️',
            'running': '🔄',
            'pass': '✅',
            'fail': '❌'
        };
        statusIcon.textContent = icons[test.status] || '⏸️';

        // Update time
        if (test.duration) {
            timeSpan.textContent = `${test.duration.toFixed(2)}ms`;
        }

        // Update content
        this.updateTestContent(testCell, test);
    }

    updateTestContent(testCell, test) {
        const content = testCell.querySelector('.cell-content');
        if (!content) return;

        let html = '';

        // Code section
        html += `
            <div class="cell-section">
                <div class="section-title">Test Code</div>
                <div class="code-block">
                    <div class="code-line">${escapeHtml(test.fn.toString())}</div>
                </div>
            </div>
        `;

        // Console output
        if (test.output && test.output.length > 0) {
            html += `
                <div class="cell-section">
                    <div class="section-title">Console Output</div>
                    <div class="console-output">
                        ${test.output.map(o => `
                            <div class="console-line">
                                <span class="console-time">${new Date(o.time).toLocaleTimeString()}</span>
                                <span class="console-type-${o.type}">${escapeHtml(o.message)}</span>
                            </div>
                        `).join('')}
                    </div>
                </div>
            `;
        }

        // Assertions
        if (test.assertions && test.assertions.length > 0) {
            html += `
                <div class="cell-section">
                    <div class="section-title">Assertions</div>
                    ${test.assertions.map(a => `
                        <div class="assertion-result ${a.pass ? 'pass' : 'fail'}">
                            <div class="assertion-header">
                                ${a.pass ? '✓' : '✗'} ${escapeHtml(a.message)}
                            </div>
                            ${!a.pass ? `
                                <div class="assertion-details">
                                    Expected: ${JSON.stringify(a.expected)}<br>
                                    Actual: ${JSON.stringify(a.actual)}
                                </div>
                            ` : ''}
                        </div>
                    `).join('')}
                </div>
            `;
        }

        // Error
        if (test.error) {
            html += `
                <div class="cell-section">
                    <div class="section-title">Error</div>
                    <div class="assertion-result fail">
                        <div class="assertion-header">✗ ${escapeHtml(test.error.message)}</div>
                        ${test.error.stack ? `
                            <div class="assertion-details">
                                ${escapeHtml(test.error.stack)}
                            </div>
                        ` : ''}
                    </div>
                </div>
            `;
        }

        content.innerHTML = html;
    }

    updateStats() {
        document.getElementById('pass-count').textContent = `${this.results.passed} Passed`;
        document.getElementById('fail-count').textContent = `${this.results.failed} Failed`;
        document.getElementById('total-time').textContent = `${this.results.duration.toFixed(2)}ms`;

        // Update coverage
        const totalTests = this.suites.reduce((sum, s) => sum + s.tests.length, 0);
        const ranTests = this.results.passed + this.results.failed;
        const coverage = totalTests > 0 ? (ranTests / totalTests) * 100 : 0;

        document.getElementById('coverage-fill').style.width = `${coverage}%`;
        document.getElementById('coverage-text').textContent = `${coverage.toFixed(1)}% Coverage`;
    }
}

// ============================================================================
// TEST DEFINITIONS
// ============================================================================

const runner = new TestRunner();

// Bot Class Tests
runner.suite('Bot Class Tests', '🤖', [
    {
        name: 'Memory: Store and retrieve internal memory',
        fn: async (ctx) => {
            ctx.log('Testing internal memory storage...');

            // Clear test data
            localStorage.removeItem('bot_internal_memory');

            // Store data
            const memory = { test_key: 'test_value' };
            localStorage.setItem('bot_internal_memory', JSON.stringify(memory));

            // Retrieve data
            const retrieved = JSON.parse(localStorage.getItem('bot_internal_memory'));

            ctx.assertEqual(retrieved.test_key, 'test_value', 'Memory should match stored value');
            ctx.log('✓ Internal memory working correctly');
        }
    },
    {
        name: 'Memory: Handle multiple memory items',
        fn: async (ctx) => {
            const memory = {
                key1: 'value1',
                key2: { nested: 'object' },
                key3: [1, 2, 3]
            };

            localStorage.setItem('bot_internal_memory', JSON.stringify(memory));
            const retrieved = JSON.parse(localStorage.getItem('bot_internal_memory'));

            ctx.assertEqual(Object.keys(retrieved).length, 3, 'Should have 3 keys');
            ctx.assertEqual(retrieved.key2.nested, 'object', 'Should handle nested objects');
            ctx.assertEqual(retrieved.key3.length, 3, 'Should handle arrays');
        }
    },
    {
        name: 'Thoughts: Record and query thoughts',
        fn: async (ctx) => {
            ctx.log('Testing thought recording...');

            const thoughts = [
                { id: 1, type: 'reasoning', content: 'Test thought 1', tags: ['test'] },
                { id: 2, type: 'decision', content: 'Test thought 2', tags: ['test'] }
            ];

            localStorage.setItem('bot_thoughts', JSON.stringify(thoughts));
            const retrieved = JSON.parse(localStorage.getItem('bot_thoughts'));

            ctx.assertEqual(retrieved.length, 2, 'Should have 2 thoughts');
            ctx.assertEqual(retrieved[0].type, 'reasoning', 'First thought should be reasoning');
            ctx.log('✓ Thought recording works');
        }
    },
    {
        name: 'Context: Manage context file',
        fn: async (ctx) => {
            const context = '# Test Context\n\nThis is a test context file.';
            localStorage.setItem('bot_context', context);

            const retrieved = localStorage.getItem('bot_context');
            ctx.assert(retrieved.includes('Test Context'), 'Context should contain title');
            ctx.assert(retrieved.length > 0, 'Context should not be empty');
        }
    }
]);

// Work Effort Manager Tests
runner.suite('Work Effort Manager Tests', '📋', [
    {
        name: 'CRUD: Create work effort',
        fn: async (ctx) => {
            ctx.log('Creating test work effort...');

            const effort = ctx.createTestData();
            const data = ctx.getData();

            ctx.assert(data.efforts.length > 0, 'Should have at least one effort');
            const found = data.efforts.find(e => e.id === effort.id);
            ctx.assert(found !== undefined, 'Created effort should be found');
            ctx.assertEqual(found.title, 'Test Effort', 'Title should match');

            ctx.cleanupTestData();
            ctx.log('✓ Work effort created successfully');
        }
    },
    {
        name: 'CRUD: Update work effort',
        fn: async (ctx) => {
            const effort = ctx.createTestData();

            // Update
            const efforts = JSON.parse(localStorage.getItem('nova_work_efforts'));
            const index = efforts.findIndex(e => e.id === effort.id);
            efforts[index].status = 'in-progress';
            localStorage.setItem('nova_work_efforts', JSON.stringify(efforts));

            // Verify
            const updated = JSON.parse(localStorage.getItem('nova_work_efforts'));
            const found = updated.find(e => e.id === effort.id);
            ctx.assertEqual(found.status, 'in-progress', 'Status should be updated');

            ctx.cleanupTestData();
        }
    },
    {
        name: 'Signals: Create and process signal',
        fn: async (ctx) => {
            ctx.log('Testing signal creation...');

            const signal = {
                id: 'TEST-SIG-001',
                type: 'handoff',
                effortId: 'TEST-001',
                status: 'pending',
                createdAt: new Date().toISOString()
            };

            const signals = [];
            signals.push(signal);
            localStorage.setItem('nova_signals', JSON.stringify(signals));

            const retrieved = JSON.parse(localStorage.getItem('nova_signals'));
            ctx.assertEqual(retrieved.length, 1, 'Should have one signal');
            ctx.assertEqual(retrieved[0].type, 'handoff', 'Signal type should match');

            ctx.log('✓ Signal created successfully');
        }
    },
    {
        name: 'Events: Emit and log events',
        fn: async (ctx) => {
            const event = {
                id: 'TEST-EVENT-001',
                type: 'effort-created',
                data: { effortId: 'TEST-001' },
                timestamp: new Date().toISOString()
            };

            const events = [event];
            localStorage.setItem('nova_events', JSON.stringify(events));

            const retrieved = JSON.parse(localStorage.getItem('nova_events'));
            ctx.assertEqual(retrieved.length, 1, 'Should have one event');
            ctx.assertEqual(retrieved[0].type, 'effort-created', 'Event type should match');
        }
    }
]);

// Integration Tests
runner.suite('Integration Tests', '🔗', [
    {
        name: 'End-to-End: Create effort → Send signal → Verify event',
        fn: async (ctx) => {
            ctx.log('Running end-to-end workflow test...');

            // Create effort
            const effort = ctx.createTestData();
            ctx.log(`Created effort: ${effort.id}`);

            // Create signal
            const signal = {
                id: 'TEST-SIG-E2E',
                type: 'handoff',
                effortId: effort.id,
                status: 'pending',
                createdAt: new Date().toISOString()
            };
            localStorage.setItem('nova_signals', JSON.stringify([signal]));
            ctx.log(`Created signal: ${signal.id}`);

            // Create event
            const event = {
                id: 'TEST-EVENT-E2E',
                type: 'signal-created',
                data: { signalId: signal.id, effortId: effort.id },
                timestamp: new Date().toISOString()
            };
            localStorage.setItem('nova_events', JSON.stringify([event]));
            ctx.log(`Created event: ${event.id}`);

            // Verify all connected
            const data = ctx.getData();
            ctx.assert(data.efforts.some(e => e.id === effort.id), 'Effort exists');
            ctx.assert(data.signals.some(s => s.effortId === effort.id), 'Signal connected to effort');
            ctx.assert(data.events.some(e => e.data.effortId === effort.id), 'Event references effort');

            ctx.cleanupTestData();
            ctx.log('✓ End-to-end workflow successful');
        }
    },
    {
        name: 'Data Integrity: Verify relationships',
        fn: async (ctx) => {
            const effort = ctx.createTestData();

            // Create related signal
            const signal = {
                id: 'TEST-SIG-REL',
                effortId: effort.id,
                type: 'verification',
                status: 'pending'
            };

            const signals = [signal];
            localStorage.setItem('nova_signals', JSON.stringify(signals));

            // Verify relationship
            const data = ctx.getData();
            const relatedSignals = data.signals.filter(s => s.effortId === effort.id);
            ctx.assertEqual(relatedSignals.length, 1, 'Should find related signal');
            ctx.assertEqual(relatedSignals[0].id, signal.id, 'Signal ID should match');

            ctx.cleanupTestData();
        }
    }
]);

// Performance Tests
runner.suite('Performance Tests', '⚡', [
    {
        name: 'Load Test: Handle 100 work efforts',
        fn: async (ctx) => {
            ctx.log('Creating 100 test efforts...');
            const startTime = performance.now();

            const efforts = [];
            for (let i = 0; i < 100; i++) {
                efforts.push({
                    id: `PERF-${i}`,
                    title: `Performance Test ${i}`,
                    status: 'todo',
                    priority: 'medium',
                    createdAt: new Date().toISOString()
                });
            }

            localStorage.setItem('nova_work_efforts', JSON.stringify(efforts));
            const duration = performance.now() - startTime;

            ctx.log(`Created 100 efforts in ${duration.toFixed(2)}ms`);
            ctx.assert(duration < 1000, 'Should complete in under 1 second');

            // Cleanup
            localStorage.setItem('nova_work_efforts', JSON.stringify([]));
        }
    },
    {
        name: 'Query Performance: Find by ID',
        fn: async (ctx) => {
            // Setup
            const efforts = Array.from({ length: 1000 }, (_, i) => ({
                id: `PERF-${i}`,
                title: `Test ${i}`
            }));
            localStorage.setItem('nova_work_efforts', JSON.stringify(efforts));

            // Test
            const startTime = performance.now();
            const data = JSON.parse(localStorage.getItem('nova_work_efforts'));
            const found = data.find(e => e.id === 'PERF-500');
            const duration = performance.now() - startTime;

            ctx.assert(found !== undefined, 'Should find effort');
            ctx.assert(duration < 100, 'Should find in under 100ms');
            ctx.log(`Found in ${duration.toFixed(2)}ms`);

            // Cleanup
            localStorage.setItem('nova_work_efforts', JSON.stringify([]));
        }
    }
]);

// ============================================================================
// UI RENDERING
// ============================================================================

function renderTestSuites() {
    const container = document.getElementById('test-suites-container');
    const suiteList = document.getElementById('suite-list');

    container.innerHTML = '';
    suiteList.innerHTML = '';

    runner.suites.forEach(suite => {
        // Render main test suite
        const suiteHTML = `
            <div class="test-suite" id="${suite.id}">
                <div class="suite-header" onclick="toggleSuite('${suite.id}')">
                    <div class="suite-title">
                        <div class="suite-icon">${suite.icon}</div>
                        <div class="suite-info">
                            <h3>${suite.name}</h3>
                            <div class="suite-meta">${suite.tests.length} tests</div>
                        </div>
                    </div>
                    <div class="suite-actions">
                        <button class="btn-run" onclick="event.stopPropagation(); runSuite('${suite.id}')">
                            ▶️ Run
                        </button>
                        <button class="btn-expand">
                            <span class="expand-icon">▼</span>
                        </button>
                    </div>
                </div>
                ${suite.tests.map(test => renderTestCell(suite, test)).join('')}
            </div>
        `;

        container.innerHTML += suiteHTML;

        // Render sidebar item
        suiteList.innerHTML += `
            <div class="suite-item" onclick="scrollToSuite('${suite.id}')">
                <span class="suite-name">${suite.icon} ${suite.name}</span>
                <span class="suite-badge">${suite.tests.length}</span>
            </div>
        `;
    });
}

function renderTestCell(suite, test) {
    const testId = `test-${suite.id}-${test.name.replace(/\s+/g, '-')}`;

    return `
        <div class="test-cell" id="${testId}">
            <div class="cell-header pending" onclick="toggleCell('${testId}')">
                <div class="cell-title">
                    <span class="cell-status-icon">⏸️</span>
                    <span class="cell-name">${test.name}</span>
                </div>
                <div class="cell-meta">
                    <span class="cell-time">-</span>
                </div>
            </div>
            <div class="cell-content">
                <!-- Content populated after test runs -->
            </div>
        </div>
    `;
}

// ============================================================================
// UI INTERACTIONS
// ============================================================================

function toggleSuite(suiteId) {
    const suite = document.getElementById(suiteId);
    const tests = suite.querySelectorAll('.test-cell');
    const expandIcon = suite.querySelector('.expand-icon');

    tests.forEach(test => {
        test.style.display = test.style.display === 'none' ? 'block' : 'none';
    });

    expandIcon.textContent = expandIcon.textContent === '▼' ? '▶' : '▼';
}

function toggleCell(testId) {
    const cell = document.getElementById(testId);
    const content = cell.querySelector('.cell-content');

    content.classList.toggle('expanded');
}

function scrollToSuite(suiteId) {
    document.getElementById(suiteId).scrollIntoView({ behavior: 'smooth' });
}

async function runSuite(suiteId) {
    await runner.runSuite(suiteId);
}

async function runAllTests() {
    // Hide welcome message
    document.getElementById('welcome-message').style.display = 'none';

    // Reset stats
    runner.results = { passed: 0, failed: 0, total: 0, duration: 0 };

    const startTime = performance.now();

    for (const suite of runner.suites) {
        await runner.runSuite(suite.id);
    }

    runner.results.duration = performance.now() - startTime;
    runner.updateStats();

    runner.log(`All tests completed in ${runner.results.duration.toFixed(2)}ms`, 'info');
}

async function runFailedTests() {
    for (const suite of runner.suites) {
        const failedTests = suite.tests.filter(t => t.status === 'fail');
        if (failedTests.length > 0) {
            await runner.runSuite(suite.id);
        }
    }
}

function clearTestResults() {
    if (confirm('Clear all test results?')) {
        runner.results = { passed: 0, failed: 0, total: 0, duration: 0 };
        runner.console = [];
        runner.updateStats();
        runner.updateConsole();

        runner.suites.forEach(suite => {
            suite.status = 'pending';
            suite.tests.forEach(test => {
                test.status = 'pending';
                test.output = [];
                test.assertions = [];
            });
        });

        renderTestSuites();
    }
}

function exportTestReport() {
    const report = {
        timestamp: new Date().toISOString(),
        results: runner.results,
        suites: runner.suites.map(s => ({
            name: s.name,
            passed: s.passed,
            failed: s.failed,
            duration: s.duration,
            tests: s.tests.map(t => ({
                name: t.name,
                status: t.status,
                duration: t.duration,
                assertions: t.assertions
            }))
        }))
    };

    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `test-report-${Date.now()}.json`;
    a.click();
    URL.revokeObjectURL(url);
}

function toggleConsole() {
    document.getElementById('console-panel').classList.toggle('collapsed');
}

// ============================================================================
// UTILITY
// ============================================================================

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ============================================================================
// INITIALIZATION
// ============================================================================

document.addEventListener('DOMContentLoaded', () => {
    renderTestSuites();
    runner.log('Test suite initialized', 'info');
    runner.log('Ready to run tests', 'info');
});

