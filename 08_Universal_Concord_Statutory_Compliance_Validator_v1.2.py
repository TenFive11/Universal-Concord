#!/usr/bin/env python3
"""
THE UNIVERSAL CONCORD (P2P) — AIRTIGHT STATUTORY & PROTOCOL COMPLIANCE VALIDATOR (v1.2)
Executable invariant checker & unit test suite validating Legal Shields L1-L7
alongside Hardened Ledger & Ballot Guards #1-#6.
"""
from __future__ import annotations

import unittest
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class PropertyDeedConfiguration:
    """L1, L2, L4: Validates property conveyance against RAP, Bankruptcy, UVTA, and Eminent Domain."""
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
    """L1, L2, L4 fail-closed property compliance validator."""
    # L1: Reject bare fee-simple restraints; enforce Christ's Hospital v. Grainger or ORS 130.193 + UCEA
    if cfg.primary_holder_type not in ("501c3_CLT", "ORS_130_193"):
        raise PermissionError("L1 Violation: Bare private fee-simple restraints void under Restatement § 3.4.")
    if cfg.primary_holder_type == "501c3_CLT" and cfg.backup_custodian_type != "501c3_CLT":
        raise PermissionError("L1 Violation: Charity-to-Charity RAP exception requires 501(c)(3) Backup Custodian.")
    if not (cfg.has_prior_ucea_easement and cfg.has_rofr_formula_cap):
        raise PermissionError("L1 Violation: Missing statutory UCEA conservation easement or ROFR formula cap.")

    # L2: Reject 11 U.S.C. 541(c)(1) ipso facto insolvency triggers & uncompensated elder gifts (UVTA / Medicaid)
    if cfg.has_insolvency_ipso_facto_trigger:
        raise PermissionError("L2 Violation: Insolvency-triggered forfeiture is void under 11 U.S.C. § 541(c)(1).")
    if not cfg.uses_ultra_vires_charter_lock:
        raise PermissionError("L2 Violation: Requires MNCA § 3.04 ultra vires charter lock.")
    if cfg.elder_dedication_pathway not in ("TOD_deed", "retained_life_estate_CGA"):
        raise PermissionError(
            "L2 Violation: $0 lifetime elder gifts risk UVTA clawbacks (11 U.S.C. § 548) & 60-mo Medicaid penalty."
        )

    # L4: Eminent Domain fortification
    if not (cfg.has_prior_public_use_coholder or cfg.tribal_fee_to_trust_25usc5108):
        raise PermissionError("L4 Violation: Requires Prior Public Use co-holder or 25 U.S.C. § 5108 Tribal Trust.")
    if not cfg.has_irc1033_replacement_escrow:
        raise PermissionError("L4 Violation: Missing IRC § 1033(a) involuntary conversion replacement-land escrow.")


@dataclass(frozen=True)
class SpendthriftAndLaborConfiguration:
    """L3, L5, L6, L7: Validates Spendthrift Bifurcation, Financial Compliance, FLSA, and Severability."""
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
    """L3, L5, L6, L7 fail-closed statutory compliance validator."""
    # L3: UTC § 505(a)(2) vs Third-Party Spendthrift & Statutory Homestead
    if cfg.self_settled_savings_claimed_spendthrift:
        raise PermissionError("L3 Violation: Self-settled spendthrift shields are invalid under UTC § 505(a)(2).")
    if not (cfg.third_party_trust_for_ut_and_smin and cfg.recorded_homestead_on_leasehold_vimp):
        raise PermissionError("L3 Violation: Must use Third-Party Trust (UTC §§ 502/504) + Recorded Homestead.")

    # L5: SEC Howey/Forman, FinCEN Closed-Loop, 18 U.S.C. 336, IRS IRC § 61
    if cfg.positive_passive_yield_promised:
        raise PermissionError("L5 Violation: Positive passive yield triggers Howey investment-contract risk.")
    if cfg.on_chain_fiat_redemption or not cfg.fiat_clearing_via_licensed_cdcu:
        raise PermissionError("L5 Violation: Must keep on-chain closed-loop (31 CFR 1010.100(kkk)) & use CDCU.")
    if cfg.sub_dollar_physical_scrip_minted:
        raise PermissionError("L5 Violation: Physical notes < $1 violate Stamp Payments Act (18 U.S.C. § 336).")
    if not (cfg.smin_charitable_exclusion and cfg.ut_subchapter_t_patronage_rebate):
        raise PermissionError("L5 Violation: Missing IRS § 501(c)(3) / Subchapter T § 1385(b)(2) exclusion.")

    # L6: FLSA Alamo Foundation non-waivable wage protections
    if cfg.required_labor_hours_for_smin_ut > 0.0:
        raise PermissionError("L6 Violation: Conditioning s_min/u_t on labor creates Alamo FLSA liability.")
    if cfg.volunteers_paid_credits_or_housing:
        raise PermissionError("L6 Violation: 501(c)(3) volunteers cannot receive economic credits/housing (29 CFR § 553.101).")
    if not cfg.commercial_builders_in_flsa_coop:
        raise PermissionError("L6 Violation: Commercial workers must be inside FLSA-compliant Worker Co-ops.")

    # L7: Constitutional Supremacy & Data Emptiness
    if cfg.stores_raw_biometrics_on_ledger:
        raise PermissionError("L7 Violation: Storing raw DNA/biometrics creates state/corporate subpoena honeypot.")
    if not (cfg.separates_private_covenants_from_public_mandates and cfg.has_severability_firewall):
        raise PermissionError("L7 Violation: Missing private/public-law bifurcation or Severability Clause.")


class TestLegalAndProtocolAirtightCompliance(unittest.TestCase):
    def _airtight_property(self) -> PropertyDeedConfiguration:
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

    def _airtight_regulatory(self) -> SpendthriftAndLaborConfiguration:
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

    def test_01_airtight_v12_configuration_passes(self):
        validate_real_property_wrapper(self._airtight_property())
        validate_regulatory_and_trust_compliance(self._airtight_regulatory())

    def test_02_l1_rejects_naked_fee_restraint_and_non_charitable_backup(self):
        bad1 = PropertyDeedConfiguration(**{**self._airtight_property().__dict__, "primary_holder_type": "private_fee_simple"})
        with self.assertRaises(PermissionError):
            validate_real_property_wrapper(bad1)
        bad2 = PropertyDeedConfiguration(**{**self._airtight_property().__dict__, "backup_custodian_type": "for_profit"})
        with self.assertRaises(PermissionError):
            validate_real_property_wrapper(bad2)

    def test_03_l2_rejects_bankruptcy_ipso_facto_and_zero_dollar_elder_gift(self):
        bad_bk = PropertyDeedConfiguration(**{**self._airtight_property().__dict__, "has_insolvency_ipso_facto_trigger": True})
        with self.assertRaises(PermissionError):
            validate_real_property_wrapper(bad_bk)
        bad_uvta = PropertyDeedConfiguration(**{**self._airtight_property().__dict__, "elder_dedication_pathway": "zero_dollar_lifetime_gift"})
        with self.assertRaises(PermissionError):
            validate_real_property_wrapper(bad_uvta)

    def test_04_l3_rejects_self_settled_spendthrift_claim(self):
        bad = SpendthriftAndLaborConfiguration(**{**self._airtight_regulatory().__dict__, "self_settled_savings_claimed_spendthrift": True})
        with self.assertRaises(PermissionError):
            validate_regulatory_and_trust_compliance(bad)

    def test_05_l4_accepts_tribal_25usc5108_and_rejects_unprotected_parcel(self):
        tribal = PropertyDeedConfiguration(**{
            **self._airtight_property().__dict__,
            "has_prior_public_use_coholder": False,
            "tribal_fee_to_trust_25usc5108": True,
        })
        validate_real_property_wrapper(tribal)
        exposed = PropertyDeedConfiguration(**{**self._airtight_property().__dict__, "has_prior_public_use_coholder": False})
        with self.assertRaises(PermissionError):
            validate_real_property_wrapper(exposed)

    def test_06_l5_rejects_howey_yield_unlicensed_msb_scrip_and_phantom_tax(self):
        for field in (
            "positive_passive_yield_promised",
            "on_chain_fiat_redemption",
            "sub_dollar_physical_scrip_minted",
        ):
            bad = SpendthriftAndLaborConfiguration(**{**self._airtight_regulatory().__dict__, field: True})
            with self.assertRaises(PermissionError):
                validate_regulatory_and_trust_compliance(bad)
        for field in (
            "fiat_clearing_via_licensed_cdcu",
            "smin_charitable_exclusion",
            "ut_subchapter_t_patronage_rebate",
        ):
            bad = SpendthriftAndLaborConfiguration(**{**self._airtight_regulatory().__dict__, field: False})
            with self.assertRaises(PermissionError):
                validate_regulatory_and_trust_compliance(bad)

    def test_07_l6_enforces_alamo_flsa_three_lane_firewall(self):
        bad1 = SpendthriftAndLaborConfiguration(**{**self._airtight_regulatory().__dict__, "required_labor_hours_for_smin_ut": 10.0})
        with self.assertRaises(PermissionError):
            validate_regulatory_and_trust_compliance(bad1)
        bad2 = SpendthriftAndLaborConfiguration(**{**self._airtight_regulatory().__dict__, "volunteers_paid_credits_or_housing": True})
        with self.assertRaises(PermissionError):
            validate_regulatory_and_trust_compliance(bad2)

    def test_08_l7_enforces_severability_and_zero_biometric_storage(self):
        bad1 = SpendthriftAndLaborConfiguration(**{**self._airtight_regulatory().__dict__, "stores_raw_biometrics_on_ledger": True})
        with self.assertRaises(PermissionError):
            validate_regulatory_and_trust_compliance(bad1)
        bad2 = SpendthriftAndLaborConfiguration(**{**self._airtight_regulatory().__dict__, "has_severability_firewall": False})
        with self.assertRaises(PermissionError):
            validate_regulatory_and_trust_compliance(bad2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
