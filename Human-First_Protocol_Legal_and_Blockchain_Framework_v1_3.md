# The Human-First Protocol: Legal & Blockchain Framework for Universal Baselines (v1.3)

> **Status (v1.3, December 14, 2026).** Research release. No lawyer, regulator or court has reviewed it. Legal mechanisms below are design aims for counsel to test, not protections. Software: **Research GO; Production NO-GO.** The Charter v1.3 controls.

**Core Mandate:** Restructure legal and economic rules so every human born enters the world with an equal stake in survival, decoupling survival from private resource ownership and reducing passive capital extraction, through **nonprofit land trusts, conservation easements, closed-loop mutual credit, a wage firewall, and a decentralized ledger**, all inside the law and locked against capture by the **75% Amendment Lock**.

---

## Executive Overview: Reversing the Rules of the Board

| System Pillar | Legacy Capital-First Rule | Human-First Rule (v1.3) | Mechanism (design aim) |
| :--- | :--- | :--- | :--- |
| **Starting Position** | Land and wealth are pre-claimed; newcomers start at zero or in debt | Every member has a protected survival buffer that no one can take without their consent | Survival floor and dividend from a third-party support trust; protected buffer $B_0$ in the ledger |
| **Land & Resources** | Perpetual fee-simple speculative monopoly | Intergenerational commons stewardship; unimproved land value stays in the commons | Nonprofit land trust with charity-to-charity gift-over, recorded conservation easement, 99-year lease resale formula, residents' due process |
| **Money & Clearing** | Debt-issued money compounding passively | Member-issued closed-loop utility credits with $\theta$-scaled issuance and a negative holding return ($-\delta$) | Closed-loop design and a licensed financial partner (not yet chosen); regulatory status open |
| **Labor & Stewardship** | Market survival coercion or unpaid work | Unconditional zero-hour survival floor; volunteering is unpaid and earns no priority; commercial work is paid | Three-lane wage firewall (*Alamo Foundation*) |
| **Governance** | Representatives, parties and simple majorities | One person, one chip; Class A gate for ordinary rules; **the Concord itself opens only to Yes from 75% of all members** | Amendment Lock (Charter Part I, Section 4; Instrument Article VIII) |

---

## Part I: Ledger Architecture and Invariants

### 1. Proof of Personhood and Personal Data (design goal, not built)
- **One living human, one credential:** each member is to hold a non-transferable secret $\sigma_i$ with commitment $C_i = H(\sigma_i)$ and unlinkable nullifiers ($\nu_{i,t}$, $\nu_{i,p}^{\text{gov}}$), with no raw DNA, biometric or personal data on the ledger. **v1.3 status:** simulated only; personhood is a flag that defaults to unverified, and no zero-knowledge proof system exists yet.
- **Protected buffer ($B_0$):** no debit may take an account below $\min(B_i, B_0)$ without the owner's explicit consent, and no involuntary debit or lien ever may. Implemented and tested in the v1.3 ledger.

### 2. Issuance, Demurrage and the Pool
- **Issuance ($u_t$):** scaled by the retirement sink $\theta \in (0, 1]$:
  $$u_t = \theta \cdot \delta \cdot \max\!\left(0, \frac{\kappa P_0 Y_t^{\text{real}}}{N_t} - B_0\right)$$
  The resulting $B^* = B_0 + u_t / (\theta \delta)$ is the level one account tends toward, **not a ceiling on total supply.** Every pool inflow is debited from a named account, every allocation is paid out of the pool and can never exceed it, and rejected epochs change nothing (all implemented and tested in v1.3).
- **Primary residence setting:** verified improvement equity $V_r^{\text{imp}}$ is exempt from demurrage in the model ($\phi_{\text{act}} = 1.0$); the model's participation figures under rate shocks are outputs of its assumptions.

### 3. Governance
- **One chip per member per motion**, no weighting, delegation or payment.
- **Class A (ordinary rules):** participation $\ge 60\%$, judgment ballots $\ge 50\%$ of tapped, Mu certified at $\ge 40\%$ of judgment (or Mu above both Yes and No), Yes $\ge 60\%$ of judgment **and** Yes $\ge 36\%$ of all active members.
- **Class B (any change to the Concord):** Yes from $\ge 75\%$ of **all** active verified members on the roll frozen at publication; 30 days' notice; 14-day vote; frozen text; 60-day shadow run for engine and monetary invariants.
- **Class C (weakening a Founding Axiom):** Yes from every active verified member, plus every Class B step.
- **Entrenchment:** changing any threshold needs the higher of the old and the new rule, never less than Class B.

---

## Part II: Legal Design (L1–L7) and What Counsel Must Answer

1. **L1 — Land stewardship:** charity-to-charity gift-over between two nonprofits, a recorded conservation and affordability easement, and a 99-year lease with a resale formula. *Counsel:* deed drafting; easement modification rules by state.
2. **L2 — Insolvency and dedications:** no insolvency triggers; every estate dedication needs the dedicator's own lawyer and a written review of Medicaid, SSI, creditor, tax and heir effects. No method is described as safe.
3. **L3 — Support trust and homestead:** third-party discretionary support trust for the floor and dividend (protection ends on payout); homestead protection of leaseholds depends on state law and is capped.
4. **L4 — Eminent domain:** easements held with public bodies and a replacement-land escrow. Tribal fee-to-trust is the tribe's and the Secretary of the Interior's decision, and the land then belongs to the United States in trust for the tribe; the Concord supports only a tribe that asks.
5. **L5 — Securities, money transmission and tax:** credits are designed as consumptive and closed-loop, with dollar clearing only through a licensed institution not yet chosen. Securities status, money transmitter licensing, closed-loop status and the tax treatment of the floor, dividend and demurrage are all open. Nothing is "insured", "exempt" or "safe".
6. **L6 — Wages:** zero-hour floor; unpaid volunteers with no priority; paid worker-owner cooperatives for commercial work.
7. **L7 — Public law and severability:** private covenants among members (Tier 1) are kept apart from lawful public reform goals (Tier 2). Severability keeps the rest standing; it does not make any clause enforceable.

Nothing in this Framework may be used publicly, and no land, money, credit or binding vote may be handled, until licensed counsel has reviewed the Instrument (Instrument Article IX).
