export type QuizQuestion =
  | { id: string; prompt: string; type: 'mcq'; options: string[]; answer: string; explanation: string }
  | { id: string; prompt: string; type: 'short'; keywords: string[]; explanation: string };

export type CurriculumLesson = {
  slug: string;
  title: string;
  summary: string;
  content: string;
};

export type CurriculumTrack = {
  name: string;
  description: string;
  lessons: CurriculumLesson[];
  quiz: QuizQuestion[];
};

type LectureInput = {
  concept: string;
  diagram: string;
  example: string;
  tradeoffs: string;
  cheat: string;
  recall: string;
};

const lecture = (input: LectureInput) => `## Core Concept & Intuition

${input.concept}

## Architecture / Data-Flow Diagram

\`\`\`text
${input.diagram}
\`\`\`

## Production Code / SQL / Config Example

${input.example}

## Trade-offs, Edge Cases & Common Pitfalls

${input.tradeoffs}

## Exam Cheat Sheet & Quick Recall

${input.cheat}

**Quick recall prompts**

${input.recall}`;

export const SOFTWARE_ENGINEERING_COURSE = 'Software Engineering from the Ground Up';

export const TRACKS: CurriculumTrack[] = [
  {
    name: 'Foundations of Software Engineering',
    description: 'SDLC, requirements, version control, CLI, debugging, and algorithmic complexity.',
    lessons: [
      {
        slug: 'sdlc-requirements',
        title: 'SDLC and Requirements Engineering',
        summary: 'Requirements, delivery lifecycles, stakeholders, and traceable acceptance criteria.',
        content: lecture({
          concept: 'Software engineering applies engineering discipline to the full lifecycle: discovering needs, specifying behavior, designing, implementing, verifying, deploying, and maintaining software. Requirements should be observable and testable. Functional requirements describe behavior; non-functional requirements describe qualities such as security, latency, availability, usability, and maintainability.',
          diagram: 'Stakeholders -> Requirements -> Architecture -> Implementation\n     ^                                         |\n     +------------ Feedback / Evaluation -------+',
          example: '```text\nRequirement REQ-12:\nGiven an authenticated owner, when a 2 MB PDF is uploaded,\nthe system stores it and returns 201 within 3 seconds (p95).\n\nAcceptance criteria:\n- Unsupported types return 415.\n- Oversized files return 413.\n- Failed storage leaves no orphaned document record.\n```\n\nTraceability links a requirement to design decisions, tests, and deployment evidence.',
          tradeoffs: 'An excessively rigid plan reduces learning; an entirely ad-hoc process makes scope, quality, and ownership unclear. Scope creep and ambiguous words (\"fast\", \"secure\", \"user-friendly\") are common failures. Write measurable constraints and separate assumptions from requirements.',
          cheat: '- SDLC stages: discover -> define -> design -> build -> verify -> deploy -> operate.\n- Functional = what the system does; non-functional = how well or under which constraints.\n- Acceptance criteria should be observable and testable.\n- Traceability: requirement -> implementation -> test.',
          recall: '- When is a requirement complete?\n- Difference between functional and non-functional requirements?\n- What makes acceptance criteria testable?',
        }),
      },
      {
        slug: 'git-cli-debugging',
        title: 'Git, CLI & Debugging',
        summary: 'Version-control workflows, command-line navigation, reproducible debugging, and root-cause analysis.',
        content: lecture({
          concept: 'Git records snapshots and relationships between revisions. Branches isolate work; commits should represent coherent changes; merging/rebasing integrate histories. The CLI is a programmable interface for files, processes, networks, and build tools. Debugging is systematic hypothesis testing: reproduce, localize, inspect evidence, change one variable, and verify.',
          diagram: 'main:  A -------- C -------- M\n         \\       /          /\n feature:  B -------------',
          example: '```bash\ngit switch -c fix/login-validation\ngit diff --check\ngit add src/auth/login.ts\ngit commit -m \"fix(auth): validate login input\"\ngit rebase main\n\n# Node/Python diagnostics\nnode --trace-warnings app.js\npython -m pdb app.py\n```\n\nA useful bug report includes expected/actual behavior, minimal reproduction, environment, logs, and the exact failing revision.',
          tradeoffs: 'Rebasing cleans local history but rewrites commits and is unsafe on shared published branches. Merge commits preserve integration history. Debug logging is valuable but can leak secrets or overwhelm systems; use levels and structured fields.',
          cheat: '- Working tree -> index -> commit; status/diff/log explain each.\n- Rebase: replay commits; merge: create/record integration.\n- Debug loop: reproduce -> isolate -> hypothesize -> instrument -> verify.\n- Never solve a failure without a reproducible baseline.',
          recall: '- When should you not rebase?\n- What belongs in a minimal bug reproduction?\n- Which Git areas does `git diff` compare?',
        }),
      },
      {
        slug: 'complexity-big-o',
        title: 'Complexity and Big-O',
        summary: 'Time/space complexity, asymptotic notation, and practical algorithm trade-offs.',
        content: lecture({
          concept: 'Big-O describes an upper-bound growth trend as input size n grows, ignoring constants and low-order terms. Complexity helps predict scaling, but real performance also depends on memory, cache behavior, I/O, data distribution, and implementation overhead.',
          diagram: 'Input n -> Algorithm -> operations and retained memory\nO(1) < O(log n) < O(n) < O(n log n) < O(n²) < O(2ⁿ)',
          example: '```python\ndef contains_pair(items: list[int], target: int) -> bool:\n    seen = set()  # O(n) total auxiliary space\n    for value in items:          # O(n)\n        if target - value in seen:\n            return True\n        seen.add(value)\n    return False\n```\n\nA hash set lookup is expected O(1), giving expected O(n) time; nested scans can be O(n²).',
          tradeoffs: 'Big-O is not a benchmark or a guarantee. A slower asymptotic algorithm may win for small n. Extra memory can reduce time (cache/index/trade-off). Worst, average, and amortized cases should be stated explicitly.',
          cheat: '- Drop constants and lower terms.\n- O(n) can hide expensive I/O or allocations.\n- Stack/recursion may consume O(n) call-stack space.\n- State expected vs. worst-case for hash structures and sorting.',
          recall: '- Why is O(n²) problematic for large n?\n- What is the difference between time and auxiliary space?\n- Why can Big-O alone not select an implementation?',
        }),
      },
    ],
    quiz: [
      { id: 'sf-mcq-1', prompt: 'A requirement says the page should be “fast.” What makes it more exam-ready?', type: 'mcq', options: ['Add more stakeholders', 'Define a measurable latency target', 'Remove acceptance criteria', 'Choose a programming language'], answer: 'Define a measurable latency target', explanation: 'Measurable targets convert vague qualities into testable requirements.' },
      { id: 'sf-mcq-2', prompt: 'Which Git operation replayed feature commits onto another branch tip?', type: 'mcq', options: ['Merge', 'Rebase', 'Clone', 'Checkout'], answer: 'Rebase', explanation: 'Rebase reapplies commits onto a new base; merge integrates histories without replay in that way.' },
      { id: 'sf-short-1', prompt: 'A scenario has an API with 1,000 nested lookups for 1,000 items. Identify the likely complexity and a better approach.', type: 'short', keywords: ['n²', 'quadratic', 'index', 'cache', 'batch', 'o(n'], explanation: 'Nested independent lookups often create quadratic behavior; batching, indexing, or caching can avoid repeated work.' },
    ],
  },
  {
    name: 'SQL & PostgreSQL',
    description: 'Relational modeling, normalization, keys and joins, transactions, indexing, and EXPLAIN.',
    lessons: [
      {
        slug: 'relational-modeling-normalization',
        title: 'Relational Modeling & 1NF/2NF/3NF',
        summary: 'Entities, relationships, keys, dependencies, and normalization.',
        content: lecture({
          concept: 'A relational model represents entities and relationships using tables, columns, keys, and constraints. Normalization reduces redundancy and update anomalies. 1NF requires atomic values and unique row identity; 2NF removes partial dependency of non-key attributes on only part of a composite key; 3NF removes transitive dependencies on non-key attributes. Pragmatic denormalization may improve read performance but adds consistency work.',
          diagram: 'Customer ─< Order ─< OrderLine >─ Product\n1 Customer: many Orders\n1 Order: many Lines\nmany Products: many Lines',
          example: '```sql\nCREATE TABLE customer (\n  id bigint PRIMARY KEY,\n  email text NOT NULL UNIQUE\n);\nCREATE TABLE customer_order (\n  id bigint PRIMARY KEY,\n  customer_id bigint NOT NULL REFERENCES customer(id),\n  created_at timestamptz NOT NULL\n);\n```\n\nBefore 3NF: `order(id, customer_id, customer_name)` duplicates customer_name. Move customer_name to `customer`.',
          tradeoffs: 'Over-normalization may require expensive joins and poorly match query/access patterns. Denormalized/report tables can be justified with documented refresh or derived-data strategies. NULLs, composite keys, and mutable natural keys require deliberate modeling.',
          cheat: '- PK: uniquely identifies a row; FK: references a parent key.\n- 1NF: atomic, unique rows.\n- 2NF: no partial dependency on a composite key.\n- 3NF: no transitive dependency through another non-key attribute.',
          recall: '- Why is a phone-numbers column with comma-separated values not 1NF?\n- What is a partial dependency?\n- How does 3NF differ from 2NF?',
        }),
      },
      {
        slug: 'joins-keys',
        title: 'Keys and JOIN Semantics',
        summary: 'Inner, outer, cross and self joins plus key and cardinality reasoning.',
        content: lecture({
          concept: 'Keys identify and connect rows. A join combines relations according to a predicate. INNER JOIN excludes unmatched rows; LEFT/RIGHT JOIN preserve unmatched rows from one input and produce NULL for missing attributes; FULL JOIN preserves both; CROSS JOIN produces all combinations. Cardinality and predicate correctness determine result size.',
          diagram: 'customers C 1 ---- < orders O\nC INNER O: matching only\nC LEFT O: all C, matching O or NULL',
          example: '```sql\nSELECT c.id, c.email, count(o.id) AS order_count\nFROM customer c\nLEFT JOIN customer_order o ON o.customer_id = c.id\nGROUP BY c.id, c.email;\n```\n\nJoin on keys and qualify columns. Filtering an outer-joined table in `WHERE` can convert its semantics to an inner join; put appropriate predicates in `ON` when preservation is required.',
          tradeoffs: 'Incorrect join direction or missing predicates can multiply rows or create Cartesian products. NULL in SQL is unknown, not the same as empty string or zero. Aggregation after joins can inflate counts; preaggregate or select distinct carefully.',
          cheat: '- INNER: intersection-like matches.\n- LEFT: all left + matches.\n- RIGHT: all right + matches.\n- FULL: all from both.\n- CROSS: Cartesian product.',
          recall: '- Where can an outer join behave like an inner join?\n- How does a LEFT JOIN produce NULL values?\n- How does join multiplicity affect COUNT?',
        }),
      },
      {
        slug: 'transactions-acid-isolation',
        title: 'Transactions, ACID & Isolation',
        summary: 'Atomic work, isolation anomalies, and locking behavior.',
        content: lecture({
          concept: 'A transaction is a unit of work with ACID properties. Atomicity is all-or-nothing, consistency preserves valid database states, isolation controls concurrent transaction visibility, and durability makes committed changes survive failures. PostgreSQL isolation levels provide different protections against dirty read, non-repeatable read, and phantom patterns.',
          diagram: 'Transaction A: BEGIN -> write -> COMMIT\n                              | log + commit record\nTransaction B: READ / snapshot / conflict',
          example: '```sql\nBEGIN;\nUPDATE account SET balance = balance - 100 WHERE id = 1;\nUPDATE account SET balance = balance + 100 WHERE id = 2;\nCOMMIT;\n```\n\nUse constraints and appropriate isolation/locking for invariants. For concurrent debit prevention, `SELECT ... FOR UPDATE` or atomic conditional updates may be appropriate.',
          tradeoffs: 'Stronger isolation can reduce anomalies but increase conflicts and retries. Long transactions hold locks/resources and widen failures. Read-only or report work may need a snapshot; write-heavy code should keep transactions short.',
          cheat: '- ACID: Atomicity, Consistency, Isolation, Durability.\n- MVCC gives PostgreSQL snapshots/visibility, not “no locks.”\n- Short transactions reduce lock exposure.\n- Retry serialization/deadlock failures where safe.',
          recall: '- Which ACID property is about committed survival?\n- Why can stronger isolation affect throughput?\n- Why do long transactions matter?',
        }),
      },
      {
        slug: 'indexing-explain',
        title: 'Indexing & EXPLAIN',
        summary: 'B-tree indexes, selectivity, plans, and evidence-based optimization.',
        content: lecture({
          concept: 'An index is an auxiliary structure that speeds lookups or enforces uniqueness but adds write and storage cost. PostgreSQL query planning uses statistics and estimates. `EXPLAIN` shows a plan; `EXPLAIN (ANALYZE, BUFFERS)` executes and reports estimated vs. actual work. Optimize from evidence, not index count.',
          diagram: 'Predicate -> Planner -> Candidate plans -> estimated cost -> execute\n                     ^\n              table statistics',
          example: '```sql\nCREATE INDEX CONCURRENTLY idx_order_customer_created\nON customer_order (customer_id, created_at DESC);\n\nEXPLAIN (ANALYZE, BUFFERS)\nSELECT * FROM customer_order\nWHERE customer_id = 42\nORDER BY created_at DESC\nLIMIT 20;\n```\n\nRun `ANALYZE` after major distribution changes; parameter and data shape affect plans.',
          tradeoffs: 'Index every column? No. Small tables, low-selectivity predicates, heavy writes, and unused indexes are costs. Composite index column order and leading/equality/range predicates matter. Covering indexes can reduce heap reads but are larger.',
          cheat: '- B-tree default for equality/range.\n- Plan: Seq Scan / Index Scan / Bitmap; read actual rows/time/buffers.\n- Composite index order follows useful access pattern.\n- Measure after changes and remove unused indexes deliberately.',
          recall: '- What does `EXPLAIN ANALYZE` add to `EXPLAIN`?\n- Why can an index make writes slower?\n- What should you correlate in estimated versus actual rows?',
        }),
      },
    ],
    quiz: [
      { id: 'sql-mcq-1', prompt: 'An order table contains customer_name copied for every order. Which normalization concern is this?', type: 'mcq', options: ['Derived state', 'Transitive/denormalized customer dependency', 'A missing index', 'A Cartesian join'], answer: 'Transitive/denormalized customer dependency', explanation: 'Customer name depends on customer, not the order key, and duplicating it can create update anomalies.' },
      { id: 'sql-mcq-2', prompt: 'Which join keeps all rows from the left relation and matching right rows?', type: 'mcq', options: ['INNER JOIN', 'LEFT JOIN', 'CROSS JOIN', 'SEMI JOIN'], answer: 'LEFT JOIN', explanation: 'LEFT JOIN preserves every left row and fills unmatched right attributes with NULL.' },
      { id: 'sql-short-1', prompt: 'Scenario: a report plan estimates 10 rows but reads 1 million. Name one next investigative step.', type: 'short', keywords: ['analyze', 'statistics', 'buffers', 'actual', 'predicate', 'plan'], explanation: 'Check and refresh statistics, predicates/data distribution, and ANALYZE/BUFFERS evidence.' },
    ],
  },
  {
    name: 'Backend & APIs',
    description: 'HTTP, REST, idempotency, auth, hashing, dependency injection, errors, and rate limiting.',
    lessons: [
      {
        slug: 'http-rest-status',
        title: 'HTTP, REST & Status Codes',
        summary: 'Resources, representations, methods, cache semantics, and precise status codes.',
        content: lecture({
          concept: 'HTTP is a stateless request/response protocol with methods, headers, status codes, and representations. REST uses resources and uniform interfaces; it is an architectural style, not simply JSON over POST. Method semantics communicate safety and idempotency. Responses should distinguish client, server, authentication, authorization, and resource-state failures.',
          diagram: 'Client -> method/path/headers/body -> Server\n        <- status/headers/representation',
          example: '```http\nPOST /payments HTTP/1.1\nIdempotency-Key: pay-2026-001\nContent-Type: application/json\n\n{\"order_id\":\"o-42\",\"amount\":2500}\n```\n\nUse 201 for a created resource, 204 for successful no-content, 400 for malformed input, 401 for unauthenticated, 403 for authenticated but forbidden, 409 for state conflicts, 422 for semantic validation, and 429 for throttling.',
          tradeoffs: 'RPC-style nested actions can be useful but should be explicit. 422 semantics vary by API. 401 versus 403 and 404 for protected resources are security and discoverability choices. A 500 should not expose internals.',
          cheat: '- GET is safe/read-oriented; HEAD etc.; POST creates/actions; PUT replace; PATCH partial.\n- Safe: read-only intent; idempotent: repeated effect is equivalent.\n- 2xx success, 4xx caller/request, 5xx server.',
          recall: '- Which methods are generally idempotent?\n- Difference between 401 and 403?\n- What is an HTTP representation?',
        }),
      },
      {
        slug: 'idempotency',
        title: 'Idempotency & Retries',
        summary: 'Safe retries, idempotency keys, deduplication, and distributed operation design.',
        content: lecture({
          concept: 'An operation is idempotent if applying it multiple times has the same intended effect as applying once. Network failures make client retries unavoidable. Servers should record an idempotency key and the result for state-changing operations that cannot safely duplicate.',
          diagram: 'Retry -> Key lookup -> found result: replay\n                    -> absent: execute -> record result',
          example: '```python\n# Pseudocode\nresult = store.begin(key)\nif result.exists:\n    return result.response\nwith transaction:\n    payment = create_once(payment_key=key)\n    store.save_response(key, payment.to_response())\nreturn payment.response\n```\n\nBind keys to account/operation and expire them according to business policy.',
          tradeoffs: 'Replaying the same status/body may be complex if resources change. Unique constraints can enforce once-only writes. Blind retries without backoff can amplify outages; use jitter and bounded attempts.',
          cheat: '- GET/PUT/DELETE generally idempotent under HTTP semantics; POST usually is not.\n- Idempotency is effect equivalence, not identical wire response necessarily.\n- Unique keys enforce atomic dedupe.',
          recall: '- Why is retrying POST payment risky?\n- What should an idempotency key scope include?\n- What is exponential backoff with jitter?',
        }),
      },
      {
        slug: 'auth-hashing-jwt',
        title: 'Authentication, Hashing & JWT',
        summary: 'Identity, authorization, password storage, signed tokens, and revocation.',
        content: lecture({
          concept: 'Authentication proves identity; authorization decides permission. Passwords should be slow-hash encoded with Argon2/bcrypt and unique salts. JWTs are signed claims/tokens, not automatically encrypted or always the best session mechanism. Verify signature and registered claims, issue narrow scopes, and define revocation/rotation.',
          diagram: 'Credentials -> verify slow hash -> claims -> sign -> token\nToken -> verify signature/exp/aud/iss -> policy -> allow/deny',
          example: '```text\nClaims: sub, iss, aud, exp, iat, scope\nNever put passwords or secrets in JWT payload.\n```\n\n```python\n# bcrypt example (library-dependent)\npassword_hash = bcrypt.hashpw(password, bcrypt.gensalt(rounds=12))\nvalid = bcrypt.checkpw(password, password_hash)\n```\n\nProtect signing keys, validate audience/issuer/expiry, and use short lifetimes with a defined refresh policy.',
          tradeoffs: 'Opaque server-side sessions are easier to revoke; JWTs scale verification but revocation and size need design. Cookies require CSRF defenses; bearer tokens require storage and exfiltration defenses. Authorization should use resource and action policy, not only a role string.',
          cheat: '- Authentication != authorization.\n- Hash passwords; do not encrypt for normal comparison.\n- Verify JWT signature + exp + iss + aud + expected scope.\n- Revocation and key rotation are operational requirements.',
          recall: '- Why are salted slow hashes used?\n- What JWT claims should be validated?\n- How do opaque sessions differ from JWT revocation?',
        }),
      },
      {
        slug: 'backend-boundaries-errors',
        title: 'Dependency Injection, Errors & Rate Limiting',
        summary: 'Composability, stable error contracts, backoff, and abuse controls.',
        content: lecture({
          concept: 'Dependency injection supplies collaborators explicitly instead of constructing globals, improving testability and configuration. Error handling should normalize expected failures and avoid leaking internals. Rate limiting protects capacity using a policy keyed appropriately (identity/IP/token/resource), response headers, and distributed counters.',
          diagram: 'Request -> middleware -> handler -> service -> repository\n               |             |          \\\n               +-- error map +-- limiter',
          example: '```json\n{\n  \"error\": {\"code\":\"RESOURCE_NOT_FOUND\",\"message\":\"User not found\",\"request_id\":\"req-123\"}\n}\n```\n\n```python\nclass UserService:\n    def __init__(self, repository):\n        self.repository = repository\n```\n\nExpected validation/domain failures should be mapped to 4xx; infrastructure failures should be logged and map to 5xx or 503.',
          tradeoffs: 'A DI container can obscure composition; a few explicit constructors are often simpler. Global 429 keys can punish shared NATs; per-user limits are bypassable. Fixed windows burst, sliding windows smooth but cost more.',
          cheat: '- Inject collaborators for testability; avoid service locator/global mutation.\n- Return stable codes plus request/correlation IDs.\n- Limit before expensive work when safe.\n- 503/Retry-After communicate temporary capacity failure.',
          recall: '- Why is dependency injection useful in tests?\n- What belongs in an API error contract?\n- Fixed-window versus sliding-window rate limiting?',
        }),
      },
    ],
    quiz: [
      { id: 'be-mcq-1', prompt: 'A POST payment succeeds but the client times out and retries. Which design reduces duplicate charges?', type: 'mcq', options: ['Random URL on each retry', 'Idempotency key and dedupe', 'Disable HTTPS', 'Return 500 always'], answer: 'Idempotency key and dedupe', explanation: 'An idempotency key lets the server recognize retries and return or preserve the original operation result.' },
      { id: 'be-mcq-2', prompt: 'A valid authenticated user lacks permission to delete a resource. Which status is best?', type: 'mcq', options: ['401', '403', '404', '503'], answer: '403', explanation: '403 means authenticated identity is known but forbidden; 401 indicates authentication failure or absence.' },
      { id: 'be-short-1', prompt: 'Scenario: password storage and JWT validation. Give two security checks.', type: 'short', keywords: ['slow', 'salt', 'argon', 'bcrypt', 'signature', 'expiry', 'exp', 'audience', 'issuer'], explanation: 'Passwords require salted slow hashes; JWTs require signature plus expiry/audience/issuer and policy checks.' },
    ],
  },
  {
    name: 'Frontend & React Architecture',
    description: 'Component lifecycle, state, hooks, derived state, async caching, accessibility, and performance.',
    lessons: [
      {
        slug: 'react-lifecycle-state',
        title: 'Components, Lifecycle & State',
        summary: 'Render models, effects, state ownership, and derived state.',
        content: lecture({
          concept: 'React components are functions of props and state that produce UI. Rendering should be pure; effects synchronize with external systems after commit. State should live near the components that own/change it. Derived values should generally be calculated instead of duplicated.',
          diagram: 'Props + state -> render -> commit DOM\n                ^             |\n         events/state       effects -> external systems',
          example: '```tsx\nconst [items, setItems] = useState<Item[]>([]);\nconst [query, setQuery] = useState(\"\");\nconst filtered = useMemo(\n  () => items.filter((item) => item.name.includes(query)),\n  [items, query]\n);\n```\n\nDo not copy `filtered` into state if `items` and `query` are sufficient.',
          tradeoffs: 'Global state solves cross-tree sharing but adds coupling and invalidation work. Effect timing differs from render and can create stale/duplicate work. `useMemo` is optimization, not a semantic necessity unless expensive.',
          cheat: '- State: changes over time and affects render.\n- Props: parent-to-child input.\n- Derived state: calculate; do not copy.\n- Effects: external synchronization and cleanup.',
          recall: '- What is impure behavior in render?\n- Why might storing filtered items in state be wrong?\n- What is a correct effect cleanup?',
        }),
      },
      {
        slug: 'hooks-async-caching',
        title: 'Hooks, Async & Caching',
        summary: 'Hook rules, request cancellation, stale results, and cache invalidation.',
        content: lecture({
          concept: 'Hooks compose stateful behavior and must run in a stable component/hook order. Async UI needs loading, success, error, stale-result, cancellation, and race handling. Caches must define keys, freshness, invalidation, and ownership.',
          diagram: 'Action -> request(key) -> cache lookup -> network\n                                 |            |\n                              fresh       stale/error',
          example: '```tsx\nuseEffect(() => {\n  const controller = new AbortController();\n  fetch(`/items?q=${q}`, { signal: controller.signal })\n    .then(setResult)\n    .catch((error) => {\n      if (error.name !== \"AbortError\") setError(error);\n    });\n  return () => controller.abort();\n}, [q]);\n```\n\nIgnore stale responses or cancel them when a newer query supersedes them.',
          tradeoffs: 'Debounce lowers requests but delays feedback. Stale-while-revalidate improves perceived latency but can display old data. Global caches require invalidation and memory policies.',
          cheat: '- Effect cleanup and AbortController protect superseded work.\n- Request identity includes query/tenant/relevant parameters.\n- Loading alone is insufficient for stale/error/race states.',
          recall: '- Why can async effects race?\n- What makes a cache key correct?\n- Where should request cancellation happen?',
        }),
      },
      {
        slug: 'frontend-a11y-performance',
        title: 'Accessibility & Performance',
        summary: 'Semantic UI, keyboard/focus behavior, Core Web Vitals, and rendering cost.',
        content: lecture({
          concept: 'Accessible UI uses semantic HTML, keyboard operability, visible focus, labels, status announcements, and appropriate ARIA only where native semantics are insufficient. Performance is user-centered: loading, interaction, layout stability, and rendering/network work.',
          diagram: 'Semantic structure -> keyboard/focus -> assistive tech\nBundle/data/network -> paint -> interaction -> vitals',
          example: '```tsx\n<button type=\"button\" aria-pressed={active} onClick={toggle}>\n  Filter\n</button>\n```\n\nUse native buttons for actions and labels for inputs. Add reduced-motion fallbacks and preserve visible focus. Measure largest contentful paint, interaction responsiveness, and layout shifts.',
          tradeoffs: 'ARIA can improve custom widgets but must implement complete keyboard/focus semantics. Premature memoization adds complexity. Code splitting helps initial load but extra chunks/churn can hurt interaction.',
          cheat: '- Native semantics first; ARIA supplements.\n- Keyboard and focus are core, not optional.\n- Reduced motion: remove/shorten non-essential animation.\n- Profile before optimizing.',
          recall: '- Why prefer a native button?\n- What does visible focus test?\n- Which LCP/INP/CLS concerns matter?',
        }),
      },
    ],
    quiz: [
      { id: 'fe-mcq-1', prompt: 'Which is usually correct for a filtered list derived from `items` and `query`?', type: 'mcq', options: ['Store filtered items as duplicated state', 'Calculate it from items/query', 'Put it in a DOM query', 'Ignore items'], answer: 'Calculate it from items/query', explanation: 'Derived values can drift if duplicated state is not updated consistently.' },
      { id: 'fe-mcq-2', prompt: 'A fast-typing search causes responses for older queries to arrive later. What should be handled?', type: 'mcq', options: ['Race/stale responses', 'CSS inheritance', 'Big-O', 'Foreign keys'], answer: 'Race/stale responses', explanation: 'Cancellation or result identity checks prevent stale responses from replacing newer UI.' },
      { id: 'fe-short-1', prompt: 'Scenario: a custom dialog must be keyboard accessible. Name two requirements.', type: 'short', keywords: ['focus', 'escape', 'tab', 'keyboard', 'aria', 'trap'], explanation: 'Consider semantic/ARIA roles, focus entry/return, keyboard dismissal, and focus containment.' },
    ],
  },
  {
    name: 'System Design, Testing & Deployment',
    description: 'Caching, queues, observability, tests, CI/CD, and cloud cold starts.',
    lessons: [
      {
        slug: 'caching-queues',
        title: 'Caching & Queues',
        summary: 'Cache layers, invalidation, TTLs, asynchronous work, retries, and delivery semantics.',
        content: lecture({
          concept: 'Caching stores reusable computed or fetched data closer to consumers to reduce latency/load. Queues decouple producers and workers for asynchronous or bursty work. Both introduce consistency, failure, duplication, and ordering questions.',
          diagram: 'Client -> API -> cache --> hit\n                    \\\\ miss -> source -> fill cache\nAPI -> queue -> worker -> result/store',
          example: '```text\ncache key: tenant:42:user:7:profile:v3\nTTL: 300s\non write: update source, invalidate affected key(s)\n```\n\nQueue jobs need idempotency keys, bounded retries, dead-letter handling, and visible status. Never silently discard poison jobs.',
          tradeoffs: 'TTL trades freshness for read cost; write invalidation can be precise but complex. Queues improve decoupling but add eventual consistency and back-pressure. At-least-once delivery requires worker dedupe.',
          cheat: '- Cache-aside: read cache then source/fill.\n- Invalidate on writes or accept TTL staleness.\n- Queue delivery: at-most-once/at-least-once/exactly-once (usually semantics at boundaries).',
          recall: '- Why is cache invalidation difficult?\n- What makes a queue worker retry-safe?\n- When should work move to a queue?',
        }),
      },
      {
        slug: 'observability',
        title: 'Observability & Failure Analysis',
        summary: 'Metrics, logs, traces, SLOs, alerting, and correlation.',
        content: lecture({
          concept: 'Observability is the ability to understand internal state from external telemetry. Metrics support aggregation and alerting, logs provide event detail, and traces follow requests across services. SLOs express reliable targets and should connect to user impact.',
          diagram: 'Request -> trace ID + span -> service A -> service B\n               | metrics    | logs       | trace',
          example: '```text\nrequest_id=req-123 trace_id=... status=503 duration_ms=842\nmetric: api_request_duration_seconds{route="/search",status="503"}\nSLO: 99.9% successful search responses over 30 days\n```\n\nCorrelate IDs, avoid secret/cardinality explosions, and alert on symptoms rather than every implementation detail.',
          tradeoffs: 'More telemetry improves diagnosis but costs money and can create noise/privacy risk. 100% tracing is expensive; sampling needs careful tail/error policies. Alerts should be actionable and linked to runbooks.',
          cheat: '- Three pillars: metrics, logs, traces.\n- SLI: measured quantity; SLO: target; SLA: externally agreed consequence.\n- High-cardinality IDs usually belong to logs/traces, not metric labels.',
          recall: '- Difference between SLI and SLO?\n- What makes an alert actionable?\n- Why avoid request IDs as metric labels?',
        }),
      },
      {
        slug: 'testing-strategy',
        title: 'Testing Pyramid & Integration Tests',
        summary: 'Unit, integration, contract, end-to-end tests and test reliability.',
        content: lecture({
          concept: 'Tests are executable specifications and risk controls. Unit tests isolate behavior, integration tests verify boundaries, contract tests protect interfaces, and end-to-end tests validate critical workflows. The mix should reflect risk and cost.',
          diagram: 'Few: E2E / critical workflows\n   Integration / contracts\nMany: fast unit tests',
          example: '```python\ndef test_transfer_is_atomic(db):\n    with pytest.raises(InsufficientFunds):\n        transfer(db, from_id=1, to_id=2, amount=9999)\n    assert balance(db, 1) == 100\n```\n\nUse test doubles for unstable or expensive dependencies, but test real database/HTTP boundaries where bugs occur.',
          tradeoffs: 'Mocks can verify implementation rather than behavior and become brittle. End-to-end suites are valuable but slow/flaky. Integration environments must be deterministic and isolated.',
          cheat: '- Unit: focused logic; integration: real boundary; contract: producer/consumer compatibility.\n- Test observable behavior and cleanup data.\n- Flaky test: quarantine/fix root cause, do not normalize.',
          recall: '- Why is a test pyramid a heuristic rather than rule?\n- Difference between mock and fake?\n- What makes a test useful?',
        }),
      },
      {
        slug: 'cicd-cloud-cold-start',
        title: 'CI/CD & Cloud Cold Starts',
        summary: 'Delivery pipelines, environments, immutable artifacts, scaling, and cold-start trade-offs.',
        content: lecture({
          concept: 'CI repeatedly validates changes; CD promotes immutable artifacts through controlled environments. Cloud cold starts are initialization delays for idle or newly scaled instances. Optimize critical-path startup and provision policy, while remembering that caching and warm pools have cost.',
          diagram: 'Commit -> CI tests -> artifact -> staging -> approval/probe -> production\n                                      | rollback artifact',
          example: '```yaml\n# CI gates (conceptual)\nsteps:\n  - install-and-build\n  - unit-and-integration-tests\n  - scan-dependencies\n  - build-immutable-artifact\n  - deploy-to-staging\n  - smoke-test\n  - promote-same-artifact\n```\n\nPin/runtime-minimize startup work and measure p95 cold-start latency.',
          tradeoffs: 'Long CI protects quality but slows feedback. Rebuilding per environment breaks immutability. Warm instances reduce latency but cost; provisioned concurrency can worsen capacity/cost design.',
          cheat: '- Promote the same artifact rather than rebuild.\n- Separate deploy and release/feature exposure when useful.\n- Cold start has download/runtime/init/network phases.',
          recall: '- Difference between continuous delivery and deployment?\n- Why promote the same artifact?\n- Which phases can contribute to cold start?',
        }),
      },
    ],
    quiz: [
      { id: 'ops-mcq-1', prompt: 'An at-least-once queue delivers the same payment job twice. What must the worker have?', type: 'mcq', options: ['A longer timeout', 'Idempotency/deduplication', 'No logging', 'A larger queue'], answer: 'Idempotency/deduplication', explanation: 'At-least-once delivery permits duplicates, so effect-bearing work must deduplicate.' },
      { id: 'ops-mcq-2', prompt: 'Which is an SLO example?', type: 'mcq', options: ['A log format', '99.9% success over 30 days', 'A CPU instruction', 'A database column'], answer: '99.9% success over 30 days', explanation: 'An SLO is a target over a time window for an SLI.' },
      { id: 'ops-short-1', prompt: 'Scenario: production deploy has intermittent cold-start latency. Give two mitigation categories.', type: 'short', keywords: ['warm', 'provision', 'startup', 'bundle', 'dependency', 'cache', 'autoscale'], explanation: 'Reduce initialization and package/startup work, or use appropriate warming/provisioning/policy for traffic.' },
    ],
  },
];
