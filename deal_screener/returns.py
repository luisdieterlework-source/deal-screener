"""Deterministic return calculator for the triage (see docs/METHODIK.md).

The language model only extracts the inputs from the document. All arithmetic happens here, so the
same inputs always give the same result and every step can be checked by hand.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

HOLD_YEARS = 5
INTEREST_RATE = 0.07       # on acquisition debt
TAX_RATE = 0.25            # flat, on cash profit after interest
DEFAULT_CAPEX_SHARE = 0.15  # of EBITDA, if the document gives no capex
MAX_DEBT_SHARE_OF_EV = 0.65
GROWTH_CAP = (-0.15, 0.15)  # base-case growth is clipped to this range
DEFAULT_MAX_EXIT_MULTIPLE = 8.0  # exit at the entry multiple, but never above this (x EBITDA)
TRANSACTION_COSTS = 0.04         # of the price: due diligence, advisers, notary, taxes (share purchases only)
CREDIT_LEVERAGE = 3.5            # x EBITDA, for the return figure "with credit"
PRICE_SEARCH = (1.0, 30.0)       # range for the price limit search (x EBITDA or x ARR)
# Software with subscriptions is priced on recurring revenue (ARR), not on EBITDA (sources: docs/METHODIK.md).
MAX_EXIT_ARR_MULTIPLE = 4.5      # median EV/revenue of private SaaS acquisitions 2015-2025
ARR_GROWTH_KEPT = 0.75           # share of last year's growth rate that is kept each year
ARR_GROWTH_CAP = (-0.15, 0.50)
SAAS_KPIS = {"nrr": "NRR", "grr": "GRR", "gross_margin": "Bruttomarge", "cac_payback_months": "CAC-Payback"}


class DebtLikeItem(BaseModel):
    """An obligation the buyer takes over that the stated net debt leaves out (pensions, shareholder loans)."""

    name: str
    amount: float = Field(ge=0)


class DealInputs(BaseModel):
    """Inputs the model reads from the document. Money in millions, in the document's currency."""

    applicable: bool = True
    reason: str = ""                        # why not applicable (fund, startup, real estate, missing data)
    structure: Literal["Anteilskauf", "Kapitalerhöhung"] = "Anteilskauf"
    currency: str = "EUR"
    enterprise_value: float | None = None   # at entry, before the transaction
    ebitda: float | None = None             # basis for the entry multiple, after known missing costs
    ebitda_history: list[float] = Field(default_factory=list)  # reported, oldest first
    ebitda_plan: list[float] = Field(default_factory=list)     # plan years after the history
    net_debt: float = 0.0                   # negative = net cash
    stake: float | None = None              # share bought, 0-1 (Anteilskauf)
    new_money: float = 0.0                  # capital increase (Kapitalerhöhung)
    capex: float | None = None              # per year
    debt_like: list[DebtLikeItem] = Field(default_factory=list)  # not in net_debt; added to price and debt
    lease_obligations: float = 0.0          # fixed rents outside net debt
    ebitda_before_rent: bool | None = None  # True only if the document says so (IFRS 16); None = not stated
    arr: float | None = None                # software with subscriptions only: annual recurring revenue
    arr_growth: float | None = None         # last year, 0.24 = 24 %
    nrr: float | None = None                # net revenue retention, 1.03 = 103 %
    grr: float | None = None                # gross revenue retention, 0.96 = 96 % (4 % gross churn)
    gross_margin: float | None = None       # 0-1
    cac_payback_months: float | None = None

    @field_validator("net_debt", "new_money", "lease_obligations", mode="before")
    @classmethod
    def _none_is_zero(cls, v: object) -> object:
        # The model writes null for "not in the document"; for these fields that means 0.
        return 0.0 if v is None else v

    @field_validator("ebitda_history", "ebitda_plan", "debt_like", mode="before")
    @classmethod
    def _none_is_empty(cls, v: object) -> object:
        return [] if v is None else v


class ReturnCase(BaseModel):
    growth: float
    moic: float
    irr: float | None


class ReturnResult(BaseModel):
    applicable: bool
    reason: str = ""
    currency: str = "EUR"
    basis: Literal["EBITDA", "ARR"] = "EBITDA"   # what the multiples refer to
    saas_kpis: str = ""                          # recurring-revenue metrics, stated and missing
    leverage: float = 0.0
    entry_multiple: float | None = None      # including debt-like items
    asked_multiple: float | None = None      # as stated in the document
    debt_like: str = ""                      # what was added to the price, e.g. "Pensionen 14,2 Mio."
    rent_note: str = ""                      # what fixed rents would mean if EBITDA is before rent
    no_growth_irr: float | None = None       # same deal, EBITDA (or ARR) stays flat; same debt as the yardstick
    exit_multiple: float | None = None
    equity_ticket: float | None = None
    stake: float | None = None
    debt_at_entry: float | None = None
    base: ReturnCase | None = None
    plan: ReturnCase | None = None
    cash_yield: float | None = None   # year-1 free cash flow / equity value (100 %)
    target_irr: float | None = None
    no_credit_irr: float | None = None    # base case without acquisition debt
    credit_irr: float | None = None       # base case with acquisition debt (majority deals only)
    credit_leverage: float | None = None  # x EBITDA used for credit_irr
    max_entry_multiple: float | None = None  # highest entry multiple that still reaches target_irr (base case)

    def summary(self) -> str:
        """German one-liner for the prompt, the table and the Excel export."""
        if not self.applicable:
            return f"nicht berechnet ({self.reason})" if self.reason else "nicht berechnet"
        c = "Mio. €" if self.currency.upper() in ("EUR", "€") else f"Mio. {self.currency}"
        parts = [f"Ticket {_de(self.equity_ticket)} {c} für {_pct(self.stake)}",
                 f"Einstieg {_de(self.entry_multiple)}x {self.basis}{self._price_parts()}",
                 f"Exit {_de(self.exit_multiple)}x"
                 + (" (gedeckelt)" if (self.exit_multiple or 0) < (self.entry_multiple or 0) - 1e-9 else ""),
                 f"Fremdkapital {_de(self.leverage)}x EBITDA" if self.leverage else "ohne Akquisitionsfinanzierung"]
        if self.base:
            parts.append(f"Basisfall ({_pct(self.base.growth)} Wachstum {'im ersten Jahr, danach abnehmend' if self.basis == 'ARR' else 'p. a.'}): {_de(self.base.moic)}x, "
                         f"IRR {_pct(self.base.irr)}")
        if self.no_growth_irr is not None:
            parts.append(f"ohne Wachstum: IRR {_pct(self.no_growth_irr)}")
        if self.plan:
            parts.append(f"Planfall ({_pct(self.plan.growth)} p. a.): {_de(self.plan.moic)}x, IRR {_pct(self.plan.irr)}")
        if self.cash_yield is not None:
            parts.append(f"freier Cashflow Jahr 1: {_pct(self.cash_yield)} des Eigenkapitals")
        if self.target_irr is not None:
            parts.append(self.price_limit_text())
        if self.leverage and self.no_credit_irr is not None:
            parts.append(f"ohne Kredit: IRR {_pct(self.no_credit_irr)}")
        elif self.credit_irr is not None:
            parts.append(f"mit Kredit ({_de(self.credit_leverage)}x EBITDA): IRR {_pct(self.credit_irr)}")
        if self.rent_note:
            parts.append(self.rent_note)
        if self.saas_kpis:
            parts.append(self.saas_kpis)
        return "; ".join(parts)

    def _price_parts(self) -> str:
        return f" ({_de(self.asked_multiple)}x laut Dokument plus {self.debt_like})" if self.debt_like else ""

    def plain_text(self) -> str:
        """The return check in plain language, for readers without a finance model in their head."""
        if not self.applicable or self.base is None:
            return ""
        plain = self.no_credit_irr if self.leverage else self.base.irr
        irr = f"Rund {_pct(plain)} pro Jahr" if plain is not None else "Kein Gewinn"
        text = f"{irr} ohne Kredit" + (f", {_pct(self.credit_irr)} mit Kredit." if self.credit_irr is not None else ".")
        if self.no_growth_irr is not None:
            text += f" Ohne Wachstum: {_pct(self.no_growth_irr)}{' mit Kredit' if self.leverage else ''}."
        text += f" Verlangt: {_de(self.entry_multiple)}-faches {self.basis}{self._price_parts()}."
        if self.target_irr is None:
            return text
        m, goal = self.max_entry_multiple, _pct(self.target_irr)
        if m is None:
            return text + f" {goal} pro Jahr sind zu keinem sinnvollen Preis erreichbar."
        limit = f"über dem {_de(PRICE_SEARCH[1])}-fachen" if m >= PRICE_SEARCH[1] else f"beim {_de(m)}-fachen"
        return text + f" Preisgrenze für {goal}{' mit Kredit' if self.leverage else ''}: {limit}. {self.price_verdict()}." + (f" {self.rent_note}." if self.rent_note else "") + (f" {self.saas_kpis}." if self.saas_kpis else "")

    def price_verdict(self) -> str:
        """Asking price against the limit; differences that vanish in rounding count as 'at the limit'."""
        asked, limit = self.entry_multiple or 0, self.max_entry_multiple or 0
        if _de(asked) == _de(limit):
            return "Preis genau an der Grenze"
        return "Preis passt" if asked < limit else "Preis zu hoch"

    def price_limit_text(self) -> str:
        goal = f"Preisgrenze für {_pct(self.target_irr)} IRR"
        asked = f"verlangt {_de(self.entry_multiple)}x"
        m = self.max_entry_multiple
        if m is None:
            return f"{goal}: auch zu {_de(PRICE_SEARCH[0])}x nicht erreichbar ({asked})"
        if m >= PRICE_SEARCH[1]:
            return f"{goal}: über {_de(PRICE_SEARCH[1])}x ({asked})"
        return f"{goal}: bis {_de(m)}x, {asked}, {self.price_verdict()}"


def _de(x: float | None, digits: int = 1) -> str:
    return "–" if x is None else f"{x:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _pct(x: float | None) -> str:
    return "–" if x is None else f"{x * 100:.0f} %"


def cagr(series: list[float]) -> float | None:
    """Compound annual growth from the first to the last value; None if not computable."""
    if len(series) < 2 or series[0] <= 0 or series[-1] <= 0:
        return None
    return (series[-1] / series[0]) ** (1 / (len(series) - 1)) - 1


def _simulate(ebitda: float, growth: float, debt: float, capex: float, exit_value: float,
              stake: float, ticket: float, years: int = HOLD_YEARS, growth_kept: float = 1.0) -> tuple[ReturnCase, float]:
    """Grow the business, pay down debt from free cash flow, exit at `exit_value` (today's size) grown alike."""
    first_fcf = None
    e, g = ebitda, growth
    for _ in range(years):
        e *= 1 + g
        g *= growth_kept
        capex_t = capex * e / ebitda
        interest = INTEREST_RATE * max(debt, 0.0)
        pre_tax = e - capex_t - interest
        fcf = pre_tax - TAX_RATE * max(pre_tax, 0.0)
        first_fcf = fcf if first_fcf is None else first_fcf
        debt -= fcf                       # negative debt = cash pile
    exit_equity = exit_value * e / ebitda - debt
    moic = stake * exit_equity / ticket
    irr = moic ** (1 / years) - 1 if moic > 0 else None
    return ReturnCase(growth=growth, moic=moic, irr=irr), first_fcf or 0.0


def saas_kpis(inputs: DealInputs) -> str:
    """Rule of 40 (computed), the stated recurring-revenue metrics and the names of the missing ones."""
    margin = inputs.ebitda / inputs.arr
    parts = [f"Rule of 40: {_pct(inputs.arr_growth + margin)} ({_pct(inputs.arr_growth)} ARR-Wachstum + "
             f"{_pct(margin)} EBITDA auf ARR)"]
    for key, label in SAAS_KPIS.items():
        value = getattr(inputs, key)
        if value is not None:
            parts.append(f"{label} {value:.0f} Monate" if key == "cac_payback_months" else f"{label} {_pct(value)}")
    missing = [label for key, label in SAAS_KPIS.items() if getattr(inputs, key) is None]
    return ", ".join(parts) + (f"; nicht genannt: {', '.join(missing)}" if missing else "")


def compute_returns(inputs: DealInputs, leverage: float,
                    max_exit_multiple: float = DEFAULT_MAX_EXIT_MULTIPLE,
                    target_irr: float | None = None) -> ReturnResult:
    """Ticket, entry multiple and 5-year return for a base case (history) and a plan case.

    `leverage` is acquisition debt in x EBITDA; it is used only when a majority is bought.
    The exit happens at the entry multiple, capped at `max_exit_multiple`, so an expensive entry
    does not turn into an equally expensive exit.
    With `target_irr`, it also searches the highest entry multiple at which the base case still
    reaches that IRR (same growth and debt rules), to compare with the asking price. Paying more never
    raises the exit: it stays at the asked multiple at most.
    Debt-like items the document leaves out of net debt are added to price and debt first.
    """
    extra = list(inputs.debt_like)
    if inputs.lease_obligations and inputs.ebitda_before_rent:
        extra.append(DebtLikeItem(name="Mieten", amount=inputs.lease_obligations))
    fixed = sum(i.amount for i in extra)
    if fixed and inputs.enterprise_value:
        full = inputs.model_copy(update={"enterprise_value": inputs.enterprise_value + fixed,
                                         "net_debt": inputs.net_debt + fixed})
    else:
        full, fixed = inputs, 0.0
    result = _compute(full, leverage, max_exit_multiple, target_irr, fixed)
    if not result.applicable:
        return result
    unit = "Mio."
    result.asked_multiple = result.entry_multiple * inputs.enterprise_value / full.enterprise_value
    result.debt_like = ", ".join(f"{i.name} {_de(i.amount)} {unit}" for i in extra if i.amount) if fixed else ""
    if inputs.lease_obligations and inputs.ebitda_before_rent is None and result.basis == "EBITDA":
        with_rent = (full.enterprise_value + inputs.lease_obligations) / inputs.ebitda
        result.rent_note = (f"Feste Mieten {_de(inputs.lease_obligations)} {unit} nicht eingerechnet; nur falls das EBITDA vor Miete "
                            f"gerechnet ist (IFRS 16), wären es {_de(with_rent)}x")
    return result


def _compute(inputs: DealInputs, leverage: float, max_exit_multiple: float, target_irr: float | None,
             fixed_debt: float, max_exit_arr: float = MAX_EXIT_ARR_MULTIPLE) -> ReturnResult:
    """The model itself. `fixed_debt` is the part of the debt that acquisition credit cannot replace."""
    base = dict(currency=inputs.currency)
    if not inputs.applicable:
        return ReturnResult(applicable=False, reason=inputs.reason, **base)
    ev, ebitda = inputs.enterprise_value, inputs.ebitda
    if not ev or not ebitda or ebitda <= 0 or ev <= 0:
        return ReturnResult(applicable=False, reason="Unternehmenswert oder EBITDA fehlt", **base)
    saas = bool(inputs.arr and inputs.arr > 0 and inputs.arr_growth is not None)
    size = inputs.arr if saas else ebitda
    multiple = ev / size
    exit_multiple = min(multiple, max_exit_arr if saas else max_exit_multiple)
    if saas:
        base |= dict(basis="ARR", saas_kpis=saas_kpis(inputs))
    capex = inputs.capex if inputs.capex is not None else DEFAULT_CAPEX_SHARE * ebitda

    if inputs.structure == "Kapitalerhöhung":
        if inputs.new_money <= 0:
            return ReturnResult(applicable=False, reason="Betrag der Kapitalerhöhung fehlt", **base)
        pre_equity = ev - inputs.net_debt
        stake = inputs.new_money / (pre_equity + inputs.new_money)
        ticket, debt, used_leverage = inputs.new_money, inputs.net_debt - inputs.new_money, 0.0
        equity_100 = pre_equity + inputs.new_money
    else:
        stake = inputs.stake if inputs.stake else 1.0
        if stake > 0.5 and leverage > 0:
            credit = max(min(leverage * ebitda, MAX_DEBT_SHARE_OF_EV * ev - fixed_debt), 0.0)
            debt = credit + fixed_debt                                 # bank debt is refinanced, pensions stay
            used_leverage = credit / ebitda
        else:
            debt, used_leverage = inputs.net_debt, 0.0
        equity_100 = ev - debt
        ticket = (equity_100 + TRANSACTION_COSTS * ev) * stake if equity_100 > 0 else 0.0
    if ticket <= 0:
        return ReturnResult(applicable=False, reason="kein positives Eigenkapital", **base)

    hist = cagr(inputs.ebitda_history)
    plan_growth = cagr([inputs.ebitda_history[-1], *inputs.ebitda_plan]) if inputs.ebitda_plan and inputs.ebitda_history else None
    # Base case is the more cautious of history and plan (history may contain acquisitions).
    candidates = [g for g in (hist, plan_growth) if g is not None]
    base_growth = min(max(min(candidates) if candidates else 0.0, GROWTH_CAP[0]), GROWTH_CAP[1])
    if saas:
        base_growth = min(max(inputs.arr_growth, ARR_GROWTH_CAP[0]), ARR_GROWTH_CAP[1]) * ARR_GROWTH_KEPT
        plan_growth = None                   # EBITDA plans say little about the value of recurring revenue
    base_case, fcf1 = _simulate(ebitda, base_growth, debt, capex, exit_multiple * size, stake, ticket,
                                growth_kept=ARR_GROWTH_KEPT if saas else 1.0)
    plan_case = None
    if plan_growth is not None:
        plan_case, _ = _simulate(ebitda, plan_growth, debt, capex, exit_multiple * size, stake, ticket)
    flat = None
    if base_growth > 0:
        flat, _ = _simulate(ebitda, 0.0, debt, capex, exit_multiple * size, stake, ticket)
    price_limit = None
    if target_irr is not None:
        price_limit = _price_limit(inputs, leverage, exit_multiple, target_irr, fixed_debt, size)
    return ReturnResult(applicable=True, leverage=used_leverage, target_irr=target_irr,
                        max_entry_multiple=price_limit, entry_multiple=multiple, exit_multiple=exit_multiple,
                        equity_ticket=ticket, no_growth_irr=flat.irr if flat else None,
                        stake=stake, debt_at_entry=debt, base=base_case, plan=plan_case,
                        cash_yield=fcf1 / equity_100 if equity_100 > 0 else None, **base)


def assess_returns(inputs: DealInputs, leverage: float, target_irr: float) -> ReturnResult:
    """Price limit from the role's point of view, plus the base-case IRR without and with credit.

    Credit is shown for majority deals only. `leverage` 0 means: price limit without credit.
    """
    result = compute_returns(inputs, leverage, target_irr=target_irr)
    if not result.applicable:
        return result
    plain = compute_returns(inputs, 0.0)
    result.no_credit_irr = plain.base.irr if plain.base else None
    if inputs.structure == "Anteilskauf" and (inputs.stake or 1.0) > 0.5:
        credit = compute_returns(inputs, CREDIT_LEVERAGE)
        if credit.applicable and credit.base:
            result.credit_irr, result.credit_leverage = credit.base.irr, credit.leverage
    return result


def _price_limit(inputs: DealInputs, leverage: float, exit_cap: float, target_irr: float, fixed_debt: float,
                 size: float) -> float | None:
    """Highest entry multiple whose base-case IRR still reaches `target_irr`; None if even the floor fails.

    Bisection on the entry multiple: a higher price means a lower IRR (same EBITDA and growth).
    The exit is at most `exit_cap`, the exit multiple at the asking price: a buyer who pays more does not sell for more.
    """
    def irr_at(m: float) -> float | None:
        r = _compute(inputs.model_copy(update={"enterprise_value": m * size}), leverage, exit_cap, None, fixed_debt, exit_cap)
        if not (r.applicable and r.base):
            return None                      # e.g. net debt above the price: no equity to buy
        return r.base.irr if r.base.irr is not None else -1.0

    lo, hi = PRICE_SEARCH
    # Start at the lowest price that leaves positive equity (net debt can exceed 1x EBITDA).
    while lo < hi and irr_at(lo) is None:
        lo += 0.5
    first = irr_at(lo)
    if first is None or first < target_irr:
        return None
    if (irr_at(hi) or -1.0) >= target_irr:
        return hi
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if (irr_at(mid) or -1.0) >= target_irr else (lo, mid)
    return lo
