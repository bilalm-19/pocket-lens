# Plan: fixing the training (draft for review, nothing here has been run yet)

Date: 2026-11-27. Status: proposal. Written for the project owner to read and approve before any work starts.

## 1. The problem, with evidence
The first mixed adapter made the model worse. On the frozen test split (81 tasks, same settings as the baseline):

| | base (untuned) | Mixed, ChatGPT answers (raw) |
|---|---|---|
| data-science | 9/25 | 7/25 |
| sql | 15/25 | 12/25 |
| shell | 14/25 | 4/25 |
| regression | 4/6 | 3/6 |
| overall | 42/81 (52%) | 26/81 (32%) |

Checks done so far (dev split, 49 tasks, used for diagnosis only):
- **Not the GGUF conversion.** The adapter scored 16/49 when run directly in PyTorch, 18/49 through llama.cpp, base 25/49.
- **Not mainly bad answers.** The shell training answers were checked against expected output, yet shell fell the most.
  An independent solver found 120 of 134 data-science answers correct. It flagged 97 of 207 Gretel SQL answers, so those
  were removed.
- **Cleaned data helped only a little.** Mixed, ChatGPT answers (cleaned), same recipe: 20/49 on dev, vs 18/49 for the raw version and 25/49 for the base.
  Per domain on dev: data-science 5 (base 4), shell 6 (base 9), sql 8 (base 11).
- **What the adapter does.** It writes terse, expert-looking one-liners with invented flag combinations, e.g.
  `find ... -maxdepth 10 -printf '%P\n' | LC_ALL=C sort` or `sed -n -E -i ... > file`. Its answers are ~40% shorter than
  the base's, which writes longer, plainer scripts that work.

### Plain-language notes on the checks above

**GGUF conversion.** Training produces the adapter in PyTorch's file format. llama.cpp, the fast server used to run the
model, reads a different format called GGUF. Converting means translating the adapter's weights into that format so
llama.cpp can apply them on top of the base model. The risk is a mistranslation, so the adapter behaves differently from
how it was trained. To rule that out, the adapter was run directly in PyTorch with no GGUF involved. It scored about the
same (16/49 vs 18/49 through llama.cpp), so the conversion was not the cause.

**"Not mainly bad answers", explained.** The first suspicion was that the model got worse because it was trained on wrong
answers. The evidence argues against that:
- Shell took the biggest hit (14 to 4 on test), but every shell training answer had been run and had to match its
  expected output. They were correct.
- Data-science: an independent solver re-solved all 134 prompts without seeing the stored answer and agreed on 120.
- SQL (the Gretel part): about half the answers were wrong, but SQL dropped the least (15 to 12).
So wrong answers cannot explain the drop. They may have added some damage, since cleaning helped slightly, but that gain
on dev was 2 tasks (18 to 20), which is within noise.

**What "cleaned data" means.** The same training set after removing the examples the independent solver flagged as wrong,
ambiguous or unanswerable: 14 data-science examples and 97 of 207 checked Gretel SQL examples (110 kept). The pools were
then rebalanced to 120 examples per domain (108 train + 12 validation each; 324 train + 36 validation for the mixed
set). The cleaned version is the raw version's recipe re-run on that cleaned set. See `docs/NAMING.md` for all adapter names.

**What "terse" means, and what the adapter does.** Terse means very short and compressed. The adapter writes compact
one-liners packed with options, instead of the plain step-by-step scripts the base writes; its answers are about 40%
shorter (median 222 vs 368 characters on dev). Those one-liners are often wrong. Example, from the dev task "replace the
host value in config.ini and write the result to a new file":
- Adapter: `sed -n -E -i -e 's#^host=...#' config.ini > config.new.ini`. It stacks flags that do not combine sensibly:
  `-i` edits the file in place, while the `>` redirect expects output on stdout.
- Base: a longer script that checks the file exists, reads it line by line and writes the result. Wordier, but it works.
The adapter imitates the dense style of ChatGPT's answers without being able to back it up, which is the style problem
the rest of this plan addresses.

## 2. Diagnosis (a hypothesis, not yet proven)
The eval grades only the result (it runs the code and compares output). The training does not. Supervised training scores
the model on how likely it found each word of ChatGPT's reference answer. That mixes two things: the substance (correct
logic) and surface habits (terse idioms, particular flags). A 4B model trained on ~120 examples per domain can copy the
habits without the skill, so it produces confident but wrong commands.

How we would know the hypothesis is right: if training on answers that were verified by tests, in the model's own style,
stops the drop, the style-imitation explanation gains support. If it does not, we look elsewhere (data amount, recipe).

## 3. The principle we want
Reward correctness, not wording. Any answer that passes the test should count equally.

## 4. Options
| | Method | What the model learns from | Needs | Rough cost per full run |
|---|---|---|---|---|
| A | Train on its own passing answers (rejection sampling) | Its own attempts that passed the test | A test per training prompt | ~30 min |
| B | Preference training (DPO) | Passing vs failing attempts for the same prompt | Same as A | ~45-60 min |
| C | Reinforcement learning on pass/fail (GRPO) | A reward of 1 for any passing answer; no reference text | Same as A | ~1-3 h, memory tight on 8 GB, untested here |
| D | Gentler imitation (lower learning rate, fewer passes) | ChatGPT's text, less strongly | Nothing new | ~10 min |

Honest note: A and B still score text; they approximate "reward correctness" by choosing which text to learn from. Only
C rewards the result directly. Estimates above are guesses, not measurements.

Cost for the lenses: the three lens runs together cost about the same as the one mixed run, since the total examples and
attempts are matched.

## 5. Proposed order (with decision gates)
### Step 0: build tests for the training prompts
- shell and the ChatGPT SQL already have expected output / expected rows.
- data-science and Gretel SQL: run each stored solution once and keep its result as the expected answer. Only use the
  examples the independent solver agreed with.
- Output: a training-prompt set where every prompt can be graded by the same graders as the eval.

### Step 1: headroom check, no training (10-15 min)
- For ~40 training prompts per domain, the base writes 8 attempts at a higher temperature. Grade all.
- Compare "passes on one attempt" with "at least one of 8 passes".
- **Gate:** if the two are close, there is little to learn from and option A will not help; stop and rethink. If the
  best-of-8 is clearly higher, go on.

### Step 2: mini run of option A (~30 min)
- Keep one passing answer per prompt, train an adapter with the unchanged recipe on ~120 prompts.
- Judge on the held-out validation prompts (12 per domain, have tests, not used for training) and on the dev split.
- Compare against base and Mixed, ChatGPT answers (cleaned).
- **Gate:** only a clear gain counts. Dev has 49 tasks, so a difference of a couple of tasks is noise. If it clearly beats
  v2 and approaches or beats the base, scale up to all prompts. If not, try D, then B.

### Step 3 (only if A helps and we want more): pilot option C
- A few steps first, to measure real step time and memory. Full run only if it fits and dev improves.

### Step 4: freeze and apply to everything
- The winning method and settings are frozen, then used unchanged for the mixed adapter and the three lenses (same data,
  same compute), so the comparison stays fair.
- Run the frozen test split once per system for the reported numbers. Nothing is tuned on test.

## 6. Rules we keep
- Choose the method on dev and validation only. The test split is used for final numbers, not for choosing.
- Same recipe and data budget for mixed and per-domain lenses.
- Report negative results as they are. If tuning never beats the base, that is the finding.

## 7. Risks and limits
- Option A/B only sharpen what the model can already do sometimes. If a prompt is never solved in 8 attempts, it
  contributes nothing. Teaching genuinely new facts (e.g. pandas 3 API changes) may still need ChatGPT answers, but only
  ones that pass the same tests.
- ~120 prompts per domain is small. Gains may be modest and within noise on a 25-task-per-domain test.
- The base is already decent (52%); the headroom may be limited, especially on easy tasks.
- Option C is untested on this GPU and may not fit or may be unstable.

## 8. Decisions needed from the owner
1. Approve the order above (headroom check first, then mini option A)?
2. If A fails the gate, should we try D (gentler recipe) and B before C?
3. OK to spend the GPU time (about an hour for steps 0-2) now?

## 10. Results so far (2026-11-27)
**Step 1, tests built.** Every checked training prompt that can have a test now has one, graded by the eval's own graders:
120 shell, 120 SQL, and 72 of 120 data-science (the other 48 build their data inside the script, so they have no fixed
answer). Every stored solution passes its own test.

**Step 2, headroom check (passes its gate).** 40 prompts per domain, base model, 1 greedy + 8 sampled attempts each:

| Domain | Greedy | One sampled attempt | Best of 8 | Never solved (of 40) |
|---|---|---|---|---|
| Data-science | 12% | 10% | 30% | 27 |
| SQL | 62% | 57% | 78% | 9 |
| Shell | 38% | 34% | 60% | 16 |

**Step 3, mini run of option A** (adapter: "Mixed, own passing answers (mini)"). 67 prompts had at least one passing attempt (31 SQL, 24 shell, 12 data-science). One
passing attempt per prompt (random, not shortest), 27 steps, unchanged recipe, 90 seconds of training.

| Measure | Base | Mixed, ChatGPT answers (raw) | Mixed, ChatGPT answers (cleaned) | Mixed, own passing answers (mini) |
|---|---|---|---|---|
| Dev split overall (49 tasks) | 25 | 18 | 20 | 24 |
| Dev: data-science / shell / sql | 4 / 9 / 11 | 5 / 4 / 8 | 5 / 6 / 8 | 6 / 8 / 9 |
| Held-out training prompts (163): ds / sql / shell | 19% / 51% / 41% | - | - | 19% / 53% / 50% |

Reading: training on answers that passed tests removed the damage. The earlier adapters lost 5 to 7 dev tasks against
the base; this one is level with it (24 vs 25, well inside noise on 49 tasks). It has not yet shown a clear gain over
the base. The shell gain on held-out prompts (41% to 50%, 6 prompts) is suggestive, not conclusive.
This supports the style-imitation diagnosis (section 2) but does not yet prove the method improves on the base.

### Full-size run: Mixed, own passing answers (full)
Sampled 215 more/other training prompts (67 data-science, 80 SQL, 80 shell, 8 attempts each). 123 prompts had a passing
attempt (56 SQL, 48 shell, 19 data-science); one passing answer per prompt, 48 steps, unchanged recipe, 142 s training.
Held-out = testable prompts the adapter never trained on (85 prompts: 40 SQL, 40 shell, 5 data-science), scored greedily
with the same tests; the base is scored on the same prompts.

| Measure | Base | Mixed, own passing answers (mini, 67) | Mixed, own passing answers (full, 123) |
|---|---|---|---|
| Dev split overall (49 tasks) | 25 | 24 | 23 |
| Dev: data-science / shell / SQL | 4 / 9 / 11 | 6 / 8 / 9 | 6 / 7 / 9 |
| Held-out SQL (40 prompts) | 62% | - | 68% |
| Held-out shell (40 prompts) | 45% | - | 53% |
| Held-out data-science (5 prompts) | 20% | - | 20% |

Reading: the adapter does no harm and shows a small gain on held-out SQL and shell (about 3 prompts each), but it is not
ahead on dev (23 vs 25). All of these differences are within noise at this sample size, so no gain is established. More
own-passing data (67 to 123 examples) did not move the dev score. Ceiling of this method: it can only sharpen what the
base already solves some of the time, and for data-science that is little (20 of 27 prompts never solved).

### Option C pilot (reinforcement learning), standard route: too slow here
84 learnable prompts (some of 8 attempts pass, some fail: 19 data-science, 27 SQL, 38 shell). A 3-step pilot of GRPO
(Unsloth + TRL, no vLLM, 8 answers per prompt, 4 prompts per step) measured: step 1 took 3.6 minutes, step 2 about 12.5
minutes, and the GPU sat at 7.8 of 8 GB. One pass over the 84 prompts (21 steps) would take hours and risks running out of
memory, so this route is not practical as built. Stopped after step 2; nothing was saved. Alternatives: preference training
(B) on the existing pass/fail attempts, a custom loop that generates with llama.cpp and updates in PyTorch, or vLLM in a
separate environment (needs approval and may not support this model/GPU).

### Decision (2026-11-27): hinted sampling for never-solved prompts ("option E")
Of the 215 training prompts, 104 had 0 correct attempts in 8 (48 data-science, 24 SQL, 32 shell). Options A, B and RL
all need at least one correct attempt, so they learn nothing from these. Chosen approach, suggested by the owner:
- For a never-solved prompt, give the model a hint toward a correct answer, sample 8 attempts, and grade them with the
  same tests.
- Train on the ORIGINAL prompt (hint removed) paired with a passing attempt, so the model learns the answer in its own
  words and style, not ChatGPT's. Repeat in rounds: newly solved prompts join the training set, and still-unsolved ones
  get another hinted round.
- Hints come from the verified stored solutions we already have (every one passes its own test), so no online model or
  manual copying is needed. Two hint forms to compare: a plain-language description of the approach (preferred, avoids
  copying) and the stored code ("adapt this, write your own").
- Guard against copying: compare each passing attempt with the stored solution and drop near-copies; track answer length
  against the earlier terse-style damage.
- First a small test on 30 never-solved prompts to measure how often hinted attempts pass and how often they copy.
Why this over the alternatives: it is the only option here that produces passing answers for prompts the base cannot
solve, while keeping the answers in the model's own style.

### Repaired prompts, then own-passing-answers again (2026-11-27)
A prompt-sufficiency review (can the prompt alone determine the expected output?) of the 306 testable training prompts found
99 needing added facts (literal values, output format, ordering, tie rules) and 6 contradictory/unreasonable. Repaired
and re-sampled with the base model (230 train prompts, 76 held-out):

| Base model, greedy, same prompts | Before repair | After repair |
|---|---|---|
| SQL (train prompts) | 62% | 81% |
| Shell | 38% | 50% |
| Data-science | 12% | 17% |
| Never solved in 8 attempts (SQL / shell / ds) | 24 / 32 / 48 | 7 / 21 / 32 |

Trained "Mixed, own passing answers (repaired prompts)" on 166 passing answers (81 SQL, 64 shell, 21 data-science), 63 steps,
unchanged recipe, 170 s:

| Measure | Base | Mixed, own passing answers (full, old prompts) | Mixed, own passing answers (repaired prompts) |
|---|---|---|---|
| Dev split overall (49) | 25 | 23 | **27** |
| Dev: data-science / shell / SQL | 4 / 9 / 11 | 6 / 7 / 9 | **8** / 7 / 10 |
| Held-out data-science (18) | 6% (1) | - | **33% (6)** |
| Held-out SQL (29) | 83% | - | 83% |
| Held-out shell (29) | 55% | - | 52% |

Reading: first adapter above the base on dev (27 vs 25), driven by data-science (4 to 8 on dev, 1 to 6 on held-out). SQL and
shell are level. Differences are small (n = 49 dev, 18 to 29 held-out per domain), so this is encouraging, not established.
Data-science is the domain with the most room: 32 of 54 training prompts are still never solved even with repaired prompts.

## 9. Not changed by this plan
Frozen eval v1, the three-system comparison design (base, mixed, routed), the data pipeline, and the 120-per-domain
checked pools. The question "do per-domain lenses beat one mixed adapter" is only meaningful once tuning beats the
untuned base; this plan is what gets us there.
