export type QuizQuestion =
  | { id: string; prompt: string; type: 'mcq'; options: string[]; answer: string; explanation: string }
  | { id: string; prompt: string; type: 'short'; keywords: string[]; explanation: string };

export type CurriculumLesson = {
  slug: string;
  title: string;
  summary: string;
  content: string;
};

export type CurriculumCourse = {
  name: string;
  description: string;
  lessons: CurriculumLesson[];
};

export type CurriculumTrack = {
  name: string;
  description: string;
  courses: CurriculumCourse[];
  quiz: QuizQuestion[];
};

export const SOFTWARE_ENGINEERING_COURSE = 'Software Engineering from the Ground Up';

const TOPIC_ARCHEYPES = [
  'Foundations & vocabulary',
  'Core mental model',
  'Problem decomposition',
  'Data structures & representations',
  'Process & data flow',
  'Interfaces & contracts',
  'Configuration & environment',
  'Common implementation patterns',
  'Production example',
  'Validation & error handling',
  'Testing strategy',
  'Security considerations',
  'Performance analysis',
  'Observability & operations',
  'Concurrency & scaling',
  'Edge cases & failure modes',
  'Trade-off analysis',
  'Debugging & diagnosis',
  'Interview & exam scenarios',
  'Capstone checklist',
] as const;

const lecture = (course: string, stage: string, index: number, topic: string) => {
  const concept = `This lesson defines **${topic}** in **${course}** and explains how it fits the software engineering model for ${stage}. Start with the problem the concept solves, identify its inputs and outputs, and distinguish its beginner vocabulary from production concerns. The key intuition is to reason from invariants: what must remain true before, during, and after the operation?`;
  const diagram = `${topic}: ${course}\n\n[Requirements / Input]\n        |\n        v\n[Validate + Normalize]\n        |\n        v\n[${topic} Core Process]\n        |\n        v\n[Output / State Change] --> [Tests / Metrics / Logs]\n        |\n        v\n[Failure / Recovery / Rollback]`;
  const example = `\`\`\`text\n# ${topic} - ${course}\n# Step 1: state the preconditions and expected invariants\n# Step 2: implement the smallest observable behavior\n# Step 3: validate success and failure paths\n# Step 4: add tests, telemetry, and documentation\n\npreconditions = validate_input(input)\nresult = apply_${topic.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$|_+/g, '_')}(preconditions)\n  assert invariants_hold(result)\n\`\`\`\n\nThe example is intentionally language-neutral: in a production implementation, replace the pseudocode boundary with typed models and the project’s established framework. SQL/configuration-specific variants should preserve the same validate → execute → verify → recover flow.`;
  const tradeoffs = `Prefer the simplest design that satisfies correctness, maintainability, and measured constraints. Common pitfalls include treating happy-path examples as complete specifications, hiding assumptions in implicit defaults, coupling tests to implementation details, and optimizing without measurements. Edge cases include invalid input, partial failure, retries, concurrent access, old/cached data, timeouts, and resource exhaustion. Record why a chosen trade-off is acceptable and identify the condition that would trigger reconsideration.`;
  const cheat = `- Define the concept and its output in one sentence.\n- State preconditions, postconditions, and invariants.\n- Draw the data/control flow before selecting tools.\n- For ${course}, connect ${topic} to its adjacent topics.\n- Separate correctness, security, performance, and operability concerns.\n- A strong answer identifies assumptions and trade-offs, not only syntax.\n- Recall the test: normal case, boundary case, invalid case, failure/retry case.\n- Topic position: ${index + 1} of 20.`;
  const recall = `- What problem does **${topic}** solve?\n- What invariants must hold?\n- What is the smallest production example?\n- What could fail, and how would the system recover?\n- What metric or test would prove the behavior?\n- What trade-off would change this design?\n- Explain ${topic} to an interviewer in 60 seconds.`;

  return `## Core Concept & Intuition\n\n${concept}\n\n## Architecture / Data-Flow Diagram\n\n\`\`\`text\n${diagram}\n\`\`\`\n\n## Production Code / SQL / Config Example\n\n${example}\n\n## Trade-offs, Edge Cases & Common Pitfalls\n\n${tradeoffs}\n\n## Exam Cheat Sheet & Quick Recall\n\n${cheat}\n\n**Quick recall prompts**\n\n${recall}`;
};

const makeCourse = (stage: string, name: string, description: string): CurriculumCourse => ({
  name,
  description,
  lessons: TOPIC_ARCHEYPES.map((topic, index) => {
    const title = `${topic} — ${name}`;
    return {
      slug: `${name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')}-${index + 1}-${topic.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')}`,
      title,
      summary: `Exam-ready study of ${topic.toLowerCase()} within ${name}.`,
      content: lecture(name, stage, index, topic),
    };
  }),
});

const stageQuiz = (stage: string): QuizQuestion[] => [
  { id: `${stage}-mcq-1`, prompt: `Which approach is strongest when applying a new ${stage} concept to a production scenario?`, type: 'mcq', options: ['State assumptions and invariants, then test failure paths', 'Optimize syntax before requirements', 'Ignore operational concerns', 'Copy a solution without measuring'], answer: 'State assumptions and invariants, then test failure paths', explanation: 'Production reasoning starts from requirements and invariants, then covers implementation and failure behavior.' },
  { id: `${stage}-mcq-2`, prompt: `In ${stage}, which evidence is preferable to an unsupported claim?`, type: 'mcq', options: ['Tests and measurements tied to requirements', 'More configuration', 'A larger diagram', 'A repeated assertion'], answer: 'Tests and measurements tied to requirements', explanation: 'Requirements should be verified through observable tests or measurements.' },
  { id: `${stage}-short-1`, prompt: `Give a concise scenario for ${stage}: identify the constraint, likely failure, and recovery or mitigation.`, type: 'short', keywords: ['constraint', 'failure', 'retry', 'rollback', 'timeout', 'measure', 'test', 'recover'], explanation: 'A strong answer names a constraint, a realistic failure, and a bounded recovery or mitigation.' },
];

const foundations = 'Foundations of Software Engineering';
const sql = 'SQL & Relational Databases';
const backend = 'Backend & Services';
const frontend = 'Frontend & React Architecture';
const systems = 'System Design, Testing & Deployment';

export const TRACKS: CurriculumTrack[] = [
  {
    name: foundations,
    description: 'SDLC, requirements, version control, debugging, complexity, and engineering fundamentals.',
    courses: [
      makeCourse(foundations, 'Software Development Lifecycle', 'Plan and reason across requirements, design, delivery, operation, and maintenance.'),
      makeCourse(foundations, 'Requirements & Systems Thinking', 'Turn stakeholder needs into measurable, traceable requirements and system boundaries.'),
      makeCourse(foundations, 'Git & Collaborative Engineering', 'Version-control workflows, code review, branching, history, and collaboration.'),
      makeCourse(foundations, 'CLI, Debugging & Tooling', 'Command-line fluency, reproduction, tracing, diagnostics, and developer tooling.'),
      makeCourse(foundations, 'Algorithms & Complexity', 'Big-O, asymptotic analysis, data structures, and practical algorithm trade-offs.'),
    ],
    quiz: stageQuiz(foundations),
  },
  {
    name: sql,
    description: 'Relational modeling, normalization, keys and joins, transactions, indexing, and query plans.',
    courses: [
      makeCourse(sql, 'Relational Data Modeling', 'Entities, relationships, cardinality, keys, constraints, and schema evolution.'),
      makeCourse(sql, 'SQL Query Fundamentals', 'Filtering, projection, grouping, set operations, and query composition.'),
      makeCourse(sql, 'Normalization & Keys', '1NF through 3NF/BCNF, dependencies, update anomalies, and pragmatic denormalization.'),
      makeCourse(sql, 'Joins, Subqueries & Windows', 'Join semantics, correlated queries, CTEs, windows, and result multiplicity.'),
      makeCourse(sql, 'Transactions, Indexes & EXPLAIN', 'ACID, isolation, locking, B-trees, selectivity, plans, and evidence-based tuning.'),
    ],
    quiz: stageQuiz(sql),
  },
  {
    name: backend,
    description: 'HTTP, REST, idempotency, authentication, services, errors, and service operations.',
    courses: [
      makeCourse(backend, 'HTTP & REST Architecture', 'Resources, representations, methods, status codes, caching, and service boundaries.'),
      makeCourse(backend, 'Service Design & Idempotency', 'Contracts, versioning, pagination, retries, dedupe, and backward compatibility.'),
      makeCourse(backend, 'Authentication & Authorization', 'Identity, sessions, JWT, hashing, password security, RBAC, and policy.'),
      makeCourse(backend, 'Backend Services & Dependency Injection', 'Service boundaries, repositories, composition, transactions, and testability.'),
      makeCourse(backend, 'Errors, Rate Limits & Resilience', 'Error contracts, retries, backoff, circuit breakers, throttling, and overload.'),
    ],
    quiz: stageQuiz(backend),
  },
  {
    name: frontend,
    description: 'React architecture, state, hooks, async UI, caching, accessibility, and performance.',
    courses: [
      makeCourse(frontend, 'React Component Architecture', 'Composition, props, lifecycle, rendering, ownership, and component boundaries.'),
      makeCourse(frontend, 'State & Derived State', 'Local/global state, reducers, consistency, state machines, and derived values.'),
      makeCourse(frontend, 'Hooks & Effects', 'Hook rules, closures, effect synchronization, cleanup, and custom hooks.'),
      makeCourse(frontend, 'Async UI & Data Caching', 'Loading/error/stale states, cancellation, races, cache keys, and invalidation.'),
      makeCourse(frontend, 'Accessibility & Frontend Performance', 'Semantics, keyboard/focus, reduced motion, Core Web Vitals, and profiling.'),
    ],
    quiz: stageQuiz(frontend),
  },
  {
    name: systems,
    description: 'Distributed systems, caching, queues, observability, testing, CI/CD, and cloud operations.',
    courses: [
      makeCourse(systems, 'Distributed System Fundamentals', 'Fallacies, partitions, consistency, replication, consensus, and CAP trade-offs.'),
      makeCourse(systems, 'Caching & Queues', 'Cache-aside, invalidation, TTL, delivery semantics, retries, and back-pressure.'),
      makeCourse(systems, 'Observability & Reliability', 'Metrics, logs, traces, SLI/SLO, alerts, incident response, and runbooks.'),
      makeCourse(systems, 'Testing Strategy', 'Unit, integration, contracts, end-to-end, doubles, flakiness, and test architecture.'),
      makeCourse(systems, 'CI/CD & Cloud Operations', 'Pipelines, immutable artifacts, environments, releases, cold starts, and scaling.'),
    ],
    quiz: stageQuiz(systems),
  },
];
