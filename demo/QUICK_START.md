# Quick Start Guide - Nova Process Demos

Three complete demonstration systems for the Nova Process architecture.

## 🚀 Modern Development Workflow (Recommended)

**Start the development server with hot reloading:**

```bash
cd demo
npm install          # One-time setup
npm run dev          # Start dev server with HMR
```

The server will automatically:
- Open your browser to http://localhost:3000
- Hot reload when you edit HTML, CSS, or JS files
- Provide fast module loading
- Support all demo pages (index, bot_demo, work_effort_manager, test_suite, etc.)

**Alternative (Simple HTTP Server):**
```bash
cd demo && python3 -m http.server 8000
# Visit: http://localhost:8000/index.html
```

---

## 🤖 Bot Class Demo

**Interactive demonstration of an autonomous AI agent**

### Features
- Chat interface with context awareness
- Dual memory system (internal/external)
- Thought journal with tagging
- Context file management
- Complete action logging

### Launch
```bash
open demo/bot_demo.html
# or
cd demo && python3 -m http.server 8000
# Visit: http://localhost:8000/bot_demo.html
```

### Quick Tour
1. **Chat Tab**: Send messages to the bot
2. **Memory Tab**: Store key-value pairs
3. **Thoughts Tab**: Record reasoning process
4. **Context Tab**: Edit persistent notepad
5. **Actions Tab**: View complete audit trail

---

## ⚡ Work Effort Manager

**Jira-style ticket system with event loops and signals**

### Features
- Kanban board with drag-and-drop
- Event-driven architecture
- Signal flow (handoff, verification, confirmation)
- Markdown export/import
- Real-time event processing

### Launch
```bash
open demo/work_effort_manager.html
# or
cd demo && python3 -m http.server 8000
# Visit: http://localhost:8000/work_effort_manager.html
```

### Quick Tour
1. **Create Work Effort**: Click "➕ New Work Effort"
2. **Drag Cards**: Move between columns
3. **Send Signals**: Click effort → Send Signal
4. **View Events**: Check Event Log tab
5. **Export**: Save to markdown file

---

## 🧪 Interactive Test Suite

**Google Colab-style testing environment**

### Features
- Expandable test cells
- Real-time test execution
- Visual pass/fail indicators
- Console output capture
- Coverage reporting

### Launch
```bash
open demo/test_suite.html
# or
cd demo && python3 -m http.server 8000
# Visit: http://localhost:8000/test_suite.html
```

### Quick Tour
1. **Run All Tests**: Click main play button
2. **Expand Test**: See code, console, assertions
3. **Check Coverage**: View coverage percentage
4. **Export Report**: Download JSON report
5. **Re-run Failed**: Quick retry

---

## 📊 Comparison

| Feature | Bot Demo | Work Effort Manager | Test Suite |
|---------|----------|---------------------|------------|
| **Purpose** | AI Agent Simulation | Project Management | Testing Environment |
| **Storage** | localStorage | localStorage + .md | Read-only |
| **Event System** | Action logging | Full event loop | Test execution |
| **Signals** | - | ✅ Complete system | - |
| **Views** | 5 tabs | 5 views | Test cells |
| **Export** | JSON | Markdown | JSON reports |
| **Interactive** | ✅ | ✅ Kanban | ✅ Expandable |

---

## 🎯 Use Together

### Integrated Workflow

1. **Create Work Effort** in manager
2. **Assign to Bot** for processing
3. **Bot Logs Thoughts** about the work
4. **Signal Handoff** when complete
5. **Export Both** for documentation

### Example Integration

```javascript
// In Bot Demo - log work effort start
bot.logAction('work_effort_started', { id: 'WE-123' });
bot.record_thought('planning', 'Starting work on WE-123');

// In Work Effort Manager - track bot actions
emitEvent('bot-assigned', { botId: 'DemoBot', effortId: 'WE-123' });
```

---

## 🚀 Next Steps

### 1. Explore Both Demos
- Spend 10 minutes with each
- Try all features
- Export data to see formats

### 2. Customize
- Edit CSS for branding
- Modify workflows
- Add custom signals

### 3. Integrate
- Connect the two systems
- Add bot actions to work efforts
- Create unified export

### 4. Extend
- Add backend integration
- Connect to real APIs
- Build multi-user features

---

## 📁 File Structure

```
demo/
├── bot_demo.html              # Bot interface
├── bot_demo.css               # Bot styling
├── bot_demo.js                # Bot logic
├── work_effort_manager.html   # Manager interface
├── work_effort_manager.css    # Manager styling
├── work_effort_manager.js     # Manager logic (event loop)
├── README.md                  # Bot documentation
├── WORK_EFFORT_MANAGER_README.md  # Manager documentation
└── QUICK_START.md            # This file
```

---

## 💡 Tips

### Bot Demo
- Enable "Include context" for richer responses
- Use memory to store important info
- Tag thoughts for easy retrieval
- Export data before clearing

### Work Effort Manager
- Drag efforts between columns for quick updates
- Use high priority sparingly
- Send verification signals for QA
- Export to markdown regularly

---

## 🎓 Learning Path

1. **Start with Bot Demo** (30 min)
   - Understand AI agent concepts
   - Learn memory systems
   - Explore context management

2. **Move to Work Effort Manager** (30 min)
   - Understand event loops
   - Learn signal patterns
   - Practice Kanban workflow

3. **Read Documentation** (1 hour)
   - Bot demo README
   - Work effort manager README
   - Test protocol documents

4. **Experiment** (Ongoing)
   - Customize both systems
   - Try integration
   - Build new features

---

## 🐛 Common Issues

### Bot Demo
- **Data not saving**: Check localStorage enabled
- **Context too large**: Increase limit in config
- **Slow responses**: Simulated delays are intentional

### Work Effort Manager
- **Signals not processing**: Event loop may have stopped
- **Can't drag**: Check browser drag-and-drop support
- **Import fails**: Verify markdown format

---

## 📚 Documentation

- **Full Bot Docs**: `README.md`
- **Full Manager Docs**: `WORK_EFFORT_MANAGER_README.md`
- **Test Protocol**: `../tests/BOT_TEST_PROTOCOL.md`
- **Test Summary**: `../tests/TEST_SUMMARY.md`

---

## 🎉 What You Get

### Complete Systems
- ✅ Bot class simulation
- ✅ Work effort management
- ✅ Event-driven architecture
- ✅ Signal flow system
- ✅ Export/import capabilities

### Production Ready
- ✅ Clean, maintainable code
- ✅ Comprehensive documentation
- ✅ No external dependencies
- ✅ Works offline
- ✅ Mobile responsive

### Learning Tools
- ✅ Real-world patterns
- ✅ Event loop implementation
- ✅ State management
- ✅ UI/UX best practices

---

## 🚀 Quick Commands

```bash
# Modern workflow (recommended)
cd demo
npm run dev              # Start Vite dev server with HMR
# Auto-opens http://localhost:3000

# Alternative: Simple HTTP server
cd demo && python3 -m http.server 8000
# Visit: http://localhost:8000/index.html

# Direct file open (no server needed)
open demo/index.html
open demo/bot_demo.html
open demo/work_effort_manager.html
```

---

**Ready to build the Nova Process!** ⚡🤖

Start with whichever demo interests you most, or try both to see how they complement each other.

**Have fun exploring!** 🎉

