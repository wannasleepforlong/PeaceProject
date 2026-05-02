# MiroFish: A Multi-Agent Swarm Intelligence Framework for Social Simulation and Predictive Modeling

---

**Authors:** MiroFish Team

**Affiliation:** Shanda Group

---

## Abstract

Traditional predictive modeling methods—ranging from statistical time-series forecasting to survey-based opinion polling—face fundamental limitations in capturing emergent social dynamics, cascading behavioral feedback loops, and the counterfactual reasoning required for strategic decision-making. This paper presents MiroFish, an open-source swarm intelligence engine that leverages large language model (LLM)-powered multi-agent simulation to forecast real-world social outcomes. MiroFish implements a five-stage pipeline: (1) automated knowledge graph construction using GraphRAG over textual seed data and live news sources; (2) programmatic generation of richly parameterized agent personas from knowledge graph entities; (3) dual-platform parallel simulation across simulated Twitter and Reddit environments using the OASIS engine, with dynamic temporal memory updates; (4) report generation via a ReACT-pattern reasoning agent equipped with multi-dimensional retrieval tools; and (5) post-simulation deep interaction through structured agent interviews and conversational report interrogation. The framework supports multi-LLM provider load-balancing, long-term agent memory via Zep Cloud, and evidence-aware forecasting with heuristic baseline projections across multiple time horizons. We demonstrate the system through case studies in public opinion simulation and literary prediction, and discuss its applicability to financial forecasting, political scenario planning, and policy impact assessment. MiroFish establishes a general-purpose sandbox for zero-risk rehearsal of complex social phenomena, while we identify current limitations in token cost, simulation fidelity, and scalability.

**Keywords:** multi-agent simulation, swarm intelligence, large language models, GraphRAG, social simulation, predictive modeling, knowledge graphs, agent-based modeling

---

## 1. Introduction

### 1.1 The Limits of Traditional Forecasting

Predicting the arc of complex social phenomena—public opinion shifts during geopolitical crises, the viral trajectory of breaking news narratives, or the outcome of policy interventions—has historically been the domain of econometric models, expert elicitation, and opinion polling. Each of these approaches carries structural constraints. Statistical models require stationarity assumptions that rarely hold during periods of rapid social change. Expert judgment is susceptible to cognitive biases including anchoring and overconfidence [1]. Survey methods capture static snapshots but cannot model the recursive interplay between media coverage, public sentiment, and elite signaling that characterizes modern information ecosystems [2].

The core challenge is that social outcomes emerge from *interaction*: thousands of individuals with heterogeneous beliefs, social positions, and personalities respond to shared stimuli, influence one another through communication networks, and collectively produce macro-level patterns that no single-actor model can derive. Agent-based modeling (ABM) has long promised to bridge this gap, but traditional ABM systems have been constrained by the need for hand-crafted behavioral rules, limited agent heterogeneity, and the absence of naturalistic linguistic behavior [3].

### 1.2 LLMs as a Catalyst for Realistic Agent Simulation

The emergence of large language models (LLMs) fundamentally alters the feasibility landscape for social simulation. Unlike rule-based agents that execute deterministic scripts, LLM-powered agents can reason about context, generate natural language content, adopt consistent personas, and adapt their behavior in response to evolving circumstances [4, 5]. Recent work has demonstrated that LLM agents can reproduce known social science findings [6], engage in cooperative and competitive strategic behavior [7], and generate emergent social phenomena that mimic real-world dynamics [8, 9].

However, translating LLMs' generative capabilities into a *predictive* engine for real-world outcomes requires solving a constellation of interdependent problems: how to populate a simulation with a representative agent population grounded in real-world data; how to structure agent memory such that simulated interactions accumulate into meaningful temporal dynamics; how to configure simulation parameters that produce realistic activity patterns; and how to synthesize simulation traces into actionable forecasts. Existing frameworks address subsets of these challenges but none provides an integrated, end-to-end pipeline for real-world predictive simulation [10, 11].

### 1.3 MiroFish: Design Goals and Contributions

MiroFish is an open-source swarm intelligence engine designed to reduce the gap between seed data (news articles, policy documents, literary texts) and actionable forecasts. Its design philosophy rests on three principles. **Generality:** the system accepts arbitrary textual seed material and a natural-language simulation requirement, without domain-specific schemas or hand-authored agent rules. **Automation:** the transition from raw text to running simulation requires no manual parameter tuning—LLMs generate ontology schemas, agent profiles, and simulation configurations programmatically. **Interaction depth:** users can inspect, interview, and converse with simulated agents and the report-generation agent after simulation completion.

This paper makes the following contributions:

1. A comprehensive five-stage pipeline architecture for LLM-driven social simulation, encompassing graph construction, environment setup, parallel simulation, report generation, and post-simulation interaction.
2. An ontology-driven approach to agent persona generation that maps knowledge graph entities to richly parameterized social media profiles with demographic details, personality traits (MBTI), behavioral tendencies, and stance configurations.
3. A ReACT-pattern report generation agent augmented with multi-dimensional retrieval tools—InsightForge for deep semantic analysis, PanoramaSearch for temporal breadth, QuickSearch for fast retrieval, and interview capabilities for direct agent interrogation.
4. An evidence-aware prediction layer that ingests live and historical news data, normalizes signals across escalation/de-escalation dimensions, and produces heuristic probability baselines for multi-horizon forecasting.
5. Open-source reference implementations of all components under the AGPL-3.0 license, with full support for multi-LLM provider load-balancing and Docker-based deployment.

---

## 2. Related Work

### 2.1 Agent-Based Social Simulation

Agent-based social simulation has a rich history spanning computational sociology, political science, and epidemiology. Seminal systems include Epstein and Axtell's Sugarscape [12], which demonstrated emergent social stratification from simple agent rules, and Schelling's segregation model [13], which showed how mild individual preferences produce macro-level separation. These classical approaches encode agent behavior as hand-authored if-then rules, limiting both behavioral richness and the scope of scenarios they can address.

More recent ABM platforms—NetLogo [14], MASON [15], and GAMA [16]—provide sophisticated modeling environments but still require domain experts to author agent decision logic. The cognitive realism of these agents is bounded by the modeler's ability to anticipate relevant behavioral strategies.

### 2.2 LLM-Powered Multi-Agent Frameworks

The application of LLMs to multi-agent simulation has accelerated dramatically since 2023. Park et al. introduced Generative Agents [8], demonstrating that LLM-powered agents with memory streams can produce believable social behaviors in a sandbox environment. The CAMEL framework [7] established structured role-playing between LLM agents for task completion, introducing inception prompting and agent specialization. OASIS (Open Agent Social Interaction Simulations) [9], developed by the CAMEL-AI team, extended this paradigm to social media simulation, modeling Twitter and Reddit environments with scalable agent populations that post, comment, repost, and form social connections.

ChatDev [17] demonstrated that LLM agents could collaborate on software engineering tasks through structured communication phases. AgentVerse [18] provided a general framework for multi-agent task solving. MetaGPT [19] introduced standardized operating procedures for multi-agent software development teams. These frameworks focus primarily on task completion rather than social simulation and predictive modeling.

### 2.3 GraphRAG and Knowledge Graphs for Simulation

Retrieval-augmented generation (RAG) has emerged as a critical technique for grounding LLM outputs in factual data [20]. GraphRAG extends this paradigm by structuring retrieved information as knowledge graphs, enabling structured queries over entity relationships, multi-hop reasoning, and temporal awareness [21]. Recent implementations leverage vector stores, graph databases, and hybrid search strategies to provide context-aware retrieval for LLM agents.

The integration of knowledge graphs with agent simulation is relatively nascent. MiroFish's approach—constructing a typed knowledge graph from seed text, populating it with entities and relationships via LLM extraction, and using it as the authoritative source for agent persona generation and report retrieval—represents a novel synthesis of GraphRAG and social simulation architectures. Zep Cloud provides the underlying graph storage with support for typed entities, temporal edges (valid_at, invalid_at, expired_at), and hybrid semantic + BM25 + cross-encoder search [22].

### 2.4 Public Opinion Modeling and Social Forecasting

Computational approaches to public opinion modeling span sentiment analysis of social media [23], agent-based simulation of opinion dynamics [24], and Bayesian forecasting from polling data [25]. Traditional sentiment analysis identifies current attitudes but cannot project their evolution under counterfactual conditions. Opinion dynamics models (e.g., bounded confidence, social impact theory) capture theoretical mechanisms but operate at high levels of abstraction. Prediction markets and forecasting tournaments [1] aggregate human judgment but require ongoing participant engagement and do not scale to arbitrary scenarios.

The combination of LLM agents with real-world seed data, dynamic memory, and structured retrieval tools—as embodied in MiroFish—offers a complementary approach: simulation-based forecasting that generates testable trajectory hypotheses from first principles.

---

## 3. System Architecture and Methodology

MiroFish implements a five-stage processing pipeline, illustrated conceptually in Figure 1. Each stage is described in detail below.

```
+-----------------+     +-----------------+     +-----------------+
|    (1) Graph    | --> |    (2) Env      | --> |   (3) Dual      |
|    Building     |     |    Setup        |     |  Simulation     |
| - Ontology gen  |     | - Entity read   |     | - Twitter env   |
| - Zep GraphRAG  |     | - Profile gen   |     | - Reddit env    |
| - News ingest   |     | - Config gen    |     | - Action logging|
| - Memory inject |     | - Persona setup |     | - IPC server    |
+-----------------+     +-----------------+     +--------+--------+
                                                          |
                                                          v
+-----------------+     +---------------------------------+
|    (5) Deep     | <-- |        (4) Report Gen           |
|  Interaction    |     | - ReACT agent reasoning         |
| - Agent chat    |     | - InsightForge retrieval        |
| - Report chat   |     | - PanoramaSearch                |
| - Interviews    |     | - Agent interviews              |
+-----------------+     | - Section-by-section generation |
                        +---------------------------------+

Figure 1. MiroFish five-stage processing pipeline.
```

### 3.1 Stage 1: Graph Building

The graph building stage transforms unstructured seed material into a structured, queryable knowledge graph that serves as the semantic foundation for all subsequent stages.

**Ontology Generation.** Given a simulation scenario (e.g., "simulate public opinion in Country A regarding a diplomatic incident with Country B"), the system first generates an ontology specification via LLM. The `OntologyGenerator` prompts the LLM to produce exactly ten entity types—eight domain-specific types (e.g., GovernmentAgency, MediaOutlet, Student, Professor, Journalist, Official, University, PublicFigure) and two universal fallback types (Person, Organization). Similarly, the LLM generates six to ten edge types (e.g., EMPLOYS, STUDIES_AT, REPORTS_ON, CRITICIZES, SUPPORTS) that capture the semantic relationships relevant to the scenario. This ontology is validated and post-processed to respect Zep API constraints before being applied to the knowledge graph.

**GraphRAG Construction.** The system uses Zep Cloud as its graph database and retrieval engine. A standalone graph is created with an identifier derived from the project context. The generated ontology is applied programmatically: entity models and edge models are dynamically constructed as Pydantic subclasses from the ontology specification and registered with the Zep graph via the `set_ontology()` API call.

**Text Ingestion and Evidence Injection.** Seed text—whether from user-uploaded documents (PDF, Markdown, TXT), auto-generated scenario descriptions, or news articles—is split into overlapping chunks (default 500 characters with 50-character overlap). Chunks are batched (default batch size of 3) and sent to Zep as `EpisodeData` objects. The system polls each episode's processing status with exponential backoff until all episodes are complete.

In parallel, the graph builder can optionally ingest real-world evidence through two channels:
- **Live News:** Uses NewsAPI to fetch recent articles relevant to the country pair and scenario, with LLM-generated smart search queries that optimize for relevance.
- **Historical News:** Uses GDELT's Global Knowledge Graph (GKG) to retrieve historical articles filtered by country codes, military themes, and tone, with composite scoring based on mention frequency and tone magnitude.

Each news article is normalized into an `EvidenceSignal` object with fields for signal type (escalatory, de-escalatory, mixed), severity, reliability weight, recency weight, and composite evidence score. These evidence signals are injected into the graph as structured episodes and also serve as input to the heuristic forecasting baseline described in Section 3.4.

**Algorithm 1: Graph Building**
```
Input:  Text corpus T, Ontology O, Country pair (C1, C2), 
        Optional: news flags (use_live, use_historical)
Output: Graph identifier G_id, enriched graph data D_g

1:  G_id ← Zep.create_graph("mirofish_" + random_hex())
2:  Zep.set_ontology(G_id, O) 
    // Dynamically generates typed entity/edge models from O
3:  chunks ← split_text(T, chunk_size=500, overlap=50)
4:  for each batch B ⊂ chunks do
5:      Zep.add_episodes(G_id, B)
6:  done
7:  wait_for_all_episodes_processed(G_id, timeout=600s)
8:  if use_live then
9:      queries ← LLM_generate_search_queries(C1, C2, scenario)
10:     articles ← NewsAPI.fetch(queries)
11:     evidence ← normalize_and_score(articles, C1, C2)
12:     Zep.add_episodes(G_id, format_evidence_batches(evidence))
13: end if
14: if use_historical then
15:     gkg_data ← GDELT.fetch_month(C1, C2)
16:     evidence_hist ← normalize_and_score(gkg_data, C1, C2)
17:     Zep.add_episodes(G_id, format_evidence_batches(evidence_hist))
18: end if
19: D_g ← {nodes: fetch_all_nodes(G_id), edges: fetch_all_edges(G_id)}
20: return (G_id, D_g)
```

### 3.2 Stage 2: Environment Setup

The environment setup stage translates the knowledge graph into executable simulation assets: agent profiles and simulation configuration.

**Entity Reading and Filtering.** The `ZepEntityReader` retrieves all nodes from the graph and filters them to identify "defined entities"—nodes that have been assigned custom type labels beyond the generic "Entity" and "Node" tags. For each such entity, the reader enriches the node information with its incident edges, associated target nodes, and temporal metadata. This produces a `FilteredEntities` collection containing structured entity objects with attributes, summaries, and relationship context.

**Profile Generation.** The `OasisProfileGenerator` converts filtered entities into agent profiles compatible with the OASIS simulation engine. Profile generation follows a dual-strategy approach based on entity type classification:

- **Individual entities** (Student, Professor, Person, PublicFigure, Journalist, Official, Activist) receive detailed character personas. The LLM prompt instructs the model to generate a 2,000-character persona description including: basic demographics (age, gender, MBTI personality type, nationality), professional background, core beliefs and values, personality traits and behavioral tendencies, communication style, interests and topical focus, social media usage patterns, and predicted stance toward the simulation scenario.
- **Group entities** (University, Organization, GovernmentAgency, MediaOutlet, Company, NGO, Institution) receive representative account personas that characterize the organization's institutional voice, communication strategy, audience, and organizational interests.

Each profile is additionally assigned platform-specific metadata: Reddit profiles receive karma scores and creation dates; Twitter profiles receive follower counts, friend counts, and status counts. All profiles carry demographic attributes (age, gender, MBTI, country, profession) and interest topic lists.

The profile generator implements a multi-LLM pool architecture. When multiple LLM provider configurations are supplied (via `LLM_API_KEY_1`, `LLM_API_KEY_2`, etc.), the generator distributes profile generation across available providers, randomly selecting a provider for each profile. This architecture serves three purposes: it distributes load across rate limits, it injects behavioral diversity through model-level variation, and it provides redundancy against individual provider failures. Profile generation executes in parallel via `ThreadPoolExecutor` with configurable worker counts.

**Simulation Configuration Generation.** The `SimulationConfigGenerator` produces a comprehensive `SimulationParameters` configuration through a multi-step LLM pipeline, avoiding single-prompt token overflow:

1. **Time Configuration:** Total simulation hours, minutes represented per round, agents activated per hour range, and hourly activity patterns (dead hours 0-5, morning 6-8, work hours 9-18, peak 19-22, night 23) with per-period activity multipliers.
2. **Event Configuration:** Hot topic keywords, narrative direction, and initial posts that seed the simulation with stimulus events. Each initial post specifies a poster entity type to enable automatic agent assignment.
3. **Agent Activity Configurations** (batched, 15 agents per batch): Individual behavioral parameters including activity level (0.0-1.0), posts per hour, comments per hour, active hour ranges, response delay bounds, sentiment bias (-1.0 to +1.0), stance (supportive/opposing/neutral/observer), and influence weight relative to the agent population.
4. **Platform Configuration:** Platform-specific parameters including recommendation algorithm weights (recency, popularity, relevance), viral propagation thresholds, and echo chamber effect strength.

When LLM generation fails or exceeds token limits, a rule-based fallback generator assigns sensible defaults stratified by entity type (e.g., Officials: low activity, work-hour schedule, high influence; Students: high activity, evening peak, low influence; Media: moderate activity, all-day schedule).

### 3.3 Stage 3: Simulation

The simulation stage executes the generated configuration as a dual-platform parallel simulation.

**Parallel Architecture.** Simulation runs Twitter and Reddit environments simultaneously using Python's asyncio concurrency model. Each platform receives the same agent population converted to platform-native formats (Twitter CSV profiles, Reddit JSON profiles). The simulation runner launches the execution script (`run_parallel_simulation.py`) as a subprocess with `start_new_session=True`, enabling clean process group termination.

**Activity Scheduling.** Agent activation follows a hierarchical scheduling scheme. At each round, the system determines the simulated hour and applies a global activity multiplier based on the time period (dead=0.05×, morning=0.4×, work=0.7×, peak=1.5×, night=0.5×). Within each period, individual agents are selected according to their per-agent active hour ranges and activity levels. This produces realistic diurnal patterns with concentrated social media activity during evening hours and near-zero activity during early morning hours.

**Action Space.** On the Twitter platform, agents can perform: `CREATE_POST`, `LIKE_POST`, `REPOST`, `QUOTE_POST`, `FOLLOW`, and `DO_NOTHING`. On the Reddit platform, the action space extends to include: `CREATE_COMMENT`, `LIKE_COMMENT`, `DISLIKE_COMMENT`, `SEARCH`, `TREND`, and `MUTE`. Each action type carries associated parameters (post content, target post/comment identifiers, search queries) and produces side effects that update the simulation database.

**Action Logging.** Both platforms write per-round actions to platform-specific `actions.jsonl` files. Each action log entry records: round number, timestamp, platform identifier, agent ID and name, action type, action arguments, and result status. The simulation runner monitors these files via a background thread, streaming new entries and updating the in-memory `SimulationRunState` object as actions arrive. This enables real-time frontend monitoring with per-platform round counts, action counts, and recent action feeds.

**Temporal Memory Updates.** Optionally, the `ZepGraphMemoryUpdater` runs as a parallel background thread that converts agent actions into natural language episode descriptions and injects them back into the Zep knowledge graph. For example, "Agent Student_A posted on Twitter: 'The university's response to this incident has been inadequate'" or "Agent Journalist_B reposted content from Official_C on Reddit." These episodes are batched (default batch size of 5 per platform) and include temporal validity windows that enable downstream tools to distinguish between current and historical facts. This creates a feedback loop where simulation interactions enrich the knowledge graph, which in turn enriches report generation retrieval.

**Inter-Process Communication.** The simulation subprocess maintains an IPC command server that listens for structured JSON command files written by the Flask backend. Supported commands include individual agent interviews, batch interviews, and graceful environment shutdown. Responses are written to response files and polled by the backend with configurable timeouts.

### 3.4 Stage 4: Report Generation

The report generation stage employs a ReACT-pattern reasoning agent that autonomously plans, retrieves, and authors a structured prediction report.

**Planning Phase.** The `ReportAgent` begins by retrieving simulation context—graph statistics, agent population composition, simulation events, and temporal scope—through the `get_simulation_context()` tool. This context, combined with the user's original simulation requirement, is presented to the LLM in a structured planning prompt. The LLM produces a `ReportOutline` containing a report title, executive summary, and a list of two to five section specifications with titles and scoping descriptions.

**ReACT Section Generation.** Each report section is generated through a reasoning-action-observation loop inspired by the ReACT pattern [26]. For each iteration:

1. **Thought:** The LLM analyzes what information is needed to write the current section, identifying gaps in available knowledge and formulating a retrieval strategy.
2. **Action:** The LLM selects and calls one of the available retrieval tools (see below), specifying structured parameters.
3. **Observation:** Tool results are formatted as structured text (including source attribution markers) and presented back to the LLM.
4. **Decision:** The LLM determines whether it has sufficient information to produce the section's "Final Answer" (the section content) or whether another tool call is needed.

The loop enforces a maximum of five tool calls per section and a maximum of three reflection rounds. This constraint prevents runaway token consumption while providing sufficient retrieval depth.

**Retrieval Tools.** The ReportAgent has access to four core tools:

- **InsightForge** (`insight_forge`): The most powerful retrieval tool. Given a query, it automatically generates sub-questions via LLM reasoning, performs multi-dimensional semantic search across the Zep graph, extracts entity-level insights with context, traces relationship chains spanning source and target nodes, and returns a structured `InsightForgeResult` with categorized facts and statistics. This tool is designed for deep analytical questions requiring synthesis across multiple graph dimensions.
- **PanoramaSearch** (`panorama_search`): Returns all nodes and all edges in the graph, including expired and invalid edges that have passed their temporal validity windows. Results are categorized into active and historical subsets. This tool is designed for breadth-first understanding of the full knowledge landscape.
- **QuickSearch** (`quick_search`): Performs a fast semantic search for direct fact retrieval, returning ranked facts with associated edges and nodes. Designed for targeted lookups during section writing.
- **InterviewAgents** (`interview_agents`): Connects to the running simulation environment via IPC to send interview questions to specific agents on both platforms. The tool loads agent persona files, uses the LLM to select the most relevant agents for the current question, generates contextual interview prompts, and aggregates responses across platforms. This tool enables the ReportAgent to directly query simulated actors about their behaviors, opinions, and decision-making processes.

Tool results are logged in full to a structured JSONL agent log and a human-readable console log, both accessible through the API for real-time progress monitoring.

**Evidence and Forecast Integration.** When live and historical news evidence was ingested during graph building, the report generation prompts include an evidence digest summarizing scored signals. The `build_forecast_baseline()` function produces heuristic probability estimates for event escalation/de-escalation at 7-day, 30-day, and 90-day horizons, using decay factors and composite evidence scores. Critically, the system prompt instructs the LLM to treat these baseline probabilities as approximate signals, not calibrated predictions, and to explicitly state uncertainty caveats in generated report text.

**Incremental Output.** Section content is saved to disk as each section completes (`section_01.md`, `section_02.md`, etc.), enabling the frontend to display partial results during generation. A `progress.json` file tracks completion status, and the full report can be requested as a concatenated Markdown file for download.

**Algorithm 2: ReACT Section Generation**
```
Input:  Section specification S, Graph G, Simulation environment E
Output: Section content C_s

1:  messages ← [system_prompt(), section_prompt(S)]
2:  tool_calls_remaining ← 5
3:  iteration ← 1
4:  while tool_calls_remaining > 0 do
5:      response ← LLM.chat(messages)
6:      if response contains "Final Answer" then
7:          C_s ← extract_final_answer(response)
8:          markdown_format_and_save(C_s, S.index)
9:          return C_s
10:     end if
11:     tool_call ← parse_tool_call(response)
12:     if tool_call is None then break
13:     tool_result ← execute_tool(tool_call, G, E)
14:     messages.append({"role": "assistant", "content": response})
15:     messages.append({"role": "user", "content": format_observation(tool_result)})
16:     tool_calls_remaining ← tool_calls_remaining - 1
17:     iteration ← iteration + 1
18: done
19: C_s ← LLM.chat(messages + final_answer_prompt())
20: markdown_format_and_save(C_s, S.index)
21: return C_s
```

### 3.5 Stage 5: Deep Interaction

After simulation completion and report generation, MiroFish provides two modalities for continued exploration.

**Report Chat.** Users can converse with the ReportAgent through a chat API endpoint. The agent analyzes each user query, determines whether the existing report content suffices or whether additional tool calls are needed, and responds accordingly. This enables follow-up questions, requests for elaboration on specific sections, and exploration of alternative scenarios not covered in the original report.

**Agent Interviews.** The simulation environment remains alive after simulation completes, maintaining the agent state and IPC server. Users can interview individual agents (specified by ID), batch interview a subset of agents, or interview all agents in the simulation. Each interview sends a prompt to the target agent through OASIS's agent response mechanism, collects the generated reply, and returns it along with agent profile metadata. This capability enables qualitative validation of simulation outcomes: users can ask agents why they took specific actions, how their opinions evolved, and what factors influenced their decisions.

**Agent Chat.** Beyond structured interviews, the system supports free-form conversation with individual agents, enabling deeper exploration of agent personalities, beliefs, and behavioral motivations.

---

## 4. Implementation Details

### 4.1 Technology Stack

MiroFish is implemented as a client-server web application with the following component architecture:

- **Backend:** Python 3.11/3.12 with the Flask web framework (v3.0+). Asynchronous task execution uses background threads with task state tracking through an in-memory `TaskManager` singleton. Subprocess management for simulation execution uses Python's `subprocess` module with platform-appropriate process group handling.
- **Frontend:** Vue.js 3.5 with Vite build tooling. Vue Router provides client-side navigation across six view routes (Home, Process/Main, Simulation View, Simulation Run, Report View, Interaction View). The internationalization layer uses vue-i18n with English and Chinese locale bundles. Axios provides HTTP client functionality with retry logic and exponential backoff.
- **Orchestration:** Node.js root-level scripts using `concurrently` for parallel frontend/backend development server management. `npm run setup:all` performs one-command dependency installation across all layers.
- **Deployment:** Docker Compose with a multi-stage Dockerfile (Python 3.11 base, Node 18+ for frontend build, `uv` for Python dependency management). Pre-built images are published to GitHub Container Registry.

### 4.2 LLM Integration

The system uses the OpenAI Python SDK (`openai` v1.0+) to communicate with any OpenAI-compatible API endpoint. The recommended configuration uses Alibaba Bailian's Qwen-plus model (`https://dashscope.aliyuncs.com/compatible-mode/v1`), though any provider with an OpenAI-compatible interface is supported.

The `LLMClient` class implements a multi-provider load-balancing architecture. When multiple LLM configurations are provided through environment variables (`LLM_API_KEY_1`, `LLM_BASE_URL_1`, `LLM_MODEL_NAME_1`, with incrementing indices), the client randomly selects from the available provider pool for each API call. This architecture provides:
- **Latency diversity:** Different endpoints may exhibit different response time distributions.
- **Rate limit distribution:** Token consumption is spread across provider quotas.
- **Behavioral diversity:** Different model families bring distinct reasoning characteristics to agent persona generation.
- **Graceful degradation:** Individual provider outages affect only a fraction of requests.

An optional "LLM Boost" configuration (`LLM_BOOST_*`) allows a separate, potentially more capable model to be assigned to critical reasoning tasks (report planning, complex analytical sections) while the standard configuration handles routine generation.

The LLM is invoked for the following tasks, each at distinct temperature settings: ontology generation (0.3), profile generation (0.7-0.8 for personality diversity), simulation configuration (0.4-0.5), ReACT reasoning (0.3), section content generation (0.5), and interactive chat (0.7).

### 4.3 Memory System

MiroFish uses Zep Cloud (zep-cloud v3.13.0) as its unified memory and knowledge graph backend. Zep provides:
- **Typed knowledge graph storage** with user-defined entity types and relationship types, supporting the dynamic ontology generated in Stage 1.
- **Temporal edge metadata** with `valid_at`, `invalid_at`, and `expired_at` timestamps, enabling time-aware retrieval that distinguishes current facts from historical ones.
- **Hybrid search** combining semantic (vector) search, BM25 lexical search, and cross-encoder reranking.
- **Pagination** with UUID-based cursor pagination for large graphs.
- **Free tier** sufficient for light to moderate simulation workloads.

The `ZepGraphMemoryUpdater` creates a bidirectional memory flow: simulation actions flow *into* the graph (as episodes describing agent behaviors), and report generation queries flow *out* of the graph (through InsightForge, PanoramaSearch, and QuickSearch tools). This creates a self-enriching knowledge loop where simulated interactions become first-class retrieval targets for analytical reasoning.

### 4.4 Frontend Architecture

The Vue.js frontend presents the five-stage pipeline as sequential step components (`Step1GraphBuild`, `Step2EnvSetup`, `Step3Simulation`, `Step4Report`, `Step5Interaction`) within the `MainView` orchestration page. Each step component polls backend endpoints for progress updates and renders stage-appropriate visualizations: entity type tables and graph statistics (Step 1), agent profile lists with filtering (Step 2), real-time action feeds with platform-specific round counters (Step 3), incrementally loading report sections (Step 4), and chat interfaces with agent selection (Step 5).

A `GraphPanel` D3.js component provides interactive visualization of the knowledge graph structure. The `HistoryDatabase` component surfaces past simulations with metadata for revisiting and comparison.

---

## 5. Use Cases and Experiments

### 5.1 Public Opinion Simulation: Wuhan University Case Study

The primary demonstrated use case simulates public opinion dynamics following a hypothetical controversial incident at Wuhan University. The simulation models the interaction between student communities, university administration, media outlets, and the broader public across simulated Twitter and Reddit platforms over a 72-hour period.

The system generates approximately 50-100 agent profiles spanning entity types including Student, Professor, UniversityAdministrator, Journalist, MediaOutlet, GovernmentOfficial, and PublicFigure. Each agent receives a detailed persona calibrated to their institutional role and position within the opinion ecosystem. The simulation configuration sets realistic activity patterns with peaks during evening hours (19:00-22:00) and near-zero activity during early morning hours (00:00-05:00).

The simulation generates several hundred social media actions per platform, including post creation, reposting, commenting, liking, and following. The temporal memory system captures evolving opinion clusters, with the echo chamber parameter driving polarization dynamics. The generated report analyzes opinion trajectory, key influencer roles, narrative shifts, and predicted short and medium-term public sentiment evolution.

### 5.2 Literary Prediction: Dream of the Red Chamber Lost Ending

A second demonstrated case applies MiroFish to a non-traditional prediction domain: reconstructing the lost final 40 chapters of Cao Xueqin's classic Chinese novel *Dream of the Red Chamber*. Seed text from the surviving 80 chapters was ingested into the knowledge graph, from which the system extracted character entities (the major figures of the Jia family), relationship edges (familial, romantic, political, economic), and thematic elements.

Agent profiles were generated for the novel's primary characters, each imbued with personality traits, social positions, motivations, and behavioral patterns derived from the source text. The simulation modeled character interactions and decision-making under the narrative pressures established in the surviving chapters. The generated report proposed a reconstructed ending based on agent behavioral consistency, relationship dynamics, and thematic trajectories extracted from the graph.

This case study demonstrates MiroFish's generality: the same pipeline architecture that models real-world social dynamics can be applied to literary and creative prediction tasks, validating the system's domain-agnostic design.

### 5.3 Planned Applications

**Financial Forecasting.** The project roadmap includes financial prediction scenarios where seed data comprises market data, earnings reports, regulatory filings, and financial news. Agents would model investor classes (retail, institutional, algorithmic), corporate actors, regulators, and media, with simulation outcomes predicting market reactions to events such as earnings surprises, regulatory changes, or geopolitical shocks.

**Political and Policy Scenario Planning.** The architecture naturally extends to modeling political opinion dynamics during elections, policy debates, or international negotiations. The ontology can encode political actors (candidates, parties, interest groups, media, voters) with policy-specific stance configurations, and the dual-platform simulation can model information ecosystem dynamics across different social media architectures.

---

## 6. Discussion

### 6.1 Strengths

**Generality across domains.** MiroFish's pipeline architecture makes no domain-specific assumptions. The ontology generator dynamically produces schemas for arbitrary scenarios; profile generation works from any knowledge graph entity set; simulation runs on any profile population. This generality is validated by the diversity of demonstrated use cases spanning public opinion, literary prediction, and planned financial/political applications.

**Zero-risk sandbox for decision rehearsal.** The system provides a consequence-free environment for exploring "what-if" scenarios. Policy-makers can test communication strategies, organizations can model crisis response outcomes, and researchers can explore theoretical social dynamics—all without real-world risk or ethical concerns about experimentation on human subjects.

**Emergent behavior capture.** Unlike rule-based ABM systems where behavior is pre-scripted, MiroFish's LLM-powered agents produce genuinely emergent interaction patterns. Agent personas are rich enough to generate non-obvious behavioral choices, and the social graph dynamics create feedback loops that can produce surprising macro-level outcomes from micro-level agent rules.

**Full pipeline automation.** The system eliminates the manual authoring bottleneck that has historically constrained ABM deployment. From seed text to forecast report, every stage is automated, enabling rapid iteration and scenario exploration.

### 6.2 Limitations

**LLM token cost.** Each simulation consumes substantial API tokens across profile generation, agent actions, and report authoring. A 72-hour simulation with 80 agents and 50 rounds can consume hundreds of thousands to millions of tokens. While multi-provider load balancing mitigates individual provider costs, the total computational budget remains a practical constraint on simulation scale and frequency.

**Simulation fidelity.** LLM-generated agent behavior, while more realistic than rule-based alternatives, does not perfectly replicate human social media behavior. Agents may produce content that is overly articulate, insufficiently context-aware, or inconsistent across rounds. The quality of simulation outputs depends heavily on prompt engineering quality, model capability, and the representativeness of seed data.

**Scalability challenges.** The dual-platform parallel architecture scales linearly with agent population, but each additional agent increases both token cost and simulation wall-clock time. Simulations with hundreds or thousands of agents—necessary for modeling national-scale phenomena—would require significant infrastructure investment or model optimization.

**Validation methodology.** The predictive outputs of the system are not yet validated against ground-truth outcomes in a controlled experimental setting. The heuristic forecasting baseline is explicitly not a calibrated model. Rigorous validation—comparing simulation predictions against historical events with known outcomes—remains future work.

### 6.3 Ethical Considerations

The capability to simulate and potentially manipulate public opinion trajectories raises significant ethical concerns. While the system is designed as a defensive and analytical tool, the same technology could be repurposed to optimize disinformation campaigns, identify vulnerable populations for targeting, or model manipulation strategies. The open-source release under AGPL-3.0 maximizes transparency and enables community auditing, but does not prevent misuse.

Additionally, synthetic agent-generated content—posts, comments, opinions—could, if exported and presented as real, constitute a novel form of synthetic misinformation. The system's output should be clearly labeled as simulation-generated and should not be presented as authentic social media content. We recommend that deployments include watermarking or provenance tracking for all synthetic outputs.

---

## 7. Conclusion and Future Work

### 7.1 Summary of Contributions

This paper presented MiroFish, a comprehensive open-source framework that bridges the gap between unstructured real-world information and structured social simulation for predictive modeling. The system's five-stage pipeline—graph building with automated ontology generation, environment setup with LLM-powered persona synthesis, dual-platform parallel simulation with temporal memory, ReACT-based report generation with multi-dimensional retrieval tools, and post-simulation deep interaction—provides an end-to-end solution for swarm intelligence-based forecasting.

The key architectural innovations include: (1) ontology-driven mapping from knowledge graph entities to richly parameterized agent profiles; (2) multi-LLM provider load-balancing that distributes cost while injecting behavioral diversity; (3) a bidirectional memory loop where simulation actions enrich the graph and graph queries inform report generation; and (4) an evidence-aware prediction layer that integrates real-world news signals with heuristic multi-horizon forecasting.

### 7.2 Future Directions

**Real-time data feeds.** The current architecture ingests news data at graph building time. A continuous data feed pipeline—streaming breaking news, social media trends, and market data into the knowledge graph during active simulation—would enable truly responsive simulation that adapts to unfolding events in real time.

**Larger-scale agent populations.** Scaling to thousands or tens of thousands of agents requires addressing both token cost and computational throughput. Potential approaches include: distillation of agent behavior patterns into cheaper, specialized models; hierarchical agent clustering where group representatives model aggregate opinion; and batched parallel invocation across distributed LLM endpoints.

**Fine-tuned domain-specific models.** The current system uses general-purpose instruction-tuned LLMs. Fine-tuning models on domain-specific social media data—with attention to authentic linguistic patterns, platform conventions, and cultural context—could substantially improve agent behavioral realism and simulation fidelity.

**Controlled validation studies.** Retrospective prediction experiments—feeding the system data as it would have been available at a past time point and comparing simulation predictions against known subsequent outcomes—would provide quantitative validation of the framework's predictive capability. This is essential for establishing MiroFish as a credible forecasting tool.

**Multi-modal seed data.** Extending the knowledge graph to ingest images, video transcripts, and structured economic data would broaden the types of scenarios the system can model and improve agent grounding in multi-dimensional real-world context.

**Adversarial robustness and safety mechanisms.** As the system matures, built-in safeguards against misuse—including output provenance tracking, content safety classifiers, and usage monitoring—should be integrated into the core architecture rather than layered on as post-hoc mitigations.

---

## References

[1] P. E. Tetlock and D. Gardner, *Superforecasting: The Art and Science of Prediction*. New York, NY, USA: Crown, 2015.

[2] D. J. Watts, "Computational social science: Exciting progress and future directions," *The Bridge on Frontiers of Engineering*, vol. 43, no. 4, pp. 5-10, 2013.

[3] E. Bonabeau, "Agent-based modeling: Methods and techniques for simulating human systems," *Proceedings of the National Academy of Sciences*, vol. 99, suppl. 3, pp. 7280-7287, 2002.

[4] L. Wang, C. Ma, X. Feng, et al., "A survey on large language model based autonomous agents," *Frontiers of Computer Science*, vol. 18, no. 6, 2024.

[5] Z. Xi, W. Chen, X. Guo, et al., "The rise and potential of large language model based agents: A survey," *arXiv preprint arXiv:2309.07864*, 2023.

[6] J. J. Horton, "Large language models as simulated economic agents: What can we learn from homo silicus?" *arXiv preprint arXiv:2301.07543*, 2023.

[7] G. Li, H. Hammoud, H. Itani, D. Khizbullin, and B. Ghanem, "CAMEL: Communicative agents for 'mind' exploration of large language model society," in *Advances in Neural Information Processing Systems*, vol. 36, 2023.

[8] J. S. Park, J. C. O'Brien, C. J. Cai, M. R. Morris, P. Liang, and M. S. Bernstein, "Generative agents: Interactive simulacra of human behavior," in *Proceedings of the 36th Annual ACM Symposium on User Interface Software and Technology (UIST)*, 2023.

[9] CAMEL-AI, "OASIS: Open Agent Social Interaction Simulations," GitHub repository, 2024. [Online]. Available: https://github.com/camel-ai/oasis

[10] Q. Wu, G. Bansal, J. Zhang, et al., "AutoGen: Enabling next-gen LLM applications via multi-agent conversation," *arXiv preprint arXiv:2308.08155*, 2023.

[11] X. Chen, M. Lin, N. Schärli, and D. Zhou, "Teaching large language models to self-debug," *arXiv preprint arXiv:2304.05128*, 2023.

[12] J. M. Epstein and R. Axtell, *Growing Artificial Societies: Social Science from the Bottom Up*. Cambridge, MA, USA: MIT Press, 1996.

[13] T. C. Schelling, "Dynamic models of segregation," *Journal of Mathematical Sociology*, vol. 1, no. 2, pp. 143-186, 1971.

[14] U. Wilensky, "NetLogo," Center for Connected Learning and Computer-Based Modeling, Northwestern University, 1999. [Online]. Available: http://ccl.northwestern.edu/netlogo/

[15] S. Luke, C. Cioffi-Revilla, L. Panait, K. Sullivan, and G. Balan, "MASON: A multiagent simulation environment," *Simulation*, vol. 81, no. 7, pp. 517-527, 2005.

[16] A. Grignard, P. Taillandier, B. Gaudou, et al., "GAMA 1.6: Advancing the art of complex agent-based modeling and simulation," in *Proceedings of PRIMA*, 2013, pp. 117-131.

[17] C. Qian, X. Cong, W. Liu, et al., "Communicative agents for software development," *arXiv preprint arXiv:2307.07924*, 2023.

[18] AgentVerse Contributors, "AgentVerse: A versatile framework for multi-LLM agent collaboration," GitHub repository, 2023. [Online]. Available: https://github.com/OpenBMB/AgentVerse

[19] S. Hong, X. Zheng, J. Chen, et al., "MetaGPT: Meta programming for multi-agent collaborative framework," *arXiv preprint arXiv:2308.00352*, 2023.

[20] P. Lewis, E. Perez, A. Piktus, et al., "Retrieval-augmented generation for knowledge-intensive NLP tasks," in *Advances in Neural Information Processing Systems*, vol. 33, pp. 9459-9474, 2020.

[21] D. Edge, H. Trinh, N. Cheng, et al., "From local to global: A Graph RAG approach to query-focused summarization," *arXiv preprint arXiv:2404.16130*, 2024.

[22] Zep, "Zep: The memory layer for AI agents," 2024. [Online]. Available: https://www.getzep.com/

[23] B. O'Connor, R. Balasubramanyan, B. R. Routledge, and N. A. Smith, "From tweets to polls: Linking text sentiment to public opinion time series," in *Proceedings of the International AAAI Conference on Web and Social Media*, vol. 4, no. 1, pp. 122-129, 2010.

[24] R. Hegselmann and U. Krause, "Opinion dynamics and bounded confidence: Models, analysis and simulation," *Journal of Artificial Societies and Social Simulation*, vol. 5, no. 3, 2002.

[25] D. A. Linzer, "Dynamic Bayesian forecasting of presidential elections in the states," *Journal of the American Statistical Association*, vol. 108, no. 501, pp. 124-134, 2013.

[26] S. Yao, J. Zhao, D. Yu, N. Du, I. Shafran, K. Narasimhan, and Y. Cao, "ReAct: Synergizing reasoning and acting in language models," in *International Conference on Learning Representations (ICLR)*, 2023.

[27] Y. Shao, L. Li, J. Dai, and X. Qiu, "Character-LLM: A trainable agent for role-playing," in *Proceedings of EMNLP*, 2023.

[28] Z. Wang, S. Mao, W. Wu, T. Ge, and F. Wei, "Unleashing the emergent cognitive synergy in large language models: A task-solving agent through multi-persona self-collaboration," *arXiv preprint arXiv:2307.05300*, 2023.

[29] A. Madaan, N. Tandon, P. Gupta, et al., "Self-refine: Iterative refinement with self-feedback," in *Advances in Neural Information Processing Systems*, vol. 36, 2023.

[30] G. V. Aher, R. I. Arriaga, and A. T. Kalai, "Using large language models to simulate multiple humans and replicate human subject studies," in *Proceedings of the 40th International Conference on Machine Learning (ICML)*, 2023.

---

*This work was supported by Shanda Group. The simulation engine is powered by OASIS, developed by the CAMEL-AI team. The source code is available under the AGPL-3.0 license at https://github.com/666ghj/MiroFish.*
