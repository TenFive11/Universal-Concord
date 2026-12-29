#!/usr/bin/env python3
"""
THE UNIVERSAL CONCORD (P2P) -- INSTRUMENT CHECKLIST CONFIGURATION CHECKER (v1.3)

What this file does: it compares a set of true/false and text settings against the
checklist written in the Concord's own statutory instrument (items L1-L7) plus the
v1.3 governance items (G1-G3). A pass means only:

    "This configuration matches the instrument's checklist."

It does NOT mean the configuration is lawful, enforceable, exempt, insured or
"legally verified". No court, regulator or licensed lawyer has reviewed the
instrument or this checker. The statute and case citations in the messages below
are the instrument's own citations, repeated so a reader can find the checklist
item; they are not legal conclusions of this code.

v1.3 adds:
  G1 amendment lock: Class B changes need Yes from >= 75% of ALL active verified
     members (snapshot at publication), >= 30 days' notice, >= 14-day voting window.
  G2 parcel reallocation requires written notice, a cure period, a hearing and an appeal.
  G3 legal review by licensed counsel recorded before public release. The flag
     defaults to False, so the default configuration reports the review as
     OUTSTANDING and the release as on hold; it is not hidden inside a "pass".

Standard library only. No network, no file writes.
"""
from __future__ import annotations

import unittest
from dataclasses import dataclass, replace
from typing import Dict, List, Optional

CHECKLIST_MATCH = "CONFIGURATION_MATCHES_INSTRUMENT_CHECKLIST"
CHECKLIST_MISMATCH = "CONFIGURATION_DOES_NOT_MATCH_INSTRUMENT_CHECKLIST"
LEGAL_REVIEW_OUTSTANDING = "LEGAL_REVIEW_BY_LICENSED_COUNSEL_OUTSTANDING"
LEGAL_REVIEW_RECORDED = "LEGAL_REVIEW_BY_LICENSED_COUNSEL_RECORDED"
RELEASE_HOLD = "HOLD_NOT_CLEARED_FOR_PUBLIC_RELEASE"
RELEASE_REVIEW_RECORDED = "CHECKLIST_MATCHED_AND_COUNSEL_REVIEW_RECORDED"
NOT_A_LEGAL_OPINION = (
    "A checklist match is not a legal opinion and does not show that any provision is "
    "lawful, enforceable or exempt."
)


class ChecklistMismatch(PermissionError):
    """Raised when a configuration does not match an instrument checklist item.

    Subclass of PermissionError so v1.2 callers that catch PermissionError still work.
    """


def _mismatch(item: str, requirement: str) -> ChecklistMismatch:
    return ChecklistMismatch(f"{item} checklist mismatch: the instrument's checklist requires {requirement}")


@dataclass(frozen=True)
class PropertyDeedConfiguration:
    """Checklist items L1, L2, L4 (property conveyance settings)."""
    primary_holder_type: str             # "501c3_CLT" | "ORS_130_193" | "private_fee_simple"
    backup_custodian_type: str           # "501c3_CLT" | "for_profit" | "none"
    has_prior_ucea_easement: bool
    has_rofr_formula_cap: bool
    has_insolvency_ipso_facto_trigger: bool
    uses_ultra_vires_charter_lock: bool
    elder_dedication_pathway: str        # "TOD_deed" | "retained_life_estate_CGA" | "zero_dollar_lifetime_gift"
    has_prior_public_use_coholder: bool
    tribal_fee_to_trust_25usc5108: bool
    has_irc1033_replacement_escrow: bool


def validate_real_property_wrapper(cfg: PropertyDeedConfiguration) -> None:
    """Fail-closed check of L1, L2, L4 against the instrument's checklist (not a legal test)."""
    # L1 (instrument cites Restatement s 3.4, the charity-to-charity exception, ORS 130.193, UCEA)
    if cfg.primary_holder_type not in ("501c3_CLT", "ORS_130_193"):
        raise _mismatch("L1", "a 501(c)(3) land trust or ORS 130.193 holder, not a bare private fee-simple restraint")
    if cfg.primary_holder_type == "501c3_CLT" and cfg.backup_custodian_type != "501c3_CLT":
        raise _mismatch("L1", "a 501(c)(3) backup custodian when the primary holder is a 501(c)(3) land trust")
    if not (cfg.has_prior_ucea_easement and cfg.has_rofr_formula_cap):
        raise _mismatch("L1", "a recorded conservation easement and a formula-capped right of first refusal")

    # L2 (instrument cites 11 U.S.C. 541(c)(1), 548, MNCA 3.04, the 60-month Medicaid look-back)
    if cfg.has_insolvency_ipso_facto_trigger:
        raise _mismatch("L2", "no insolvency-triggered forfeiture clause")
    if not cfg.uses_ultra_vires_charter_lock:
        raise _mismatch("L2", "the ultra vires charter lock")
    if cfg.elder_dedication_pathway not in ("TOD_deed", "retained_life_estate_CGA"):
        raise _mismatch("L2", "a transfer-on-death or retained-life-estate pathway, not a $0 lifetime gift")

    # L4 (instrument cites prior public use, 25 U.S.C. 5108, IRC 1033(a))
    if not (cfg.has_prior_public_use_coholder or cfg.tribal_fee_to_trust_25usc5108):
        raise _mismatch("L4", "a prior-public-use co-holder or a tribal fee-to-trust arrangement")
    if not cfg.has_irc1033_replacement_escrow:
        raise _mismatch("L4", "an involuntary-conversion replacement-land escrow")


@dataclass(frozen=True)
class SpendthriftAndLaborConfiguration:
    """Checklist items L3, L5, L6, L7."""
    # L3
    self_settled_savings_claimed_spendthrift: bool
    third_party_trust_for_ut_and_smin: bool
    recorded_homestead_on_leasehold_vimp: bool
    # L5
    positive_passive_yield_promised: bool
    on_chain_fiat_redemption: bool
    fiat_clearing_via_licensed_cdcu: bool
    sub_dollar_physical_scrip_minted: bool
    smin_charitable_exclusion: bool
    ut_subchapter_t_patronage_rebate: bool
    # L6
    required_labor_hours_for_smin_ut: float
    volunteers_paid_credits_or_housing: bool
    commercial_builders_in_flsa_coop: bool
    # L7
    separates_private_covenants_from_public_mandates: bool
    has_severability_firewall: bool
    stores_raw_biometrics_on_ledger: bool


def validate_regulatory_and_trust_compliance(cfg: SpendthriftAndLaborConfiguration) -> None:
    """Fail-closed check of L3, L5, L6, L7 against the instrument's checklist (not a legal test).

    Name kept from v1.2 for compatibility; it checks checklist conformance only.
    """
    # L3 (instrument cites UTC 502/504/505(a)(2) and homestead statutes)
    if cfg.self_settled_savings_claimed_spendthrift:
        raise _mismatch("L3", "that self-settled savings are not described as spendthrift-protected")
    if not (cfg.third_party_trust_for_ut_and_smin and cfg.recorded_homestead_on_leasehold_vimp):
        raise _mismatch("L3", "a third-party trust for dividend and floor, and a recorded homestead on the leasehold")

    # L5 (instrument cites Howey/Forman, 31 CFR 1010.100(kkk), 18 U.S.C. 336, IRC 61, 501(c)(3), 1385(b)(2))
    if cfg.positive_passive_yield_promised:
        raise _mismatch("L5", "no promise of positive passive yield")
    if cfg.on_chain_fiat_redemption or not cfg.fiat_clearing_via_licensed_cdcu:
        raise _mismatch("L5", "no on-ledger fiat redemption and dollar clearing only through a licensed credit union")
    if cfg.sub_dollar_physical_scrip_minted:
        raise _mismatch("L5", "no physical notes below $1")
    if not (cfg.smin_charitable_exclusion and cfg.ut_subchapter_t_patronage_rebate):
        raise _mismatch("L5", "the floor and dividend to be set up under the tax treatments the instrument names")

    # L6 (instrument cites Alamo Foundation and 29 CFR 553.101)
    if cfg.required_labor_hours_for_smin_ut > 0.0:
        raise _mismatch("L6", "that floor and dividend are not conditioned on labour hours")
    if cfg.volunteers_paid_credits_or_housing:
        raise _mismatch("L6", "that volunteers receive no credits or housing for volunteering")
    if not cfg.commercial_builders_in_flsa_coop:
        raise _mismatch("L6", "commercial workers to be inside wage-law-compliant worker cooperatives")

    # L7
    if cfg.stores_raw_biometrics_on_ledger:
        raise _mismatch("L7", "that no raw biometric data is stored on the ledger")
    if not (cfg.separates_private_covenants_from_public_mandates and cfg.has_severability_firewall):
        raise _mismatch("L7", "private/public-law separation and a severability clause")


@dataclass(frozen=True)
class GovernanceAndReleaseConfiguration:
    """v1.3 checklist items G1 (amendment lock), G2 (parcel due process), G3 (counsel review).

    Defaults describe the v1.3 design, except legal_review_by_licensed_counsel_recorded,
    which defaults to False: nobody has recorded such a review.
    """
    # G1 amendment lock
    class_b_yes_numerator: int = 3
    class_b_yes_denominator: int = 4
    class_b_threshold_basis: str = "all_active_verified_members_at_publication"
    amendment_notice_days: int = 30
    amendment_voting_window_days: int = 14
    amendment_text_hash_must_match: bool = True
    # G2 parcel reallocation due process
    parcel_reallocation_requires_notice: bool = True
    parcel_reallocation_cure_period_days: int = 90
    parcel_reallocation_requires_hearing: bool = True
    parcel_reallocation_requires_appeal: bool = True
    # G3 legal review before public release (record of a review by licensed counsel)
    legal_review_by_licensed_counsel_recorded: bool = False
    legal_review_reference: Optional[str] = None  # e.g. the date and the reviewer's role; no personal data needed


def validate_governance_checklist(cfg: GovernanceAndReleaseConfiguration) -> None:
    """Fail-closed check of G1 and G2. G3 is reported separately (see checklist_report)."""
    num, den = cfg.class_b_yes_numerator, cfg.class_b_yes_denominator
    if den <= 0 or num * 4 < 3 * den:  # fraction must be >= 3/4, integer arithmetic
        raise _mismatch("G1", "Class B amendments to need Yes from at least 75% of members")
    if cfg.class_b_threshold_basis != "all_active_verified_members_at_publication":
        raise _mismatch("G1", "the Class B 75% to be counted over ALL active verified members, snapshotted at publication")
    if cfg.amendment_notice_days < 30:
        raise _mismatch("G1", "at least 30 days between publication and the opening of an amendment vote")
    if cfg.amendment_voting_window_days < 14:
        raise _mismatch("G1", "an amendment voting window of at least 14 days")
    if not cfg.amendment_text_hash_must_match:
        raise _mismatch("G1", "that any change to an amendment's text restarts the notice clock")

    if not cfg.parcel_reallocation_requires_notice:
        raise _mismatch("G2", "written notice before any parcel reallocation")
    if cfg.parcel_reallocation_cure_period_days <= 0:
        raise _mismatch("G2", "a cure period before any parcel reallocation")
    if not cfg.parcel_reallocation_requires_hearing:
        raise _mismatch("G2", "a hearing before any parcel reallocation")
    if not cfg.parcel_reallocation_requires_appeal:
        raise _mismatch("G2", "an appeal before any parcel reallocation")


def checklist_report(
    property_cfg: PropertyDeedConfiguration,
    regulatory_cfg: SpendthriftAndLaborConfiguration,
    governance_cfg: Optional[GovernanceAndReleaseConfiguration] = None,
) -> Dict[str, object]:
    """Run every checklist item and report. Never says "verified" or "compliant".

    Returns a dict with:
      checklist_status: CHECKLIST_MATCH or CHECKLIST_MISMATCH
      mismatches: list of mismatch messages (empty on a match)
      legal_review: LEGAL_REVIEW_OUTSTANDING unless a counsel review is recorded
      release_status: RELEASE_HOLD unless the checklist matches AND a review is recorded
      note: NOT_A_LEGAL_OPINION
    """
    governance_cfg = governance_cfg or GovernanceAndReleaseConfiguration()
    mismatches: List[str] = []
    for fn, cfg in (
        (validate_real_property_wrapper, property_cfg),
        (validate_regulatory_and_trust_compliance, regulatory_cfg),
        (validate_governance_checklist, governance_cfg),
    ):
        try:
            fn(cfg)  # type: ignore[arg-type]
        except ChecklistMismatch as exc:
            mismatches.append(str(exc))
    matched = not mismatches
    reviewed = governance_cfg.legal_review_by_licensed_counsel_recorded
    return {
        "checklist_status": CHECKLIST_MATCH if matched else CHECKLIST_MISMATCH,
        "mismatches": mismatches,
        "legal_review": LEGAL_REVIEW_RECORDED if reviewed else LEGAL_REVIEW_OUTSTANDING,
        "release_status": RELEASE_REVIEW_RECORDED if (matched and reviewed) else RELEASE_HOLD,
        "note": NOT_A_LEGAL_OPINION,
    }


class TestInstrumentChecklistConformance(unittest.TestCase):
    def _checklist_property(self) -> PropertyDeedConfiguration:
        return PropertyDeedConfiguration(
            primary_holder_type="501c3_CLT",
            backup_custodian_type="501c3_CLT",
            has_prior_ucea_easement=True,
            has_rofr_formula_cap=True,
            has_insolvency_ipso_facto_trigger=False,
            uses_ultra_vires_charter_lock=True,
            elder_dedication_pathway="retained_life_estate_CGA",
            has_prior_public_use_coholder=True,
            tribal_fee_to_trust_25usc5108=False,
            has_irc1033_replacement_escrow=True,
        )

    def _checklist_regulatory(self) -> SpendthriftAndLaborConfiguration:
        return SpendthriftAndLaborConfiguration(
            self_settled_savings_claimed_spendthrift=False,
            third_party_trust_for_ut_and_smin=True,
            recorded_homestead_on_leasehold_vimp=True,
            positive_passive_yield_promised=False,
            on_chain_fiat_redemption=False,
            fiat_clearing_via_licensed_cdcu=True,
            sub_dollar_physical_scrip_minted=False,
            smin_charitable_exclusion=True,
            ut_subchapter_t_patronage_rebate=True,
            required_labor_hours_for_smin_ut=0.0,
            volunteers_paid_credits_or_housing=False,
            commercial_builders_in_flsa_coop=True,
            separates_private_covenants_from_public_mandates=True,
            has_severability_firewall=True,
            stores_raw_biometrics_on_ledger=False,
        )

    def test_01_v13_configuration_matches_checklist(self):
        validate_real_property_wrapper(self._checklist_property())
        validate_regulatory_and_trust_compliance(self._checklist_regulatory())
        validate_governance_checklist(GovernanceAndReleaseConfiguration())

    def test_02_l1_rejects_naked_fee_restraint_and_non_charitable_backup(self):
        with self.assertRaises(PermissionError):
            validate_real_property_wrapper(replace(self._checklist_property(), primary_holder_type="private_fee_simple"))
        with self.assertRaises(PermissionError):
            validate_real_property_wrapper(replace(self._checklist_property(), backup_custodian_type="for_profit"))

    def test_03_l2_rejects_ipso_facto_and_zero_dollar_elder_gift(self):
        with self.assertRaises(PermissionError):
            validate_real_property_wrapper(replace(self._checklist_property(), has_insolvency_ipso_facto_trigger=True))
        with self.assertRaises(PermissionError):
            validate_real_property_wrapper(replace(self._checklist_property(), elder_dedication_pathway="zero_dollar_lifetime_gift"))

    def test_04_l3_rejects_self_settled_spendthrift_claim(self):
        with self.assertRaises(PermissionError):
            validate_regulatory_and_trust_compliance(
                replace(self._checklist_regulatory(), self_settled_savings_claimed_spendthrift=True))

    def test_05_l4_accepts_tribal_option_and_rejects_unprotected_parcel(self):
        validate_real_property_wrapper(replace(self._checklist_property(), has_prior_public_use_coholder=False,
                                               tribal_fee_to_trust_25usc5108=True))
        with self.assertRaises(PermissionError):
            validate_real_property_wrapper(replace(self._checklist_property(), has_prior_public_use_coholder=False))

    def test_06_l5_items(self):
        for name in ("positive_passive_yield_promised", "on_chain_fiat_redemption", "sub_dollar_physical_scrip_minted"):
            with self.assertRaises(PermissionError):
                validate_regulatory_and_trust_compliance(replace(self._checklist_regulatory(), **{name: True}))
        for name in ("fiat_clearing_via_licensed_cdcu", "smin_charitable_exclusion", "ut_subchapter_t_patronage_rebate"):
            with self.assertRaises(PermissionError):
                validate_regulatory_and_trust_compliance(replace(self._checklist_regulatory(), **{name: False}))

    def test_07_l6_items(self):
        with self.assertRaises(PermissionError):
            validate_regulatory_and_trust_compliance(replace(self._checklist_regulatory(), required_labor_hours_for_smin_ut=10.0))
        with self.assertRaises(PermissionError):
            validate_regulatory_and_trust_compliance(replace(self._checklist_regulatory(), volunteers_paid_credits_or_housing=True))

    def test_08_l7_items(self):
        with self.assertRaises(PermissionError):
            validate_regulatory_and_trust_compliance(replace(self._checklist_regulatory(), stores_raw_biometrics_on_ledger=True))
        with self.assertRaises(PermissionError):
            validate_regulatory_and_trust_compliance(replace(self._checklist_regulatory(), has_severability_firewall=False))

    def test_09_g1_amendment_lock(self):
        g = GovernanceAndReleaseConfiguration()
        validate_governance_checklist(replace(g, class_b_yes_numerator=4, class_b_yes_denominator=5))  # 80% is stricter
        for bad in (
            dict(class_b_yes_numerator=2, class_b_yes_denominator=3),
            dict(class_b_yes_numerator=74, class_b_yes_denominator=100),
            dict(class_b_yes_denominator=0),
            dict(class_b_threshold_basis="votes_cast"),
            dict(amendment_notice_days=29),
            dict(amendment_voting_window_days=13),
            dict(amendment_text_hash_must_match=False),
        ):
            with self.assertRaises(ChecklistMismatch):
                validate_governance_checklist(replace(g, **bad))

    def test_10_g2_parcel_reallocation_due_process(self):
        g = GovernanceAndReleaseConfiguration()
        for bad in (
            dict(parcel_reallocation_requires_notice=False),
            dict(parcel_reallocation_cure_period_days=0),
            dict(parcel_reallocation_requires_hearing=False),
            dict(parcel_reallocation_requires_appeal=False),
        ):
            with self.assertRaises(ChecklistMismatch):
                validate_governance_checklist(replace(g, **bad))

    def test_11_g3_default_reports_review_outstanding_and_hold(self):
        r = checklist_report(self._checklist_property(), self._checklist_regulatory())
        self.assertEqual(r["checklist_status"], CHECKLIST_MATCH)
        self.assertEqual(r["legal_review"], LEGAL_REVIEW_OUTSTANDING)
        self.assertEqual(r["release_status"], RELEASE_HOLD)
        self.assertEqual(r["note"], NOT_A_LEGAL_OPINION)
        self.assertFalse(GovernanceAndReleaseConfiguration().legal_review_by_licensed_counsel_recorded)
        reviewed = GovernanceAndReleaseConfiguration(legal_review_by_licensed_counsel_recorded=True)
        r2 = checklist_report(self._checklist_property(), self._checklist_regulatory(), reviewed)
        self.assertEqual(r2["release_status"], RELEASE_REVIEW_RECORDED)
        # A recorded review does not rescue a checklist mismatch.
        r3 = checklist_report(replace(self._checklist_property(), has_irc1033_replacement_escrow=False),
                              self._checklist_regulatory(), reviewed)
        self.assertEqual(r3["checklist_status"], CHECKLIST_MISMATCH)
        self.assertEqual(r3["release_status"], RELEASE_HOLD)
        self.assertEqual(len(r3["mismatches"]), 1)

    def test_12_report_never_claims_legal_verification(self):
        r = checklist_report(self._checklist_property(), self._checklist_regulatory(),
                             GovernanceAndReleaseConfiguration(legal_review_by_licensed_counsel_recorded=True))
        text = " ".join(str(v) for v in r.values()).lower()
        for word in ("legally verified", "airtight", "compliant", "certified", "cleared"):
            self.assertNotIn(word, text.replace("not a legal opinion", ""))


if __name__ == "__main__":
    unittest.main(verbosity=2)
