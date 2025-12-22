# Nova Process - Interactive Test Suite

**Google Colab-style test execution environment** with expandable cells, real-time results, and comprehensive coverage reporting.

## 🎯 Overview

An interactive testing environment that feels like Google Colab - run tests individually or as suites, see results in real-time, expand cells to view details, and export comprehensive reports.

## ✨ Features

### 🧪 Test Execution
- **Individual Test Runs**: Click play button on any test
- **Suite Runs**: Execute entire test suites
- **Run All**: Execute all tests sequentially
- **Re-run Failed**: Quickly re-run only failed tests

### 📊 Visual Feedback
- **Color-Coded Status**: Green (pass), Red (fail), Blue (running), Yellow (pending)
- **Expandable Cells**: Click to see code, console output, assertions
- **Progress Indicators**: Real-time execution progress
- **Performance Metrics**: Execution time per test

### 🔍 Test Details
- **Source Code Display**: See exactly what's being tested
- **Console Output**: View all log statements with timestamps
- **Assertion Results**: Pass/fail with expected vs actual values
- **Error Stack Traces**: Full debugging information

### 📈 Coverage & Stats
- **Coverage Dashboard**: Visual coverage percentage
- **Pass/Fail Counts**: Real-time statistics
- **Suite Summaries**: Quick status overview
- **Performance Tracking**: Total execution time

### 📥 Export & Reporting
- **JSON Export**: Complete test report with all details
- **Console Log**: Full execution history
- **Shareable Reports**: Send to team or CI/CD

## 🚀 Getting Started

### Launch

```bash
# Option 1: Direct open
open demo/test_suite.html

# Option 2: Local server
cd demo && python3 -m http.server 8000
# Visit: http://localhost:8000/test_suite.html
```

### First Run

1. **Click "▶️ Run All Tests"** to execute entire suite
2. **Watch tests run** with real-time status updates
3. **Click any test cell** to expand and see details
4. **Review results** in sidebar statistics

## 📋 Test Categories

### 🤖 Bot Class Tests (4 tests)
- Memory storage and retrieval (internal/external)
- Thought journal recording and querying
- Context file management
- Action logging

### 📋 Work Effort Manager Tests (4 tests)
- CRUD operations (Create, Read, Update, Delete)
- Signal creation and processing
- Event emission and logging
- Data persistence

### 🔗 Integration Tests (2 tests)
- End-to-end workflows
- Data integrity and relationships
- Cross-system communication

### ⚡ Performance Tests (2 tests)
- Load testing with 100+ items
- Query performance benchmarks
- Execution time validation

**Total: 12 comprehensive tests**

## 🎨 UI Guide

### Test Cell Structure

```
┌─────────────────────────────────────────┐
│ ✅ Test Name                 │ 45.2ms   │ ← Header (click to expand)
├─────────────────────────────────────────┤
│ Test Code                               │ ← Source code
│   function test() { ... }               │
├─────────────────────────────────────────┤
│ Console Output                          │ ← Logs & messages
│   12:30:45 Testing feature X...         │
├─────────────────────────────────────────┤
│ Assertions                              │ ← Pass/fail details
│   ✓ Should equal expected value         │
│   ✓ Should not be null                  │
├─────────────────────────────────────────┤
│ Result: PASS                            │ ← Final verdict
└─────────────────────────────────────────┘
```

### Status Icons
- ⏸️ **Pending**: Not yet run
- 🔄 **Running**: Currently executing
- ✅ **Pass**: Test succeeded
- ❌ **Fail**: Test failed

### Color Scheme
- **Green**: Passed tests and assertions
- **Red**: Failed tests and errors
- **Blue**: Running/active state
- **Yellow**: Pending/warning state

## 🔧 Writing Tests

### Basic Test Structure

```javascript
runner.suite('Suite Name', '🎯', [
    {
        name: 'Test Name',
        fn: async (ctx) => {
            // Setup
            ctx.log('Starting test...');

            // Execute
            const result = someFunction();

            // Assert
            ctx.assertEqual(result, expected, 'Should match expected');

            // Cleanup
            ctx.cleanupTestData();
        }
    }
]);
```

### Available Assertions

```javascript
// Basic assertions
ctx.assert(condition, 'message')
ctx.assertTrue(value, 'message')
ctx.assertFalse(value, 'message')

// Equality
ctx.assertEqual(actual, expected, 'message')
ctx.assertNotEqual(actual, expected, 'message')

// Console
ctx.log('info message')
ctx.error('error message')

// Data access
const data = ctx.getData()  // Get all stored data

// Test helpers
const testItem = ctx.createTestData()  // Create test data
ctx.cleanupTestData()  // Remove test data
```

### Example Test

```javascript
{
    name: 'CRUD: Create work effort',
    fn: async (ctx) => {
        ctx.log('Creating test work effort...');

        // Create test data
        const effort = ctx.createTestData();

        // Verify it exists
        const data = ctx.getData();
        const found = data.efforts.find(e => e.id === effort.id);

        // Assertions
        ctx.assert(found !== undefined, 'Effort should exist');
        ctx.assertEqual(found.title, 'Test Effort');

        // Cleanup
        ctx.cleanupTestData();

        ctx.log('✓ Test completed');
    }
}
```

## 📊 Coverage Reporting

### What's Covered

| Module | Tests | Coverage |
|--------|-------|----------|
| Bot Memory | 2 | 100% |
| Bot Thoughts | 1 | 100% |
| Bot Context | 1 | 100% |
| Work Efforts | 2 | 100% |
| Signals | 1 | 100% |
| Events | 1 | 100% |
| Integration | 2 | 100% |
| Performance | 2 | 100% |

### Coverage Calculation

```
Coverage % = (Tests Run / Total Tests) × 100
```

The coverage bar updates in real-time as tests execute.

## 🎯 Use Cases

### Development
- **TDD**: Write tests first, then implement
- **Debugging**: Isolate and test specific functionality
- **Refactoring**: Ensure changes don't break existing code

### CI/CD
- **Automated Testing**: Run from command line
- **Export Reports**: JSON format for CI systems
- **Performance Gates**: Fail if tests take too long

### Documentation
- **Living Examples**: Tests show how code should work
- **API Documentation**: Tests demonstrate usage
- **Edge Cases**: Tests document expected behavior

### Team Collaboration
- **Shared Understanding**: Tests define requirements
- **Code Review**: Tests validate changes
- **Onboarding**: New team members see examples

## 🔍 Debugging Failed Tests

### 1. Expand the Test Cell
Click the failed test to see full details

### 2. Check Console Output
Look for log messages showing execution flow

### 3. Review Assertions
See exactly what was expected vs actual

### 4. Check Stack Trace
Find the exact line where it failed

### 5. Fix and Re-run
Click the test's run button to verify fix

## ⚡ Performance Guidelines

### Test Speed Targets
- **Unit Tests**: < 50ms per test
- **Integration Tests**: < 200ms per test
- **Load Tests**: < 1000ms per test

### Optimization Tips
1. Use `ctx.createTestData()` sparingly
2. Clean up after each test
3. Avoid unnecessary localStorage operations
4. Mock external dependencies
5. Use setup/teardown efficiently

## 📥 Export Format

### JSON Report Structure

```json
{
  "timestamp": "2025-11-06T...",
  "results": {
    "passed": 10,
    "failed": 2,
    "total": 12,
    "duration": 523.45
  },
  "suites": [
    {
      "name": "Bot Class Tests",
      "passed": 3,
      "failed": 1,
      "duration": 145.2,
      "tests": [
        {
          "name": "Memory: Store and retrieve",
          "status": "pass",
          "duration": 45.2,
          "assertions": [...]
        }
      ]
    }
  ]
}
```

## 🛠️ Configuration

### Add New Test Suite

```javascript
runner.suite('New Suite Name', '🎨', [
    // Add tests here
]);
```

### Add New Test

```javascript
{
    name: 'Descriptive test name',
    fn: async (ctx) => {
        // Test implementation
    }
}
```

### Customize Appearance

Edit `test_suite.css`:

```css
:root {
    --pass-color: #0F9D58;   /* Green */
    --fail-color: #DB4437;   /* Red */
    --running-color: #4285F4; /* Blue */
}
```

## 🔗 Integration

### With Bot Demo

Tests automatically access Bot Demo data:

```javascript
const thoughts = ctx.getData().botThoughts;
const memory = ctx.getData().botMemory;
```

### With Work Effort Manager

Tests can create and manipulate efforts:

```javascript
const effort = ctx.createTestData();
// Test with effort
ctx.cleanupTestData();
```

### With Admin Portal

Export test reports compatible with admin portal:

```javascript
exportTestReport();  // Creates JSON report
```

## 🎓 Best Practices

### DO ✅
- Write descriptive test names
- Test one thing per test
- Clean up test data
- Log important steps
- Use meaningful assertions
- Keep tests fast
- Test edge cases

### DON'T ❌
- Test multiple things in one test
- Leave test data behind
- Skip assertions
- Test implementation details
- Make tests dependent on each other
- Ignore failing tests
- Write slow tests

## 🐛 Troubleshooting

### Tests Not Running
- Check browser console for errors
- Verify localStorage is enabled
- Refresh the page

### Assertions Failing
- Expand cell to see details
- Check expected vs actual values
- Review console output
- Verify test data setup

### Performance Issues
- Run tests individually
- Check for slow operations
- Review console timing
- Optimize test setup/teardown

## 🚀 Advanced Features

### Custom Assertions

Add to TestRunner class:

```javascript
createTestContext(test) {
    return {
        // ... existing methods

        assertContains: (array, item, message) => {
            const pass = array.includes(item);
            test.assertions.push({
                pass,
                message: message || `Expected array to contain ${item}`,
                actual: array,
                expected: `contains ${item}`
            });
            if (!pass) throw new Error(message);
        }
    };
}
```

### Async Tests

All tests are async by default:

```javascript
{
    name: 'Async operation test',
    fn: async (ctx) => {
        await someAsyncFunction();
        ctx.assert(true, 'Async completed');
    }
}
```

### Test Hooks

Add setup/teardown:

```javascript
{
    name: 'Test with hooks',
    beforeEach: () => {
        // Setup before test
    },
    afterEach: () => {
        // Cleanup after test
    },
    fn: async (ctx) => {
        // Test logic
    }
}
```

## 📚 Related Documentation

- **Bot Demo**: `README.md`
- **Work Effort Manager**: `WORK_EFFORT_MANAGER_README.md`
- **Admin Portal**: Admin portal integration
- **Test Protocol**: `../tests/BOT_TEST_PROTOCOL.md`

## 🎉 What Makes This Special

1. **Colab-style Interface**: Familiar, intuitive design
2. **Real-time Feedback**: See results as tests execute
3. **Expandable Details**: Drill down into any test
4. **No Setup Required**: Pure JavaScript, works immediately
5. **Visual Coverage**: Understand test completeness at a glance
6. **Export Reports**: Share results with team
7. **Performance Tracking**: Ensure tests stay fast

---

**Ready to Test!** 🧪

Open `test_suite.html` and start testing your Nova Process systems with confidence!

**Last Updated**: November 6, 2025

