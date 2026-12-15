# Design, code style and review guide

Use it at three moments: before you design, while you write the code, and when
you review. The first two sections say what to do. The principles table gives
the question behind each rule, and the later sections give examples
that illustrate how to apply the rules in practice.

## Before you implement

Do these steps in sequence, before the first line of production code. Each
step takes minutes, and each one prevents a class of review comment.

1. **Write the caller's code first (D1, D8, D12).** Name the real consumer.
   Write the five to ten lines that the consumer will write: the imports, the
   inputs, the one call, the result. An awkward example shows an awkward API.
   Keep the example; it becomes the test and the documented demo.
2. **Search before you build (D7).** Look in the existing codebase, then in the pinned
   libraries, for the mechanism. Read the library's API for the pinned
   version. When the library already unifies the cases (obstore: a local
   folder and a bucket), call it directly. Before you wrap a library, read
   how it names and prints its own objects: obstore's stores print their
   bucket and prefix, so a wrapper that only carried a name was not needed.
   Try each sketch, yours or a reviewer's, against the pinned version before
   you accept it.
3. **Give each responsibility one owner (D1).** Write one sentence for each
   new module, class and function. A sentence that needs "and" is two blocks.
   Apply the change test: if the backend, the store or the format changed,
   only one module changes.
4. **Model the inputs (D3, D4, D5).** Decide first which types are pydantic
   models, with the three questions of *Pydantic models* below; they come
   before "use the simplest record". Each group of configuration inputs is
   one pydantic model. The rule of one field is its type. A rule across
   fields is a validator. Derive a dependent value; do not ask for it. A
   check against outside data (a dataset, a checkpoint, a machine) is a
   function, called where that data is known. A model holds only what its
   rules and its consumer read. Decide the error type and what a refusal
   shows as part of the model: callers and tests depend on both. Details:
   *Pydantic models* below.
5. **Parse and open at the entry, then pass objects (D2, D4).** A raw string
   is parsed once, where it enters the program. A resource is opened once.
   Functions below the entry take the parsed type or the open object, never
   the string. Decide who creates, owns and releases each piece of state.
6. **Plan one path (D13).** Local and remote, CPU and GPU, one backend and
   another go through the same calls. When you plan a second path, find the
   interface that removes it.
7. **Size each guarantee (D14).** For each guarantee (durable, atomic,
   exactly once), name the failure it protects against and the cost of that
   failure. Use the cheapest mechanism that detects or recovers from it.
8. **Decide the failures (D9, D15).** List the inputs and states that must fail.
   For each check, name the value that causes the constraint, and make the
   check read that value.
   Each one raises a named error, once, where the code knows the meaning.
9. **Choose the checks (D11, D12).** For each requirement, name the test and
   the bug that makes it fail. Plan to see each new test fail.

When a step changes a decision that a design doc records, change the doc in
the same change.

## Code style

- **The main function tells the story.** A reader of the main function alone
  sees what goes in, what comes out, and each step in sequence
  (`read → transform → write`). Each step hides its work behind one call.
- **Names follow the section *Naming* below.**
- **A class holds state or an invariant; a function does one step.** Make a
  class when callers always use the same functions together on the same
  inputs: its constructor runs the check, so a caller cannot skip it
  (`PolicyDatasetMap`). Do not make a class that only holds a library object
  and a label.
- **No wrapper without a boundary.** A function that forwards one call is
  removed. A class of our own over a library is justified in two cases: the
  backends differ in API and we must unify them, or the class holds state of
  its own. In no other case: call the library.
- **A helper that only feeds a library's low-level API is a warning.** It
  usually means the code asks the library for more than the need. Find the
  plain form first (one `ValueError` with all messages, not hand-built error
  details).
- **An `except` clause is a dependency.** A package that catches a library's
  exception imports that library and must declare it. Decide that before you
  move error handling into a caller.
- **Text that tests assert on is a contract.** Before you remove the source
  of a name in a message or a log, find the tests that read it.
- **No callable parameter to join two paths.** A function that takes
  `write` and `describe` callables so that two cases can share it is two
  paths in one name. Make one path (D13).
- **No type test on a collaborator outside its boundary module.** A check of
  "local or bucket" (`isinstance`, `startswith("gs://")`) appears in one
  module only.
- **Pass narrow inputs.** A function takes the fields it reads, not a whole
  context object.
- **A data structure fits its use.** A dict is read by key. A sequence of
  pairs that code only loops over is a list or a tuple.
- **Translate an error once.** Catch a library's error where the domain
  meaning is known, and raise the domain error there. Do not pass it through
  a second general error on the way.
- **A stated reason is true.** A docstring or an error message that gives a
  reason has a type, a check or a configuration behind it. With none, state
  the rule that the code enforces.
- **Short docstrings.** One sentence says what the function does; then the
  contract: units, errors, ownership. The history and the argument for a
  decision go in the design doc.
- **Tests read as examples.** A test calls the consumer-facing interface
  with readable inputs and asserts the result that a consumer sees.

## Pydantic models

### When a type is a pydantic model

Ask these three questions first, before you choose any other kind of record.
One "yes" makes the type a pydantic model:

1. **Does the value come from outside the program?** A file, a command-line
   flag, an environment variable, a person, another service.
2. **Is it stored or sent?** Written to a file, put in a job, read back later.
3. **Does it have rules that a person must be told about when they break
   them?**

**These questions come before the rule "use the simplest record"**  . Only when all three answers are
"no" is the type an internal record, and only then does the simplest record
apply: a dataclass, a `NamedTuple` or a `TypedDict`.

The value's outermost use decides, because a type cannot be half of each. A
location is passed between our own functions, which looks internal, but it is
born in a file, a flag and an environment variable, so it is a pydantic model.
A batch that the loader makes and the next line reads is born inside the
program, so it is a dataclass.

| Type | The three answers | Kind |
| --- | --- | --- |
| `TrainingSpec`, `JobSpec`, a checkpoint's manifest | From outside; stored | Pydantic |
| `GcsLocation`, `LocalLocation` | A field of the training spec; a flag; an environment variable | Pydantic |
| `TrainingJobConfig` | A person supplies the values and can get them wrong; not stored | Pydantic; the close case |
| `DatasetBatch` | Made and read by our code, in one step | Dataclass |
| `PolicyDatasetMap` | Holds behavior and a checked state, not data to parse | Plain class |
| The arguments of `run()` | Objects that the caller's code built | Plain arguments |

Pydantic is not for a check against outside data (a function, called where
the data is known), not for a class that does work or owns a resource, and
not for a group of arguments that is only passed on.

When the locations were dataclasses, three extra pieces were needed to make
them work as a config field: a parse function that held all the rules, its
own error type, and a hand-written schema. As pydantic models they need none.

### How to write one

Use the following forms:

- **A type that is one value is a `RootModel`.** It reads from that value and
  writes it back, with no before-validator and no serializer, and its JSON
  schema is correct. A location is `RootModel[str]` with a `uri` property; a
  model with one `uri` field would describe an object where the document
  holds a string.
- **The rule of one field is its type; the rules across fields are one
  validator** that collects the broken rules and raises them together, in one
  `ValueError` whose message names each field. Pydantic reports the field
  errors first, and the errors across fields only when each field is valid.
- **A check that needs outside data is a function, not a validator.** A
  validator does no I/O.
- **Do not make a changed copy of a parsed model.** `model_copy(update=...)`
  and `model_construct` run no rule. Build a new model with the constructor.
- **Know what a refusal shows.** With `hide_input_in_errors`, the text of an
  error does not show the bad value, so a message that you write names the
  field and the value itself.
- **A model holds only what its rules and its consumer read.** A field that
  holds a whole object to read one value of it is too wide
  (`data_uri`, not the whole `TrainingSpec`).
- **Two models stay apart when they differ in lifetime.** Ask who stores it,
  who reads it, and how many of one exist for each of the other. `TrainingSpec`
  is stored, the worker reads it, and one serves many jobs;
  `TrainingJobConfig` lives for one call on the caller's side.
- **One convention for all models.** Before you add a guard to one model (a
  second validation, a copy that validates), look at what the consumers of
  the other models do. Close a general gap for all of them, in one decision.

## Naming

A reader who has not seen the design must know from the name what the thing
is. Use consistent Python naming conventions and the following rules.

| What | Rule | Yes | No |
| --- | --- | --- | --- |
| Case | `snake_case` for functions and variables, `CapWords` for classes, `UPPER_SNAKE_CASE` for constants. A private name has a leading `_`. | `parse_location`, `JobSpec`, `RUN_DIR_VAR` | `parseLocation`, `job_Spec` |
| Function | Starts with a verb and says what the call does or returns, read with its object and arguments. | `build_job_spec_from_training_config`, `open_store` | `build_train_job_spec`, `_problem` |
| Function that answers yes or no | Starts with `is_`, `has_` or `can_`, and returns a `bool`. | `is_save_due` | `_is_a_location` for a function that returns the location |
| Class | A noun for the thing it is. No `Manager`, `Helper`, `Handler` or `Util`. | `PolicyDatasetMap`, `Checkpointer` | `MapHelper`, `DataManager` |
| Module (file) | Its one responsibility; the folder gives the context. | `run.py` in `trainer/` | `pipeline.py`, `utils.py`, `helpers.py` |
| Variable and field | What it holds, not its type. | `uri`, `training_spec` | `text`, `objects`, `data`, `spec` beside a `JobSpec` |
| Collection | A plural noun; a mapping says key and value. | `policy_feature_to_dataset_field` | `mapping`, `locations` for pairs that nothing reads by key |
| Physical value | The quantity with no unit for SI; the unit in the name for a value that is not SI. | `max_wait`, `disk_gb` | `timeout_seconds`, `disk` |

Twelve rules apply to all of them:

- **One thing, one name.** The name in the design doc is the name in the
  identifiers, the docstrings and the error messages. "The document" for the
  training spec is a second name.
- **Only the words that the context does not say.**
  `policy.validate_dataset(...)`, not `policy.validate_policy_dataset(...)`.
  But a name must stand alone where it is read: `Location` in a module of
  its own says less than `StorageLocation`.
- **No vague word.** `process`, `handle`, `helper`, `manager`, `data`,
  `info`, `util` and `misc` name nothing.
- **Whole words.** No abbreviation that the domain does not use: `resources`,
  not `res`; `gpu` and `uri` are domain words.
- **Check the neighbors.** Two names that sit side by side must not be
  confused: a job executes a run, so `training_run.py` beside
  `training_job.py` confuses.
- **A test name states the behavior.** It says what happens, as a sentence:
  `test_a_local_dataset_for_a_job_in_an_image_is_refused`.
- **Name an object for what it is, not for the act that uses it.**
  `TrainingJobConfig` holds a job's settings; `TrainingSubmission` named the
  act of submitting.
- **A function named `build_X` returns an `X`.** A builder that takes a
  `TrainingJobSpec` and returns a `JobSpec` must not be named
  `build_training_job_spec`.
- **A name must not look like a subclass of a type it is not.**
  `TrainingJobSpec` beside `JobSpec` reads as "a `JobSpec` for training".
- **A helper's name says what it returns, in the library's terms.**
  `_make_problem` returned pydantic's error details.
- **Read the name at its call site.** A rename that is right for the class
  can be wrong where it is used: `text` → `uri` gave `spec.data.uri.uri`.
- **Rename before review.** A name is cheapest to change before a reviewer
  and other code depend on it.

When a good name is hard to find, the block probably does two things, or
nothing of its own (D1, D10).

## Reviewing

**Review the contract, not just the diff.** Identify the real consumer and
observable behavior first. A finding must explain the **location, failing
scenario, impact, and suggested direction**. Cite a principle ID only as
supporting context. Favor changes that improve code health; do not demand
perfect code or introduce complexity for hypothetical future needs.

## Principles

| ID | Principle | Review question |
| --- | --- | --- |
| D1 | **Put responsibilities and dependencies at the right boundary.** | Who owns each decision? Does each block do one job, take only what it needs, and receive collaborators rather than constructing them? Do general modules avoid imports from specific apps and backends? If the backend behind a block changed, would only that block change? Does a model or a function hold only what it reads? Does a package declare each library whose exceptions it catches? |
| D2 | **Make state lifetime explicit.** | Who creates, owns, updates, and releases state? Is it scoped to a call, batch, action chunk, session, or run? |
| D3 | **Keep one source of truth.** | Is a fact derived rather than independently configured? Are we duplicating a schema, domain type, or library default? Repeated code is better than conflicting facts. Does this code follow the convention of its neighbors, or does it add a mechanism that only it has? |
| D4 | **Parse once into useful types.** | Can the input boundary turn supported raw data into a type that downstream consumers can trust, instead of repeatedly parsing or checking dictionaries? Is every group of configuration inputs one schema model (for example, Pydantic in Python), with rules across fields as its validators, so that the caller gets all errors together? Do the rules of a type live in the type, and does the code pass the parsed or opened object on, not the raw string? |
| D5 | **Keep configuration separate from runtime state.** | Are user intent, actual capability, and observed runtime values distinct? Does every configuration option have a real consumer? Do two models that differ in who stores them, who reads them and how many exist stay apart? |
| D6 | **Enforce invariants at their owning boundary.** | Can a common entry point guarantee the rule once? Are duplicate checks needed at independent trust/process boundaries? |
| D7 | **Reuse before building.** | Can the standard library or a pinned dependency do this? Does a wrapper provide a genuine boundary, or only forward calls? A class of our own over a library is justified when it unifies APIs that differ or holds state of its own. |
| D8 | **Build the smallest useful increment.** | Which current consumer needs each abstraction, option, or compatibility path? Can a simple example prove the intended API? Is this change focused, safe, and reviewable on its own? Which consumer needs each capability, not only each abstraction: is the cheap form of the need enough? |
| D9 | **Make failure explicit.** | Does invalid input fail meaningfully instead of silently changing behavior? Are normal outcomes unnecessarily treated as exceptions? Is an error translated once, where the code adds meaning to it? |
| D10 | **Make names and execution flow tell the story.** | Reading only the main function, can someone tell what goes in, what comes out, and what each step does? Do variables, functions, and classes name their purpose precisely, without vague names (`process`, `handle`, `helper`, `data`) or excessive length? Does each module hide meaningful work behind a small, hard-to-misuse interface rather than shallow indirection? Does one thing have one name in identifiers, docstrings, and error messages? Does a name say what the value holds, not its type (`uri`, not `text`)? |
| D11 | **Test observable behavior clearly.** | Which plausible bug makes the test fail? Could it pass if the operation did nothing? Does it exercise a consumer-facing interface with readable inputs and assertions, rather than duplicate or generated noise? |
| D12 | **Verify the complete contract.** | Do callers, examples, stored formats, and docs agree with actual results? Does a type, check, or configuration back each reason that a docstring or error message gives? Can another developer run the documented demo/tests, including a clean setup for build changes? After a change of responsibility, do the docs still state the old division, in words that a search for the old names does not find? Which tests assert on a message or a name that this change removes? |
| D13 | **One code path for one job.** | Do all cases (local and remote, one backend and another) go through the same calls of one interface? Does a function take callables, or branch on the type of a collaborator, only to serve two paths? |
| D14 | **Match the guarantee to the failure.** | Which failure does this guarantee protect against, and what does that failure cost without it? Can a cheaper mechanism detect or recover from it? |
| D15 | **A check reads the cause of its constraint.** | Which value causes this constraint? Does the check read that value, or one that only goes with it today? If the two came apart, which would the rule follow? |

## Additional design guidance

- **Names tell the story (D10):** A reader should understand the inputs,
  outputs, and sequence by reading the main function alone. Prefer domain-specific
  names such as `find_route` and `estimate_cost` over vague names like `helper`
  or `handle`; avoid names so long they obscure the flow.
- **Cohesive, deep blocks (D1, D10):** The application layer composes steps
  (`read → transform → write`); each step hides its implementation. Keep
  vendor-specific backends at the edge, and inject collaborators when that
  makes the core independent. A block that needs several unrelated "ands"
  to describe its job probably has unclear boundaries.
- **Usable interfaces (D1, D8, D10):** Expose only what callers need; avoid
  giving a component an entire context object just to access one field.
  Provide a minimal usage example for a new library. An awkward example
  often reveals an awkward API.
- **Fewer facts and knobs (D3–D5):** Reuse domain types, derive dependent
  values, and keep implementation constants in code rather than user config.
  Parse stable input facts once; check *changing external facts* when used.
 
- **Focused tests and reproducible use (D11, D12):** Prefer a few tests that
  distinguish failure modes over many near-duplicates. Readable test setup
  can justify some repetition. Run the example/tests; for build changes,
  verify the documented build setup from a clean host.

## Practical design patterns

- **Configuration is a schema model with its own rules (D4, D6, D9):** A
  function that takes loose keyword arguments and checks them by hand is a
  configuration without a model; so is a dataclass whose rules live in a
  separate parse function. Put the inputs in one pydantic model. The rule of
  one field is its type, and a rule across fields (the device against the
  resources) is a validator, so the caller gets all errors together and the
  builder only builds. The location classes, as models, validate and
  serialize themselves, with no custom `pydantic_core` schema.
- **Parse and open once, then pass the object (D2, D4):** Each storage
  function took the location as a string, checked it again and opened a new
  store: five stores before the first step of a resume. Parse the location
  where it enters, open the store once, and pass the store.
- **One object for what callers always use together (D1, D6, D10):** The
  compatibility check, the statistics under policy keys, and the batch
  mapping all came from one map and were always used together. As
  `PolicyDatasetMap`, the constructor runs the check, so a caller cannot map
  a batch from a dataset that failed it.
- **One path, and the caller does not know the backend (D1, D13, D14):**
  `checkpoint.py` chose between a local write and a bucket upload. The local
  path had `fsync`, a partial manifest and a cleanup; the bucket path staged
  and uploaded; one function took two callables to serve both. A power loss
  damages only the newest checkpoint, and a resume can use the one before,
  so the flush was a larger guarantee than the failure needs. `put` each
  file, then the manifest, for both stores; a checksum in the manifest
  detects damage. The test: if checkpoints moved to another store, only
  `storage.py` should change.
- **Call the library; do not wrap what it already unifies (D7, D9):**
  obstore gives one API for a local folder and a bucket. `Store` added only
  a name for messages, which the store already holds. `create_text` added an
  encode and turned `AlreadyExistsError` into `FileExistsError`, which its
  one caller caught again to raise `RunDirTaken`. Call the library, and
  translate its error once, where the domain meaning is known. A function
  that only forwards one call needs a reason.
- **A name says what the thing is (D10):** `pipeline.py` did not say
  training; `run.py` holds `run()`. `build_train_job_spec` did not say what
  it builds from. "The document" (`document_uri`) was a second name for the
  training spec. A field `text` said its type; `uri` says what it holds.
  Check a new name against its neighbors: a job executes a run, so
  `training_run.py` beside `training_job.py` confuses. A data structure is
  part of the name: a dict that nothing reads by key is a list of pairs.
- **A stated reason needs a contract (D5, D12):** "A job in an image runs on
  another machine" was in a docstring and an error message, but no type or
  check made it true: the backend selects the machine, not the image. State
  the rule that the code enforces, and put the check where the fact is
  known.
- **Write down what the reviewer will ask (D5, D8):** A value fixed in code
  that looks like configuration draws "why is it fixed here?": name the
  component that will supply it, and the reason or tracked requirement. A function in a general
  package draws "where else is it used?": name the second consumer, in code
  or in a tracked requirement, or move the function beside its one caller.
- **A check reads its cause (D5, D15):** The `gs://` rule of a training job
  read `image`, because today each job with an image runs on a remote virtual machine.
  The cause is the backend: a local job can run in an image. A rule that
  reads a stand-in is wrong as soon as the two come apart.
- **The smallest form of the need (D8):** "The caller gets every error at
  once" needed one `ValueError` with all messages. Errors with a field path
  for each needed a helper over pydantic's low-level API, for a GUI that does
  not exist. A second validation in a builder is also unnecessary when other model
  consumers rely on the same validated contract.
- **Search the docs for the old claim (D12):** After the checks moved from
  the builder to the model, a search for the old names was clean, and seven
  sentences still said "the builder checks".
- **One example, one command (D3, D8):** Two tasks prepared the same
  synthetic dataset. The second example now uses the first example's
  command. Before adding an example, a task, or a fixture, look for one that
  already does the step.

## Illustrative examples

- **D1, D5 — Ownership:** The dataset owns its field names; the trainer maps
  them to policy keys. The launcher accepts a job spec rather than importing
  the training schema.
- **D2 — State lifetime:** Relative offsets `[0.1, 0.2, 0.3]` from state `1.0`
  yield `[1.1, 1.2, 1.3]`, not `[1.1, 1.3, 1.6]`. The reference belongs to
  the entire action chunk.
- **D3, D4, D6 — One contract:** Store `chunk_size`, derive the window, parse
  a policy into its typed union once, and validate loss reduction in the shared
  `forward` path rather than every policy family.
- **D8 — Real consumers:** A migration hook for an obsolete format was
  unreachable because the loader rejected that format first. Its test
  invented an unsupported mixed input.
- **D11 — Meaningful test:** A CPU-to-CPU transfer test passed even if the
  transfer did nothing.
- **D12 — Complete tooling:** Git ignoring `.venv` did not stop Bazel from
  discovering build files inside Python wheels.

## Apply judgment

- Repeat validation across real trust boundaries; parsing cannot prove
  changing resource availability or dataset compatibility. Such a check
  against outside data stays a function, called where the data is known; it
  does not become a model validator. A cache or
  snapshot is not automatically duplicate configuration: define its
  authority and consistency rules.
- Choose types, modes, and fixtures based on consumers. `TypedDict` may fit
  Torch parameter groups; an optimized Torch mode may change semantics; a
  large fixture may cover a unique initialization path.
- Follow a framework's convention rather than a local preference when the
  two disagree: `policy(batch)` is how PyTorch calls `forward` and runs the
  hooks. Explain the convention in the reply, not in a wrapper.
- Fix bugs, unclear boundaries, and missing essential tests introduced by the
  change. Track unrelated refactoring and future features separately. A
  smaller change is useful only if its behavior remains correct and usable.
  See [review standard](https://google.github.io/eng-practices/review/reviewer/standard.html).

## Further reading

- **Code review and simplicity:** [Google review checklist](https://google.github.io/eng-practices/review/reviewer/looking-for.html),
  [review standard](https://google.github.io/eng-practices/review/reviewer/standard.html),
  and [small changes](https://google.github.io/eng-practices/review/developer/small-cls.html).
- **Module boundaries and testability:** [Google's Guide to Writing Testable Code](https://testing.googleblog.com/2008/11/guide-to-writing-testable-code.html)
  (constructors, collaborators, globals, classes doing too much);
  [Clean Architecture](https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html)
  (dependency direction);
  [Observable API behavior](https://www.hyrumslaw.com/) (observable API behavior becomes relied upon).
- **Data and configuration:** [Parse, don't validate](https://lexi-lambda.github.io/blog/2019/11/05/parse-don-t-validate/);
  [Google SRE — Configuration Design](https://sre.google/workbook/configuration-design/).
- **Readable tests and avoiding speculative features:** [Google Testing Blog — Tests Too DRY? Make Them DAMP!](https://testing.googleblog.com/2019/12/testing-on-toilet-tests-too-dry-make.html);
  [Abseil's design philosophy](https://abseil.io/about/philosophy).

Commit shaping, mid-review rebasing, reviewer replies, and issue status belong
in **review workflow guidance**, not in this guide. The examples and
references explain principles; an accepted change does not prove current correctness.
