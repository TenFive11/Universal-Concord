#!/usr/bin/env python3
"""
THE UNIVERSAL CONCORD (POWER TO THE PUBLIC / P2P) -- v1.3 RESEARCH REFERENCE
Reference ledger state machine, hardened ledger, ballot rules (Classes A/B/C),
10,000-node retention model, housing-pathway recurrence, panel-capture arithmetic,
and a unittest suite.

STATUS: research reference code. It is not a deployable ledger and has not been
reviewed for production use.

WHAT IS SIMULATED ONLY (NOT IMPLEMENTED):
  * Personhood. `CivicNode.is_verified_human` is a flag set by the caller. No code
    here decides whether an account belongs to a unique living person. It defaults
    to False in v1.3.
  * "Zero-knowledge" identity. `zk_hash` is plain SHA-256 over text. There is no
    proof system, no membership tree, and nothing stops one person holding several
    credentials. `claim_dividend_zk` receives the raw secret, so whoever runs the
    ledger sees it. The "nullifier" is only a SHA-256 tag used to refuse a second
    claim in the same epoch.
  * Ballot privacy and coercion resistance. Ballots are integer tallies passed in
    by the caller. Nothing links a ballot to a credential, hides it, or prevents a
    voter being watched or paid.
  * Offline bearer notes / mesh settlement. No offline-note code exists. Nothing
    here enforces bounds on notes issued while partitioned.
  * Credential recovery. There is no recovery path for a lost or stolen secret.

Model outputs (retention, housing) follow from the inputs assumed in the code. They
are not evidence about real people or real housing markets.

Standard library only. No network, no file writes.
v1.3 changes are listed in the v1.3 release notes; see comments marked "v1.3".
"""
from __future__ import annotations

import hashlib
import math
import random
import unittest
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Set, Tuple


def zk_hash(*parts: str) -> str:
    """Domain-separated SHA-256 over text.

    SIMULATED ONLY: this stands in for a zk-friendly hash (e.g. Poseidon) in a
    design that is not implemented. It provides no zero-knowledge property.
    """
    payload = "||".join(parts).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


@dataclass
class CivicNode:
    node_id: str
    secret_commitment: str          # SHA-256 of the secret (simulated commitment, not a Merkle leaf)
    # v1.3: defaults to False. Personhood is SIMULATED ONLY: the caller asserts it,
    # nothing here verifies it.
    is_verified_human: bool = False
    balance: float = 0.0
    civic_reverence: float = 0.0    # S_i(t): honour score; zero voting weight, no material benefit attached here


@dataclass
class StewardshipParcel:
    parcel_id: str
    v_land: float                   # Unimproved location value
    v_imp: float                    # Steward-owned improvement equity (labour/materials)
    utilization: float = 1.0        # u_r in [0, 1]
    eco_health: float = 1.0         # e_r in [0, 1]
    alienable_fee_simple: bool = False  # Axiom A5: must stay False
    # v1.3: the account that pays this parcel's land rent into the Commons Pool.
    # The hardened ledger refuses a parcel without a named, existing payer.
    steward_account: Optional[str] = None


class UniversalConcordLedger:
    """Baseline (unhardened) reference epoch state machine from Historical_Back-Test.md.

    Kept unchanged for regression and to demonstrate the known v1.1 weak spots
    (negative balances, unfunded pool inflows, non-atomic epochs). Do not use it
    as a model of the intended rules; use HardenedUniversalConcordLedger.
    """

    def __init__(
        self,
        buffer_b0: float = 25000.0,
        delta: float = 0.005,
        theta_sink: float = 1.0,
        kappa_velocity: float = 1.0,
        price_anchor_p0: float = 1.0,
        reverence_decay_rho: float = 0.05,
    ):
        self.B0 = buffer_b0
        self.delta = delta
        self.theta = theta_sink
        self.kappa = kappa_velocity
        self.P0 = price_anchor_p0
        self.rho = reverence_decay_rho
        self.epoch = 0
        self.commons_pool = 0.0
        self.nodes: Dict[str, CivicNode] = {}
        self.parcels: Dict[str, StewardshipParcel] = {}
        self.spent_issuance_nullifiers: Dict[int, Set[str]] = {}
        # Unused in this file (no governance-nullifier code exists); kept for API compatibility.
        self.spent_governance_nullifiers: Dict[str, Set[str]] = {}

    def compute_utility_anchored_dividend(self, real_utility_output: float) -> float:
        """u_t = delta * max(0, (kappa * P0 * Y_real) / N_t - B0)."""
        n_humans = sum(1 for n in self.nodes.values() if n.is_verified_human)
        if n_humans == 0:
            return 0.0
        target_per_capita = (self.kappa * self.P0 * real_utility_output) / n_humans
        return self.delta * max(0.0, target_per_capita - self.B0)

    def _claim_is_valid(self, node_id: str, local_secret: str, already_used: Set[str]) -> Optional[str]:
        """Return the claim's nullifier if the claim is valid, else None. Does not mutate state."""
        node = self.nodes.get(node_id)
        if node is None or not node.is_verified_human:
            return None
        if zk_hash("COMMIT", local_secret) != node.secret_commitment:
            return None
        nullifier = zk_hash(local_secret, "DOM_ISS", str(self.epoch))
        if nullifier in self.spent_issuance_nullifiers.get(self.epoch, set()) or nullifier in already_used:
            return None
        return nullifier

    def claim_dividend_zk(self, node_id: str, local_secret: str, u_t: float) -> bool:
        """Credit one dividend if the secret matches and this epoch's tag is unused.

        SIMULATED ONLY: the raw secret is passed in; this is not a zero-knowledge claim.
        v1.3: an unknown node_id returns False instead of raising KeyError.
        """
        nullifier = self._claim_is_valid(node_id, local_secret, set())
        if nullifier is None:
            return False
        self.spent_issuance_nullifiers.setdefault(self.epoch, set()).add(nullifier)
        self.nodes[node_id].balance += u_t
        return True

    def step_epoch(
        self,
        real_utility_output: float,
        secrets: Dict[str, str],
        net_trades: Dict[str, float],
        voluntary_labor_utility: Dict[str, float],
        restorative_dedications: Dict[str, float],
        baseline_draw: float = 1000.0,
    ) -> Dict[str, float]:
        """Baseline epoch transition (unhardened; see class docstring)."""
        assert abs(sum(net_trades.values())) < 1e-6, "Internal P2P trade must sum to zero"
        u_t = self.compute_utility_anchored_dividend(real_utility_output)
        initial_supply = sum(n.balance for n in self.nodes.values())
        total_demurrage = 0.0

        for nid, node in self.nodes.items():
            chi = 1.0 if node.is_verified_human else 0.0
            surplus = max(0.0, node.balance - chi * self.B0)
            d_i = self.delta * surplus
            node.balance = node.balance - d_i + net_trades.get(nid, 0.0)
            total_demurrage += d_i

            ded_i = restorative_dedications.get(nid, 0.0)
            lab_i = voluntary_labor_utility.get(nid, 0.0)
            burn_i = max(0.0, d_i + ded_i + lab_i - baseline_draw)
            node.civic_reverence = (1.0 - self.rho) * node.civic_reverence + burn_i

        minted_count = 0
        for nid, sec in secrets.items():
            if self.claim_dividend_zk(nid, sec, u_t):
                minted_count += 1

        land_rent_inflow = 0.0
        for p in self.parcels.values():
            assert not p.alienable_fee_simple, "Axiom A5 violation: fee-simple enclosure forbidden"
            phi_eco = 1.0 + 2.0 * ((1.0 - p.utilization) ** 2) + 3.0 * (max(0.0, 0.8 - p.eco_health) ** 2)
            land_rent_inflow += 0.05 / 12.0 * p.v_land * phi_eco

        retired_sink = self.theta * total_demurrage
        commons_demurrage = (1.0 - self.theta) * total_demurrage
        # Known baseline flaw (fixed in the hardened ledger): rent and dedications are
        # added to the pool without being debited from any account.
        self.commons_pool += commons_demurrage + land_rent_inflow + sum(restorative_dedications.values())

        final_supply = sum(n.balance for n in self.nodes.values())
        lhs = final_supply + retired_sink + commons_demurrage
        rhs = initial_supply + minted_count * u_t
        assert abs(lhs - rhs) < 1e-6, f"Monetary conservation failed: {lhs} != {rhs}"

        self.epoch += 1
        return {
            "epoch": self.epoch,
            "u_t": round(u_t, 4),
            "total_supply": round(final_supply, 2),
            "commons_pool": round(self.commons_pool, 2),
        }

    def allocate_quadratic_voice(self, surplus_budget: float, voice_ballots: Dict[str, Dict[str, float]]) -> Dict[str, float]:
        """Legacy Quadratic Voice reference preserved for backwards regression (does not touch the pool)."""
        root_sums: Dict[str, float] = {}
        for nid, allocations in voice_ballots.items():
            if not self.nodes[nid].is_verified_human:
                continue
            total_voice = sum(v for v in allocations.values() if v >= 0)
            assert total_voice <= 1.0 + 1e-6, "Voice budget W_i = 1 exceeded"
            for prop_id, v in allocations.items():
                if v > 0:
                    root_sums[prop_id] = root_sums.get(prop_id, 0.0) + math.sqrt(v)
        scores = {p: s ** 2 for p, s in root_sums.items()}
        denom = sum(scores.values()) or 1.0
        return {p: round(surplus_budget * sc / denom, 2) for p, sc in scores.items()}


# ==============================================================================
# HARDENED IMPLEMENTATION
# ==============================================================================

_EPS = 1e-9
_CONSERVATION_TOL = 1e-6


class HardenedUniversalConcordLedger(UniversalConcordLedger):
    """
    Hardened reference state machine (v1.3).

      1. Protected balance (Axiom A4). For a verified account, no debit may take the
         balance below min(start-of-epoch balance, B0) unless the owner consents
         (owner_consent[node_id] is True) -- and involuntary debits (liens,
         land rent) may never go below it, even with consent. Demurrage only
         touches the surplus above B0, so it never reaches the protected amount.
      2. Issuance is scaled by theta_sink, so the per-account fixed point
         B0 + u_t / (theta * delta) equals target capacity per head.
         NOTE: that is a fixed point for one idle account, not a ceiling on total
         supply. The pool is outside that formula.
      3. Atomic epochs (v1.3). step_epoch validates everything first and computes
         the whole next state before changing anything. A rejected epoch leaves
         balances, claim records, the pool and the epoch counter exactly as before.
      4. Funded pool (v1.3). Land rent is debited from each parcel's named steward
         account and dedications from the dedicating account. The conservation
         check includes the pool. Allocations debit the pool and refuse to
         over-allocate.
      5. One-chip proportional allocation replaces quadratic voice.

    NOT IMPLEMENTED: offline mesh bearer notes, personhood, zero-knowledge proofs,
    ballot privacy (see the module docstring). v1.2's docstring said this class
    enforced bounded offline bearer notes; no such code existed and the claim is
    withdrawn.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.retired_total = 0.0          # cumulative theta * demurrage retired
        self.external_debit_total = 0.0   # cumulative involuntary debits paid out of the ledger
        self.pool_inflow_total = 0.0      # cumulative funded inflows to the pool
        self.disbursed_total = 0.0        # cumulative pool allocations paid out
        self.disbursements: Dict[str, Dict[str, float]] = {}

    def compute_utility_anchored_dividend(self, real_utility_output: float) -> float:
        """
        Hardened issuance rule: u_t = theta * delta * max(0, (kappa * P_0 * Y_real) / N_t - B_0).
        Per-account fixed point B0 + u_t / (theta * delta) = (kappa * P_0 * Y_real) / N_t,
        assuming the pool's share is paid back to members (see class docstring).
        """
        n_humans = sum(1 for n in self.nodes.values() if n.is_verified_human)
        if n_humans == 0:
            return 0.0
        if self.theta <= 0.0 or self.theta > 1.0:
            raise ValueError("theta_sink must lie in (0, 1].")
        target_per_capita = (self.kappa * self.P0 * real_utility_output) / n_humans
        return self.theta * self.delta * max(0.0, target_per_capita - self.B0)

    # ------------------------------------------------------------------ helpers
    def state_snapshot(self) -> Tuple:
        """Comparable snapshot of all mutable ledger state (for atomicity tests and audits)."""
        return (
            self.epoch,
            self.commons_pool,
            tuple(sorted((k, n.balance, n.civic_reverence) for k, n in self.nodes.items())),
            tuple(sorted((e, tuple(sorted(s))) for e, s in self.spent_issuance_nullifiers.items())),
            self.retired_total,
            self.external_debit_total,
            self.pool_inflow_total,
            self.disbursed_total,
            tuple(sorted((m, tuple(sorted(a.items()))) for m, a in self.disbursements.items())),
        )

    def _protected_floor(self, node: CivicNode) -> float:
        return min(node.balance, self.B0) if node.is_verified_human else 0.0

    def _check_debit(
        self,
        nid: str,
        start_balance: float,
        floor: float,
        decay: float,
        involuntary: float,
        voluntary: float,
        credits: float,
        consent: bool,
    ) -> float:
        """Validate one account's debits; return the balance after them (before any dividend).

        Order: overdraft (ValueError), then involuntary debits against the protected
        floor (PermissionError, consent irrelevant), then voluntary debits against the
        floor (PermissionError unless the owner consented). Credits received in the
        same epoch are not counted toward the floor (fail closed).
        """
        after = start_balance - decay + credits - voluntary - involuntary
        if after < -_EPS:
            raise ValueError(f"Insufficient funds / overdraft rejected for {nid}: {after}")
        if start_balance - decay - involuntary < floor - _EPS:
            raise PermissionError(
                f"Axiom A4 violation: involuntary debit on {nid} penetrates protected buffer "
                f"(owner consent cannot authorise this)"
            )
        if not consent and start_balance - decay - involuntary - voluntary < floor - _EPS:
            raise PermissionError(
                f"Axiom A4 violation: debit on {nid} would go below its protected balance "
                f"without owner_consent=True"
            )
        return max(0.0, after)

    # --------------------------------------------------------------- the epoch
    def step_epoch(
        self,
        real_utility_output: float,
        secrets: Dict[str, str],
        net_trades: Dict[str, float],
        voluntary_labor_utility: Dict[str, float],
        restorative_dedications: Dict[str, float],
        baseline_draw: float = 1000.0,
        involuntary_debits: Dict[str, float] | None = None,
        owner_consent: Dict[str, bool] | None = None,
    ) -> Dict[str, float]:
        """
        Atomic epoch transition. Phase 1 validates every input and computes the
        complete next state without touching self; phase 2 checks conservation on
        the proposed state; phase 3 commits with plain assignments. Any exception
        is raised before phase 3, so a rejected epoch changes nothing.

        Inputs:
          net_trades: per-account net transfer; must sum to zero and name existing accounts.
          restorative_dedications: amount each account moves from its own balance into
            the Commons Pool (a voluntary debit).
          involuntary_debits: liens/fees paid out of the ledger (never below the protected balance).
          owner_consent: {node_id: True} lets that owner's voluntary debits (trades,
            dedications) go below the protected balance. Involuntary debits never may.
        Land rent for each parcel is an involuntary debit on parcel.steward_account.
        """
        involuntary_debits = involuntary_debits or {}
        owner_consent = owner_consent or {}

        # ---- Phase 1a: input validation (no state change) ----
        if abs(sum(net_trades.values())) >= 1e-6:
            raise ValueError("Internal P2P trade must sum to zero")
        for label, mapping in (
            ("net_trades", net_trades),
            ("restorative_dedications", restorative_dedications),
            ("involuntary_debits", involuntary_debits),
            ("voluntary_labor_utility", voluntary_labor_utility),
        ):
            for nid in mapping:
                if nid not in self.nodes:
                    raise ValueError(f"{label} names unknown account {nid!r} (no named source/destination)")
        for nid, amt in restorative_dedications.items():
            if amt < 0.0:
                raise ValueError("Dedication cannot be negative")
        for nid, amt in involuntary_debits.items():
            if amt < 0.0:
                raise ValueError("Involuntary debit cannot be negative")

        u_t = self.compute_utility_anchored_dividend(real_utility_output)

        # ---- Phase 1b: parcels and land rent (each rent debited from a named payer) ----
        rent_due: Dict[str, float] = {}
        for p in self.parcels.values():
            if p.alienable_fee_simple:
                raise PermissionError("Axiom A5 violation: fee-simple enclosure forbidden")
            phi_eco = 1.0 + 2.0 * ((1.0 - p.utilization) ** 2) + 3.0 * (max(0.0, 0.8 - p.eco_health) ** 2)
            rent = 0.05 / 12.0 * p.v_land * phi_eco
            if rent > 0.0:
                if p.steward_account is None or p.steward_account not in self.nodes:
                    raise ValueError(
                        f"Parcel {p.parcel_id}: land rent has no named, existing payer account"
                    )
                rent_due[p.steward_account] = rent_due.get(p.steward_account, 0.0) + rent

        # ---- Phase 1c: per-account debits, protected balance, overdraft ----
        proposed_balances: Dict[str, float] = {}
        proposed_reverence: Dict[str, float] = {}
        total_demurrage = 0.0
        for nid, node in self.nodes.items():
            chi = 1.0 if node.is_verified_human else 0.0
            d_i = self.delta * max(0.0, node.balance - chi * self.B0)
            j_i = net_trades.get(nid, 0.0)
            ded_i = restorative_dedications.get(nid, 0.0)
            invol_i = involuntary_debits.get(nid, 0.0) + rent_due.get(nid, 0.0)
            proposed_balances[nid] = self._check_debit(
                nid,
                start_balance=node.balance,
                floor=self._protected_floor(node),
                decay=d_i,
                involuntary=invol_i,
                voluntary=max(0.0, -j_i) + ded_i,
                credits=max(0.0, j_i),
                consent=bool(owner_consent.get(nid, False)),
            )
            total_demurrage += d_i
            lab_i = voluntary_labor_utility.get(nid, 0.0)
            burn_i = max(0.0, d_i + ded_i + lab_i - baseline_draw)
            proposed_reverence[nid] = (1.0 - self.rho) * node.civic_reverence + burn_i

        # ---- Phase 1d: dividend claims (validated, not yet recorded) ----
        new_nullifiers: Set[str] = set()
        for nid, sec in secrets.items():
            nullifier = self._claim_is_valid(nid, sec, new_nullifiers)
            if nullifier is not None:
                new_nullifiers.add(nullifier)
                proposed_balances[nid] += u_t
        minted_count = len(new_nullifiers)

        # ---- Phase 2: conservation on the proposed state, pool included ----
        retired = self.theta * total_demurrage
        to_pool = (
            (1.0 - self.theta) * total_demurrage
            + sum(rent_due.values())
            + sum(restorative_dedications.values())
        )
        external = sum(involuntary_debits.values())
        initial_supply = sum(n.balance for n in self.nodes.values())
        final_supply = sum(proposed_balances.values())
        proposed_pool = self.commons_pool + to_pool
        lhs = final_supply + proposed_pool + retired + external
        rhs = initial_supply + self.commons_pool + minted_count * u_t
        if abs(lhs - rhs) >= _CONSERVATION_TOL * max(1.0, abs(rhs)):
            raise RuntimeError(f"Monetary conservation failed (pool included): {lhs} != {rhs}")

        # ---- Phase 3: commit (plain assignments only) ----
        for nid, node in self.nodes.items():
            node.balance = proposed_balances[nid]
            node.civic_reverence = proposed_reverence[nid]
        if new_nullifiers:
            self.spent_issuance_nullifiers.setdefault(self.epoch, set()).update(new_nullifiers)
        self.commons_pool = proposed_pool
        self.pool_inflow_total += sum(rent_due.values()) + sum(restorative_dedications.values())
        self.retired_total += retired
        self.external_debit_total += external
        self.epoch += 1
        return {
            "epoch": self.epoch,
            "u_t": round(u_t, 4),
            "total_supply": round(final_supply, 2),
            "commons_pool": round(self.commons_pool, 2),
        }

    # --------------------------------------------------------------- the pool
    def fund_pool_from(self, account_id: str, amount: float, owner_consent: bool = False) -> None:
        """Move `amount` from a named account into the Commons Pool (a voluntary dedication).

        The protected-balance rule applies: without owner_consent=True the account may not
        go below min(balance, B0).
        """
        if account_id not in self.nodes:
            raise ValueError(f"Unknown source account {account_id!r}")
        if not (amount > 0.0) or math.isinf(amount):
            raise ValueError("Pool funding must be a positive finite amount")
        node = self.nodes[account_id]
        after = self._check_debit(
            account_id, node.balance, self._protected_floor(node), 0.0, 0.0, amount, 0.0, owner_consent
        )
        node.balance = after
        self.commons_pool += amount
        self.pool_inflow_total += amount

    def allocate_one_chip_proportional(
        self,
        surplus_budget: float,
        single_chip_choices: Dict[str, str],
        motion_id: Optional[str] = None,
        on_shortfall: str = "refuse",
    ) -> Dict[str, float]:
        """
        One-chip proportional allocation that pays out of the Commons Pool (v1.3).

        Every verified account casts one indivisible chip for one project. The budget is
        split in whole cents by largest remainder, so the parts sum exactly to the budget.
        The pool is debited by the amount paid. If the budget exceeds what is left in the
        pool, on_shortfall="refuse" (default) raises ValueError and pays nothing;
        on_shortfall="scale" pays only what is left. Total paid never exceeds the pool.
        A motion_id can be paid only once.
        """
        if on_shortfall not in ("refuse", "scale"):
            raise ValueError("on_shortfall must be 'refuse' or 'scale'")
        if not (surplus_budget >= 0.0) or math.isinf(surplus_budget):
            raise ValueError("Budget must be a non-negative finite amount")
        if motion_id is None:
            motion_id = f"motion-{len(self.disbursements) + 1}"
        if motion_id in self.disbursements:
            raise ValueError(f"Motion {motion_id!r} has already been paid")

        counts: Dict[str, int] = {}
        for nid, prop_id in single_chip_choices.items():
            if nid not in self.nodes or not self.nodes[nid].is_verified_human:
                continue
            counts[prop_id] = counts.get(prop_id, 0) + 1
        total = sum(counts.values())
        if total == 0:
            return {}

        pool_cents = int(math.floor(self.commons_pool * 100.0 + 1e-6))
        budget_cents = int(round(surplus_budget * 100.0))
        if budget_cents > pool_cents:
            if on_shortfall == "refuse":
                raise ValueError(
                    f"Over-allocation refused: motion asks {budget_cents / 100:.2f}, "
                    f"pool holds {pool_cents / 100:.2f}"
                )
            budget_cents = pool_cents

        shares = {p: budget_cents * c // total for p, c in counts.items()}
        leftover = budget_cents - sum(shares.values())
        order = sorted(counts, key=lambda p: (-((budget_cents * counts[p]) % total), p))
        for p in order[:leftover]:
            shares[p] += 1
        paid = {p: c / 100.0 for p, c in shares.items()}

        self.commons_pool -= budget_cents / 100.0
        self.disbursed_total += budget_cents / 100.0
        self.disbursements[motion_id] = dict(paid)
        return paid


# ==============================================================================
# BALLOT RULES (v1.3): integer arithmetic only at every threshold
# ==============================================================================

BALLOT_CLASS_A = "A"  # ordinary law, guideline, operational change
BALLOT_CLASS_B = "B"  # Concord amendment lock: charter, statutory instrument, voting/panel rules, engine/monetary invariants
BALLOT_CLASS_C = "C"  # weakening a Founding Axiom
_CLASS_RANK = {BALLOT_CLASS_A: 1, BALLOT_CLASS_B: 2, BALLOT_CLASS_C: 3}

MIN_NOTICE_DAYS = 30
MIN_VOTING_WINDOW_DAYS = 14
MIN_SHADOW_RUN_DAYS = 60

# Procedural reason codes (Class B and C). Each failure has its own label.
REASON_PROCEDURE_RECORD_MISSING = "PROCEDURE_RECORD_MISSING"
REASON_NOTICE_TOO_SHORT = "NOTICE_PERIOD_UNDER_30_DAYS"
REASON_VOTING_WINDOW_TOO_SHORT = "VOTING_WINDOW_UNDER_14_DAYS"
REASON_TEXT_HASH_MISSING = "TEXT_HASH_MISSING"
REASON_TEXT_CHANGED = "TEXT_CHANGED_SINCE_PUBLICATION"
REASON_SHADOW_RUN_TOO_SHORT = "SHADOW_RUN_UNDER_60_DAYS"
REASON_SHADOW_RUN_UNRECORDED = "SHADOW_RUN_RESULT_UNRECORDED"
REASON_SHADOW_RUN_VIOLATIONS = "SHADOW_RUN_BASELINE_RIGHTS_VIOLATIONS"


@dataclass(frozen=True)
class AmendmentProcedureRecord:
    """Procedure facts for a Class B or C ballot.

    notice_days: whole days between publication of the text and the opening of voting.
    voting_window_days: whole days the vote is open.
    text_hash_at_publication / text_hash_at_vote: digests of the proposal text. Any
      change to the text means a new publication: the notice clock restarts.
    changes_engine_or_monetary_invariant: True if the amendment touches the ledger
      engine or a monetary invariant; then a shadow run of >= 60 days with zero
      baseline-rights violations is also required.
    """
    notice_days: int
    voting_window_days: int
    text_hash_at_publication: str
    text_hash_at_vote: str
    changes_engine_or_monetary_invariant: bool = False
    shadow_run_days: int = 0
    shadow_run_baseline_rights_violations: Optional[int] = None


def required_class_for_rule_change(old_class: str, new_class: str) -> str:
    """Class needed to change a threshold or amendment rule (entrenchment).

    Returns the higher of the rule's current class and its proposed class, so a rule
    cannot be moved to an easier class by the easier class's own vote. Because any change
    to the voting or amendment rules is itself a Class B matter, the result is never
    below Class B.
    """
    for c in (old_class, new_class):
        if c not in _CLASS_RANK:
            raise ValueError(f"Unknown ballot class {c!r}")
    higher = max(old_class, new_class, key=_CLASS_RANK.__getitem__)
    return max(higher, BALLOT_CLASS_B, key=_CLASS_RANK.__getitem__)


def _check_int_tally(n_active: int, yes: int, no: int, mu: int, present: int) -> None:
    for v in (n_active, yes, no, mu, present):
        if not isinstance(v, int) or isinstance(v, bool):
            raise TypeError("Ballot counts must be integers.")
    if n_active <= 0:
        raise ValueError("Active membership must be positive.")
    if min(yes, no, mu, present) < 0 or yes + no + mu + present > n_active:
        raise ValueError("Invalid chip tally.")


def _tally_status(ballot_class: str, n: int, y: int, no: int, mu: int, p: int) -> Tuple[str, str]:
    """Core tally rule, integer arithmetic only. Returns (status, reason)."""
    v = y + no + mu + p
    j = y + no + mu
    if 100 * v < 60 * n:
        return "MU_INSUFFICIENT_THREAD", "Participation < 60% weave threshold."
    if j == 0 or 2 * j < v:
        return "MU_INSUFFICIENT_THREAD", "Active judgment density < 50% of tapped chips."
    if 5 * mu >= 2 * j or (mu > y and mu > no):
        return "CERTIFIED_MU", "Question Unasked (Mu >= 40% of judgment or plurality)."
    if ballot_class == BALLOT_CLASS_A:
        if 5 * y >= 3 * j and 100 * y >= 36 * n:
            return "ADOPTED", ">= 60% participation, >= 60% affirmative judgment, and >= 36% absolute floor."
        return "REJECTED_ON_MERITS", "Failed 60% affirmative judgment or 36% absolute membership floor."
    if ballot_class == BALLOT_CLASS_B:
        if 4 * y >= 3 * n:
            return "ADOPTED", "Yes from >= 75% of ALL active verified members (Class B amendment lock)."
        return "REJECTED_ON_MERITS", "Yes below 75% of all active verified members (Class B amendment lock)."
    if ballot_class == BALLOT_CLASS_C:
        if y == n:
            return "ADOPTED", "Unanimous Yes of all active verified members (Class C)."
        return "REJECTED_ON_MERITS", "Class C requires Yes from every active verified member."
    raise ValueError(f"Unknown ballot class {ballot_class!r}")


def _result(ballot_class: str, n: int, y: int, no: int, mu: int, p: int, status: str, reason: str) -> Dict[str, object]:
    # Ratios below are rounded floats for DISPLAY only; every threshold above is integer arithmetic.
    v = y + no + mu + p
    j = y + no + mu
    out: Dict[str, object] = {
        "status": status,
        "reason": reason,
        "ballot_class": ballot_class,
        "participation": round(v / n, 4),
        "absentee_uncounted": n - v,
    }
    if status != "MU_INSUFFICIENT_THREAD":
        out["yes_share"] = round(y / j, 4)
        out["mu_share"] = round(mu / j, 4)
        if status != "CERTIFIED_MU":
            out["absolute_yes"] = round(y / n, 4)
    return out


def evaluate_concord_ballot_hardened(
    n_active: int,
    yes: int,
    no: int,
    mu: int,
    present: int,
) -> Dict[str, object]:
    """
    Class A ballot (ordinary law, guideline, operational change), as in the v1.2 charter.
    Integer arithmetic only, V = Y+N+M+P, J = Y+N+M:
      1. participation: 100*V >= 60*N_act, else MU_INSUFFICIENT_THREAD
      2. judgment density: J > 0 and 2*J >= V, else MU_INSUFFICIENT_THREAD
      3. 5*M >= 2*J (Mu >= 40% inclusive) or (M > Y and M > N) -> CERTIFIED_MU
      4. 5*Y >= 3*J and 100*Y >= 36*N_act -> ADOPTED, else REJECTED_ON_MERITS
    The 36% floor closes the 18% capture of 180Y/0N/120M/300P on a roll of 1,000.
    """
    _check_int_tally(n_active, yes, no, mu, present)
    status, reason = _tally_status(BALLOT_CLASS_A, n_active, yes, no, mu, present)
    return _result(BALLOT_CLASS_A, n_active, yes, no, mu, present, status, reason)


def _procedure_failure(ballot_class: str, proc: Optional[AmendmentProcedureRecord]) -> Optional[str]:
    if proc is None:
        return REASON_PROCEDURE_RECORD_MISSING
    if proc.notice_days < MIN_NOTICE_DAYS:
        return REASON_NOTICE_TOO_SHORT
    if proc.voting_window_days < MIN_VOTING_WINDOW_DAYS:
        return REASON_VOTING_WINDOW_TOO_SHORT
    if not proc.text_hash_at_publication or not proc.text_hash_at_vote:
        return REASON_TEXT_HASH_MISSING
    if proc.text_hash_at_vote != proc.text_hash_at_publication:
        return REASON_TEXT_CHANGED
    if proc.changes_engine_or_monetary_invariant:
        if proc.shadow_run_days < MIN_SHADOW_RUN_DAYS:
            return REASON_SHADOW_RUN_TOO_SHORT
        if proc.shadow_run_baseline_rights_violations is None:
            return REASON_SHADOW_RUN_UNRECORDED
        if proc.shadow_run_baseline_rights_violations != 0:
            return REASON_SHADOW_RUN_VIOLATIONS
    return None


def evaluate_concord_amendment_ballot(
    ballot_class: str,
    n_active_at_publication: int,
    yes: int,
    no: int,
    mu: int,
    present: int,
    procedure: Optional[AmendmentProcedureRecord],
) -> Dict[str, object]:
    """
    Class B (Concord amendment lock) or Class C (weakening a Founding Axiom).

    n_active_at_publication MUST be the count of active verified members snapshotted
    when the proposal text was published, not a recount at the close of voting, so the
    denominator cannot be shrunk (e.g. by suspending members) while the vote is open.
    Members admitted after publication are not in the denominator, and a tally larger
    than the snapshot is rejected as invalid.

    Procedure checks run first and fail closed with status REJECTED_PROCEDURE and a
    distinct reason_code. Then the tally rule (integer arithmetic):
      gates 1-3 as Class A (participation, judgment density, Mu safeguard), then
      Class B: ADOPTED only if 4*Y >= 3*N_act (Yes from >= 75% of ALL active members)
      Class C: ADOPTED only if Y == N_act (unanimity of all active members)
    """
    if ballot_class not in (BALLOT_CLASS_B, BALLOT_CLASS_C):
        raise ValueError("evaluate_concord_amendment_ballot handles Class B and C only")
    _check_int_tally(n_active_at_publication, yes, no, mu, present)
    failure = _procedure_failure(ballot_class, procedure)
    if failure is not None:
        return {
            "status": "REJECTED_PROCEDURE",
            "reason": f"Procedural requirement not met: {failure}.",
            "reason_code": failure,
            "ballot_class": ballot_class,
        }
    status, reason = _tally_status(ballot_class, n_active_at_publication, yes, no, mu, present)
    return _result(ballot_class, n_active_at_publication, yes, no, mu, present, status, reason)


def evaluate_concord_ballot(
    ballot_class: str,
    n_active_snapshot: int,
    yes: int,
    no: int,
    mu: int,
    present: int,
    procedure: Optional[AmendmentProcedureRecord] = None,
) -> Dict[str, object]:
    """Dispatch by class. For Class B/C pass the publication-time member snapshot."""
    if ballot_class == BALLOT_CLASS_A:
        return evaluate_concord_ballot_hardened(n_active_snapshot, yes, no, mu, present)
    return evaluate_concord_amendment_ballot(ballot_class, n_active_snapshot, yes, no, mu, present, procedure)


def smallest_adopting_yes(ballot_class: str, n_active: int) -> Tuple[int, Tuple[int, int, int, int]]:
    """Exhaustive search over every tally on a roll of n_active; smallest Yes that adopts.

    Procedure checks are assumed satisfied (they do not depend on the tally).
    """
    n = n_active
    for y in range(n + 1):
        for no in range(n - y + 1):
            for mu in range(n - y - no + 1):
                for p in range(n - y - no - mu + 1):
                    if _tally_status(ballot_class, n, y, no, mu, p)[0] == "ADOPTED":
                        return y, (y, no, mu, p)
    raise ValueError("No adopting tally exists")


# ==============================================================================
# PANEL (SORTITION) CAPTURE ARITHMETIC
# ==============================================================================

def independent_seat_capture_probability(n_seats: int, faction_share: float, seats_needed: Optional[int] = None) -> float:
    """Chance a faction holding `faction_share` of the roll fills >= seats_needed seats.

    The published figures (10.40, 3.33, 1.17, 0.70, 0.42 % for 3, 7, 11, 13, 15 seats at
    f = 0.20, majority needed) come from this binomial. The 1.17% figure for N = 11,
    f = 0.20 is an upper bound on capture ONLY when all of these hold:
      * cohorts are of equal size and each cohort fills exactly one seat;
      * a drawn member cannot decline the seat (otherwise a faction that always accepts
        raises its effective share);
      * capture means holding a majority of seats (a lower co-signature or veto
        threshold is easier to reach).
    With unequal cohort sizes a 20% faction can hold a majority with certainty
    (see cohort_seat_capture_probability and its test). It also does not bound the
    chance that at least one of many panels is captured.
    """
    if seats_needed is None:
        seats_needed = n_seats // 2 + 1
    f = faction_share
    return sum(math.comb(n_seats, j) * (f ** j) * ((1.0 - f) ** (n_seats - j)) for j in range(seats_needed, n_seats + 1))


def cohort_seat_capture_probability(cohort_faction_shares: Sequence[float], seats_needed: Optional[int] = None) -> float:
    """One seat per cohort, filled by a uniform draw within that cohort.

    cohort_faction_shares[k] is the faction's share of cohort k. Returns the chance the
    faction fills >= seats_needed seats (default: a majority). Exact dynamic programme.
    """
    n = len(cohort_faction_shares)
    if seats_needed is None:
        seats_needed = n // 2 + 1
    dist = [1.0] + [0.0] * n
    for q in cohort_faction_shares:
        new = [0.0] * (n + 1)
        for k, pr in enumerate(dist):
            if pr == 0.0:
                continue
            new[k] += pr * (1.0 - q)
            if k + 1 <= n:
                new[k + 1] += pr * q
        dist = new
    return sum(dist[seats_needed:])


# ==============================================================================
# MODELS: RETENTION AND HOUSING (outputs follow from assumed inputs)
# ==============================================================================

def _pareto_retention_run(
    seed: int,
    n_nodes: int,
    r_cap: float,
    delta_yr: float,
    phi_act: float,
    p_0: float,
    primary_home_exempt: bool,
) -> Tuple[List[float], List[bool], List[Tuple[float, float, float, float]]]:
    """Body of simulate_pareto_10000_retention (unchanged from v1.2, same random draw order)."""
    rng = random.Random(seed)
    nodes = []
    for i in range(n_nodes):
        rank = (i + 0.5) / n_nodes
        # Assumed Pareto-lognormal wealth & labour profile (deciles 1-5 <4k, 6-9 4k-224k, 10: 224k-27.4M+)
        if rank <= 0.50:
            wealth = rng.uniform(0.0, 4_000.0)
            income = rng.uniform(18_000.0, 42_000.0)
            alpha = rng.uniform(0.2, 1.2)
            burn = rng.uniform(500.0, 4_000.0)
        elif rank <= 0.90:
            wealth = 4_000.0 + ((rank - 0.50) / 0.40) ** 2.2 * 220_000.0
            income = rng.uniform(45_000.0, 125_000.0)
            alpha = rng.uniform(0.3, 1.3)
            burn = rng.uniform(1_000.0, 8_000.0)
        else:
            tail_u = (1.0 - rank) / 0.10
            wealth = 224_000.0 * (max(tail_u, 1e-4) ** -0.52)
            income = rng.uniform(110_000.0, 400_000.0)
            alpha = rng.uniform(0.8, 1.6) if rng.random() < 0.45 else rng.uniform(0.0, 0.15)
            burn = wealth * 0.02 if alpha > 0.5 else 0.0
        nodes.append((income, wealth, alpha, burn))

    b0 = 25_000.0
    tau_wage = 0.22
    tau_coop = 0.15
    rent_shock = 26_000.0
    sigma_rev = 0.45
    gamma_mesh = 4_000.0

    active = [i < int(p_0 * n_nodes) for i in range(n_nodes)]
    rng.shuffle(active)
    p_t = sum(active) / n_nodes
    trajectory = [p_t]

    for _epoch in range(10):
        u_floor = 18_000.0 * (0.4 + 0.6 * p_t)
        u_t = 12_000.0 * p_t
        new_active = []
        for income, wealth, alpha, burn in nodes:
            effective_liquid = wealth * 0.35 if primary_home_exempt else wealth
            u_exit = (1.0 - tau_wage) * income + r_cap * wealth - rent_shock
            demurrage = delta_yr * max(0.0, (1.0 - phi_act) * effective_liquid - b0)
            u_stay = (
                (1.0 - tau_coop) * income
                + u_floor
                + u_t
                + gamma_mesh * p_t
                - demurrage
                + sigma_rev * alpha * burn
            )
            new_active.append(u_stay >= u_exit)
        active = new_active
        p_t = sum(active) / n_nodes
        trajectory.append(p_t)
        if len(trajectory) >= 2 and abs(trajectory[-1] - trajectory[-2]) < 1e-6:
            break
    return trajectory, active, nodes


def simulate_pareto_10000_retention(
    seed: int = 42,
    n_nodes: int = 10_000,
    r_cap: float = 0.042,
    delta_yr: float = 0.0584,
    phi_act: float = 0.45,
    p_0: float = 0.25,
    primary_home_exempt: bool = False,
) -> Tuple[List[float], int]:
    """
    10,000-node stay-or-exit model (behaviour unchanged from v1.2).

    The result follows from the model's assumed inputs and is NOT evidence about real
    behaviour: staying is assumed to bring a lower tax rate (15% vs 22%), a floor of up to
    18,000/yr, a dividend of up to 12,000, mesh benefits of up to 4,000, and leaving is
    assumed to cost an extra 26,000/yr. Nothing limits what those benefits cost to provide.

    With the defaults (seed 42) this returns the path 25.00% -> 99.18% -> 99.57% -> 99.57%
    and 9,957 of 10,000 staying (99.57%); 95.70% of the top tenth stay. The figure of
    96.27% published in v1.2 outreach is not what this code produces.
    """
    trajectory, active, _nodes = _pareto_retention_run(seed, n_nodes, r_cap, delta_yr, phi_act, p_0, primary_home_exempt)
    return trajectory, sum(active)


def pareto_retention_top_decile_share(seed: int = 42, n_nodes: int = 10_000, **kwargs) -> float:
    """Share of the wealthiest tenth (rank > 0.90) who stay, from the same model run."""
    params = dict(r_cap=0.042, delta_yr=0.0584, phi_act=0.45, p_0=0.25, primary_home_exempt=False)
    params.update(kwargs)
    _traj, active, _nodes = _pareto_retention_run(seed, n_nodes, **params)
    top = [active[i] for i in range(n_nodes) if (i + 0.5) / n_nodes > 0.90]
    return sum(top) / len(top)


def simulate_housing_pathway(
    capture_rate: float,
    estate_rate: float,
    start_share: float = 0.015,
    turnover: float = 0.068,
    target: float = 0.35,
    report_year: int = 28,
    max_years: int = 99,
) -> Tuple[int, float]:
    """Share of homes in trust: c(next) = c + (1 - c) * (turnover * capture + estate_rate).

    Returns (first year the share reaches `target`, or -1 if not within max_years;
    share at `report_year`). The forecast is driven entirely by the assumed intake rates.
    Pathways B (22% capture) and C (28% capture) assume a split-rate land value tax that
    is not law; only Pathway A (10% capture, 0.20%/yr estate gifts) assumes no new law.
    """
    c = start_share
    yr_target = -1
    c_report = float("nan")
    annual_capture = turnover * capture_rate + estate_rate
    for yr in range(1, max(max_years, report_year) + 1):
        c = c + (1.0 - c) * annual_capture
        if yr_target == -1 and c >= target:
            yr_target = yr
        if yr == report_year:
            c_report = c
    return yr_target, c_report


# ==============================================================================
# TEST SUITE
# ==============================================================================

def _ledger_with(nodes: Sequence[Tuple[str, str, bool, float]], **kw) -> HardenedUniversalConcordLedger:
    led = HardenedUniversalConcordLedger(buffer_b0=25000.0, delta=0.005, theta_sink=1.0, **kw)
    for nid, sec, human, bal in nodes:
        led.nodes[nid] = CivicNode(nid, zk_hash("COMMIT", sec), human, balance=bal)
    return led


class TestUniversalConcordBacktestsAndEdgeCases(unittest.TestCase):
    def test_01_single_generation_demurrage_and_equilibrium(self):
        """25-yr compression at 0.5%/mo & 1.0%/mo, and the 300-epoch baseline run."""
        delta_05 = 1.0 - (1.0 - 0.005) ** 300
        self.assertAlmostEqual(delta_05 * 100.0, 77.77, places=2)
        delta_req_95 = 1.0 - (0.05 ** (1.0 / 300.0))
        self.assertAlmostEqual(delta_req_95 * 100.0, 0.9936, places=4)
        delta_10 = 1.0 - (1.0 - 0.01) ** 300
        self.assertAlmostEqual(delta_10 * 100.0, 95.10, places=2)

        ledger = UniversalConcordLedger(buffer_b0=25000.0, delta=0.005, theta_sink=1.0)
        ledger.nodes["newcomer"] = CivicNode("newcomer", zk_hash("COMMIT", "s1"), True, balance=0.0)
        ledger.nodes["hoarder"] = CivicNode("hoarder", zk_hash("COMMIT", "s2"), True, balance=1_000_000.0)
        for _ in range(300):
            ledger.step_epoch(
                real_utility_output=225_000.0 * 2.0,
                secrets={"newcomer": "s1", "hoarder": "s2"},
                net_trades={"newcomer": 0.0, "hoarder": 0.0},
                voluntary_labor_utility={},
                restorative_dedications={},
            )
        self.assertAlmostEqual(ledger.nodes["newcomer"].balance, 174606.2, places=0)
        self.assertAlmostEqual(ledger.nodes["hoarder"].balance, 397276.5, places=0)
        gap_reduction = 1.0 - (
            abs(ledger.nodes["hoarder"].balance - ledger.nodes["newcomer"].balance) / 1_000_000.0
        )
        self.assertAlmostEqual(gap_reduction * 100.0, 77.73, places=1)

        # Same run on the hardened ledger gives the same balances (theta = 1).
        hard = _ledger_with([("newcomer", "s1", True, 0.0), ("hoarder", "s2", True, 1_000_000.0)])
        for _ in range(300):
            hard.step_epoch(450_000.0, {"newcomer": "s1", "hoarder": "s2"}, {}, {}, {})
        self.assertAlmostEqual(hard.nodes["newcomer"].balance, 174606.2, places=0)
        self.assertAlmostEqual(hard.nodes["hoarder"].balance, 397276.5, places=0)

    def test_02_nullifier_double_claim_and_unverified_account(self):
        """At most one claim per epoch; unverified accounts get no buffer and no dividend."""
        ledger = _ledger_with([("alice", "sec_a", True, 30000.0), ("alice_aux", "sec_aux", False, 30000.0)])
        self.assertTrue(ledger.claim_dividend_zk("alice", "sec_a", 1000.0))
        self.assertFalse(ledger.claim_dividend_zk("alice", "sec_a", 1000.0))  # replay rejected
        self.assertFalse(ledger.claim_dividend_zk("alice_aux", "sec_aux", 1000.0))  # unverified rejected
        self.assertFalse(ledger.claim_dividend_zk("nobody", "x", 1000.0))  # v1.3: unknown id, no KeyError
        # Alice already claimed in epoch 0, so the epoch's own claim for her is refused.
        ledger.step_epoch(225000.0, {"alice": "sec_a"}, {}, {}, {})
        self.assertAlmostEqual(ledger.nodes["alice"].balance, 31000.0 - 0.005 * 6000.0, places=6)
        self.assertAlmostEqual(ledger.nodes["alice_aux"].balance, 30000.0 * (1.0 - 0.005), places=4)

    def test_03_default_is_not_verified_human(self):
        """v1.3: personhood is never assumed."""
        self.assertFalse(CivicNode("x", "c").is_verified_human)

    def test_04_panel_capture_figures_and_their_conditions(self):
        """Published binomial figures reproduce; equal cohorts never exceed them; unequal cohorts can be captured."""
        expected = {3: 10.40, 7: 3.33, 11: 1.17, 13: 0.70, 15: 0.42}
        for n, pct in expected.items():
            self.assertAlmostEqual(independent_seat_capture_probability(n, 0.20) * 100.0, pct, places=2)

        # Equal cohorts, one seat each, faction mass 20% packed evenly into k of 11 cohorts.
        binom = independent_seat_capture_probability(11, 0.20)
        for k in range(6, 12):
            shares = [2.2 / k] * k + [0.0] * (11 - k)  # 0.20 * 11 / k each
            self.assertLessEqual(cohort_seat_capture_probability(shares), binom + 1e-12)
        self.assertAlmostEqual(cohort_seat_capture_probability([0.20] * 11), binom, places=12)

        # Unequal cohorts: six small cohorts (2% of the roll each) are all faction, five large
        # cohorts (17.6% each) are 0.08/0.88 faction. Faction = 20% of the roll; capture is certain.
        sizes = [0.02] * 6 + [0.176] * 5
        shares = [1.0] * 6 + [0.08 / 0.88] * 5
        self.assertAlmostEqual(sum(s * q for s, q in zip(sizes, shares)), 0.20, places=12)
        self.assertAlmostEqual(sum(sizes), 1.0, places=12)
        self.assertAlmostEqual(cohort_seat_capture_probability(shares), 1.0, places=12)

    def test_05_housing_pathways_exact(self):
        """Recurrence outputs (B and C assume a land value tax that is not law)."""
        cases = {"A": (0.10, 0.0020, 48, 23.10), "B": (0.22, 0.0065, 20, 46.34), "C": (0.28, 0.0140, 13, 61.55)}
        for name, (cap, est, yr, share28) in cases.items():
            y, c28 = simulate_housing_pathway(cap, est)
            self.assertEqual(y, yr, name)
            self.assertEqual(round(c28 * 100.0, 2), share28, name)

    def test_06_pareto_retention_exact_values(self):
        """Exact values with seed 42 (model output from assumed inputs, not evidence)."""
        traj, stayed = simulate_pareto_10000_retention(r_cap=0.042, p_0=0.25)
        self.assertEqual([round(t * 100.0, 2) for t in traj], [25.00, 99.18, 99.57, 99.57])
        self.assertEqual(stayed, 9957)
        self.assertEqual(round(traj[-1] * 100.0, 2), 99.57)
        self.assertEqual(round(pareto_retention_top_decile_share() * 100.0, 2), 95.70)

        traj_shock, s_shock = simulate_pareto_10000_retention(r_cap=0.09, phi_act=0.20, p_0=0.10, primary_home_exempt=False)
        traj_prot, s_prot = simulate_pareto_10000_retention(r_cap=0.09, phi_act=0.20, p_0=0.10, primary_home_exempt=True)
        self.assertEqual((s_shock, s_prot), (9850, 9905))
        self.assertGreater(traj_prot[-1], traj_shock[-1])

    def test_07_baseline_overdraft_vs_hardened_protection(self):
        """Baseline allows negative balances; hardened rejects overdraft and B0 penetration."""
        base = UniversalConcordLedger(buffer_b0=25000.0)
        base.nodes["v"] = CivicNode("v", zk_hash("COMMIT", "s1"), True, balance=10000.0)
        base.nodes["p"] = CivicNode("p", zk_hash("COMMIT", "s2"), True, balance=10000.0)
        base.step_epoch(0.0, {"v": "s1", "p": "s2"}, {"v": -50000.0, "p": 50000.0}, {}, {})
        self.assertEqual(base.nodes["v"].balance, -40000.0)  # demonstrates the unpatched flaw

        hard = _ledger_with([("v", "s1", True, 10000.0), ("p", "s2", True, 10000.0)])
        before = hard.state_snapshot()
        with self.assertRaises(ValueError):
            hard.step_epoch(0.0, {"v": "s1", "p": "s2"}, {"v": -50000.0, "p": 50000.0}, {}, {})
        with self.assertRaises(PermissionError):
            hard.step_epoch(0.0, {"v": "s1", "p": "s2"}, {}, {}, {}, involuntary_debits={"v": 100.0})
        self.assertEqual(hard.state_snapshot(), before)

    def test_08_protected_balance_needs_consent_and_involuntary_never(self):
        """Review case: a 10,000 'trade' debit against a protected 25,000 is refused without consent."""
        led = _ledger_with([("victim", "sv", True, 25000.0), ("other", "so", True, 10000.0)])
        before = led.state_snapshot()
        with self.assertRaises(PermissionError):
            led.step_epoch(0.0, {}, {"victim": -10000.0, "other": 10000.0}, {}, {})
        self.assertEqual(led.state_snapshot(), before)
        # Dedication is also a debit and needs consent below the protected balance.
        with self.assertRaises(PermissionError):
            led.step_epoch(0.0, {}, {}, {}, {"victim": 1.0})
        with self.assertRaises(PermissionError):
            led.fund_pool_from("victim", 1.0)
        # Involuntary debits may never go below it, even with consent.
        with self.assertRaises(PermissionError):
            led.step_epoch(0.0, {}, {}, {}, {}, involuntary_debits={"victim": 1.0}, owner_consent={"victim": True})
        self.assertEqual(led.state_snapshot(), before)
        # With the owner's explicit consent the voluntary trade goes through.
        led.step_epoch(0.0, {}, {"victim": -10000.0, "other": 10000.0}, {}, {}, owner_consent={"victim": True})
        self.assertAlmostEqual(led.nodes["victim"].balance, 15000.0, places=9)
        self.assertAlmostEqual(led.nodes["other"].balance, 20000.0, places=9)
        # Involuntary debit of the surplus above B0 is allowed.
        rich = _ledger_with([("r", "sr", True, 30000.0)])
        rich.step_epoch(0.0, {}, {}, {}, {}, involuntary_debits={"r": 4975.0})
        self.assertAlmostEqual(rich.nodes["r"].balance, 25000.0, places=9)

    def test_09_rejected_epoch_is_atomic_and_retry_matches_clean(self):
        """Review's Alice/Bob case: clean epoch; flagged parcel rejected with no state change; retry exact."""
        def make() -> HardenedUniversalConcordLedger:
            led = _ledger_with([
                ("alice", "sa", True, 30000.0),
                ("bob", "sb", True, 30000.0),
                ("carol", "sc", True, 200000.0),  # named payer of the parcel's land rent
            ])
            led.parcels["P1"] = StewardshipParcel("P1", v_land=100000.0, v_imp=50000.0, steward_account="carol")
            return led

        args = (45000.0 * 3, {"alice": "sa", "bob": "sb"}, {"alice": -1000.0, "bob": 1000.0}, {}, {})
        clean = make()
        clean.step_epoch(*args)
        self.assertAlmostEqual(clean.nodes["alice"].balance, 29075.0, places=6)
        self.assertAlmostEqual(clean.nodes["bob"].balance, 31075.0, places=6)
        self.assertEqual(clean.epoch, 1)

        led = make()
        before = led.state_snapshot()
        led.parcels["P1"].alienable_fee_simple = True
        with self.assertRaises(PermissionError):
            led.step_epoch(*args)
        self.assertEqual(led.state_snapshot(), before)  # balances, claims, pool, epoch unchanged
        self.assertEqual(led.spent_issuance_nullifiers.get(0, set()), set())

        led.parcels["P1"].alienable_fee_simple = False
        led.step_epoch(*args)
        self.assertEqual(led.state_snapshot(), clean.state_snapshot())

    def test_10_reference_inputs_cannot_name_unknown_accounts(self):
        """v1.3: a trade or dedication naming an unknown account is refused before any change."""
        led = _ledger_with([("a", "s", True, 50000.0)])
        before = led.state_snapshot()
        with self.assertRaises(ValueError):
            led.step_epoch(0.0, {}, {"a": -1000.0, "ghost": 1000.0}, {}, {})
        with self.assertRaises(ValueError):
            led.step_epoch(0.0, {}, {}, {}, {"ghost": 10000.0})
        self.assertEqual(led.state_snapshot(), before)

    def test_11_pool_inflows_are_debited_from_named_sources(self):
        """Review's case: 12 epochs, parcel worth 1,000,000 and a 10,000 dedication each epoch."""
        led = _ledger_with([("member", "sm", True, 20000.0), ("steward", "ss", True, 500000.0),
                            ("donor", "sd", True, 400000.0)])
        led.parcels["P"] = StewardshipParcel("P", v_land=1_000_000.0, v_imp=0.0, steward_account="steward")
        start_total = sum(n.balance for n in led.nodes.values())
        for _ in range(12):
            led.step_epoch(0.0, {}, {}, {}, {"donor": 10000.0})
        self.assertAlmostEqual(led.commons_pool, 170000.0, places=6)
        self.assertAlmostEqual(led.pool_inflow_total, 170000.0, places=6)
        self.assertAlmostEqual(led.nodes["member"].balance, 20000.0, places=9)
        end_total = sum(n.balance for n in led.nodes.values())
        # Every unit in the pool came out of a named account (or was retired as demurrage).
        self.assertAlmostEqual(start_total, end_total + led.commons_pool + led.retired_total, places=6)

        # A parcel with no named payer is refused, with no state change.
        bad = _ledger_with([("m", "s", True, 20000.0)])
        bad.parcels["Q"] = StewardshipParcel("Q", v_land=1_000_000.0, v_imp=0.0)
        before = bad.state_snapshot()
        with self.assertRaises(ValueError):
            bad.step_epoch(0.0, {}, {}, {}, {})
        self.assertEqual(bad.state_snapshot(), before)

    def test_12_allocations_debit_the_pool_and_never_over_allocate(self):
        """Two motions each asking for the whole pool: the second is refused, or scaled to what is left."""
        hard = _ledger_with([(f"c_{i}", f"s_{i}", True, 0.0) for i in range(10)]
                            + [("donor", "sd", True, 100000.0)])
        hard.fund_pool_from("donor", 10_000.0)
        choices = {f"c_{i}": ("water" if i < 7 else "transit") for i in range(10)}
        alloc = hard.allocate_one_chip_proportional(10_000.0, choices, motion_id="A")
        self.assertEqual(alloc, {"water": 7000.0, "transit": 3000.0})
        self.assertAlmostEqual(hard.commons_pool, 0.0, places=9)
        with self.assertRaises(ValueError):
            hard.allocate_one_chip_proportional(10_000.0, {"c_0": "clinic"}, motion_id="B")
        self.assertEqual(hard.allocate_one_chip_proportional(10_000.0, {"c_0": "clinic"}, motion_id="B2",
                                                             on_shortfall="scale"), {"clinic": 0.0})
        self.assertLessEqual(hard.disbursed_total, hard.pool_inflow_total + 1e-9)

        # Partial pool: second motion scaled to what is left; total paid equals the pool exactly.
        h2 = _ledger_with([("x", "sx", True, 0.0), ("y", "sy", True, 0.0), ("z", "sz", True, 0.0),
                           ("donor", "sd", True, 100000.0)])
        h2.fund_pool_from("donor", 10_000.0)
        a = h2.allocate_one_chip_proportional(6_000.0, {"x": "p", "y": "q", "z": "q"}, motion_id="M1")
        self.assertAlmostEqual(sum(a.values()), 6000.0, places=9)
        b = h2.allocate_one_chip_proportional(10_000.0, {"x": "r"}, motion_id="M2", on_shortfall="scale")
        self.assertEqual(b, {"r": 4000.0})
        self.assertAlmostEqual(h2.disbursed_total, 10_000.0, places=9)
        self.assertAlmostEqual(h2.commons_pool, 0.0, places=9)
        with self.assertRaises(ValueError):
            h2.allocate_one_chip_proportional(1.0, {"x": "r"}, motion_id="M1")  # same motion twice

        # Cent rounding never pays more than the budget.
        h3 = _ledger_with([(k, k, True, 0.0) for k in "abc"] + [("donor", "sd", True, 100000.0)])
        h3.fund_pool_from("donor", 100.0)
        c = h3.allocate_one_chip_proportional(100.0, {"a": "p", "b": "q", "c": "r"})
        self.assertAlmostEqual(sum(c.values()), 100.0, places=9)

    def test_13_theta_issuance_fixed_point(self):
        """theta = 0.5: baseline u_t overshoots; hardened per-account fixed point matches target."""
        base = UniversalConcordLedger(buffer_b0=25000.0, delta=0.005, theta_sink=0.5)
        base.nodes["a"] = CivicNode("a", zk_hash("COMMIT", "s1"), True, balance=0.0)
        u_base = base.compute_utility_anchored_dividend(225000.0)
        self.assertAlmostEqual(base.B0 + u_base / (base.theta * base.delta), 425000.0, places=2)
        hard = HardenedUniversalConcordLedger(buffer_b0=25000.0, delta=0.005, theta_sink=0.5)
        hard.nodes["a"] = CivicNode("a", zk_hash("COMMIT", "s1"), True, balance=0.0)
        u_hard = hard.compute_utility_anchored_dividend(225000.0)
        self.assertAlmostEqual(hard.B0 + u_hard / (hard.theta * hard.delta), 225000.0, places=2)

    def test_14_class_a_review_tallies(self):
        """1,000-member tallies from the review (Class A)."""
        self.assertEqual(evaluate_concord_ballot_hardened(1000, 180, 0, 120, 300)["status"], "CERTIFIED_MU")
        self.assertEqual(evaluate_concord_ballot_hardened(1000, 240, 150, 0, 210)["status"], "REJECTED_ON_MERITS")
        self.assertEqual(evaluate_concord_ballot_hardened(1000, 420, 130, 50, 150)["status"], "ADOPTED")
        self.assertEqual(evaluate_concord_ballot_hardened(1000, 1, 0, 0, 599)["status"], "MU_INSUFFICIENT_THREAD")
        self.assertEqual(evaluate_concord_ballot_hardened(1000, 0, 0, 0, 600)["status"], "MU_INSUFFICIENT_THREAD")
        # Inclusive boundaries: exactly 60% participation, 40% Mu, 60% Yes, 36% floor.
        self.assertEqual(evaluate_concord_ballot_hardened(100, 24, 0, 16, 20)["status"], "CERTIFIED_MU")
        self.assertEqual(evaluate_concord_ballot_hardened(100, 36, 24, 0, 0)["status"], "ADOPTED")
        self.assertEqual(evaluate_concord_ballot_hardened(100, 35, 0, 0, 25)["status"], "REJECTED_ON_MERITS")
        self.assertEqual(evaluate_concord_ballot_hardened(100, 59, 0, 0, 0)["status"], "MU_INSUFFICIENT_THREAD")
        with self.assertRaises(TypeError):
            evaluate_concord_ballot_hardened(1000, 420.0, 130, 50, 150)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            evaluate_concord_ballot_hardened(1000, 600, 300, 100, 1)

    def _good_proc(self, engine: bool = False) -> AmendmentProcedureRecord:
        return AmendmentProcedureRecord(
            notice_days=30, voting_window_days=14,
            text_hash_at_publication="h1", text_hash_at_vote="h1",
            changes_engine_or_monetary_invariant=engine,
            shadow_run_days=60 if engine else 0,
            shadow_run_baseline_rights_violations=0 if engine else None,
        )

    def test_15_class_b_amendment_lock(self):
        """420/130/50/150 adopts under A but not under B; 749 vs 750 of 1,000 under B."""
        proc = self._good_proc()
        self.assertEqual(evaluate_concord_ballot(BALLOT_CLASS_A, 1000, 420, 130, 50, 150)["status"], "ADOPTED")
        self.assertEqual(evaluate_concord_ballot(BALLOT_CLASS_B, 1000, 420, 130, 50, 150, proc)["status"],
                         "REJECTED_ON_MERITS")
        self.assertEqual(evaluate_concord_ballot(BALLOT_CLASS_B, 1000, 749, 251, 0, 0, proc)["status"],
                         "REJECTED_ON_MERITS")
        self.assertEqual(evaluate_concord_ballot(BALLOT_CLASS_B, 1000, 750, 250, 0, 0, proc)["status"], "ADOPTED")
        self.assertEqual(evaluate_concord_ballot(BALLOT_CLASS_B, 1000, 750, 0, 0, 0, proc)["status"], "ADOPTED")
        self.assertEqual(evaluate_concord_ballot(BALLOT_CLASS_B, 1000, 180, 0, 120, 300, proc)["status"],
                         "CERTIFIED_MU")
        with self.assertRaises(ValueError):  # more chips than the publication-time snapshot
            evaluate_concord_ballot(BALLOT_CLASS_B, 1000, 1001, 0, 0, 0, proc)

    def test_16_class_c_unanimity(self):
        proc = self._good_proc()
        self.assertEqual(evaluate_concord_ballot(BALLOT_CLASS_C, 1000, 1000, 0, 0, 0, proc)["status"], "ADOPTED")
        self.assertEqual(evaluate_concord_ballot(BALLOT_CLASS_C, 1000, 999, 1, 0, 0, proc)["status"],
                         "REJECTED_ON_MERITS")
        self.assertEqual(evaluate_concord_ballot(BALLOT_CLASS_C, 1000, 999, 0, 0, 0, proc)["status"],
                         "REJECTED_ON_MERITS")
        self.assertEqual(evaluate_concord_ballot(BALLOT_CLASS_C, 1000, 1000, 0, 0, 0, None)["reason_code"],
                         REASON_PROCEDURE_RECORD_MISSING)

    def test_17_each_procedural_failure_has_its_own_label(self):
        base = self._good_proc(engine=True)
        cases = [
            (None, REASON_PROCEDURE_RECORD_MISSING),
            (AmendmentProcedureRecord(29, 14, "h", "h"), REASON_NOTICE_TOO_SHORT),
            (AmendmentProcedureRecord(30, 13, "h", "h"), REASON_VOTING_WINDOW_TOO_SHORT),
            (AmendmentProcedureRecord(30, 14, "", ""), REASON_TEXT_HASH_MISSING),
            (AmendmentProcedureRecord(30, 14, "h1", "h2"), REASON_TEXT_CHANGED),
            (AmendmentProcedureRecord(30, 14, "h", "h", True, 59, 0), REASON_SHADOW_RUN_TOO_SHORT),
            (AmendmentProcedureRecord(30, 14, "h", "h", True, 60, None), REASON_SHADOW_RUN_UNRECORDED),
            (AmendmentProcedureRecord(30, 14, "h", "h", True, 60, 1), REASON_SHADOW_RUN_VIOLATIONS),
        ]
        labels = set()
        for cls in (BALLOT_CLASS_B, BALLOT_CLASS_C):
            for proc, code in cases:
                r = evaluate_concord_ballot(cls, 100, 100, 0, 0, 0, proc)
                self.assertEqual(r["status"], "REJECTED_PROCEDURE")
                self.assertEqual(r["reason_code"], code)
                labels.add(code)
            self.assertEqual(evaluate_concord_ballot(cls, 100, 100, 0, 0, 0, base)["status"], "ADOPTED")
        self.assertEqual(len(labels), len(cases))

    def test_18_exhaustive_smallest_adopting_yes_on_roll_of_100(self):
        self.assertEqual(smallest_adopting_yes(BALLOT_CLASS_A, 100)[0], 36)
        self.assertEqual(smallest_adopting_yes(BALLOT_CLASS_B, 100)[0], 75)
        self.assertEqual(smallest_adopting_yes(BALLOT_CLASS_C, 100)[0], 100)

    def test_19_entrenchment_rule_change_class(self):
        A, B, C = BALLOT_CLASS_A, BALLOT_CLASS_B, BALLOT_CLASS_C
        self.assertEqual(required_class_for_rule_change(A, A), B)  # a voting-rule change is at least Class B
        self.assertEqual(required_class_for_rule_change(A, B), B)
        self.assertEqual(required_class_for_rule_change(B, A), B)
        self.assertEqual(required_class_for_rule_change(B, B), B)
        self.assertEqual(required_class_for_rule_change(B, C), C)
        self.assertEqual(required_class_for_rule_change(C, A), C)  # cannot demote an axiom by an easier vote
        self.assertEqual(required_class_for_rule_change(C, B), C)
        with self.assertRaises(ValueError):
            required_class_for_rule_change("D", A)


if __name__ == "__main__":
    unittest.main(verbosity=2)
