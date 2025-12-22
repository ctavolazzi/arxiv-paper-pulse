

# Nova Process - Work Effort Manager

A complete Jira-style work effort and ticket management system with event loops, signals, verification, handoff, and confirmation workflows.

## 🌟 Overview

This is a **production-ready** work effort management system built with vanilla HTML, CSS, and JavaScript. It features a complete event-driven architecture with signal processing, state management, and markdown export/import.

## ✨ Key Features

### 1. **Event Loop System** 🔄
- Continuous event processing (100ms cycle)
- Signal queue management
- Asynchronous event handling
- Real-time status updates

### 2. **Signal Flow** 📡
Complete signal types with verification and handoff:
- **Handoff Signals**: Transfer ownership with confirmation
- **Verification Signals**: Request and confirm verification
- **Confirmation Signals**: Explicit acknowledgment
- **Status Change Signals**: Automatic status transitions

### 3. **Work Effort Management** 📋
- Create, read, update, delete (CRUD) operations
- Kanban board with drag-and-drop
- List view with sorting
- Timeline view
- Priority levels (Low, Medium, High, Critical)
- Status workflow (Backlog → To Do → In Progress → Review → Done)

### 4. **Views** 👀
- **Board View**: Kanban-style columns
- **List View**: Tabular data display
- **Timeline View**: Chronological activity
- **Event Log**: Complete audit trail
- **Signal Flow**: Visual signal diagram

### 5. **Markdown Integration** 📄
- Export all data to `.md` format
- Import from markdown files
- Human-readable format
- Version control friendly

## 🚀 Getting Started

### Quick Start

```bash
# Option 1: Direct file open
open demo/work_effort_manager.html

# Option 2: Local server (recommended)
cd demo
python3 -m http.server 8000
# Visit: http://localhost:8000/work_effort_manager.html
```

### First Steps

1. **Create a Work Effort**:
   - Click "➕ New Work Effort"
   - Fill in title, status, priority
   - Add description, assignee, tags
   - Enable verification/handoff if needed

2. **Move Through Workflow**:
   - Drag cards between columns
   - Or edit and change status
   - Signals auto-process in background

3. **Send Signals**:
   - Click on any work effort
   - Click "Send Signal"
   - Choose type (handoff, verification, etc.)
   - Add recipient and message

4. **Monitor Activity**:
   - View Event Log for complete history
   - Check Signal Flow for visual diagram
   - Watch stats in sidebar

## 🏗️ Architecture

### Event Loop

```javascript
startEventLoop()
  └── processSignalQueue() [every 100ms]
      ├── Find pending signals
      ├── Process by type
      │   ├── handleHandoffSignal()
      │   ├── handleVerificationSignal()
      │   ├── handleConfirmationSignal()
      │   └── handleStatusChangeSignal()
      └── Emit events
```

### Signal Flow

```
Create Signal → Queue → Event Loop → Process → Confirm → Complete
                  ↓                      ↓
              Emit Event            Update State
```

### State Management

```javascript
State {
  efforts: [],      // All work efforts
  events: [],       // Event history (last 100)
  signals: [],      // Signal queue
  eventLoop: null   // Loop interval
}
```

## 📊 Signal Types Explained

### 1. Handoff Signal
**Purpose**: Transfer work effort to another person

**Flow**:
1. Send handoff signal with recipient
2. System emits `handoff-initiated` event
3. Simulates confirmation (500ms)
4. Updates assignee
5. Emits `handoff-confirmed` event

**Use Case**: When work needs to move between team members

### 2. Verification Signal
**Purpose**: Request formal verification of work

**Flow**:
1. Send verification signal
2. Set `pendingVerification` flag
3. Emits `verification-requested` event
4. Simulates verification (1000ms)
5. Sets `verified` flag
6. Emits `verification-confirmed` event

**Use Case**: Quality assurance, code review, approval processes

### 3. Confirmation Signal
**Purpose**: Explicit acknowledgment

**Flow**:
1. Send confirmation signal
2. Emits `confirmation-sent` event
3. Updates `lastConfirmation` timestamp

**Use Case**: Acknowledging receipt, confirming understanding

### 4. Status Change Signal
**Purpose**: Trigger state transitions

**Flow**:
1. Signal created on status change
2. Processed by event loop
3. Emits `status-changed` event
4. Updates effort status

**Use Case**: Automated workflow transitions

## 🎨 UI Components

### Kanban Board
- 5 columns: Backlog, To Do, In Progress, Review, Done
- Drag-and-drop between columns
- Real-time count badges
- Visual priority indicators

### Effort Cards
- Compact view with key info
- Priority badges (color-coded)
- Signal indicators
- Verification status
- Assignee display

### Modals
- Create/Edit effort
- View detailed information
- Send signals
- Responsive design

## 📁 Data Structure

### Work Effort

```javascript
{
  id: "WE-ABC123",
  title: "Implement feature X",
  description: "Full description...",
  status: "in-progress",
  priority: "high",
  assignee: "John Doe",
  dueDate: "2025-12-31",
  tags: ["backend", "api"],
  requiresVerification: true,
  requiresHandoff: false,
  verified: false,
  pendingVerification: false,
  createdAt: "2025-11-06T...",
  updatedAt: "2025-11-06T..."
}
```

### Signal

```javascript
{
  id: "WE-XYZ789",
  type: "handoff",
  effortId: "WE-ABC123",
  recipient: "Jane Smith",
  message: "Passing to you for review",
  status: "pending",
  createdAt: "2025-11-06T...",
  processedAt: "2025-11-06T..."
}
```

### Event

```javascript
{
  id: "WE-EVENT001",
  type: "effort-created",
  data: { effortId: "WE-ABC123" },
  timestamp: "2025-11-06T..."
}
```

## 📤 Export/Import

### Export to Markdown

Click "📄 Export to .md" to generate a complete markdown document:

```markdown
# Nova Process - Work Efforts

Generated: 11/6/2025, 10:30:00 PM

---

## Statistics

- Total Efforts: 12
- In Progress: 3
- Completed: 5
- Pending Signals: 2

## In Progress (3)

### WE-ABC123: Implement feature X

- **Priority**: high
- **Assignee**: John Doe
- **Due Date**: 2025-12-31
- **Created**: 2025-11-06T...
- **Updated**: 2025-11-06T...

**Description**:
Full description of the work...

**Tags**: backend, api

---

[... more efforts ...]

## Recent Events

- **effort-created** (11/6/2025, 10:25:00 PM): effortId: WE-ABC123
- **status-changed** (11/6/2025, 10:26:00 PM): from: todo, to: in-progress
[... more events ...]
```

### Import from Markdown

Click "📥 Import .md" and select a markdown file with the format above.

**Supported Fields**:
- ID and Title (from headers)
- Priority
- Assignee
- Due Date
- Status (inferred from section)

## 🔧 Configuration

### Event Loop Timing

Adjust processing frequency in `work_effort_manager.js`:

```javascript
State.eventLoop = setInterval(() => {
    processSignalQueue();
    updateSignalIndicator();
}, 100); // milliseconds
```

### Storage

Data is stored in browser `localStorage`:

```javascript
STORAGE_KEYS: {
    efforts: 'nova_work_efforts',
    events: 'nova_events',
    signals: 'nova_signals'
}
```

### Event History Limit

Change retention in `emitEvent()`:

```javascript
// Keep only last 100 events
if (State.events.length > 100) {
    State.events = State.events.slice(0, 100);
}
```

## 🎯 Use Cases

### Software Development
- User stories and tasks
- Sprint planning
- Code review workflow
- Bug tracking

### Project Management
- Work breakdown structure
- Task dependencies
- Resource allocation
- Progress tracking

### Team Collaboration
- Handoff between shifts
- Verification workflows
- Status updates
- Communication trail

### Operations
- Incident management
- Change requests
- Approval workflows
- Audit trails

## 🔐 Security & Privacy

- **Local Only**: All data stored in browser localStorage
- **No Backend**: No server communication
- **Export Control**: You own your data
- **Privacy**: Nothing leaves your machine

## 🚀 Advanced Features

### Custom Event Handlers

Add custom logic in `processSignalQueue()`:

```javascript
function processSignalQueue() {
    pendingSignals.forEach(signal => {
        // Your custom logic here

        switch (signal.type) {
            case 'custom-type':
                handleCustomSignal(signal);
                break;
        }
    });
}
```

### Webhook Integration

Extend `emitEvent()` to send webhooks:

```javascript
function emitEvent(type, data) {
    const event = { /* ... */ };

    // Send to external system
    fetch('/api/webhook', {
        method: 'POST',
        body: JSON.stringify(event)
    });

    State.events.unshift(event);
}
```

### Custom Views

Add new views in HTML:

```html
<div id="custom-view" class="view-container">
    <!-- Your custom view -->
</div>
```

Register in nav:

```html
<a href="#" class="nav-item" data-view="custom" onclick="switchView('custom')">
    <span class="nav-icon">🎯</span>
    <span class="nav-label">Custom</span>
</a>
```

## 📊 Statistics & Analytics

The sidebar tracks:
- **Total Efforts**: All work efforts
- **In Progress**: Currently active
- **Pending Signals**: Awaiting processing
- **Completed**: Finished efforts

## 🎨 Customization

### Colors

Edit CSS variables in `work_effort_manager.css`:

```css
:root {
    --primary: #0052CC;
    --success: #00875A;
    --warning: #FF991F;
    --danger: #DE350B;
    /* ... more variables */
}
```

### Status Workflow

Modify statuses in HTML and update arrays:

```javascript
const statuses = ['backlog', 'todo', 'in-progress', 'review', 'done'];
```

### Priority Levels

Add/remove in HTML `<select>` and CSS:

```css
.priority-badge.urgent {
    background: #FF0000;
    color: white;
}
```

## 🐛 Troubleshooting

### Data Not Saving
- Check if localStorage is enabled
- Check browser console for errors
- Try exporting data as backup

### Signals Not Processing
- Check Event Log for errors
- Verify event loop is running
- Check browser console

### Import Not Working
- Ensure markdown format matches export
- Check for required fields (ID, Title)
- Verify status values match system

## 📈 Performance

- **Lightweight**: ~100KB total
- **Fast Rendering**: Virtual DOM not needed
- **Efficient Loop**: 100ms cycle minimal overhead
- **Scalable**: Handles 100s of efforts smoothly

### Optimization Tips

1. **Event History**: Limit to 50-100 events
2. **Rendering**: Use `requestAnimationFrame` for smoother UI
3. **Storage**: Compress data before saving
4. **Filtering**: Use indexes for large datasets

## 🔮 Future Enhancements

Potential additions:
- [ ] Real backend integration
- [ ] Multi-user collaboration
- [ ] Real-time sync
- [ ] Email notifications
- [ ] Calendar integration
- [ ] Time tracking
- [ ] Dependencies graph
- [ ] Gantt chart view
- [ ] Comments/discussions
- [ ] File attachments
- [ ] API for external tools
- [ ] Mobile app

## 🤝 Integration

### With Bot Class

The event system can integrate with the Bot class:

```javascript
function emitEvent(type, data) {
    // ... existing code ...

    // Send to Bot for processing
    if (window.DemoBot) {
        DemoBot.logAction('work_effort_event', { type, data });
    }
}
```

### With External Systems

Export webhook-compatible events:

```javascript
const webhookPayload = {
    event: event.type,
    timestamp: event.timestamp,
    data: event.data,
    source: 'nova-process'
};
```

## 📚 Related Documentation

- **Bot Demo**: `bot_demo.html` - AI agent interface
- **Test Protocol**: `tests/BOT_TEST_PROTOCOL.md`
- **Work Efforts Guide**: `_work_efforts_/` (if exists)

## 💡 Tips & Best Practices

1. **Use Descriptive Titles**: Makes search and filtering easier
2. **Add Tags Liberally**: Enables better categorization
3. **Enable Verification**: For critical work items
4. **Export Regularly**: Backup your data
5. **Review Event Log**: Understand system behavior
6. **Use Priority Wisely**: Not everything is critical
7. **Keep Moving**: Don't let efforts stall in one status
8. **Document in Description**: Add context and details

## 📞 Support

For questions or issues:
1. Check this README
2. Review browser console
3. Export data for debugging
4. Check localStorage contents

## 🎓 Learning Resources

### Event-Driven Architecture
- Event loops and async processing
- Signal patterns
- State management

### Project Management
- Kanban methodology
- Work breakdown structure
- Status workflows

### Web Development
- Drag-and-drop API
- localStorage API
- CSS Grid & Flexbox

---

**Built for the Nova Process** ⚡
*A complete work effort management system with event-driven architecture*

**Version**: 1.0.0
**Last Updated**: November 6, 2025

