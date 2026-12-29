# The Universal Concord (P2P): Backtest and Legal Audit (v1.3)

> **Status of this document**
>
> - This is a **research release**. It describes a design and the results of models run on that design.
> - **No lawyer, regulator or court has reviewed it.** Nothing here is legal, tax or financial advice, and nothing here says that any part of the design is lawful anywhere.
> - Ledger engineering is rated **Research GO / Production NO-GO**. The code is not ready to hold anyone's money, votes or homes.
> - **Every model output here is the result of assumed inputs, not evidence** about how real people, markets or courts would behave.
>
> v1.3 replaces "Backtest and Airtight Legal Audit" (v1.2) and applies the corrections of the independent review UC12-20261213-01 (2026-12-13). Where this document and the charter differ, the charter controls.

---

## 1. Summary

v1.2 found real problems in its own code and fixed several. It then called the result verified and the legal wrapper airtight. Both went too far. In short: several v1.2 arithmetic results reproduce; the charter's ballot rule closes the 18% minority hole; the ledger had faults the v1.2 tests missed (now addressed in the v1.3 code); the headline model figures are outputs of chosen assumptions, and two published figures were wrong as stated; and the legal section can only describe what the design aims for.

| Suite | What it covers | Result as reported | Status in v1.3 |
| :--- | :--- | :--- | :--- |
| Core protocol reference | 300-epoch run, per-account fixed point 225,000, decay identity, 100-node game | Newcomer 174,606.2, hoarder 397,276.5, gap cut 77.73%. Decay compression over 300 months: 77.77% at 0.5%/month, 95.10% at 1.0%/month. 100-node game: 95 of 100 stay | 300-epoch figures reproduce in the review's re-implementation; compression figures are arithmetic of the decay factor and recheck. 225,000 is not a supply ceiling (2.2). The 100-node game uses hand-typed payoffs: illustration only |
| Backtest and edge-case suite | Retention, housing, panel draws, fixes #1 to #6 | "9 / 9 OK" | Re-run Dec 14, 2026: OK. Several v1.2 tests assert only loose bounds ("above 94%") and pass whatever the exact answer is; the v1.3 tests assert the exact values |
| Four-state ballot evaluator | Yes / No / Mu / Present outcomes, 11+2k panels | 18% hole found and closed in the charter rule | Charter rule holds (2.5). Amendment lock added (section 3) |
| Agent Board v0.5.1 validator (separate project) | 223 unit tests, three probes, mutation suite | 223 / 223 OK; probes fail closed | **Not independently checked.** It tests the agent board, not the Concord |
| Woven Ledger P2 to P5 | Fault tolerance, refinement, anti-rollback, liveness | Gates P2 to P5 open | **Research GO / Production NO-GO**, unchanged |
| Legal compliance validator | Settings checklist for L1 to L7 | All checks pass | Shows only that settings match the instrument's own checklist, not what a court or agency would accept |

---

## 2. Technical and mathematical findings

### 2.1 Finding #1: protected buffer and overdraft

- **v1.2 finding (correct):** the original `step_epoch` checked only that trades summed to zero, so a 50,000 debit could take a 10,000 balance to minus 40,000.
- **v1.2 fix:** reject any step leaving a balance below zero, and any debit labelled "involuntary" that cuts into the protected buffer B0.
- **Limit:** the guard covers only debits the caller labels involuntary. A 10,000 debit labelled as a trade is accepted and empties the account. No signature or consent is an input anywhere.
- **Status in v1.3:** addressed in the v1.3 code as a ledger rule. Any debit that would take an account below min(balance, B0) is refused unless the call carries the owner's explicit consent, and an involuntary debit can never go below it, even with consent. The consent flag is still simulated: proving that the owner really gave it depends on real identity and signatures (2.9). The buffer is a ledger rule, not a legal protection from creditors (see L3).

### 2.2 Finding #2: dividend overshoot; the fixed point is not a supply ceiling

- **v1.2 finding (correct as arithmetic):** when only a fraction theta of demurrage is retired (theta = 0.5), the unscaled dividend gives a per-account fixed point of 425,000 against a 225,000 target (+88.9%).
- **v1.2 fix:** `u = theta * delta * max(0, kappa * P0 * Y_real / N - B0)`.
- **Correction:** that fix reaches 225,000 only if the pool's share of demurrage is paid back to members every epoch. In the released ledger the pool only accumulates, so balances settle at 125,000 and the pool grows without limit (theta = 0.5, target 225,000 a head):

| Epochs | Balance per head | Pool per head | Total per head |
|---|---|---|---|
| 300 | 96,439 | 26,780 | 123,220 |
| 1,200 | 124,686 | 237,657 | 362,343 |
| 6,000 | 125,000 | 1,437,500 | 1,562,500 |

- **Not a ceiling for one account either.** After 25 years the hoarder is still 172,276 above 225,000; any excess halves only every 138 months. Steady net sales of 1,000 per epoch settle an account at 425,000; 5,000 per epoch at 1,225,000.
- **Inflows from nowhere.** The v1.2 hardened ledger added land rent and "dedications" to the pool without debiting any account and left them out of its conservation check: twelve epochs moved the pool from 0 to 170,000 while the check passed.
- **Shortfall.** If real capacity falls 30%, balances stay more than 5% above what capacity backs for 429 months (35.8 years).
- **Status in v1.3:** the pool findings are addressed in the v1.3 code: every pool inflow must be debited from a named source, and the pool is included in the conservation check. "Zero unbacked inflation" is not claimed. Recirculation, funding and shortfall rules remain open.

### 2.3 Finding #3: offline partitions and the B0 kink

- **v1.2 finding (correct):** the identity `(1 - delta)^a * (1 - delta)^b = (1 - delta)^(a + b)` holds only for a fixed amount with no transfers. Across B0, order matters: on one account, demurrage was 25.00 or 0.00 depending on whether an offline note was recognised before or after the epoch's decay.
- **Correction:** v1.2 listed "bounded offline mesh bearer notes" as a fix. **No such code exists in the release.** Two offline notes of 20,000 against a 30,000 balance are each valid alone; when they meet, the epoch is rejected, one shop goes unpaid for goods already handed over, and an unrelated payment in the same epoch fails too.
- **Status in v1.3:** open (section 8).

### 2.4 Finding #4: quadratic voting versus one chip

`allocate_quadratic_voice` used quadratic vote-splitting, which the charter bans. It was replaced by `allocate_one_chip_proportional`, one indivisible chip per verified member. Unchanged.

### 2.5 Finding #5: the 18% minority hole in the ballot rule

The older rule counted Present chips toward 60% participation, dropped them from the judgment count, and certified Mu only above 40%. On a roll of 1,000, 180 Yes / 0 No / 120 Mu / 300 Present passed with **18%** of members voting Yes.

The charter rule (Class A below) requires all four gates:

1. Tapped chips (Yes + No + Mu + Present) at least 60% of active members.
2. Judgment ballots (Yes + No + Mu) at least 50% of tapped chips.
3. Certified Mu if Mu is **40% or more** of judgment ballots, or Mu exceeds both Yes and No.
4. Yes at least 60% of judgment ballots **and at least 36% of all active members**.

| Tally of 1,000 (Yes / No / Mu / Present) | Older rule | Charter rule |
|---|---|---|
| 180 / 0 / 120 / 300 | ADOPTED | CERTIFIED_MU |
| 240 / 150 / 0 / 210 | ADOPTED | REJECTED_ON_MERITS |
| 420 / 130 / 50 / 150 | ADOPTED | ADOPTED |
| 1 / 0 / 0 / 599 | MU_INSUFFICIENT_THREAD | MU_INSUFFICIENT_THREAD |

Over every tally on a roll of 100, the smallest Yes that can adopt a measure is **18** under the older rule and **36** under the charter rule. Every public description must quote the charter rule exactly and say that the charter controls.

### 2.6 Finding #6: interest-rate sensitivity and home equity

- **Kept, not independently checked:** W_crit of $606,584 (p0 = 0.25) to $846,060 (p* = 0.96) at a 4.2% capitalisation rate, falling to $301,419 under a shock (9.0%, phi_act = 0.20, p0 = 0.10).
- **Restated:** v1.2 called home improvement equity "100% exempt productive stewardship capital". It is a **model setting** (phi_act = 1.0, no demurrage on home equity), a design choice, not a legal classification.
- **Model output under the 9% shock:** 98.50% stay with home equity charged, 99.05% without; the top tenth stay at 85.0% and 90.5%. These follow from the assumptions in 4.1.

### 2.7 New: rejected epochs and claim markers (atomicity)

- **Finding:** the v1.2 hardened `step_epoch` wrote balances, recorded claims and credited dividends before checking parcels. A parcel error left those changes in place with the epoch counter unchanged. Retrying applied the trade and decay twice and the dividend once: with Alice paying Bob 1,000 and a 100 dividend each, Alice ended 1,020.375 short and Bob 969.625 over.
- **Mirror fault:** the reference ledger rejected a batch with one bad claim after recording the good claimant's marker but before crediting anyone; a retry was refused as a duplicate, so that member lost the epoch's dividend.
- **Status in v1.3:** fixed in the v1.3 code. An epoch is validated in full before anything is written; a rejected epoch leaves balances, claim markers, pool and epoch counter unchanged.

### 2.8 New: panel capture and competing motions

The charter's figure, that an 11-seat panel cuts capture by a 20% faction to **1.17%**, holds **only if** cohorts are equal in size, each cohort fills one seat, a drawn member cannot decline, and capture means a majority. Then 1.17% is the worst case (0.24% to 1.17% depending on how the faction spreads). The series for 3, 7, 11, 13 and 15 seats is 10.40%, 3.33%, 1.17%, 0.70%, 0.42%.

Where it fails:

- **Unequal cohorts.** The charter limits seats per cohort, not cohort size. If six small cohorts (2% of the roll each) are all faction, a 20% faction wins 6 of 11 seats every time.
- **Declined seats.** If faction members always accept and others accept half the time, capture is 12.21%; at a quarter of the time, 50%.
- **Lower thresholds.** At the reference script's default of three co-signatures, a 20% faction holds three or more of 11 seats 38.26% of the time.
- **Many panels.** At 1.17% each, at least one of 60 panels is captured 50.5% of the time; of 300 panels, 97%.
- **Competing motions.** The v1.2 allocation never debited the pool, so two motions could each promise the same 10,000. **Fixed in the v1.3 code:** allocations debit the pool and are refused beyond what remains.
- **Missing rules:** recusal, conflicts of interest, eligibility, remedies and appeals. Open.

### 2.9 Identity and ballots

The released code does not implement proof of personhood or private ballots. Verification is a caller-set flag (default true); the "zero-knowledge" identity is a hashed secret with no proof system, and the claim function sees the raw secret; attestation has no per-attester limit; ballots are tallies passed in by the caller, unlinked to credentials and unprotected against coercion or vote buying; there is no credential recovery. **All ballots in this release are simulated.**

---

## 3. v1.3 amendment lock

v1.2's higher lock (60% participation, 75% approval, 60-day shadow run) did not say what the 75% was measured against, so the Yes count needed could depend on turnout. v1.3 sets three classes.

**Class A: ordinary rules.** Unchanged: participation at least 60%, judgment density at least 50%, Mu certified at 40% inclusive, Yes at least 60% of judgment ballots and at least 36% of all active members (2.5).

**Class B: any change to the Concord itself** (the charter, the statutory instrument, the voting and panel rules, the engine and monetary invariants):

- Yes from **at least 75% of ALL active verified members**, counted against the roll frozen when the proposal is published. Every member who does not vote Yes counts against it.
- Full text published **at least 30 days** before voting opens; voting open **at least 14 days**.
- **Any change to the text restarts the clock.**
- Engine and monetary invariants also need a **60-day shadow run with zero baseline-rights violations**.

**Class C: weakening a Founding Axiom.** Yes from **all** active verified members.

**Changing a threshold** needs the higher of the old and new threshold (raising Class B to 80% needs 80%; lowering it to 60% still needs 75%).

| Roll | Tally or count | Class A | Class B |
|---|---|---|---|
| 1,000 | 420 Yes / 130 No / 50 Mu / 150 Present | Passes (75% tapped, 80% judgment density, Mu 8.3%, Yes 70% of judgment and 42% of roll) | Fails (420 < 750) |
| 1,000 | 749 Yes | | Fails |
| 1,000 | 750 Yes | | Passes (with notice, voting period and any shadow run met) |
| 100 | Smallest Yes that can change the Concord | | 75 |

---

## 4. Model outputs and historical figures

### 4.1 Retention: a model assumption, not a finding

Outreach said participation "converges in 4 epochs from a 25% seed to 96.27% retention". The released retention function, re-implemented line for line with the same seed, gives:

| | Published | Released code |
|---|---|---|
| Path | 25% to 95.42% to 96.24% to 96.27% | 25.00% to 99.18% to 99.57% to 99.57% |
| Stay, of 10,000 | 9,627 | 9,957 |
| Top tenth who stay | 62.7% | 95.70% |

The released code gives **99.57%**, and it is **not a finding about people**. The bottom 90% stay by construction: staying is assumed to bring a lower tax rate (15% against 22%), an 18,000 floor, a 12,000 dividend and 4,000 in mesh benefits, and leaving is assumed to cost 26,000 a year more, with no limit on what those benefits cost to provide. Halving the benefits and removing the exit cost still leaves about 98% staying: the answer is in the inputs. The 43 who leave hold 12.7% of modelled wealth.

### 4.2 Land-trust foreclosure record

Source: Thaden and Rosenberg, "Outperforming the Market", Lincoln Institute of Land Policy.

| | Land-trust loans | Comparison |
|---|---|---|
| Seriously delinquent, end of 2009 | 1.62% | 7.01% prime (ratio 4.3); subprime 30.56% |
| Seriously delinquent, end of 2008 | 1.98% | 3.74% (ratio about 1.9) |
| In foreclosure, end of 2009 | 0.56% | 3.31% prime; 4.58% all loans |
| Completed foreclosures | 9 of 2,160 (2009); 5 of 1,928 (2008) | |

The **4.3x** ratio is **end of 2009 against prime loans** (1.62% vs 7.01%); for 2008 it is about 1.9. **Some owners did lose their homes** (9 of 2,160 completed foreclosures in 2009). The survey reports that no foreclosed home was lost from a trust's portfolio in 2009, and that 29 of 57 troubled loans were cured.

### 4.3 Housing pathways: a model assumption, not a forecast

Share in trust next year = share + (1 - share) * (6.8% turnover * capture rate + estate gift rate), from 1.5%.

| Pathway | Year 35% is reached | Share at year 28 | Earlier back-test document |
|---|---|---|---|
| A, voluntary only (10% capture, 0.20% gifts) | 48 | 23.10% | 55 years, 22.16% |
| B (22% capture via split-rate land value tax, 0.65%) | 20 | 46.34% | 20 years, 44.17% |
| C (28% capture, 1.40%) | 13 | 61.55% | 13 years, 58.09% |
| 3% capture, 0.05% gifts | 164 | 8.27% | |
| 1% capture, no gifts | 612 | 3.36% | |

- The assumed intake is the whole forecast: B and C take 2.15% and 3.30% of all remaining private homes into trust every year. Starting from today's scale (about 0.03% of 149.8 million US housing units) changes the answer by a year at most.
- **Pathways B and C depend on a land value tax that is not law**; the instrument lists it as an unenacted reform. Pathway A needs no new law and takes 48 years.
- **Owner-occupied homes:** about **87.7 million** (Census Bureau, Q3 2026), not 52.9 million.

### 4.4 Historical support

"Validated across 10 historical regimes" becomes: **supported by historical analogies, none of which ran the whole design together.** Land trusts, mutual credit, cooperatives and commons governance each support one part; none combined demurrage, a dividend, sortition panels and land trusts. The Mondragon, WIR and Ostrom figures are unchecked.

---

## 5. Legal design: aims and open questions (L1 to L7)

Each item states what the design aims for and what a licensed lawyer in each state concerned must answer. Where the review read the cited law, its lay reading is given. **Citations it did not name are carried from v1.2 and not independently checked.** A document cannot certify its own enforceability.

### L1. Keeping land out of speculative resale

- **Concern:** a bare ban on resale, or a title shift on a future sale, may be void as a restraint on alienation or under the rule against perpetuities.
- **Aims for:** title in a charitable land trust with a charity-to-charity gift-over to an independent backup custodian (v1.2 cites *Christ's Hospital v. Grainger*, Restatement (Third) of Trusts section 28, ORS 130.193, 12 Del. C. section 3556); a prior-recorded conservation and affordability easement under the state's version of the Uniform Conservation Easement Act; a 99-year renewable ground lease with a resale formula and a right of first refusal.
- **Correction:** v1.2 said such easements are beyond court modification. Arizona's version says the act does not affect a court's power to modify or terminate an easement under law and equity. Check each state.
- **Open:** the reference script moves a parcel to commons reallocation automatically after three epochs of low use or low ecological score, with no notice, cure, hearing or appeal. No promise of lifetime home security can be made while that is so. The v1.2 draft deed clause is withdrawn pending a lawyer's drafting.

### L2. Bankruptcy, voidable transfers and Medicaid

- **Concerns:** insolvency-triggered forfeitures (11 U.S.C. sections 541(c)(1), 363(l)); claw-back of gifts as voidable transfers (section 548, Uniform Voidable Transactions Act); Medicaid's 60-month look-back (42 U.S.C. section 1396p(c)).
- **Aims for:** no insolvency triggers, a nonprofit asset lock with a recorded servitude, and elder dedications that do not impoverish the giver.
- **Corrections:** the Medicaid statute treats buying an annuity as a transfer for less than fair value unless the State is named remainder beneficiary, and a charitable gift annuity contains a gift by design. A transfer-on-death deed is not free of exposure: a State may recover from property passing by "survivorship, life estate, living trust, or other arrangement"; the home stays the owner's until death; the deed is revocable.
- **Open:** the bankruptcy and voidable-transfer points (unchecked); whether the dividend, floor or support trust counts as income or resources for Medicaid, SSI or food assistance.

### L3. Spendthrift trust and homestead

- **Concern (correct):** under Uniform Trust Code section 505(a)(2) a person cannot shield their own deposits with a self-settled spendthrift trust.
- **Aims for:** floor and dividend paid from a third-party discretionary support trust; leaseholds protected under state homestead law.
- **Corrections:** a discretionary trust protects money only until paid out; self-deposited funds are not protected; homestead protection for a 99-year leasehold depends on state law and is capped. The ledger's protected buffer (2.1) is not a legal protection.

### L4. Eminent domain

- **Concern (correct):** no private deed or quorum removes a government's eminent domain power.
- **Aims for:** cross-held easements that raise the process and compensation a taking needs; condemnation proceeds to a replacement-land escrow (v1.2 cites IRC section 1033(a); unchecked); partnership with a federally recognised tribe where the tribe wants it.
- **Correction:** tribal fee-to-trust is **the tribe's and the Secretary of the Interior's choice**. The Secretary "is authorized, in his discretion" to acquire land (25 U.S.C. section 5108), and the land then belongs to **the United States in trust for the tribe**, not to the Concord. It is then free of state and local tax. The tribe must want it and the Secretary may decline. No tribe has been asked.
- **Open:** whether the prior public use doctrine restrains a state or federal taking, as against a rival local body.

### L5. Securities, money transmission and tax

- **Concerns:** securities law (*Howey*); money transmitter rules (31 C.F.R. section 1010.100(ff), 18 U.S.C. section 1960); the Stamp Payments Act (18 U.S.C. section 336); income tax on credits and floor value (IRC section 61).
- **Aims for:** credits for consumption, with negative yield and no external exchange (v1.2 cites *Forman*); a closed-loop system; dollar clearing only through a chartered credit union; no physical tokens under $1.00; floor help through a charity and rebates through a cooperative.
- **Corrections:**
  - Securities status turns on facts and no regulator has ruled. The design aims not to be a security.
  - Closed-loop prepaid access (31 C.F.R. section 1010.100(kkk)) is usable only at a defined merchant or location, "such as a specific retailer or retail chain, a college campus, or a subway system", up to $2,000 per device per day; a narrower exclusion applies only where users cannot transfer value to each other. Whether a member-to-member ledger with a credit-union gateway fits is open.
  - No credit union is named in the release. Share insurance is believed to cover deposits, not credits on a separate ledger (not verified).
  - A patronage dividend (26 U.S.C. section 1388(a)) is paid on the basis of business done with the patron, under a prior obligation, from that business's earnings. The Concord dividend is equal for all and unconditional, so on its face it is not one.
  - **The floor cannot be both need-based and unconditional.** The instrument calls it relief for income-qualifying beneficiaries in one place and an unconditional birthright in another. One must be chosen; tax and benefits questions depend on which.
- **Open:** federal and state money transmitter rules, the Stamp Payments Act point, demurrage as a service fee, tax treatment of floor and dividend.

### L6. Wage law

- **Concern (correct):** under *Tony and Susan Alamo Foundation v. Secretary of Labor*, people working for in-kind benefits can be employees under the Fair Labor Standards Act whatever they sign.
- **Aims for:** (A) floor and dividend require no work; (B) volunteers in non-commercial charitable work receive nothing of economic value; (C) productive work in worker cooperatives paying at least minimum wage.
- **Corrections:** 29 C.F.R. section 553.101 **covers volunteers for public agencies only**; a private cooperative or nonprofit is not one. And if Civic Reverence brings "stewardship trust priority" for homes, it could be read as pay.
- **Open:** the right volunteer standard for private nonprofits; lane C's ownership exemption (v1.2 cites 29 U.S.C. section 213; unchecked).

### L7. Preemption and severability

- **Concern (correct):** a private association cannot override state or federal law by contract.
- **Aims for:** separating private covenants members keep among themselves from public reform goals pursued lawfully.
- **Corrections:** a severability clause keeps the rest standing when one clause falls; **it does not make any clause enforceable** and cannot stop a court striking down the wrapper. "Biometric seizure is factually impossible" is a design aim; the code handles no biometrics.

---

## 6. Verification summary and file index

Paths are relative to the v1.2 release folder.

- `code/universal_concord_ledger_backtest.py`: v1.2 suite; 9 tests OK when run on Dec 14, 2026. Superseded by the v1.3 code for the atomicity and pool fixes.
- `code/universal_concord_protocol_reference.py`: 300-epoch figures reproduce in the review's re-implementation.
- `code/universal_concord_legal_compliance_validator.py`: checks settings against the instrument's own checklist only.
- v1.3 code, run Dec 14, 2026 with Python 3 standard library: `universal_concord_ledger_backtest_v1_3.py` 19 tests OK; `universal_concord_protocol_reference_v1_3.py` 7 tests OK; `universal_concord_legal_compliance_validator_v1_3.py` 12 tests OK. The v1.2 retention function, run directly, gives 25.00, 99.18, 99.57, 99.57%.
- `charters/`, `legal/`: v1.2 charter and instrument. The charter controls the ballot rule; section 3 supersedes the v1.2 higher lock.

---

## 7. Changes from v1.2

1. "Airtight" dropped; status box added.
2. Every legal assurance ("airtight", "safe", "exempt", "immune", "court-tested", "unseizable") replaced by the design aim and the open question.
3. Ballot rule quoted exactly, with the 18% hole and 36% floor.
4. New amendment lock: Classes A, B, C; frozen roll; 30-day notice, 14-day vote, restart on change; higher-of rule.
5. Panel capture 1.17% kept with its conditions; failure cases added.
6. Atomicity and pool findings added, fixed in the v1.3 code.
7. 225,000 described as a per-account fixed point, not a supply ceiling.
8. Offline bearer notes described as not implemented.
9. Retention corrected to 99.57% and labelled a model assumption.
10. Foreclosure ratio dated to 2009 against prime; 2008 ratio and completed foreclosures added.
11. Housing table corrected; B and C tied to an unenacted land value tax.
12. Owner-occupied homes corrected to about 87.7 million.
13. Historical claim restated as analogies.
14. Home-equity "exemption" restated as a model setting; validator pass as a checklist match.
15. Broken local file links removed.

---

## 8. Still open

- **Lawyer review in each target state** of every item in section 5, including residents' notice, cure, hearing and appeal rights, and effects on Medicaid, SSI and food-assistance eligibility.
- **Regulator questions:** securities, closed-loop and money transmitter status (federal and state), credit-union arrangements and share insurance, tax treatment of floor, dividend and demurrage.
- **Real identity and ballot cryptography:** unique personhood, attestation limits, private and coercion-resistant ballots, credential recovery, signed debits.
- **Offline settlement:** bounded notes, merging partitions, ordering around B0.
- **Pool and supply:** recirculation, funding sources, stock limits, shortfalls.
- **Panel rules:** recusal, conflicts, eligibility and appeals are drafted in charter v1.3; cohort size limits and declined seats still need numbers and testing.
- **Unverified figures:** the charter's wealth-transfer figures ($97.4 trillion, 52.5% of household net worth; $124 trillion through 2048); Mondragon, WIR and Ostrom figures; W_crit (2.6); Agent Board 223 / 223.
- **Real-world testing:** the scripts are simulations. Nothing has run on real members, real money or real land.
