#!/usr/bin/env python3
"""
The Universal Concord (Power to the Public / P2P) -- v1.3 RESEARCH REFERENCE
First-principles reference algorithms and a small game-theoretic simulation.

Covers:
1. Simulated identity commitment and per-epoch claim tags (Axiom A1) -- SIMULATED ONLY
2. Utility-anchored dividend and buffer-exempt demurrage (Axioms A3, A4)
3. Closed-form per-account fixed point B* and the 25-year compression arithmetic
4. Unbundled stewardship parcels: ground rent, improvement equity, and vacancy /
   ecological review that leads to reallocation only after notice, a cure period,
   a hearing and an appeal (Axiom A5)
5. Multi-signature stewardship check and equal-budget quadratic voice (Axiom A2)
6. A decay identity for partitioned accounts (NOT an offline settlement protocol)
7. A hand-parameterised stay-or-exit game ("taking the burn")

STATUS: research reference code, not a deployable system.

WHAT IS SIMULATED ONLY (NOT IMPLEMENTED):
  * Personhood / proof of personhood ("zk-PoP"). Membership of
    `verified_primary_vaults` is asserted by the caller; no code verifies that an
    account belongs to a unique living person.
  * Zero-knowledge proofs. `poseidon_mock_hash` is SHA-256 over text. The
    "commitment" and "nullifier" are plain hashes of a secret: there is no proof
    system, no membership tree, and no unlinkability guarantee.
  * Ballot privacy and coercion resistance. No ballot code here hides or binds votes.
  * Offline bearer notes and mesh settlement. `offline_mesh_semigroup_decay` checks
    only that decaying a fixed surplus for a then b months equals decaying it for a+b
    months. It involves no transfers and enforces nothing about offline notes.
  * Sybil resistance. `sybil_bound` is a formula; nothing calls it or enforces it.

Outputs of the stay-or-exit game come from payoffs typed in by hand. They are not
evidence about real behaviour.

Standard library only. No network, no file writes.
Run: python3 -I universal_concord_protocol_reference_v1_3.py   (demo, then unit tests)
"""

from __future__ import annotations
import hashlib
import math
import sys
import unittest
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple


# ==============================================================================
# 1. SIMULATED IDENTITY PRIMITIVES (NOT zero-knowledge, NOT proof of personhood)
# ==============================================================================

def poseidon_mock_hash(*parts: str) -> str:
    """Domain-separated SHA-256 over text, standing in for a zk-friendly hash (e.g. Poseidon).

    SIMULATED ONLY: provides no zero-knowledge or unlinkability property.
    """
    payload = "||".join(parts).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


@dataclass(frozen=True)
class HumanNodeCredential:
    """
    Axiom A1 design aim: one credential per living person. SIMULATED ONLY.

    This object holds a text secret and derives SHA-256 tags from it. Nothing here
    shows that the holder is a person, that one person holds one credential, or that
    the secret stays local; transferability is not prevented by code. There is no
    recovery path for a lost or stolen secret.
    """
    node_id: str
    local_secret_sigma: str = field(repr=False)

    @property
    def commitment(self) -> str:
        return poseidon_mock_hash("COMMIT", self.local_secret_sigma)

    def issuance_nullifier(self, epoch: int) -> str:
        return poseidon_mock_hash(self.local_secret_sigma, "DOM_ISS", str(epoch))

    def governance_nullifier(self, proposal_id: str) -> str:
        return poseidon_mock_hash(self.local_secret_sigma, "DOM_GOV", proposal_id)


def sybil_bound(corrupt_nodes_a: int, vouch_cap_vmax: int, conductance_phi0: float, min_degree_kmin: int) -> float:
    """Theorem 1.4 formula: graph-conductance bound on sustainable Sybil nodes.

    Formula only. No code in this release calls it or enforces a vouching cap, so it
    bounds nothing in the simulation.
    """
    return (corrupt_nodes_a * vouch_cap_vmax) / (conductance_phi0 * min_degree_kmin)


# ==============================================================================
# 2. PHYSICAL-UTILITY-ANCHORED ISSUANCE & BUFFER-EXEMPT DEMURRAGE LEDGER
# ==============================================================================

@dataclass
class PhysicalUtilityBasket:
    """Audited physical commons output capacities anchoring currency against hyperinflation."""
    microgrid_kwh: float
    clt_shelter_months: float
    potable_water_kiloliters: float
    staple_food_kg: float

    def real_utility_index(self, weights: Tuple[float, float, float, float]) -> float:
        w1, w2, w3, w4 = weights
        return (
            w1 * self.microgrid_kwh
            + w2 * self.clt_shelter_months
            + w3 * self.potable_water_kiloliters
            + w4 * self.staple_food_kg
        )


def compute_utility_anchored_dividend(
    y_real: float,
    population_n: int,
    delta: float,
    buffer_b0: float,
    kappa: float = 1.0,
    price_level_p0: float = 1.0,
) -> float:
    """
    u_t = delta * max(0, (kappa * P_0 * Y_t^real) / N_t - B_0)
    Ties issuance to the stated capacity figure Y_real. It does not by itself bound
    total supply: the commons pool and steady net income are outside this formula,
    and the code cannot check that Y_real is real.
    """
    if population_n <= 0:
        raise ValueError("Population N_t must be positive.")
    per_capita_capacity_value = (kappa * price_level_p0 * y_real) / population_n
    return delta * max(0.0, per_capita_capacity_value - buffer_b0)


def required_demurrage_for_generation(horizon_months: int = 300, residual_epsilon: float = 0.05) -> float:
    """
    Theorem 2.4: Single-Generation Transition Formula.
    delta_req(T, epsilon) = 1 - epsilon^(Delta_t / T)
    For T = 300 months (25 years) and 95% disparity compression (epsilon = 0.05).
    """
    return 1.0 - (residual_epsilon ** (1.0 / horizon_months))


@dataclass
class MeshLedgerState:
    buffer_b0: float = 25_000.0
    delta: float = 0.005          # 0.5% monthly baseline demurrage (or ~0.009936 for 95% 25-yr compression)
    theta_sink_share: float = 1.0 # Share retired vs routed directly to Commons Pool
    balances: Dict[str, float] = field(default_factory=dict)
    # Membership is asserted by the caller (SIMULATED personhood; nothing verifies it).
    verified_primary_vaults: Set[str] = field(default_factory=set)
    spent_issuance_nullifiers: Set[int] = field(default_factory=set)  # unused; kept for API compatibility
    nullifiers_by_epoch: Dict[int, Set[str]] = field(default_factory=dict)
    commons_pool: float = 0.0
    retired_total: float = 0.0
    disbursed_total: float = 0.0

    def steady_state_ceiling(self, dividend_u: float) -> float:
        """Per-account fixed point B* = B_0 + u / (theta * delta) for an idle account.

        Not a ceiling on total supply or on an account with steady net income, and it
        assumes the pool's share of demurrage is paid back to members.
        """
        return self.buffer_b0 + dividend_u / (self.theta_sink_share * self.delta)

    def snapshot(self) -> Tuple:
        return (
            tuple(sorted(self.balances.items())),
            tuple(sorted((e, tuple(sorted(s))) for e, s in self.nullifiers_by_epoch.items())),
            self.commons_pool,
            self.retired_total,
            self.disbursed_total,
        )

    def step_epoch(
        self,
        epoch: int,
        dividend_u: float,
        claims: List[Tuple[str, str]],  # (account_id, issuance_nullifier)
        net_trades: Optional[Dict[str, float]] = None,
        owner_consent: Optional[Dict[str, bool]] = None,
    ) -> Dict[str, float]:
        """
        One epoch transition with a conservation check that includes the pool.

        v1.3: atomic. Every claim in the batch and every trade is validated before
        anything is recorded; a rejected batch records no claim tag, changes no balance
        and leaves the pool unchanged, so a valid claimant can retry.

        v1.3: protected balance (Axiom A4). A trade debit may not take a verified
        account below min(current balance, B0) unless owner_consent[acct] is True, and
        no account may go below zero.
        """
        net_trades = net_trades or {}
        owner_consent = owner_consent or {}
        if abs(sum(net_trades.values())) > 1e-9:
            raise ValueError("Internal peer-to-peer trade J_{i,t} must sum to zero.")

        # ---- validate claims without recording them ----
        recorded = self.nullifiers_by_epoch.get(epoch, set())
        batch_nulls: Set[str] = set()
        minted_accounts: Set[str] = set()
        for acct, nullifier in claims:
            if acct not in self.verified_primary_vaults:
                raise PermissionError(f"Account {acct} is not in the (simulated) verified set.")
            if nullifier in recorded or nullifier in batch_nulls:
                raise ValueError("Duplicate epoch nullifier rejected (at-most-once minting).")
            if acct in minted_accounts:
                raise ValueError(f"Account {acct} claims twice in one batch.")
            batch_nulls.add(nullifier)
            minted_accounts.add(acct)

        # ---- compute the proposed state ----
        prev_supply = sum(self.balances.values())
        d_tot = 0.0
        new_balances: Dict[str, float] = {}
        all_accounts = set(self.balances.keys()) | minted_accounts | set(net_trades.keys())
        for acct in sorted(all_accounts):
            b_curr = self.balances.get(acct, 0.0)
            verified = acct in self.verified_primary_vaults
            chi_i = 1.0 if verified else 0.0
            decay_i = self.delta * max(0.0, b_curr - chi_i * self.buffer_b0)
            j_i = net_trades.get(acct, 0.0)
            after_debits = b_curr - decay_i + j_i
            if after_debits < -1e-9:
                raise ValueError(f"Overdraft rejected for {acct}: {after_debits}")
            floor = min(b_curr, self.buffer_b0) if verified else 0.0
            if j_i < 0.0 and after_debits < floor - 1e-9 and not owner_consent.get(acct, False):
                raise PermissionError(
                    f"Axiom A4: debit on {acct} goes below its protected balance without owner_consent=True"
                )
            d_tot += decay_i
            u_i = dividend_u if acct in minted_accounts else 0.0
            new_balances[acct] = after_debits + u_i

        retired = self.theta_sink_share * d_tot
        to_pool = (1.0 - self.theta_sink_share) * d_tot
        new_pool = self.commons_pool + to_pool
        lhs = sum(new_balances.values()) + new_pool + retired
        rhs = prev_supply + self.commons_pool + len(minted_accounts) * dividend_u
        if abs(lhs - rhs) >= 1e-7 * max(1.0, abs(rhs)):
            raise RuntimeError(f"Conservation violation (pool included): {lhs} != {rhs}")

        # ---- commit ----
        self.nullifiers_by_epoch.setdefault(epoch, set()).update(batch_nulls)
        self.balances = new_balances
        self.commons_pool = new_pool
        self.retired_total += retired
        return {"d_tot": d_tot, "minted_total": len(minted_accounts) * dividend_u, "new_supply": sum(new_balances.values())}

    def disburse_from_pool(self, motion_id: str, allocations: Dict[str, float], on_shortfall: str = "refuse") -> Dict[str, float]:
        """Pay a motion's allocations out of the pool (v1.3). Never pays more than the pool holds.

        on_shortfall="refuse" raises ValueError if the total exceeds the pool;
        "scale" pays every line pro rata to what is left.
        """
        if on_shortfall not in ("refuse", "scale"):
            raise ValueError("on_shortfall must be 'refuse' or 'scale'")
        if any(v < 0 or math.isinf(v) or math.isnan(v) for v in allocations.values()):
            raise ValueError("Allocations must be non-negative finite amounts")
        total = sum(allocations.values())
        if total <= self.commons_pool + 1e-9:
            paid = dict(allocations)
        elif on_shortfall == "refuse":
            raise ValueError(f"Over-allocation refused for {motion_id}: asks {total:.2f}, pool {self.commons_pool:.2f}")
        else:
            factor = self.commons_pool / total
            paid = {k: v * factor for k, v in allocations.items()}
        amount = min(sum(paid.values()), self.commons_pool)
        self.commons_pool -= amount
        self.disbursed_total += amount
        return paid


# ==============================================================================
# 3. DUAL-LAYER UNBUNDLED STEWARDSHIP, MULTI-SIG & QUADRATIC VOICE GOVERNANCE
# ==============================================================================

@dataclass
class StewardshipParcel:
    """
    Axiom A5 design aim: non-enclosure and unbundled property rights.
    Separates unimproved Commons Land Value from labour-built Improvement Equity and
    models an anti-privatisation transfer rule. This is a data model only; it says
    nothing about whether any such rule is legally enforceable.
    """
    parcel_id: str
    land_value: float
    improvement_equity: float
    steward_id: str
    federated_backup_custodian: str = "FEDERATED_COMMONS_CUSTODIAN_ROOT"
    degradation_epochs: int = 0
    # v1.3: reaching the degradation threshold only opens a review; it never moves the
    # steward's home by itself. See reallocate_after_due_process.
    reallocation_review_open: bool = False

    def update_improvement_equity(self, verified_labor_investment: float, depreciation_rate: float = 0.02) -> float:
        """V_r^imp(t+1) = (1 - gamma_dep) * V_r^imp(t) + I_r^verified(t). Excludes raw land inflation."""
        self.improvement_equity = (1.0 - depreciation_rate) * self.improvement_equity + verified_labor_investment
        return self.improvement_equity

    def assess_commons_lease_and_covenant(
        self,
        tau_land_rate: float,
        utilization_u: float,
        ecological_health_e: float,
        e_min: float = 0.75,
        u_crit: float = 0.30,
        e_crit: float = 0.50,
        alpha_vac: float = 2.0,
        beta_eco: float = 3.0,
        tau_reversion_epochs: int = 3,
    ) -> Tuple[float, bool]:
        """
        Computes ground rent L_r(t) = tau_L * V_r^land * Phi_eco(e_r, u_r).

        v1.3: if low use or low ecological score persists for tau_reversion_epochs, this
        OPENS a reallocation review and returns True as the second value
        ("review opened"). It no longer reassigns the parcel automatically: v1.2 moved
        the steward out after three epochs with no notice, cure period, hearing or
        appeal. Reallocation now happens only through reallocate_after_due_process.
        """
        phi_eco = 1.0 + alpha_vac * ((1.0 - utilization_u) ** 2) + beta_eco * (max(0.0, e_min - ecological_health_e) ** 2)
        ground_rent = tau_land_rate * self.land_value * phi_eco

        if utilization_u < u_crit or ecological_health_e < e_crit:
            self.degradation_epochs += 1
        else:
            self.degradation_epochs = 0
            self.reallocation_review_open = False  # condition cured: any open review closes

        if self.degradation_epochs >= tau_reversion_epochs:
            self.reallocation_review_open = True
        return ground_rent, self.reallocation_review_open

    def reallocate_after_due_process(
        self,
        written_notice_given: bool,
        cure_period_days_elapsed: int,
        hearing_held: bool,
        appeal_concluded_or_waived: bool,
        min_cure_period_days: int = 90,
    ) -> str:
        """Move the parcel to the commons pool only after every procedural step is recorded.

        Fails closed (PermissionError) if no review is open or any step is missing.
        The minimum cure period is a parameter of this model, not a legal standard.
        """
        if not self.reallocation_review_open:
            raise PermissionError("No reallocation review is open for this parcel.")
        if not written_notice_given:
            raise PermissionError("Reallocation refused: no written notice recorded.")
        if cure_period_days_elapsed < min_cure_period_days:
            raise PermissionError("Reallocation refused: cure period has not elapsed.")
        if not hearing_held:
            raise PermissionError("Reallocation refused: no hearing recorded.")
        if not appeal_concluded_or_waived:
            raise PermissionError("Reallocation refused: appeal not concluded or waived.")
        self.steward_id = "COMMONS_POOL_REALLOCATION"
        self.reallocation_review_open = False
        return self.steward_id

    def attempt_privatization_sale(self, board_votes_for_sale_pct: float) -> str:
        """
        Poison-Pill Anti-Privatization Clause: Even if 100% of trustees vote to privatize,
        title automatically snaps to the federated backup commons custodian.
        """
        if board_votes_for_sale_pct > 0.0:
            self.steward_id = self.federated_backup_custodian
            return f"POISON_PILL_TRIGGERED -> Title transferred to {self.federated_backup_custodian}"
        return "COMMONS_INTACT"


def quadratic_voice_allocation(
    surplus_budget: float,
    voice_allocations: Dict[str, Dict[str, float]],  # human_id -> {project_id: voice_credits}
) -> Dict[str, float]:
    """
    Axiom A2: One Person, One Voice (dV/dB = 0).
    Every verified human holds equal voice budget sum_p v_{i,p} <= 1.0.
    A_p = (sum_i sqrt(v_{i,p}))^2; F_p = S_commons * A_p / sum_q A_q.
    """
    projects: Set[str] = set()
    for human_id, alloc in voice_allocations.items():
        if sum(alloc.values()) > 1.0 + 1e-9 or any(v < 0 for v in alloc.values()):
            raise ValueError(f"Invalid voice budget for {human_id}; must be non-negative and <= 1.0.")
        projects.update(alloc.keys())

    scores: Dict[str, float] = {}
    for p in projects:
        root_sum = sum(math.sqrt(alloc.get(p, 0.0)) for alloc in voice_allocations.values())
        scores[p] = root_sum ** 2

    total_score = sum(scores.values())
    if total_score == 0:
        return {p: 0.0 for p in projects}
    return {p: surplus_budget * (scores[p] / total_score) for p in projects}


def verify_multisig_stewardship_quorum(
    valid_zk_pop_signers: Set[str],
    submitted_signatures: Set[str],
    sortition_council_members: Set[str],
    min_citizen_supermajority: float = 2.0 / 3.0,
    min_council_witnesses: int = 3,
) -> bool:
    """
    Multi-signature check: requires both
      * signatures from >= min_citizen_supermajority of ALL registered signers in
        valid_zk_pop_signers (v1.2's docstring said "participating" signers; the code has
        always divided by all registered signers), and
      * at least min_council_witnesses co-signatures from sortition council members.
    Signer verification is SIMULATED (set membership asserted by the caller).
    Note: the default of 3 council co-signatures is below a majority of an 11-seat
    panel; a 20% faction holds 3 or more of 11 seats about 38% of the time under the
    independent-seat model, so this threshold is not covered by the 1.17% panel figure.
    """
    verified_sigs = submitted_signatures & valid_zk_pop_signers
    council_sigs = verified_sigs & sortition_council_members
    citizen_ratio = len(verified_sigs) / max(1, len(valid_zk_pop_signers))
    return (citizen_ratio >= min_citizen_supermajority) and (len(council_sigs) >= min_council_witnesses)


# ==============================================================================
# 4. OFFLINE MESH COMMUTATIVE SEMIGROUP RECONCILIATION
# ==============================================================================

def offline_mesh_semigroup_decay(surplus_s0: float, delta: float, dt_partition_1: int, dt_partition_2: int) -> Tuple[float, float]:
    """
    Decay identity only: S_0 * (1 - delta)^dt1 * (1 - delta)^dt2 == S_0 * (1 - delta)^(dt1 + dt2).

    This is NOT an offline settlement protocol and proves nothing about offline mesh
    partitions: it uses a fixed surplus with no transfers, no bearer notes and no
    double-spend handling. Offline bearer notes are not implemented (SIMULATED ONLY).
    """
    sequential = surplus_s0 * ((1.0 - delta) ** dt_partition_1) * ((1.0 - delta) ** dt_partition_2)
    combined = surplus_s0 * ((1.0 - delta) ** (dt_partition_1 + dt_partition_2))
    return sequential, combined


# ==============================================================================
# 5. SOCIO-POLITICAL SHARED BURDEN ("TAKING THE RUB / BURN") & NODE RETENTION GAME
# ==============================================================================

@dataclass
class SharedBurdenNode:
    """
    Models the Good -> Better -> Best Directional Postulate & Voluntary Burden-Bearer Game.
    - Every systemic shift carries friction R_tot ("the rub" / "the burn").
    - Voluntarily "taking the burn" (phi_i > 0) incurs direct effort cost c_burn * phi_i
      and earns a Civic Reverence score Psi_i (social honour and recognition, zero vote
      weight). This model attaches no material benefit (housing, goods or access
      priority) to the score; v1.2's mention of "stewardship trust priority" is not
      implemented anywhere in the code.
    - Every node has free agency to remain (Accept) or exit (Reject).
    - All payoffs are typed in by hand by the caller; the result is not evidence.
    """
    node_id: str
    archetype: str  # "young_builder_steward" | "restorative_asset_dedicator" | "everyday_resident" | "extractive_speculator"
    initial_wealth: float
    willingness_to_take_burn: float  # intrinsic joy/service drive alpha_service >= 0
    outside_exit_payoff: float

    def evaluate_stay_vs_exit(
        self,
        survival_floor_value: float,
        cooperative_surplus_share: float,
        burn_share_phi: float,
        total_transition_burn: float,
        reverence_recognition_weight: float,
        hoarding_demurrage_cost: float,
    ) -> Tuple[bool, float, float]:
        """
        Computes net Concord payoff U_stay vs outside legacy payoff U_exit.
        Returns (remains_in_concord, u_stay, civic_reverence_score).
        """
        direct_burn_cost = burn_share_phi * total_transition_burn
        # Reverence & joyful service utility for those willing to take the burn
        civic_reverence = reverence_recognition_weight * math.log1p(10.0 * burn_share_phi)
        service_fulfillment = self.willingness_to_take_burn * direct_burn_cost

        u_stay = (
            survival_floor_value
            + cooperative_surplus_share
            - direct_burn_cost
            + service_fulfillment
            + civic_reverence
            - hoarding_demurrage_cost
        )
        return (u_stay >= self.outside_exit_payoff), u_stay, civic_reverence


def run_verification_suite() -> None:
    print("=== UNIVERSAL CONCORD (P2P) v1.3 REFERENCE DEMO (simulated identity; model outputs, not evidence) ===")

    # 1. Single-Generation Convergence Math
    delta_05_25yr_compression = 1.0 - ((1.0 - 0.005) ** 300)
    delta_req_95 = required_demurrage_for_generation(300, 0.05)
    delta_10_25yr_compression = 1.0 - ((1.0 - 0.01) ** 300)
    print(f"[Math 1] 25-Yr Disparity Compression at 0.50%/mo: {delta_05_25yr_compression * 100:.2f}%")
    print(f"[Math 2] Exact monthly delta for 95.00% compression in 25 yrs: {delta_req_95 * 100:.4f}%/mo")
    print(f"[Math 3] 25-Yr Disparity Compression at 1.00%/mo: {delta_10_25yr_compression * 100:.2f}%")

    # 2. Ledger Equilibrium & Multi-Wallet Split Resistance
    ledger = MeshLedgerState(buffer_b0=25_000.0, delta=0.005, theta_sink_share=1.0)
    b_star = ledger.steady_state_ceiling(1_000.0)
    assert abs(b_star - 225_000.0) < 1e-6
    print(f"[Math 4] Per-account fixed point B* for an idle account (B0=25k, u=1k, delta=0.5%; not a supply ceiling): {b_star:,.0f} credits")

    # Simulate 300 months between Newcomer (0 credits) and Hoarder (1,000,000 credits)
    alice = HumanNodeCredential("alice_newcomer", "secret_alice_991")
    whale = HumanNodeCredential("whale_hoarder", "secret_whale_772")
    ledger.verified_primary_vaults = {alice.node_id, whale.node_id}
    ledger.balances = {alice.node_id: 0.0, whale.node_id: 1_000_000.0}
    initial_gap = abs(ledger.balances[whale.node_id] - ledger.balances[alice.node_id])

    for ep in range(1, 301):
        ledger.step_epoch(
            epoch=ep,
            dividend_u=1_000.0,
            claims=[
                (alice.node_id, alice.issuance_nullifier(ep)),
                (whale.node_id, whale.issuance_nullifier(ep)),
            ],
        )
    final_gap = abs(ledger.balances[whale.node_id] - ledger.balances[alice.node_id])
    print(f"[Sim  1] After 300 epochs (25 yrs): Newcomer={ledger.balances[alice.node_id]:,.1f}, "
          f"Hoarder={ledger.balances[whale.node_id]:,.1f}, Gap Reduced={(1 - final_gap/initial_gap)*100:.2f}%")

    # 3. Quadratic Voice 100-to-1 Broad Utility Proof
    allocs = {"plutocrat": {"narrow_pet_project": 1.0}}
    for i in range(100):
        allocs[f"citizen_{i}"] = {"community_water_microgrid": 0.01}  # same total 1.0 voice sum!
    funding = quadratic_voice_allocation(101_000.0, allocs)
    ratio = funding["community_water_microgrid"] / funding["narrow_pet_project"]
    assert abs(ratio - 100.0) < 1e-6
    print(f"[Math 5] Quadratic Voice Broad-vs-Factional Ratio (equal 1.0 total input): {ratio:.1f} : 1")

    # 4. Offline Mesh Semigroup Reconciliation & Poison-Pill Test
    seq, comb = offline_mesh_semigroup_decay(80_000.0, 0.005, 7, 11)
    assert abs(seq - comb) < 1e-9
    parcel = StewardshipParcel("CLT-NC-001", land_value=200_000.0, improvement_equity=180_000.0, steward_id="coop_builders")
    pill_msg = parcel.attempt_privatization_sale(1.0)
    print(f"[Mesh 6] Decay identity error (no transfers; not an offline settlement test): {abs(seq - comb):.2e} | Poison-Pill 100% Sale Vote: {pill_msg}")

    # 5. Game-Theoretic Node Retention & "Taking the Burn" Simulation
    population = [
        SharedBurdenNode(f"young_steward_{i}", "young_builder_steward", 5_000, 1.15, 18_000) for i in range(30)
    ] + [
        SharedBurdenNode(f"everyday_member_{i}", "everyday_resident", 22_000, 0.70, 22_000) for i in range(55)
    ] + [
        SharedBurdenNode(f"restorative_boomer_{i}", "restorative_asset_dedicator", 650_000, 0.95, 34_000) for i in range(10)
    ] + [
        SharedBurdenNode(f"pure_rentier_{i}", "extractive_speculator", 2_500_000, 0.0, 95_000) for i in range(5)
    ]

    stayed = 0
    reverence_by_group: Dict[str, List[float]] = {}
    for node in population:
        if node.archetype == "young_builder_steward":
            phi, dem = 0.020, 0.0
        elif node.archetype == "restorative_asset_dedicator":
            phi, dem = 0.030, 1_500.0
        elif node.archetype == "everyday_resident":
            phi, dem = 0.0018, 0.0
        else:
            phi, dem = 0.0, 65_000.0

        keep, u_stay, rev = node.evaluate_stay_vs_exit(
            survival_floor_value=24_000.0,
            cooperative_surplus_share=14_000.0,
            burn_share_phi=phi,
            total_transition_burn=500_000.0,
            reverence_recognition_weight=12_000.0,
            hoarding_demurrage_cost=dem,
        )
        if keep:
            stayed += 1
        reverence_by_group.setdefault(node.archetype, []).append(rev)

    print(f"[Game 7] Hand-set payoff game, nodes staying: {stayed}/{len(population)} ({stayed/len(population)*100:.1f}% nodes remain)")
    for arch, revs in reverence_by_group.items():
        print(f"         Archetype={arch:28s} | Avg Civic Reverence Score={sum(revs)/len(revs):,.1f}")


# ==============================================================================
# 6. UNIT TESTS (v1.3)
# ==============================================================================

class TestProtocolReferenceV13(unittest.TestCase):
    def _ledger(self) -> MeshLedgerState:
        led = MeshLedgerState(buffer_b0=25_000.0, delta=0.005, theta_sink_share=1.0)
        led.verified_primary_vaults = {"alice", "bob"}
        led.balances = {"alice": 30_000.0, "bob": 10_000.0}
        return led

    def test_01_demo_numbers_unchanged(self):
        led = MeshLedgerState(buffer_b0=25_000.0, delta=0.005, theta_sink_share=1.0)
        self.assertAlmostEqual(led.steady_state_ceiling(1_000.0), 225_000.0, places=6)
        a = HumanNodeCredential("a", "sa")
        w = HumanNodeCredential("w", "sw")
        led.verified_primary_vaults = {"a", "w"}
        led.balances = {"a": 0.0, "w": 1_000_000.0}
        for ep in range(1, 301):
            led.step_epoch(ep, 1_000.0, [("a", a.issuance_nullifier(ep)), ("w", w.issuance_nullifier(ep))])
        self.assertAlmostEqual(led.balances["a"], 174_606.2, places=0)
        self.assertAlmostEqual(led.balances["w"], 397_276.5, places=0)
        self.assertAlmostEqual(required_demurrage_for_generation() * 100.0, 0.9936, places=4)

    def test_02_rejected_claim_batch_does_not_burn_valid_claim(self):
        """Review case: batch [alice, mallory] rejected; alice can then claim alone."""
        led = self._ledger()
        alice = HumanNodeCredential("alice", "sa")
        mallory = HumanNodeCredential("mallory", "sm")
        before = led.snapshot()
        with self.assertRaises(PermissionError):
            led.step_epoch(7, 100.0, [("alice", alice.issuance_nullifier(7)), ("mallory", mallory.issuance_nullifier(7))])
        self.assertEqual(led.snapshot(), before)
        self.assertEqual(led.nullifiers_by_epoch.get(7, set()), set())
        out = led.step_epoch(7, 100.0, [("alice", alice.issuance_nullifier(7))])
        self.assertEqual(out["minted_total"], 100.0)
        self.assertAlmostEqual(led.balances["alice"], 30_000.0 - 25.0 + 100.0, places=9)
        with self.assertRaises(ValueError):  # a real duplicate is still refused
            led.step_epoch(7, 100.0, [("alice", alice.issuance_nullifier(7))])

    def test_03_duplicate_inside_one_batch_is_atomic(self):
        led = self._ledger()
        alice = HumanNodeCredential("alice", "sa")
        bob = HumanNodeCredential("bob", "sb")
        before = led.snapshot()
        with self.assertRaises(ValueError):
            led.step_epoch(1, 100.0, [("bob", bob.issuance_nullifier(1)), ("alice", alice.issuance_nullifier(1)),
                                      ("alice", alice.issuance_nullifier(1))])
        self.assertEqual(led.snapshot(), before)

    def test_04_protected_balance_and_overdraft(self):
        led = self._ledger()
        before = led.snapshot()
        with self.assertRaises(PermissionError):  # bob 10,000 protected; 5,000 trade debit needs consent
            led.step_epoch(1, 0.0, [], {"bob": -5_000.0, "alice": 5_000.0})
        with self.assertRaises(ValueError):  # overdraft refused even with consent
            led.step_epoch(1, 0.0, [], {"bob": -20_000.0, "alice": 20_000.0}, owner_consent={"bob": True})
        self.assertEqual(led.snapshot(), before)
        led.step_epoch(1, 0.0, [], {"bob": -5_000.0, "alice": 5_000.0}, owner_consent={"bob": True})
        self.assertAlmostEqual(led.balances["bob"], 5_000.0, places=9)

    def test_05_pool_disbursement_never_exceeds_pool(self):
        led = MeshLedgerState(theta_sink_share=0.5)
        led.verified_primary_vaults = {"x"}
        led.balances = {"x": 1_025_000.0}
        led.step_epoch(1, 0.0, [])
        pool = led.commons_pool
        self.assertAlmostEqual(pool, 0.5 * 0.005 * 1_000_000.0, places=6)
        led.disburse_from_pool("A", {"water": pool})
        with self.assertRaises(ValueError):
            led.disburse_from_pool("B", {"clinic": pool})
        self.assertEqual(led.disburse_from_pool("B", {"clinic": pool}, on_shortfall="scale"), {"clinic": 0.0})
        self.assertAlmostEqual(led.disbursed_total, pool, places=9)
        self.assertGreaterEqual(led.commons_pool, 0.0)

    def test_06_parcel_reallocation_requires_due_process(self):
        parcel = StewardshipParcel("P", land_value=200_000.0, improvement_equity=50_000.0, steward_id="family")
        for _ in range(3):
            _rent, review = parcel.assess_commons_lease_and_covenant(0.004, utilization_u=0.1, ecological_health_e=0.9)
        self.assertTrue(review)
        self.assertEqual(parcel.steward_id, "family")  # no automatic eviction
        with self.assertRaises(PermissionError):
            parcel.reallocate_after_due_process(False, 90, True, True)
        with self.assertRaises(PermissionError):
            parcel.reallocate_after_due_process(True, 89, True, True)
        with self.assertRaises(PermissionError):
            parcel.reallocate_after_due_process(True, 90, False, True)
        with self.assertRaises(PermissionError):
            parcel.reallocate_after_due_process(True, 90, True, False)
        self.assertEqual(parcel.steward_id, "family")
        self.assertEqual(parcel.reallocate_after_due_process(True, 90, True, True), "COMMONS_POOL_REALLOCATION")
        # A cured condition closes the review.
        p2 = StewardshipParcel("P2", 1.0, 1.0, "s")
        for _ in range(3):
            p2.assess_commons_lease_and_covenant(0.004, 0.1, 0.9)
        p2.assess_commons_lease_and_covenant(0.004, 0.9, 0.9)
        self.assertFalse(p2.reallocation_review_open)
        with self.assertRaises(PermissionError):
            p2.reallocate_after_due_process(True, 90, True, True)

    def test_07_hand_set_game_result(self):
        """95/100 stay with the demo's hand-typed payoffs (not evidence)."""
        rentier = SharedBurdenNode("r", "extractive_speculator", 2_500_000, 0.0, 95_000)
        keep, u_stay, _ = rentier.evaluate_stay_vs_exit(24_000.0, 14_000.0, 0.0, 500_000.0, 12_000.0, 65_000.0)
        self.assertFalse(keep)
        self.assertAlmostEqual(u_stay, -27_000.0, places=6)


if __name__ == "__main__":
    run_verification_suite()
    print()
    unittest.main(argv=[sys.argv[0], "-v"])
