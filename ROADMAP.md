# JARVIS Roadmap

## MVP (current)
- [x] Mobile-first chat interface
- [x] Browser speech input/output (where supported)
- [x] FastAPI backend
- [x] SQLite persistent memory
- [x] Task list and completion
- [x] Safe fallback command parser
- [x] Optional OpenAI-compatible backend configuration
- [ ] Test and CI validation

## Next
- Android app-launch integration and explicit device capability detection
- Workflow/automation adapters (AutoPie integration research)
- Screenshot/OCR understanding
- Agent planner and action verifier
- Approval queue for sensitive actions
- Local model connection guide
- Installable PWA polish and offline shell

## Safety boundaries
- No trade execution or broker connections
- No financial transactions
- No publishing/sending/deleting without confirmation
- Allowlisted tools only
- Actions must be logged and verified
