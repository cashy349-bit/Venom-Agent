# Venom Agent feature inventory

Included means the stated local behavior is implemented. Optional requires a provider, account, browser feature or additional software. Partial names a limitation. Planned means unavailable. See use.txt for configuration and testing.

206 included · 107 optional · 132 partial · 80 planned

| ID | Feature | State | What works and limitations |
|---|---|---|---|
| 1 | Autonomous reasoning | Optional | Agent mode chooses one registered tool per model round and can continue from its receipts. |
| 2 | Self-correction | Partial | One corrected tool request is allowed. Repeated identical calls stop. There is no general repair engine. |
| 3 | Long-term memory | Included | Project notes and mission history persist in SQLite. |
| 4 | Context awareness | Partial | Follow-ups use earlier turns, attachments and relevant project notes. No ambient device monitoring. |
| 5 | Adaptive learning | Partial | Store preferences and rate outcomes. Ratings are available to /review but do not retrain models. |
| 6 | Multi-model routing | Optional | Auto respects per-agent ROUTES_JSON preferences and ordered fallbacks. |
| 7 | Task prioritization | Included | Task board ranks priority, /next also considers deadlines. Run next raises a queued job. |
| 8 | Goal persistence | Included | Open Activity after restart to resume paused runs. Interrupted tools require inspection. |
| 9 | Fact verification | Partial | Evidence checks quotations against attached documents. It cannot validate every claim. |
| 10 | Calibrated confidence estimates | Planned | No statistical confidence model. |
| 11 | Screen understanding | Partial | Use screen preview, mark a still or send one frame to a configured Vision model. No continuous model feed. |
| 12 | Mouse and keyboard control | Partial | VenomDive highlights controls and supports approved clicks and text edits inside a tab. No OS-wide pointer control. |
| 13 | Application launching and management | Partial | /open starts approved local executables. No process management. |
| 14 | File organization | Included | Use project folders, /organize, version history, restore and export. |
| 15 | Terminal execution | Partial | Only fixed commands for optional tools and isolated tests. No unrestricted shell. |
| 16 | Clipboard integration | Included | Copy results and paste images or text in the composer. |
| 17 | Screenshot analysis | Optional | Vision with a capable model, /ocr with Tesseract, or /visualdiff with Pillow. |
| 18 | Multi-monitor support | Partial | Screen picker can select an available display. One capture at a time. |
| 19 | Software installation | Planned | No general system package manager. |
| 20 | Background execution | Included | Local worker threads process queued runs while the service stays open. |
| 21 | Autonomous browsing | Partial | Model can request approved static page reads. No authenticated browsing. |
| 22 | Deep internet research | Partial | /research extracts up to five approved URLs. No open-web search crawler. |
| 23 | Form filling | Partial | Use reviewed text replacements on ordinary pages in the optional extension. Sensitive fields and unsupported controls are skipped. |
| 24 | Web extraction | Optional | /fetch extracts visible text and links for allowed static HTTPS pages. |
| 25 | Price comparison | Included | /compareprices orders uploaded CSV offers in a single currency. /prices optionally extracts prices. |
| 26 | Website change monitoring | Optional | Schedule /watch for an allowed URL. Text differences appear in Activity. |
| 27 | Document analysis | Optional | Install document extras to process text PDFs, DOCX, XLSX and PPTX with document tools. |
| 28 | Email management | Partial | /connect gmail lists labels and /connect outlook lists recent subjects. No inbox modifications. |
| 29 | Shopping assistance and checkout | Planned | No checkout flow or payment handling. |
| 30 | Live information retrieval | Optional | /fetch, /papers and /datasets return current service responses when online. |
| 31 | Full-stack application generation | Partial | A model can draft source files with /write. Build and deployment are separate. |
| 32 | Automatic debugging | Partial | Use the Ares role and provide logs. No unattended host repair. |
| 33 | GitHub integration | Optional | /github owner/repo or owner/repo/number reads issue details. |
| 34 | Codebase understanding | Partial | /map lists symbols and imports. Attach selected code to Forge for deeper review. |
| 35 | Automated testing | Optional | /test runs unittest in offline Docker. /browser runs explicit HTML assertions. |
| 36 | Code optimization | Partial | Forge can propose revisions. No automatic performance validation. |
| 37 | Defensive code checks | Partial | /audit checks local Python syntax, JSON, merge markers and possible credentials. No full scanner. |
| 38 | Pull request creation | Planned | No remote repository writes. |
| 39 | HTML preview | Included | Preview HTML and inline CSS in Files with scripts and network resources disabled. |
| 40 | Deployment management | Planned | No deployment credentials or production release service. |
| 41 | Voice conversation | Partial | Browser dictation and result playback are turn based. |
| 42 | Custom wake word | Planned | No background listening. |
| 43 | Interruptible speech | Optional | Press the speaker control again to stop supported browser playback. |
| 44 | Multilingual interaction | Optional | Set a speech locale and choose a multilingual model. |
| 45 | Custom personalities | Included | Agents can be created, cloned and versioned. Applying a role to text generation needs a model. |
| 46 | Animated 3D avatar | Partial | A procedurally projected particle core responds to pointer movement and microphone state. No character rig. |
| 47 | Camera understanding | Optional | Capture a frame and submit it in Vision mode. |
| 48 | Voice-controlled operations | Partial | Use voice to issue tab commands and confirm edits or clicks. Speech support varies by browser. |
| 49 | Tone awareness | Partial | The Echo role can adapt its wording using a model. No audio emotion analysis. |
| 50 | Offline speech recognition | Optional | /transcribe accepts audio with an installed local faster-whisper model. |
| 51 | Multi-agent system | Optional | Council runs three roles concurrently before a synthesis pass. |
| 52 | Agent creator | Included | Create a custom role by entering instructions under Agents. |
| 53 | Dynamic tool creation | Planned | The tool registry is developer-controlled. Generated scripts are not loaded as tools. |
| 54 | Workflow recovery | Partial | Independent mode retains results and prepares an incomplete-step draft. Review dependencies before rerunning. |
| 55 | Scheduled automation | Included | Schedule a mission or workflow with a start time and repeat interval. |
| 56 | Sandbox execution | Optional | /test uses a disposable restricted Python test container when Docker is enabled. |
| 57 | Knowledge graph | Partial | Memory links notes by common words. No entity-resolution system. |
| 58 | Cross-device synchronization | Planned | Project data remains on the host. |
| 59 | Action rollback | Partial | Restore file and role revisions. External effects cannot be undone automatically. |
| 60 | Proactive assistance | Partial | /frequent suggests repetitive work. Schedule a brief to get updates. |
| 61 | Swarm intelligence | Partial | Council runs parallel reviewers. Agents cannot recursively delegate work. |
| 62 | Digital twin | Planned | No imitation model trained on user behavior. |
| 63 | Infinite workspace | Planned | No general zoomable work canvas. |
| 64 | Mission mode | Partial | Durable missions and sequential workflows support checkpoints with finite model call limits. |
| 65 | Live activity view | Included | Activity polls worker state and shows timestamped actions and results. |
| 66 | Skill marketplace | Planned | No public marketplace or installation service. |
| 67 | Time machine | Partial | File and agent version restore plus manual database backup. No universal time travel. |
| 68 | Local AI mode | Optional | Use an installed Ollama model or compatible loopback endpoint. |
| 69 | Predictive automation | Partial | /frequent detects repeated tasks for scheduling. Repetition is identified by exact prompt. |
| 70 | Human takeover | Partial | Pause, cancel and edit missions between actions. No live remote desktop handoff. |
| 71 | Cost intelligence | Partial | Usage tracks reported tokens and estimated prices with PRICES_JSON. No automatic spending optimization. |
| 72 | Agent communication | Partial | Council sends proposals to the coordinating model. No peer messaging protocol. |
| 73 | Persistent virtual computer | Planned | A local job service does not provision cloud desktops. |
| 74 | Visual workflow builder | Included | Drag or use arrows to order commands in Automations. Supports linear flows. |
| 75 | Improvement pipeline | Partial | /review, /benchmark and feedback expose performance. Human review chooses changes. |
| 76 | Tree-based planning | Planned | No search tree over candidate actions. |
| 77 | AI debate | Optional | Debate mode cross-critiques two independent proposals and synthesizes a response in five model calls. |
| 78 | Outcome simulation | Planned | No environment simulator. |
| 79 | Dynamic replanning | Partial | Agent mode can choose subsequent tools from prior results within budget. |
| 80 | Experience library | Included | Pin successful missions, inspect them and use Edit or Run again. |
| 81 | Mistake memory | Included | Failed runs are persisted. /review groups recurrent error messages. |
| 82 | Automatic task decomposition | Partial | /plan uses simple rules. Plan mode can request model-generated milestones. |
| 83 | Model fallback | Optional | Auto can change endpoints after transport or malformed-service errors. |
| 84 | Context compression | Partial | Character caps and bounded history trim context. /summarize is a separate extractive tool. |
| 85 | Uncertainty detection | Planned | No trained uncertainty detector. |
| 86 | Episodic memory | Included | Search previous missions and follow prior turns by parent link. |
| 87 | Semantic memory | Partial | Notes use literal term relevance and priorities rather than embeddings. |
| 88 | Procedural memory | Included | Save a workflow on a schedule or pin it in Activity for reuse. |
| 89 | Automatic memory prioritization | Included | Relevant terms and user-set ranks order the notes selected for context. |
| 90 | Memory expiration | Included | Set lifetime in days. The scheduler purges expired notes. |
| 91 | Encrypted knowledge vault | Optional | Use vault.py for named private notes on a supported system keyring. Regular project memory is unencrypted. |
| 92 | Conversation search | Included | Search mission prompts across the 500 most recent or pinned records. |
| 93 | Project-specific memories | Included | Queries and saved notes are scoped to the selected project. |
| 94 | Visual memory | Partial | Camera and screenshot captures persist as files. No automatic visual retrieval. |
| 95 | Memory dashboard | Included | Create, edit, prioritize and remove notes in Memory. |
| 96 | Watch and learn | Planned | No learning from recorded user demonstrations. |
| 97 | Action recorder | Planned | No desktop action recording. |
| 98 | Virtual desktops | Planned | No independent workstation images. |
| 99 | Parallel browser sessions | Partial | Independent /browser test jobs can use separate local Chromium processes. |
| 100 | Application awareness | Planned | No active-window tracking. |
| 101 | Resource management | Partial | Worker limits and Docker quotas are fixed. No adaptive hardware optimization. |
| 102 | Automatic troubleshooting | Partial | /audit identifies specific source errors. Ares can review supplied diagnostics. |
| 103 | Crash recovery | Included | Unexpectedly interrupted runs become paused. Interrupted side effects are not silently repeated. |
| 104 | Remote device management | Planned | No remote enrollment or controls. |
| 105 | Universal file conversion | Partial | /convert, /image and /media handle selected formats only. |
| 106 | Text-to-image generation | Planned | No image generator bundled. |
| 107 | Text-to-video generation | Planned | No video synthesis provider. |
| 108 | Image editing | Optional | /image applies resize, sharpen, grayscale, thumbnail or contrast with Pillow. |
| 109 | Original music generation | Planned | No music generation service. |
| 110 | Sound effects generation | Planned | No sound effect generator. |
| 111 | Automatic video editing | Partial | /media creates muted previews and contact sheets via FFmpeg. |
| 112 | 3D model generation | Planned | No 3D asset generation engine. |
| 113 | Website design | Partial | A model can propose markup. Preview HTML in Files. |
| 114 | Slides and infographics | Partial | /slides exports a text deck with python-pptx. No infographic engine. |
| 115 | Game development | Partial | A model can draft code. No full interactive game editor. |
| 116 | Repository mapping | Partial | /map lists attached files and Python or JS connections. No whole-repository resolver. |
| 117 | Architecture generation | Partial | Plan mode can draft architecture with a model. No infrastructure generator. |
| 118 | Live code execution | Partial | Restricted Docker tests and isolated browser checks. No general REPL. |
| 119 | Dependency conflict resolution | Partial | /dependencies flags conflicting exact version pins. No transitive dependency solver. |
| 120 | Documentation generation | Included | /docs writes a Markdown reference from Python signatures and docstrings. |
| 121 | Database design | Partial | A coding model can draft schema text. No live database access. |
| 122 | API integration builder | Partial | Registered services and optional MCP client. No general builder UI. |
| 123 | Automatic CI/CD setup | Planned | No automated CI deployment. |
| 124 | Performance profiler | Partial | /profile ranks supplied timing data. No automatic instrumentation. |
| 125 | Code migration | Planned | No verified framework migration system. |
| 126 | Local-first processing | Included | Local tools and storage work without accounts or network. |
| 127 | Encrypted credential vault | Optional | vault.py integrates supported OS keyrings for selected service credentials. No in-app key display. |
| 128 | Biometrics | Planned | No operating-system authentication integration. |
| 129 | Per-tool permissions | Included | DISABLE_TOOLS removes commands. Sensitive actions require one-time review. |
| 130 | Prompt injection handling | Partial | /inspect and model context checks flag some common text patterns. No guarantee against adversarial data. |
| 131 | Malicious file detection | Planned | No antivirus engine or malware sandbox. |
| 132 | Network activity dashboard | Partial | Timeline records service actions and model calls. No device-wide network monitor. |
| 133 | Audit logs | Partial | Mission actions are logged. Not all operator edits are audited. |
| 134 | Emergency stop | Included | The header stop control cancels queued work and disables schedules. In-flight calls may finish. |
| 135 | Sensitive data redaction | Partial | /redact and text filters cover common patterns only. Always review data before sharing. |
| 136 | Interactive neural sphere | Included | Mission control renders a rotating point cloud with pointer interaction. |
| 137 | Holographic HUD | Partial | Dark translucent panels and orbital graphics. No physical display integration. |
| 138 | Live agent map | Planned | No live communication graph. |
| 139 | Dynamic environment | Partial | Mic state and accent preferences alter visuals. No activity-specific theme engine. |
| 140 | Floating desktop companion | Planned | No native overlay. |
| 141 | Execution timeline | Included | Mission detail displays timestamped operations and available receipts. |
| 142 | Voice waveform | Optional | Voice memo uses the browser audio analyzer to draw a live waveform. |
| 143 | Split-screen workspace | Partial | Result and timeline share a desktop view. No four-pane IDE. |
| 144 | Gesture controls | Planned | No gesture detection model. |
| 145 | Appearance settings | Partial | Four persistent accent palettes. Layout is responsive but fixed. |
| 146 | Device ecosystem | Partial | Optional /connect home reads Home Assistant states. No multi-device controls. |
| 147 | Agent cloning | Included | Copy any role, choose a new name and save independent instructions. |
| 148 | Continuous improvement | Partial | Benchmark history and ratings can be reviewed on a schedule. No automatic edits. |
| 149 | Offline intelligence | Included | Offline summaries, formulas, search, project tools and optional local inference. |
| 150 | Mission control | Partial | Project dashboard for local work, agents and schedules. No remote device fleet. |
| 151 | Goal negotiation | Partial | Decision mode compares alternatives. User resolves any competing objectives. |
| 152 | Alternative strategies | Optional | Decision mode solicits alternative approaches and ranks the supplied ratings with an explicit formula. |
| 153 | Task dependency mapping | Included | The task board enforces prerequisites and /track creates sequential links. |
| 154 | Predictive failure detection | Partial | Syntax, database and dependency checks can flag specific problems. No general predictive model. |
| 155 | Adaptive execution speed | Planned | No automatic quality-latency controller. |
| 156 | Decision history | Partial | Timeline records choices and tool results. It does not expose private model reasoning. |
| 157 | Requirement extraction | Optional | Blueprint extracts requirements, risks, acceptance criteria and milestones for review from a request. |
| 158 | Interruption handling | Partial | Cancel a pending tab action, stop the controller or pause a queued mission. In-flight calls may finish. |
| 159 | Completion verification | Partial | /validate enforces required terms. /browser and /test verify explicit cases. |
| 160 | Dynamic resource allocation | Planned | Worker counts and caps are configured at launch. |
| 161 | Automatic model benchmarking | Partial | Compare runs parallel requests and /benchmark aggregates prior runs. No standard test corpus. |
| 162 | Model downloads and management | Optional | Discover Ollama installations in Settings. /pull requests a local model download after approval. |
| 163 | Model leaderboard | Included | /benchmark orders models by result ratings and mean call latency. |
| 164 | Token prediction | Partial | /estimate uses a four-character heuristic. It is not a tokenizer. |
| 165 | Context window management | Partial | Bounded history and configured character limits. No provider-specific token counting. |
| 166 | GPU optimization | Planned | Hardware allocation is left to the model server. |
| 167 | Quantized models | Partial | Ollama can serve supported quantized models. Venom does not perform quantization. |
| 168 | Fine-tuning | Planned | No training job pipeline. |
| 169 | Response comparison | Optional | Compare mode runs up to four configured models on the same input and displays each answer. |
| 170 | Hybrid inference | Partial | Configure local and hosted endpoints with Auto. No split-model inference. |
| 171 | Browser streaming | Partial | Live browser preview on this device. Only individual frames can be saved or attached. |
| 172 | Terminal streaming | Planned | Test output is collected at completion. |
| 173 | Task queue management | Partial | Run next raises priority. Pause and cancel remove work from the active queue. No arbitrary sorting. |
| 174 | Virtual desktop camera | Planned | No virtual desktop stream. |
| 175 | Artifact panel | Included | Mission outputs open in Files. Includes image, video, text and static HTML previews. |
| 176 | Interactive code editor | Included | Edit source text and save revisions in Files. Plain text, without language services. |
| 177 | Execution graph | Partial | Task cards show prerequisites and workflow steps are ordered. No live graph layout. |
| 178 | Checkpoint branching | Partial | Open previous versions and start new follow-ups from any mission. No forked OS snapshots. |
| 179 | Session replay | Partial | Inspect the event timeline and rerun a mission. No deterministic playback. |
| 180 | Manual intervention | Partial | Approve, pause or cancel between actions. In-flight calls are not preempted. |
| 181 | Meeting transcription | Optional | /transcribe creates a time-coded transcript and extractive summary with local faster-whisper. |
| 182 | Calendar conflicts | Partial | /calendar checks uploaded CSV events for overlaps. No automatic rescheduling. |
| 183 | Daily briefings | Included | Schedule /brief every 1440 minutes within a project. |
| 184 | Notification filtering | Partial | The notification list selects approvals, errors and scheduled results. No learned preferences. |
| 185 | Receipt and document organization | Partial | /organize copies by extension. /ocr can extract receipt text. No automatic receipt classification. |
| 186 | Itinerary planning | Partial | A connected model can draft an itinerary. There is no reservations system. |
| 187 | Expense tracking | Included | Retain an expenses CSV in Files and run /expenses for category totals. |
| 188 | Custom voice profiles | Partial | Choose a device voice and pronunciation rules. No voice cloning. |
| 189 | Translation | Partial | Use a multilingual model with text or transcribed material. No streaming translation. |
| 190 | Location-based reminders | Planned | Reminder triggers are time based only. |
| 191 | Issue-to-code | Partial | Read a GitHub issue and use a Forge follow-up to propose changes. No automatic repository patches. |
| 192 | Screenshot-to-frontend | Partial | Use Vision to request markup and save it manually. No pixel-match guarantee. |
| 193 | Design tool integration | Planned | No direct design service connector. |
| 194 | Regression tests | Optional | Schedule supported Docker test runs or browser checks. Each execution needs confirmation. |
| 195 | Visual bug detection | Partial | /visualdiff identifies changed pixels in same-size images. It cannot decide correctness. |
| 196 | Cross-platform builds | Planned | No mobile or desktop build farm. |
| 197 | Migration testing | Included | /migrate tests a SQLite schema, migration and optional assertion in memory. |
| 198 | Production monitoring | Partial | Schedule /watch to compare permitted websites. No production metrics or escalation chain. |
| 199 | Release notes | Included | /releases groups conventional commit messages into changes, fixes and tests. |
| 200 | Project reconstruction | Planned | No reliable recovery of missing code or files. |
| 201 | Custom agent SDK | Partial | Python tool decorator and role definitions are extension points. No standalone SDK distribution. |
| 202 | Plugin development environment | Planned | No plugin editor or packaging service. |
| 203 | MCP server manager | Partial | One configured Streamable HTTP client can list and invoke approved tools. No server fleet management. |
| 204 | Agent-to-agent protocol | Planned | No external agent messaging standard. |
| 205 | Shared knowledge databases | Partial | Roles in one workspace share project notes. No team access controls. |
| 206 | Multi-user collaboration | Planned | Single-operator local service. |
| 207 | Agent version control | Included | Custom agent edits create revisions. Open a version and save it to restore. |
| 208 | Task templates | Included | Quick start, mission editing and saved workflows allow reuse. |
| 209 | Custom tool policies | Included | Configure disabled tools, allowed web hosts, approved MCP names and application paths. |
| 210 | Distributed execution | Planned | Workers run on one host. |
| 211 | WebGL core | Partial | 3D math and 2D Canvas projection. No WebGL renderer. |
| 212 | Spatial audio | Planned | No spatial sound engine. |
| 213 | Dynamic glass effects | Partial | Modal backdrop blur and core lighting. No real-time glass shaders. |
| 214 | Command palette | Included | Ctrl K or Command K searches pages, commands, projects' current data and recent tasks. |
| 215 | Animated role avatars | Planned | Each role has an icon. No independent character animation. |
| 216 | Infinite zoom canvas | Planned | No freeform document canvas. |
| 217 | Transparent desktop overlay | Planned | No native window integration. |
| 218 | Adaptive dashboards | Partial | Page content and layouts adapt to device width, mission state and active tools. |
| 219 | Knowledge universe | Included | Memory → Connections projects notes onto a rotating sphere and shows keyword links. |
| 220 | Cinematic startup sequence | Planned | App opens directly into Mission control. |
| 221 | Dream mode | Partial | Schedule /review for a retrospective. No idle detector or automatic self-editing. |
| 222 | Parallel universe | Partial | Compare mode runs independent model responses. No OS-level parallel execution branches. |
| 223 | Autonomous skill acquisition | Planned | No automatic generation and installation of tool code. |
| 224 | Digital workforce | Partial | Multi-role council and assigned tasks. Assignments do not automatically run workers. |
| 225 | Agent factory | Partial | Agent designer drafts a role with example tests. User imports and edits roles locally. No hosted deployment. |
| 226 | Self-evaluation | Partial | /score measures specified term coverage. It does not validate truth. |
| 227 | Prompt optimization | Planned | No automatic prompt tuning. |
| 228 | Skill evolution | Planned | No learned modification of registered tools. |
| 229 | Failure pattern recognition | Included | /review counts recurring error messages and lists user feedback. |
| 230 | Knowledge gap detection | Partial | /coverage checks requested terms against project notes. No concept-level assessment. |
| 231 | Automatic learning curriculum | Optional | Curriculum generates a structured course from the goal with prerequisites, exercises and criteria. |
| 232 | Behavior adaptation | Partial | Role instructions and project notes inform connected models. No behavioral training. |
| 233 | Strategy benchmarking | Partial | Compare responses and ratings. No controlled experiment runner. |
| 234 | Knowledge consolidation | Partial | Identical memory entries are merged within a project. No semantic deduplication. |
| 235 | Improvement sandbox | Planned | The app never modifies its own runtime automatically. |
| 236 | Video understanding | Partial | Generate a contact sheet and use Vision. No live video model. |
| 237 | Object tracking | Planned | No real-time tracking layer. |
| 238 | Handwriting recognition | Partial | A compatible Vision model may interpret uploaded handwriting. No handwriting-specific model. |
| 239 | Equation recognition | Partial | Vision may extract equations. /calc accepts numeric arithmetic only. |
| 240 | Screen element detection | Partial | The controller finds labeled DOM controls. Vision can inspect stills. No automatic pixel-based clicking. |
| 241 | Visual document comparison | Optional | Use /visualdiff on image exports of equal dimensions with Pillow. |
| 242 | Diagram understanding | Optional | Attach a diagram in Vision mode with an image-capable endpoint. |
| 243 | Automatic image annotations | Planned | No annotation writer. |
| 244 | Camera translation | Partial | Capture a still and request translation from a suitable Vision model. |
| 245 | Physical measurement | Planned | No camera calibration. |
| 246 | Full-duplex conversation | Planned | Voice input and output are separate. |
| 247 | Whisper mode | Partial | Settings → Voice can reduce playback volume. No whisper synthesis. |
| 248 | Noise suppression | Partial | Voice memo requests noise suppression when the browser supports it. No custom noise reduction model. |
| 249 | Speaker identification | Planned | No speaker enrollment. |
| 250 | Voice authentication | Planned | No biometric authentication. |
| 251 | Conversational timing | Planned | No turn-taking controller. |
| 252 | Live subtitles | Optional | Interim transcripts appear during supported browser dictation. |
| 253 | Pronunciation dictionary | Included | Voice preferences apply text substitutions before playback. |
| 254 | Offline wake word | Planned | No always-on microphone service. |
| 255 | Speaker separation | Planned | Local transcription does not perform diarization. |
| 256 | Academic paper discovery | Optional | /papers retrieves Crossref publication metadata. |
| 257 | Citation generation | Optional | /papers formats available title, year, author and DOI fields. |
| 258 | Source credibility assessment | Planned | No automatic credibility rating. |
| 259 | Contradiction detection | Partial | Evidence and Debate identify potential contradictions with a model. Conclusions need review. |
| 260 | Research timelines | Included | /timeline orders lines containing ISO dates. |
| 261 | PDF table extraction | Optional | /tables exports detected tables using pdfplumber. |
| 262 | Dataset discovery | Optional | /datasets looks up public dataset metadata. |
| 263 | Literature review | Partial | Combine /papers, documents and a model follow-up. No systematic search or screening engine. |
| 264 | Evidence mapping | Included | /evidence indexes terms by attachment name and source line. |
| 265 | Topic monitoring | Partial | Schedule /papers or /watch. Paper searches lack novelty filtering. |
| 266 | Cloud provisioning | Planned | No infrastructure account or VM creation. |
| 267 | Autoscaling | Planned | No elastic capacity manager. |
| 268 | Distributed workers | Planned | Local threads only. |
| 269 | GPU scheduler | Planned | No GPU orchestration. |
| 270 | Automatic backups | Included | Enable BACKUP_DAYS for automatic daily SQLite copies and retention. Manual backups via run.py --backup. |
| 271 | Cloud provider switching | Planned | No workload migration. |
| 272 | Container orchestration | Partial | Individual test containers only. No cluster management. |
| 273 | Service health | Partial | System status and optional host telemetry. No service fleet dashboard. |
| 274 | Disaster recovery | Partial | Manual database restore and restart checks. No redundant failover. |
| 275 | Idle resource shutdown | Planned | No infrastructure power controls. |
| 276 | Gmail and Outlook | Partial | Read labels or message subjects with manually supplied access tokens. |
| 277 | Telegram and Discord | Optional | /telegram and /discord require explicit approval for a configured destination. |
| 278 | WhatsApp Business | Planned | No WhatsApp client. |
| 279 | GitHub and GitLab | Partial | Read issues on GitHub and project listings on GitLab. No remote writes. |
| 280 | Drive and OneDrive | Partial | /connect lists Google Drive or OneDrive metadata. No synchronization. |
| 281 | Notion and Obsidian | Partial | Notion user list and Markdown file handling. No live vault connection. |
| 282 | Spotify playback | Planned | No playback client. |
| 283 | Smart home | Partial | Read configured Home Assistant states. No device commands. |
| 284 | Maps and navigation | Planned | No interactive maps or route service. |
| 285 | Office and Workspace | Partial | Selected file formats and read-only service endpoints. No native collaborative editing. |
| 286 | Holographic avatar | Partial | Interactive particle core, without human rig or spatial display. |
| 287 | Particle neural sphere | Included | Thousands of projected points respond to pointer movement and speech input state. |
| 288 | Dynamic lighting | Partial | Voice memo amplitude changes the particle core behind the dialog. No ambient microphone monitoring. |
| 289 | Physics-based transitions | Planned | No physical simulation engine. |
| 290 | 3D memory map | Included | Rotate and inspect up to 55 project notes and their shared terms. |
| 291 | System telemetry | Partial | /telemetry reads CPU, memory, disk and uptime. No streaming GPU charts. |
| 292 | Cinematic task transitions | Planned | No task cutscenes. |
| 293 | Shader engine | Planned | No custom shader editor. |
| 294 | AR workspace | Planned | No augmented reality runtime. |
| 295 | VR control room | Planned | No virtual reality runtime. |
| 296 | Autonomous project manager | Partial | Blueprint, linked tasks and project summaries support management. No autonomous assignment and delivery. |
| 297 | Personal AI operating system | Partial | File workspace, model tools and editor. No operating system or unrestricted terminal. |
| 298 | AI Council | Optional | Orion, Forge and Apollo make proposals. A coordinator synthesizes them. Debate adds peer critique. |
| 299 | Workflow generator | Partial | /workflow drafts steps for recognized phrases. Visual editor supports review, runs and scheduling. |
| 300 | Persistent digital assistant | Partial | Local background workers, memory and schedules. No always-on hosting or cross-device sync. |
| 301 | Numerical verification | Included | /verify recalculates arithmetic equalities and checks numeric values against the supplied lines. |
| 302 | Answer validation | Included | /verify and Verified mode evaluate claims. Master can also require specific output text. |
| 303 | Hallucination detection | Included | Flags unsupported numeric, wording and negation changes against attached evidence. Heuristic with false positives and missed contradictions. |
| 304 | Evidence-linked responses | Included | /lookup and Verified responses identify the source filename, line number and matching text. |
| 305 | Structured data reasoning | Included | /reportdata groups CSV records, filters rows and computes aggregates. /query handles tables. |
| 306 | Automatic model escalation | Optional | Verified with Auto escalates unresolved checks to up to three configured models. |
| 307 | Answer regeneration | Optional | Verified prompts for one extractive correction per model after a failed source check. |
| 308 | Semantic answer cache | Included | Verified reuses successful checks for normalized phrases and common synonyms for 24 hours, scoped to project, model choice, masking rules and source revisions. |
| 309 | Multi-stage verification | Included | Verified ranks evidence, selects passages, checks each claim, then records an audit. Optional models add correction passes. |
| 310 | Accuracy dashboard | Included | Studio → Quality charts claim coverage by model with links to the underlying checks. This score measures evidence overlap. |
| 311 | Mission deadlines | Included | Set a deadline in Master. Expired missions stop starting steps, including during approval waits. |
| 312 | Dynamic sub-agent creation | Optional | An ask step can instantiate a temporary named specialist with role instructions for one model call. |
| 313 | Background task queues | Included | SQLite queue, background workers, priorities, schedules, pause and cancellation. |
| 314 | Dependency-aware execution | Included | Master orders steps by prerequisites and references. The queue waits for required missions. |
| 315 | Automatic task delegation | Included | Assigns a specialist by tool, with manual overrides. The role directs model calls and labels deterministic tools. |
| 316 | Execution time estimation | Included | Dry run estimates sequential execution time from prior durations or defaults. |
| 317 | Task cancellation recovery | Included | Recover a cancelled Master, Workflow or Independent run from a safe checkpoint after its worker exits. |
| 318 | Dry-run mode | Included | Preview the graph, role assignments, planned writes, risks and call counts without executing actions. |
| 319 | Conditional workflows | Included | Master when conditions test a prior result for a substring and skip unmatched branches. |
| 320 | Workflow loops | Included | Master repeat runs up to eight iterations per step with an index and a total bound of 64. |
| 321 | Automatic tab grouping | Optional | VenomDive extension → Tabs groups unpinned tabs by host on demand with optional browser permission. |
| 322 | Browser session bookmarks | Optional | Save, restore and delete non-private HTTP and HTTPS tab lists in the extension options page. |
| 323 | Visual website comparison | Optional | Attach two website screenshots for /visualdiff or /regression. Requires Pillow. |
| 324 | Shopping cart management | Included | Studio → Quality stores a project shopping list with quantity, prices and totals. Checkout is manual. |
| 325 | Product availability alerts | Optional | Schedule /stock for an approved public URL. Text matching sends a project alert when availability changes. |
| 326 | Automatic coupon comparison | Included | Ranks supplied percentage and fixed coupon rules after applying minimum-spend and maximum-discount limits. |
| 327 | Website translation overlays | Optional | Translate es, fr or hi overlays translated text on supported English page elements. Browser model or limited local UI dictionary. Original restores it. |
| 328 | Interactive form completion with review | Included | VenomDive Fill previews named edits and checks each control before applying an approved value. |
| 329 | Multi-website research comparison | Optional | /webcompare extracts titles, summaries, prices and shared words from two to five allowed HTTPS pages. |
| 330 | Browser task recording and replay | Included | VenomDive Record, End record and Replay keep up to eight approved label-based actions in memory and repeat the reviews. |
| 331 | AI pair programming | Optional | /develop uses the selected model to propose a source revision, review findings and a diff. |
| 332 | Live code suggestions | Included | Studio → Code checks edits and suggests project symbols. /infer supplies additional local feedback. |
| 333 | Repository-wide refactoring | Included | Rename across supported workspace source files with a diff, change fingerprint and atomic apply. Python uses tokens. Other supported languages use word boundaries. |
| 334 | Automatic environment setup | Included | setup_local.py creates an isolated environment, installs selected extras and tests a scratch database. |
| 335 | Visual code changes | Included | The editor compares revisions and renders added and removed lines. /develop also writes a diff. |
| 336 | Git branch management | Optional | Local Git checkpoints, branch listing, creation, switching and restoring tracked project sources require Git. |
| 337 | Build error intelligence | Included | /buildfix uses build output, known error patterns and source locations to suggest fixes. |
| 338 | Automatic test generation | Included | /testgen generates Python unittests from supported functions, doctests and simple arithmetic. Review assertions before use. |
| 339 | Application crash analysis | Included | /buildfix reads a supplied crash log or traceback and links supported error locations to code. |
| 340 | One-click project export | Included | Files → Download project files exports current asset versions in a ZIP. Full database backup is separate. |
| 341 | Living AI core | Included | The dashboard core animates a projected point cloud with activity-driven movement. |
| 342 | Neural connections | Included | Nearby points in the core are joined with animated lines. This is an activity visualization. |
| 343 | Interactive command wheel | Included | Alt K opens the eight-section Studio command wheel. |
| 344 | Transparent terminal | Included | Alt T opens a translucent terminal for registered agent commands and recent history. |
| 345 | Dynamic wallpapers | Included | Studio → Workspace selects animated Aurora, Dusk or Ocean backgrounds or disables them. |
| 346 | Agent status indicators | Included | Mission and service indicators reflect queued, running, waiting, completed and failed states. |
| 347 | Detachable panels | Included | Open the current Studio panel in a separate browser window with the same workspace selected. |
| 348 | Mini assistant mode | Included | VenomDive exposes a compact floating controller with commands, focus and pause. |
| 349 | Interactive execution timeline | Included | Activity shows individual execution events. Studio also opens missions from the status strip. |
| 350 | Live workspace minimap | Included | Studio's vertical section markers track visible panels and scroll to the selected panel. |
| 351 | Native Android app | Optional | Native Android Java client, manifest, resources, build script and signed preview APK. Requires a running companion server. |
| 352 | Android home-screen widgets | Optional | Add the Venom Agent home widget for the last synced status and a shortcut to the app. |
| 353 | Telegram Mini App dashboard | Optional | The companion serves a Telegram Mini App. Signed owner launches can monitor missions, submit tasks and hand off notes. |
| 354 | Telegram voice commands | Optional | Private Telegram voice messages use local faster-whisper weights for plan and calculation commands. |
| 355 | Telegram mission progress notifications | Optional | An opt-in bot listener sends mission status changes to the configured Telegram owner. |
| 356 | Remote approval via Telegram | Optional | Private owner-only approval buttons check the current pending action and reject stale callbacks. |
| 357 | Android share menu | Optional | Android accepts shared text and images into the native companion for review. |
| 358 | Mobile document scanner | Optional | Camera or supplied image to /scan for contrast enhancement and optional four-corner correction. Requires Pillow on the host. |
| 359 | Cross-device clipboard | Optional | Manually send and receive project text with a paired device. Clipboard reads expire after ten minutes. |
| 360 | Desktop mission monitoring from Android | Optional | Pair with monitor access to view recent server missions and open their results on Android. |
| 361 | Temporary sessions | Included | run.py --temporary creates a clean, disposable workspace with automatic backups and remote services disabled. |
| 362 | Application-specific permissions | Included | Add tool names or app aliases such as app:editor to project restrictions in Privacy. |
| 363 | Privacy zones | Included | Mask literal phrases in outgoing model text and hide selected rectangles in VenomDive still frames before export. |
| 364 | Budget enforcement | Included | Runtime enforces call limits and a conservative rolling text-model spend estimate using configured prices. Image requests are blocked under a price cap. |
| 365 | Network destination permissions | Included | Restrict model and tool network hosts per project, in addition to the operator's web allowlist. |
| 366 | Action preview | Included | Approval cards, Master dry runs and VenomDive show the proposed operation before execution. |
| 367 | Session isolation | Included | Each project has scoped records. Temporary mode uses a separate database. The owner controls all projects. |
| 368 | Automatic inactivity locking | Included | Configure inactivity minutes in Privacy to clear this tab's session key and return to the connection screen. |
| 369 | Device authorization dashboard | Included | Issue scoped companion keys, see last use and expiry, and revoke access per project. |
| 370 | Encrypted backups | Optional | Privacy exports an encrypted whole-database backup. restore.py validates and restores it in a new folder. Requires cryptography and SQLite serialization support. |
| 371 | Agent Builder Studio | Included | Studio → Knowledge and Agents let you create, customize, package, inspect and install instruction-based agents. |
| 372 | Autonomous Development Studio | Optional | Studio → Code uses /develop for candidate edits, static checking, a correction attempt, diffs and Python test generation. Review and apply locally. |
| 373 | Personal Cloud Computer | Optional | cloud/ supplies a self-hosted Docker desktop with Firefox, a terminal, persistent project storage and a private noVNC connection. |
| 374 | AI Intelligence Router | Optional | Adaptive Auto routing uses recorded success and latency, subject to configured role preferences and available providers. |
| 375 | Master Mission Mode | Included | Master plans, assigns, checks and commits a bounded mission graph, with optional model steps and review gates. |
| 376 | Action impact scoring | Included | Master assigns a visible impact score using the operation category and checkpoint policy. |
| 377 | Decision simulation | Included | /decide runs 2,000 reproducible gain or loss trials per supplied scenario and ranks the results. |
| 378 | Assumption tracker | Included | Master saves a project assumption list for inspection and editing. |
| 379 | Constraint solver | Included | /solve searches subsets of up to 16 options under budget, exclusion, required-item and dependency constraints. |
| 380 | Conflict resolution | Included | Resolve contradictory notes in Knowledge, reopen older values, or model mutually exclusive choices with /solve. |
| 381 | Priority inheritance | Included | Higher priority propagates to prerequisites within Master and when enqueuing dependent missions. |
| 382 | Resource forecasting | Included | /forecast estimates time and model token use from recent successful work and call records. |
| 383 | Opportunity detection | Included | The overview and /forecast identify repeated prompts as automation candidates. |
| 384 | Decision checkpoints | Included | Master pauses at checkpoint steps and displays their definition before continuation. |
| 385 | Strategy switching | Included | A failing read-only step may switch to an explicit fallback and repeat its output check. |
| 386 | Duplicate action prevention | Included | Project request IDs deduplicate submissions. Master rejects duplicate output paths and records completed steps. |
| 387 | Infinite loop detection | Included | Cycle detection, iteration limits and repeated tool-call checks stop unbounded execution. |
| 388 | Automatic retry timing | Included | Master retries recoverable read failures up to three times at exponentially increasing intervals. |
| 389 | Partial execution recovery | Included | Resume safe checkpoints and retry only failed Independent actions. Indeterminate external writes require review. |
| 390 | State consistency checker | Included | Quality → Check workspace checks SQLite integrity, asset digests, task chains, mission files and approvals. |
| 391 | Transaction-based execution | Included | Master stages text writes, checks file versions and commits them in one SQLite transaction. External calls remain outside it. |
| 392 | Precondition verification | Included | Prerequisites, required file existence and required input text are checked before execution. |
| 393 | Post-execution testing | Included | Master must conditions validate each step result. Static QA and screenshot checks are separate tools. |
| 394 | Execution timeout manager | Included | Mission time limits stop subsequent steps and bound model calls. In-flight OS or network operations may finish. |
| 395 | Failure isolation | Included | Independent and unrelated Master branches keep separate outcomes so a failed step need not stop unrelated work. |
| 396 | Memory sources | Included | Notes store origin text, creation or update time, and optional mission references. |
| 397 | Conflicting memory detection | Included | Detects conflicting structured facts written as key = value, key followed by a colon, or key is value. |
| 398 | Outdated information identification | Included | Flags notes older than 90 days and those within a week of expiry. Automatic model context omits these. |
| 399 | Memory importance decay | Included | Relevance scoring halves a note's importance every 60 days while preserving its original rank. |
| 400 | Memory relationship visualization | Included | Knowledge → Connections visualizes associations between project memories. |
| 401 | Selective memory sharing between agents | Included | Restrict individual notes to selected agent roles for automatic context and recall. |
| 402 | Memory import and export | Included | Export notes as JSON or merge a package of up to 500 records with duplicate checks. |
| 403 | Memory revision history | Included | Editing a note appends a revision. Inspect and restore revisions from Knowledge. Deleting a note removes its history. |
| 404 | Context-dependent personality preferences | Included | Store style instructions by role, or override them with a role and mode pair. |
| 405 | Automatic project knowledge summaries | Included | The project knowledge summary combines current tasks, files, non-conflicting shared notes and review flags. |
| 406 | Autonomous QA engineer | Included | /qa automatically checks project code for supported syntax, merge markers, common Python issues and architecture rules. Execution tests are separate. |
| 407 | Visual regression engine | Optional | /regression compares two screenshots with a configurable changed-pixel threshold. Requires Pillow. |
| 408 | Dependency health dashboard | Included | Code → Dependency status checks requirements.txt against installed Python packages. Version constraints use packaging when installed. |
| 409 | API mock server | Included | Code creates and removes keyed loopback JSON mock routes with an HTTP response code. |
| 410 | Database relationship visualizer | Included | Code → Inspect tables infers relationships from id and matching table_id columns on CSV or JSON imports. |
| 411 | Natural language SQL | Included | /query translates supported list, filter and aggregation phrases to parameterized SELECT queries on temporary tables. |
| 412 | Automatic changelog tracking | Included | Every new workspace file revision records a change. /changes and Studio show the history. |
| 413 | Code ownership mapping | Optional | The Git owners view counts attributed lines by author in the local repository. Requires Git. |
| 414 | Offline development environment | Included | Edit, compare, version and check local workspace code offline. Git and sandbox execution require extra tools. |
| 415 | Architecture violation detection | Included | Detect forbidden imports using path-prefix and import-prefix rules for Python and supported JavaScript syntax. |
| 416 | Cross-device task handoff | Optional | Handoff messages open as editable drafts in the target workspace. Requires a connected client. |
| 417 | Notification synchronization | Optional | Mission state and recent alerts synchronize through polling while a companion is open. Android notifications require OS permission. |
| 418 | Battery-aware execution | Optional | Android checks battery charge and adapts refresh timing. Supported browsers also reduce background work on low battery. |
| 419 | Network-aware operation | Included | Connection-aware refresh and retry in the dashboard. The Android companion also checks network availability. |
| 420 | Device capability detection | Included | Devices reports host, runtime, dependency and browser API availability. Detection does not grant permissions. |
| 421 | Offline mission queue | Included | Keep up to 20 pending dashboard missions after confirmation and resubmit on reconnect. Android has a persistent foreground retry queue. |
| 422 | Bluetooth device integration | Optional | Devices reads battery percentage from a user-selected Web Bluetooth peripheral with the standard Battery Service. |
| 423 | Desktop system tray integration | Optional | TRAY=1 starts an optional pystray menu for the dashboard and VenomDive on supported desktops. |
| 424 | Android Quick Settings tile | Optional | Android Quick Settings tile opens the native companion after the tile is added. |
| 425 | Global keyboard shortcuts | Optional | GLOBAL_KEYS=1 enables Ctrl Alt V and Ctrl Alt D with pynput on supported desktops. In-app shortcuts work independently. |
| 426 | Storyboard generation | Optional | /storyboard produces numbered illustrated panels and a shot list from text beats with Pillow. |
| 427 | Intelligent scene composition | Optional | The storyboard chooses framing, light and placement from scene cues. /thumbnail places text over the quieter half of an image. |
| 428 | Consistent original characters | Optional | A name deterministically selects the same original illustrated character design and color across storyboard panels and runs. |
| 429 | Automatic video subtitles | Optional | /captions produces an SRT attachment from speech using a locally installed faster-whisper model. |
| 430 | Video scene detection | Optional | /scenes uses FFmpeg to find scene changes and exports a timestamp CSV. |
| 431 | Background removal | Optional | /cutout removes an edge-connected background with tolerance. Optional rembg enables segmentation. |
| 432 | Thumbnail generation | Optional | /thumbnail crops an image and composes a title on a 1280 × 720 cover with Pillow. |
| 433 | Interactive infographics | Included | /infographic converts a two-column CSV into a standalone interactive HTML bar chart. |
| 434 | Color palette extraction | Optional | /palette extracts dominant colors and produces a swatch sheet and hex codes with Pillow. |
| 435 | Brand identity generation | Optional | /brand generates a monogram, visual identity sheet and machine-readable color specification with Pillow. |
| 436 | Split workspace profiles | Included | Switch projects or detach panels in separate windows. Profiles separate data and preferences under one owner. |
| 437 | Workspace snapshots | Included | Snapshot current files, roles, tasks, notes and selected preferences. Restore into a new project. |
| 438 | Project health score | Included | Project health averages available task completion, mission success and memory freshness indicators. |
| 439 | Interactive dependency tree | Included | Expand task dependencies in the overview tree and navigate to their task controls. |
| 440 | Universal drag and drop | Included | Drop local files across dashboard views for review and upload. Reorder workflow steps by dragging. |
| 441 | Command history suggestions | Included | Type in the composer for matching past commands. The Studio terminal recalls recent input. |
| 442 | Custom dashboard widgets | Included | Select built-in dashboard widgets per project and save the layout. |
| 443 | Live collaboration cursors | Optional | Canvas polls shared cursor positions for up to 30 active participants. Open another session or a paired browser to collaborate. |
| 444 | Collaborative annotations | Included | Click the project canvas to leave a positioned annotation. Collaborating clients receive saved annotations on refresh. |
| 445 | Workspace templates | Included | Launch, Development, Research and Design templates create projects with linked tasks and a starter file. |
| 446 | Agent Studio | Included | Studio combines agent design, local roles, style overrides, sharing, model routing and mission controls. |
| 447 | Intelligent Model Fusion | Optional | Fusion uses two to four models on Auto, ranks candidates by evidence or overlap, then requests a synthesis. |
| 448 | Agent Marketplace | Included | A workspace-local marketplace includes starter agents, review, install, publish and JSON exchange. No public registry is hosted. |
| 449 | Autonomous Mission Control Center | Included | Studio and Activity show active missions, queue links, deadlines, reviews, recovery, task dependencies, project health and repeated work. |
| 450 | Evolution Engine | Planned | No model training or automatic rewrites. |
| 451 | VenomDive command strip | Included | Open the integrated controller on a dashboard page with Alt V or use VenomDive in the sidebar. |
| 452 | Current-tab browser extension | Optional | Optional unpacked Chromium extension runs in the tab you activate using activeTab and scripting. |
| 453 | Control picker | Included | Targets lists up to 150 named controls and supports selecting an item by its displayed number. |
| 454 | Local phrase matching | Included | Find my settings and similar phrases can highlight a uniquely matching label without a model. |
| 455 | Live highlight | Included | An outlined caption tracks the selected element while it remains on the page. |
| 456 | Reviewed click | Included | A confirmed click runs once on the selected element. A click does not guarantee a website outcome. |
| 457 | Reviewed text entry | Included | Preview the new value before replacing a plain text or search field or a text area. |
| 458 | Text undo | Included | Revert the last edit after review while the same field still has the value that was inserted. |
| 459 | Stale target detection | Included | Review again if a label, destination, field value or target node has changed. |
| 460 | Dive command chains | Included | Separate up to eight actions with then. Confirm each click and edit. |
| 461 | In-page navigation | Included | Find page text and scroll up, down, to the top or to the bottom. |
| 462 | Session interruption | Included | Pause, cancel a pending step with Esc or press Esc twice to close. Submitted missions have their own controls. |
| 463 | Tab action history | Included | Inspect the last 20 local action messages during the current controller session. |
| 464 | Voice commands and reading | Optional | Use available browser speech recognition to dictate commands and speech synthesis to read selected text. |
| 465 | Reviewed model guidance | Optional | In the dashboard, send a question and control names after review. The model can suggest a highlight only. |
| 466 | Controller mission launch | Included | Run /brief or another Agent mission from the dashboard controller after confirmation. |
| 467 | Practice notebook | Included | Try commands on the Title and Note fields. Save real Markdown revisions in Files. |
| 468 | Live screen preview | Optional | Request a single shared surface with browser permission. No live feed goes to the model. |
| 469 | Freeze and release | Optional | Freeze one frame and stop all tracks of the shared stream. |
| 470 | Screenshot markup | Included | Open an image and place up to 20 numbered markers. Undo or clear marks before saving. |
| 471 | Saved captures | Included | Store a marked frame as a JPEG in Dive frames under Files. |
| 472 | Vision draft | Optional | Prepare an unsent Vision request with the saved frame. Starting it requires a suitable model. |
| 473 | Independent command mode | Included | Preserve successful results and skip commands that require a missing previous output. |
| 474 | Recovery shortcuts | Included | /preflight previews commands, /recover lists incomplete runs and Review incomplete steps prepares a new draft. |
| 475 | Verified expense follow-ups | Included | Use exact cents for supported totals, highest, lowest and ties. Consult the event for the saved source revision. |
| 476 | Ghost Cursor | Included | Open VenomDive and use Ghost Save note to preview a pointer without clicking. |
| 477 | Website Layout Adaptation | Included | Learned targets use labels and stable attributes to suggest replacements. Select and confirm a changed target. |
| 478 | Cross-Tab Workflows | Optional | Use the desktop Chromium extension options to queue up to eight commands across tabs with VenomDive already active. Check each step. |
| 479 | Visual Action Path | Included | Use Path Title then Save note for a numbered route preview. Esc dismisses the overlay. |
| 480 | Smart Waiting | Included | Wait ready and Wait for Title poll visible controls and busy indicators for up to 15 seconds. |
| 481 | Browser Workspace Profiles | Optional | Personal, Research and Development keep separate tab lists and in-memory workflows in extension options. Browser logins remain shared. |
| 482 | Page-to-Spreadsheet | Included | Export table 1 downloads a visible HTML table as an XLSX with plain text cells. Use the extension on other sites. |
| 483 | Interactive Browser Teaching | Included | Teach Publish, click a safe control and choose Remember. The name is held in this controller session. |
| 484 | Website Accessibility Assistant | Included | Landmarks and Next heading move focus among visible page regions and headings. |
| 485 | Floating Mini Browser | Optional | Venom OS → Mini browser shows a movable, resizable view of a chosen tab using browser display capture. Viewing only. |
| 486 | Task Difficulty Classification | Included | Review draft estimates quick, standard or complex work. Auto can route by tier if models are configured. |
| 487 | Context Relevance Inspector | Optional | Mission → Context shows redacted matching notes, retrieval scores and glossary terms for supported model conversations. |
| 488 | Answer Freshness Detection | Included | Context flags time-sensitive language and older reference dates or attachments. No live fact checking. |
| 489 | Model Compatibility Checker | Optional | Intelligence reads a configured provider catalog on request or uses model capability overrides. Missing capabilities stay unknown. |
| 490 | Adaptive Response Length | Optional | Send a length preference with supported model conversations based on task complexity and explicit wording. |
| 491 | Personal Vocabulary Learning | Included | Intelligence suggests recurring acronyms and names. Approve definitions for use in project prompts. |
| 492 | Missing Information Detection | Included | Review draft flags absent attachments, recipients, dates, target languages or debugging details using rules. |
| 493 | Automatic Prompt Testing | Optional | /prompttest compares 2–5 variants with required and excluded phrases using a configured model. Writes JSON scores. |
| 494 | Conversation Branch Merging | Included | /merge combines 2–6 completed missions and ancestors in a deduplicated Markdown result. Follow up on the new mission. |
| 495 | Knowledge Update Suggestions | Included | Review conflicting and aging memory entries in Intelligence and open Memory to edit them. |
| 496 | Figma-to-Code Workflow | Included | /figma converts attached Figma JSON into HTML, CSS and layer notes. Images and vector artwork need original assets. |
| 497 | Live Mobile Preview | Included | Preview local HTML and inline CSS at phone and tablet sizes. Tracks saved revisions until edited. Scripts and external requests disabled. |
| 498 | Automatic API Documentation | Included | /apidocs generates OpenAPI and Markdown drafts from literal Python route decorators and common Express routes. |
| 499 | Database Query Optimizer | Included | /sqlplan uses SQLite EXPLAIN QUERY PLAN on attached schema in memory to suggest indexes and highlight scans. No live database changes. |
| 500 | Code Complexity Heatmap | Included | Release shows Python function branch estimates and JavaScript or TypeScript file estimates. |
| 501 | Unused Code Detector | Included | /unused flags Python imports, functions and unreferenced assets for manual review. Dynamic use can be missed. |
| 502 | Automatic Design System | Included | /designkit generates CSS variables and an HTML component sample from project colors and font sizes. |
| 503 | Build Size Analyzer | Included | /sizes and Release show file sizes and large compressed entries in ZIP, APK, JAR, AAB and wheel files. |
| 504 | Version Compatibility Matrix | Optional | /compat compares Python 3.10–3.15 with project constraints and locally installed package metadata using packaging. |
| 505 | Release Readiness Dashboard | Included | Release summarizes source findings, recent QA mission outcomes, dependency rules, tasks and pending work. Refresh to recheck. |
| 506 | QR Device Pairing | Optional | Enable the companion port and install qrcode. Generate a two-minute one-use invitation with selected permissions in Devices. |
| 507 | Telegram Mission Cards | Optional | Configured owner receives private job status cards and can request /mission ID with applicable actions. |
| 508 | Telegram File Delivery | Optional | The configured private owner can request a generated output from its mission card. |
| 509 | Android Floating Assistant | Optional | Opt in to Android overlay permission for a draggable shortcut to the companion. |
| 510 | Voice Message Replies | Optional | Telegram Voice reply uses local FFmpeg with flite and Opus. Android read-aloud uses device speech synthesis. |
| 511 | Notification Action Buttons | Optional | Android mission notifications support review and permitted pause or resume actions when synchronized. |
| 512 | Android Lock-Screen Controls | Optional | Opt in to a limited pause action on the lock screen. Android OS notification policy applies. Resume requires unlock. |
| 513 | Tablet Desktop Mode | Optional | The native companion uses two panes on screens at least 720 dp wide. Venom OS windows support tablet touch. |
| 514 | Telegram Daily Reports | Optional | Configure TELEGRAM_DAILY_UTC for a private once-daily activity summary while the listener is running. /daily requests one immediately. |
| 515 | Device Presence Detection | Included | Devices shows last sync and online, away, never synced or expired states for paired clients. |
| 516 | Animated Venom Liquid Core | Included | Procedural animated contours respond to voice level and mission activity. Switch the home screen to particles in Themes. |
| 517 | Interactive Wallpaper Engine | Included | The Venom OS background follows pointer movement, task activity and completion ratio. Honors reduced motion. |
| 518 | 3D Agent Command Center | Included | Agents shows roles projected from a rotating 3D sphere. Select a role to inspect work or draft a new mission. |
| 519 | Live Resource Rings | Optional | Project tokens use a rolling 24-hour display target. CPU and RAM use psutil, GPU uses a compatible nvidia-smi sensor. Missing values show a dash. |
| 520 | Dynamic Island Assistant | Included | Click the status pill to expand current and recent missions, refreshed from the host. |
| 521 | AI Face Expressions | Included | The core reacts to voice, active work, review, success and failure. Disable the face in Themes. |
| 522 | Custom Startup Animation Editor | Included | Themes lets you preview and save startup text, movement, duration and default view in this browser. |
| 523 | Cinematic Mission Replay | Included | Play, pause, seek and change speed through recorded mission events without repeating actions. |
| 524 | Theme Marketplace | Included | A local palette gallery and editor with validated theme JSON import and export. No hosted store. |
| 525 | Venom OS Interface | Included | Open the dock, widgets and multiple movable, resizable windows. Narrow screens use one visible app at a time. |
