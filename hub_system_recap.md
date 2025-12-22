# Hub System Recap

**Date:** 2025-11-06 10:20 

## Vision
- Spin up collaborative hubs that coordinate multiple bots
- Each hub has a dedicated controller bot responsible for orchestration
- Member bots execute tasks, integrate with Gemini API, and report findings
- Results are captured in a structured logbook for transparency and iteration
- System should grow knowledge over time and refine its own processes

## Core Components (Planned)
1. **Hub Model**
   - `id`, `name`, `mission`, `controllerBotId`, `memberBotIds`, `status`, timestamps
2. **Controller Bot**
   - Subclass/specialization of existing Bot demo behavior
   - Issues missions, aggregates outputs, manages hub state
3. **Member Bots**
   - Reuse current bot capabilities (memory, context, thought logging)
   - Execute assignments received from the controller
4. **Logbook**
   - Append-only timeline (timestamp, actor, action, payload)
   - Stored in localStorage initially (`nova_hub_logs`), exportable as JSON
5. **UI Surface**
   - New `Hubs` module inside `nova_app.html`
   - Views for hub list, hub details, active missions, real-time log stream
6. **Workflows**
   - Create hub → choose controller → add member bots → define mission
   - Controller dispatches tasks; bots report back; logs capture each step
   - Supports Gemini-backed research loops out of the box

## Immediate Next Steps
- Extend unified app navigation to include `Hubs`
- Prototype localStorage-backed hub manager and logbook
- Integrate with existing debug panel for monitoring
- Prepare for future Gemini API calls by wiring lightweight request helper directly into the controller bot

## Notes
- Follow "Direct & Minimal" style: inline logic, no premature abstraction
- Maintain compatibility with current `npm run dev` workflow (Vite)
- Logging discipline is essential for autonomy and auditability
- Future iterations can swap localStorage for IndexedDB/SQLite once prototype is proven
