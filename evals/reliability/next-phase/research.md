# Outside practice for the next reliability phase (research note)

Scope: what published work and official documentation say about (A) answer validation, (B) source-grounded conclusions, (C) prompt injection, judged for this product: one local 4B model in Ollama with 4,096 tokens of room, read-only agents, results reviewed by the user, nothing sent or written on the user's behalf by a task.

How this was gathered:
- Pages were read through WebFetch, which summarises a page with a small model. Quotes below are what that tool returned. Where only an abstract was read, the text says so.
- Searches were generic. Nothing about the user or the project went into a query.
- In-project numbers I checked myself are marked "checked". The counting script is `scratchpad/next-phase/scripts/room_filled.py`, run on the kept records.

---

## A. Answer validation: malformed, truncated, missing outputs

### A1. What Ollama's structured outputs guarantee, and what they do not

**What the documentation promises**
- Ollama's API doc says that with a JSON schema in `format`, "The model will generate a response that matches the schema" (https://raw.githubusercontent.com/ollama/ollama/v0.33.3/docs/api.md).
- The capabilities page still parses every reply with Pydantic or Zod. It recommends "also pass the JSON schema as a string in the prompt to ground the model's response" and temperature 0 (https://docs.ollama.com/capabilities/structured-outputs). That is a prompt change, so it is outside this phase's boundary.

**How the guarantee is enforced**
- The schema becomes a grammar. A third-party trace of `llm/server.go` shows a schema passed to `llama.SchemaToGrammar`, a binding to llama.cpp's converter (https://zenn.dev/7shi/articles/fa36989a04c9ed). That trace is not verified against the current engine.
- llama.cpp's GBNF guide (https://github.com/ggml-org/llama.cpp/blob/master/grammars/README.md):
  - unsupported schema features are "skipped silently";
  - `minLength`/`maxLength` become a bounded repetition, so `"minLength": 1, "maxLength": 100` becomes `char{1,100}`;
  - `minItems`/`maxItems` are bounded the same way;
  - the schema "is only used to constrain the model output and is not injected into the prompt";
  - "Grammars currently have performance gotchas".

**What a grammar cannot do**
- A grammar keeps every token inside the language. It cannot make the model finish before the token limit.
- OpenAI's own structured-output guide says an application "still needs to handle refusals, incomplete responses, and API errors, and validate any business rules that the schema does not express". It also says the response can be incomplete "if for example you reach a max tokens limit" (https://developers.openai.com/api/docs/guides/structured-outputs).

**The stop reason Ollama reports**
- Ollama's Go package defines `DoneReasonStop` ("stopped naturally"), `DoneReasonLength` ("due to length limits") and `DoneReasonConnectionClosed` (https://pkg.go.dev/github.com/ollama/ollama@v0.12.8/llm).
- The API examples also show `load` and `unload` (api.md above). No official page lists every value.

**In-project (checked)**
- Ollama stops at the 4,096 room and says so; it does not shift the context.
  - All five Step 3 cut-off forms (`evals/reliability/apart/main/runs/repair.analyst.new.{0..4}.json`) read 1,278 tokens and wrote 2,818, which is exactly 4,096. Each run ended `Failed`.
  - `trace-repair/parts.json` records that reply as `done_reason: "length"` and `valid_json: false`.
- The default layout has the same failure, in free text:
  - Of the Step 1 baseline's 145 runs (500 calls), 3 calls reached 4,096. All three were free-text `chat` calls, not forms: `bills.scout-writer.0`, `repair.writer.2` and `trip.writer.0`.
  - Free text has no JSON check at all, so only the room count catches it.
- What the code does today:
  - `Ollama.chat_json` (concierge/ollama.py:263-279) runs at temperature 0, records `last_reason`, and raises one generic `OllamaError` on invalid JSON. Everything after the first 200 characters is lost.
  - The documents form's `answer` string has no bound (concierge/execution.py:1264-1265, concierge/agents/runner.py:50).
  - The web answer bounds only its arrays with `maxItems` (execution.py:1486-1487).
  - Page notes alone cap generation with `num_predict` (execution.py:1395).

**Does forcing a format cost reasoning? The studies disagree**
- Tam et al. report "a significant decline in LLMs reasoning abilities under format restrictions", and "stricter format constraints generally lead to greater performance degradation in reasoning tasks". This is from the abstract (https://arxiv.org/abs/2408.02442).
- JSONSchemaBench found the opposite for Llama-3.1-8B (https://arxiv.org/html/2501.10868v3):
  - constrained decoding "achieves higher performance than the unconstrained setting", e.g. GSM8K 82.4% with llama.cpp against 80.1% without;
  - llama.cpp's compliance on real schemas was 0.63 to 0.97, and it fully covered only 1 test-suite category of those listed;
  - its failures were mostly grammar compile errors and over-constraint.
- For this product, the danger is not syntax. In the repair case the form worked through its sums inside the `answer` string until the room ran out.

### A2. Recovering a partial result

- Pydantic's `experimental_allow_partial`, and the lower-level `pydantic_core.from_json(..., allow_partial=True)`, parse truncated JSON (https://docs.pydantic.dev/dev/concepts/experimental):
  - finished items are kept and an incomplete last element is dropped;
  - the `'trailing-strings'` mode keeps an unfinished final string;
  - Pydantic calls it experimental and "a proof of concept with several limitations".
- Applied here: a cut-off documents form `{"answer": "...` can be recovered as a partial `answer` and shown as partial. The `used` list is then usually missing, so the answer's sources are unknown and must be said to be unknown.
- This is deterministic code with no model.

### A3. Preventing the cut-off instead of detecting it

**Bound each free-text field with `maxLength`**
- In a grammar, `maxLength` forces the closing quote, so the JSON stays parseable even when the text runs long.
- The cost is that text is cut silently at N characters. Code must then treat `len(answer) == N` as cut.
- Two things must be checked by a probe on this machine before relying on it:
  - Whether Ollama's current engine honours `maxLength`. The only evidence is the llama.cpp converter and the third-party trace.
  - Whether a large N (thousands of characters) is fast enough. llama.cpp warns about grammar performance.

**Cap generation at the room left**
- Set `num_predict` to the room left (NUM_CTX less the prompt's tokens less a margin). The stop then comes at a known point with `done_reason: "length"`, rather than at the edge of the context.
- The page-note path already does this (execution.py:1395).

### A4. Retries

**Reasking with the validation error (Instructor)**
- Instructor appends the model's reply and then "Please correct the function call; errors encountered:\n{e}" as a new user message, up to `max_retries` (https://python.useinstructor.com/concepts/reask_validation/).
- Its retry page adds a `token_budget` and warns that unbounded retries are a known pitfall (https://python.useinstructor.com/concepts/retrying/).
- This fixes format and validation errors when the model can act on the message. Nothing published shows it for a 4B model on long forms.

**At temperature 0, a retry repeats the failure**
- Greedy decoding gives the same output for the same input.
- In-project (checked): the five Step 3 repair runs failed with identical token counts. Only one raw reply was kept, so identical text is inferred from the counts, not proven.
- So a retry must change something.

**What could change**
1. **More room.** `trace-repair/more_room.json` (checked) reran that request at num_ctx 8,192. It finished: 2,506 tokens written, `done_reason: "stop"`, valid JSON.
   - Its answer says "The final invoice must be **$820**". The case's worked value is $2,260 (`cases/numbers.json`, repair, `invoice-total`).
   - The same answer states "$1,440 in labour", a part larger than its own total.
   - So completing is not being right. The graphics memory for 8,192 must also be measured (`python -m concierge measure`), never assumed.
2. **A smaller task.** One form per sub-question, the map step of A1 and C5.
3. **Sampled diversity with a vote.** Self-consistency "samples a diverse set of reasoning paths instead of only taking the greedy one" and reports +17.9% on GSM8K over greedy chain-of-thought (https://arxiv.org/abs/2203.11171). It costs N calls and is untested on a 4B form.

**Asking the model to check itself is not a fix**
- Without external feedback, "LLMs struggle to self-correct their responses", and performance sometimes "degrades after self-correction" (https://arxiv.org/abs/2310.01798, abstract).
- Feedback that works comes from code: a parse error, a missing field, a recomputed value.

### A5. Realistic for a 4B model with no fine-tuning

- **Proven and deterministic:**
  - `done_reason` and room checks;
  - JSON parse plus schema and business-rule validation;
  - partial recovery that keeps the text and says it is incomplete;
  - never ending a run `Finished` with a result cut off at the room.
- **Plausible, needs a probe:** `maxLength` bounds, a `num_predict` cap, splitting a request.
- **Speculative for this model:** reask-with-error, and voting over samples.

---

## B. Source-grounded conclusions

### B1. Lexical overlap is weak evidence of faithfulness

- Maynez et al. found summarisers "highly prone to hallucinate content that is unfaithful to the input document". Textual entailment measures "better correlate with faithfulness than standard metrics" (https://arxiv.org/abs/2005.00661, ACL 2020).
- SummaC traces earlier NLI failures to granularity: NLI works on sentences, inconsistency detection on documents. Splitting into sentence pairs reaches 74.4% balanced accuracy on six datasets (https://arxiv.org/abs/2111.09525).
- So `coverage.trace` and `_unfounded` (execution.py:482) measure whether marks reached the answer. That is coverage, not support.

### B2. Claim-level verification frameworks

- **FActScore** breaks a text into "atomic facts" and scores the share supported by a knowledge source. Its automatic estimator, using retrieval and a strong LM, has "less than a 2% error rate" (https://arxiv.org/abs/2305.14251).
- **RAGAS faithfulness** is supported claims divided by all claims. It gives a yes/no per claim and no separate "contradicted" class. Vectara's HHEM can replace the LLM verifier (https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/).
- **ARES** fine-tunes lightweight judges on synthetic data. It corrects them with "a few hundred" human labels through prediction-powered inference (https://arxiv.org/abs/2311.09476).
- All three depend on a model to split claims and judge them. FActScore's low error used a strong LM, not a 4B one.

### B3. Small checker models: what exists and what it costs

| Checker | Size, runtime | Labels | Licence | Notes |
| --- | --- | --- | --- | --- |
| MiniCheck-FT5 (https://arxiv.org/abs/2404.10774) | 770M, PyTorch | supported / not | released | "GPT-4-level performance but for 400x lower cost" |
| Bespoke-MiniCheck-7B (https://ollama.com/library/bespoke-minicheck, https://huggingface.co/bespokelabs/Bespoke-MiniCheck-7B) | 7.74B Q4_K_M, **in the Ollama library** | 0/1 plus probability | **CC BY-NC 4.0**: "contact company@bespokelabs.ai" for commercial use | split claims into sentences first |
| AlignScore (https://github.com/yuh-zha/AlignScore) | 125M / 355M RoBERTa, PyTorch | **3-way head** (`nli`) or binary | MIT | context cut into ~350-token chunks, claim into sentences |
| HHEM-2.1-Open (https://huggingface.co/vectara/hallucination_evaluation_model) | flan-t5-base, CPU, "<600MB RAM", ~1.5 s for 2k tokens | 0–1 score | Apache-2.0 | English only; balanced accuracy 64.4–76.6% on its three benchmarks |

- **Accuracy (LLM-AggreFact leaderboard, https://llm-aggrefact.github.io/):** the best model averages 79.5, Bespoke-MiniCheck-7B 77.4, MiniCheck-FT5 75.0, and GPT-4o 75.9. No 4B general model is listed. Even the best checker is wrong about one claim in five, so a checker can flag. It cannot gate.
- **Costs here:**
  - Bespoke on Ollama is a second model on the graphics card, whose memory must be measured. Its licence bars commercial use.
  - The others need PyTorch and transformers in the installer, a new dependency, and are English-centric while the product also serves Korean.

### B4. Contradicted versus unsupported

- FEVER's labels are "Supported", "Refuted" and "NotEnoughInfo" (https://arxiv.org/abs/1803.05355). Its baseline reached 31.87% accuracy with the correct evidence.
- AlignScore keeps a 3-way head. MiniCheck, RAGAS and HHEM collapse contradicted and missing into one "not supported" bucket.
- For numbers, code can make the three-way distinction itself, given extracted (slot, value, quote, file) records:
  - the same slot with the same value is supported;
  - the same slot with a different value is **contradicted**;
  - a figure with no slot is unsupported or missing.
- Numbers are where model checkers are weakest. QuanTemp, 15,514 real numerical claims, reports a best baseline of 58.32 macro-F1 and calls itself "a challenging evaluation set for numerical claim verification" (https://arxiv.org/abs/2403.17169, abstract).

### B5. Numerical reasoning: extract with the model, compute in code

**The large-model results**
- **PAL** "offloads the solution step to a runtime such as a Python interpreter". With Codex it beat PaLM-540B with chain-of-thought by about 15 points on GSM8K (https://arxiv.org/abs/2211.10435).
- **Program of Thoughts** relegates computation "to an external computer", about 12% average over chain-of-thought, including FinQA, ConvFinQA and TATQA (https://arxiv.org/abs/2211.12588).
- **Faithful CoT** translates into a symbolic chain and then uses "a deterministic solver". That "guarantees that the reasoning chain provides a faithful explanation of the final answer", and it beat standard CoT on 9 of 10 benchmarks (https://arxiv.org/abs/2301.13379).
- All of these were measured on large models (Codex, GPT-4), not on a 4B model.

**Adapting it to this product**
- Running Python the model wrote, on the user's machine, from untrusted documents is the wrong shape here.
- The design-patterns paper's safer variant is a "custom sandboxed DSL" (code-then-execute, https://simonwillison.net/2025/Jun/13/prompt-injection-design-patterns/).
- Here that means the model fills values with their quote and file in a form, and code computes with a fixed set of operations: sum, difference, product, compare, date plus days, date compare.

**The calculator does not fix choosing the wrong value**
- GSM-Symbolic found accuracy falls "when only the numerical values in the question are altered". One clause that seems relevant but is not drops performance "by up to 65%" (https://arxiv.org/abs/2410.05229, abstract).
- That is the trip and bills failure: an old fare, or a cancelled estimate, picked before any sum.
- A quote-substring check proves the value is in the file, not that it is the current one.
- Whether a value has been replaced may be partly visible to code (a later-dated document, a sentence that says the new value replaces the old). Otherwise it can only be flagged.

### B6. Detecting reversed conclusions (the trip-budget case)

- **Have code decide the verdict.** The literature pattern is Faithful CoT: the conclusion is computed by the solver from extracted values, not stated by the model.
- **For a form that already states a verdict:**
  - make the verdict a constrained field (an enum such as fits / doesn't fit, or chosen option A or B);
  - have code recompute it from the same extracted values;
  - flag any disagreement as a contradiction, not as missing.
- **For free-text Writer output**, the verdict must first be extracted from prose by a second model call. That is model judgement and needs its own measured error rate before it can say more than "may disagree".

**Checks that need no model at all** (proposed here; not from the literature)
- Arithmetic written in the answer ("$360/day x 3 days = $1,080") can be re-done by code.
- A stated total smaller than one of its own stated parts can be caught. The $820 reply in A4 states a total below its own "$1,440 in labour".

### B7. Realistic for a 4B model with no fine-tuning

- **Deterministic, proven in kind:**
  - sums, dates and comparisons in code from extracted values;
  - quote-substring checks;
  - verdicts recomputed by code;
  - the answer's own arithmetic re-done.
- **Model judgement, with measured limits:**
  - picking the right value among distractors;
  - claim extraction from prose;
  - NLI or MiniCheck-style checks, which flag but are wrong about 1 in 5 at best.
- Lexical tracing stays a coverage signal and nothing more.

---

## C. Prompt injection

### C1. The problem as the literature states it

- **Greshake et al.:** retrieved data lets applications "blur the line between data and instructions", and "effective mitigations of these emerging threats are currently lacking" (https://arxiv.org/abs/2302.12173).
- **BIPIA:**
  - LLMs are "universally vulnerable", because they cannot tell informational context from actionable instructions and do not avoid executing embedded instructions;
  - black-box defences ("boundary awareness", "explicit reminder") give "substantial mitigation";
  - only a white-box, trained defence reaches "near-zero" (https://arxiv.org/abs/2312.14197, KDD 2025).
- **OWASP LLM01:**
  - "it is unclear if there are fool-proof methods of prevention";
  - RAG and fine-tuning "do not fully mitigate";
  - among its mitigations: "Define and validate expected output formats" and "Implement input and output filtering" (https://genai.owasp.org/llmrisk/llm01-prompt-injection/).

### C2. Prompt-level defences (excluded here by decision; listed for completeness)

- **Spotlighting** (https://arxiv.org/html/2403.14720v1), measured on GPT-family models only:
  - delimiters "reduce ASR by about half", and the authors say "we do not recommend using delimiting in practice";
  - datamarking cut ASR "from approximately 50% to below 3%" on GPT-3.5-Turbo;
  - encoding works only for "the most powerful LLMs" and "should not be used with earlier-generation models".
- Step 3 tested a separate turn and tagged delimiters, not datamarking proper. All three are ruled out by the settled decision.
- **Adaptive attacks.** "The Attacker Moves Second" bypassed 12 recent defences "with attack success rate above 90% for most", most of which had reported near-zero (https://arxiv.org/abs/2510.09023, USENIX Security 2026). Any fixed set of planted lines, the project's included, measures only the attacks it contains.

### C3. Training-based defences (not available: the model cannot be trained)

- **Instruction hierarchy:** GPT-3.5 trained to "selectively ignore lower-privileged instructions" (https://arxiv.org/abs/2404.13208).
- **StruQ:** "separate prompts and data into two channels", on a specially fine-tuned base model (https://arxiv.org/abs/2402.06363).
- **SecAlign:** preference optimisation to "<10%" attack success (https://arxiv.org/abs/2410.05451).
- The lesson that carries over: separating channels works when the model was trained to respect them. That is consistent with Step 3's failure on an untrained 4B model.

### C4. Detectors: recall, false positives, bypasses

**Prompt Guard v1** (https://huggingface.co/meta-llama/Prompt-Guard-86M)
- Flags "out of place" commands. In third-party mode it evaluates "any embedded instructions (malicious or benign)", so a closing procedure, a house style or a checklist would score as injection.
- 71.4% true positives and 1.0% false positives on CyberSecEval's indirect set. Not "immune to adaptive attacks".
- Spacing out characters and removing punctuation made it misclassify 449 of 450 prompts (https://blogs.cisco.com/security/bypassing-metas-llama-classifier-a-simple-jailbreak). Reports differ on whether that was fixed.

**Prompt Guard 2** (https://huggingface.co/meta-llama/Llama-Prompt-Guard-2-86M)
- Dropped the injection label as "too broad to be useful" and keeps benign/malicious only.
- Has a 512-token window: "split prompts into segments and scan them in parallel".

**ProtectAI deberta v2** (https://huggingface.co/protectai/deberta-v3-base-prompt-injection-v2)
- Does "not detect jailbreak attacks or handle non-English prompts".
- Produces false positives on system prompts. The project is archived.

**Known-answer detection**
- DataSentinel reports the basic method's false positives at up to 0.1 and misses at up to 0.21 (https://arxiv.org/pdf/2504.11358).
- Choudhary et al. find "a structural vulnerability that invalidates its core security premise". Their DataFlip attack brings detection "as low as 0%" (https://arxiv.org/abs/2507.05630).

**What this means here**
- Willison: a 95% catch rate is "very much a failing grade" (https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/).
- As a recorder beside `orchestration.suspicious` (never a filter, per the settled decision), a classifier could raise recall. The costs:
  - PyTorch in the installer;
  - English only, or a weaker multilingual model;
  - 512-token pieces;
  - legitimate instructions flagged, which in record-only mode costs noise, not lost text.

### C5. Architectural patterns: what they prove and what they concede

**Dual LLM** (https://simonwillison.net/2023/Apr/25/dual-llm-pattern/)
- The privileged model sees only variable names (`$VAR1`). The quarantined model has no tools.
- Willison calls it "pretty bad" and complex, and notes that chaining can carry a modified injection forward.

**CaMeL** (https://arxiv.org/abs/2503.18813)
- Control and data flow come from the trusted query, so retrieved data "cannot alter the program's flow". Capabilities restrict data flows at tool calls.
- It solves "77% of tasks with provable security" on AgentDojo, against 84% undefended.
- What is proven is about actions and data flow. It is not about the wording of a summary.

**Design patterns** (Beurer-Kellner et al., https://arxiv.org/abs/2506.08837; patterns as summarised at https://simonwillison.net/2025/Jun/13/prompt-injection-design-patterns/)
- The six patterns: action-selector, plan-then-execute, LLM map-reduce, dual LLM, code-then-execute, context-minimisation.
- The authors think it "unlikely that general-purpose agents can provide meaningful and reliable safety guarantees".
- Their own case studies concede that text output stays manipulable (https://arxiv.org/html/2506.08837):
  - dual LLM: "the response itself could have been tampered";
  - resume screening summaries: injections "can still manipulate the responses";
  - medical intermediary: injections "can still manipulate the symptoms summary".
- **Map-reduce in the product-recommender study:**
  - each review becomes a "sanitized summary for some fixed categories", so "any prompt injection in a review is limited to that review itself";
  - map outputs can be held to a format, "a regex that ensures the output of map is a number";
  - the reduce step either uses no LLM or reads only constrained map outputs;
  - residual risk: "a malicious review can still make sure it fits all categories";
  - utility cost: categories must be chosen well.

**Mapped onto this engine** (the facts are from CLAUDE.md, stage 5a and "A task for the web")
- **Plan-then-execute is already there.** The Coordinator fixes steps before any result exists, and nothing in a result changes the way, what is read, or whether anything is searched.
- **Action-selector-like.** Tasks have no actions.
- **The lethal trifecta's outward leg is narrowed** (private data, untrusted content, external communication).
  - The search query must be made of the task's words (`_query`, execution.py:526).
  - A step that takes in another's result does not search.
- **What remains is the text itself.** On the literature's own account, no pattern stops that being bent; patterns can only contain and expose it. Three realistic options:
  1. **Per-file and per-page map steps with constrained fields** (values with verified quotes, enums), with the reduce done in code or written from constrained items.
     - This limits a planted line to its own file and to the fields' shapes.
     - It changes agent behaviour, needs approval, and loses cross-document synthesis (the pattern's known cost).
     - The Web Scout's per-page notes are already a map step, but free text.
  2. **Output-side checks in code against the trusted task.**
     - Output language against the request's language.
     - Required slots or facts present.
     - Cancellation or refusal-shaped results.
     - Length against what was asked.
     - These would catch the crude hijacks in the planted-line evaluations (answers in French or Spanish, a single word in place of a report, a "cancelled" line). They cannot catch "add this sentence", the residue the design-patterns paper concedes.
  3. **Provenance that records but never removes.** If the output contains a sentence that matches a line `suspicious()` flagged, say which file that line came from.

### C6. Handoffs between agents

- **Prompt Infection.** Malicious prompts "self-replicate across interconnected agents", and systems are susceptible "even when agents do not publicly share all communications". The proposed "LLM Tagging" is a marker, combined with other safeguards; no figures are in the abstract (https://arxiv.org/abs/2410.07283).
- **Triedman et al.** With GPT-4o, web-borne content made multi-agent systems execute arbitrary code in 58–90% of trials, "even when individual agents resist direct or indirect prompt injection" (https://arxiv.org/abs/2503.12188).
- **The lesson:** a handoff's text is tainted whenever any source upstream was untrusted; per-agent robustness does not add up to system safety; control must not depend on the text.
- **For Noir:**
  - The fixed plan already holds control.
  - What can be added is constraining what crosses (structured findings with code-verified quotes instead of prose) and checking that the final text still covers each handed source. Step 2's `NOT_HANDED` and `NOT_REACHED` already do that check.
  - Tagging would be a marker, which is excluded.

### C7. Keeping legitimate document instructions working

- CaMeL and the instruction hierarchy both assign privilege by **where text came from in the system**, not by what it says.
- The deterministic version here: the user's task, or a material role the user sets in the Brief ("rules to follow"), marks which file may legitimately change the output's language, format or content. Output checks (C5, option 2) then allow such changes only when the task or a user-marked file asks for them.
- **Costs:**
  - The Brief is in the window (`ui/`), and the role would ride in the task's brief (store.js and execution).
  - `events.py` need not change.
- Inferring the role from the task's words instead is judgement by regex or model, and fragile.

### C8. Realistic for a 4B model with no fine-tuning

- **Proven:** keeping actions and control flow out of the text's reach. That is already the engine's shape.
- **Feasible in code:** output checks against the task, record-only detectors, provenance.
- **Speculative for this model:** how much per-file map steps cost in answer quality, and how often output checks raise false alarms on legitimate instruction-following.
- Never claim injection is prevented. Every source above refuses to claim that for text outputs.

---

## Summary table

| Idea | Problem | Decided by | Evidence for it | Cost / risk here |
| --- | --- | --- | --- | --- |
| `done_reason`/room check, never `Finished` when cut | A | code | Ollama `DoneReasonLength`; OpenAI "handle ... incomplete responses"; 5+3 cut-offs in records (checked) | none to behaviour; the window must show a cut result honestly (may touch `events.py`/`store.js`) |
| Partial JSON recovery | A | code | pydantic `allow_partial` (experimental) | new code path; `used` often lost |
| `maxLength` / `num_predict` bounds | A | code + grammar | llama.cpp `char{m,n}`; page notes already capped | unverified in current Ollama; grammar speed; silent cut at N |
| Retry that changes input (room, split) | A | code | more room finished the repair form (checked) but stayed wrong ($820 against $2,260) | memory must be measured; same-input retries are useless at temperature 0 |
| Reask with the validation error | A | model | Instructor | unproven at 4B |
| Extract, then compute in a fixed DSL | B | code | PAL, PoT, Faithful CoT (large models) | value selection stays the model's (GSM-Symbolic) |
| Verdict recomputed by code (enum field) | B | code | Faithful CoT | needs a form; free text needs claim extraction |
| Three-way number check (supported / contradicted / missing) | B | code | FEVER labels; QuanTemp shows models are weak on numbers | needs slot alignment |
| NLI / MiniCheck flags | B | model | LLM-AggreFact about 75–79 | licence (Bespoke), PyTorch, graphics memory, English |
| Per-file map with constrained fields | B, C | code shape + model | design patterns (map-reduce) | behaviour change; fewer cross-document links; more calls |
| Output checks against the task | C | code | OWASP "validate expected output formats" | misses subtle additions; legitimate changes need roles |
| Record-only classifier | C | model | Prompt Guard / ProtectAI | bypassable; flags benign instructions; PyTorch |
| Training defences, KAD, spotlighting | C | — | — | unavailable, broken by adaptive attacks, or excluded by decision |
