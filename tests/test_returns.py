"""Return calculator: hand-checkable cases."""

import pytest

from deal_screener.returns import DealInputs, assess_returns, cagr, compute_returns


def test_cagr():
    assert cagr([100, 121]) == pytest.approx(0.21)
    assert cagr([100, 110, 121]) == pytest.approx(0.10)
    assert cagr([5]) is None and cagr([0, 5]) is None


def test_no_growth_no_debt_returns_only_cash():
    # EV 70 = equity, EBITDA 10, capex 0: FCF 7.5 p.a. (25 % tax), 5 years -> 37.5 cash. Purchase costs 4 % = 2.8.
    r = compute_returns(DealInputs(enterprise_value=70, ebitda=10, ebitda_history=[10, 10], capex=0, stake=1), 0)
    assert r.equity_ticket == pytest.approx(72.8) and r.entry_multiple == 7 and r.leverage == 0
    assert r.base.moic == pytest.approx(107.5 / 72.8) and r.cash_yield == pytest.approx(7.5 / 70)


def test_buyout_leverage_only_for_majority():
    inputs = dict(enterprise_value=60, ebitda=10, ebitda_history=[10, 10], capex=0)
    major = compute_returns(DealInputs(stake=0.7, **inputs), leverage=3.5)
    minor = compute_returns(DealInputs(stake=0.3, **inputs), leverage=3.5)
    assert major.leverage == 3.5 and major.equity_ticket == pytest.approx((60 - 35 + 2.4) * 0.7)
    assert minor.leverage == 0 and minor.equity_ticket == pytest.approx((60 + 2.4) * 0.3)
    assert major.base.moic > minor.base.moic


def test_base_case_takes_the_more_cautious_growth():
    r = compute_returns(DealInputs(enterprise_value=50, ebitda=5, ebitda_history=[2.5, 5.0],
                                   ebitda_plan=[5.25, 5.5], stake=1), 0)
    assert r.base.growth == pytest.approx(cagr([5.0, 5.25, 5.5]))
    assert r.base.growth < 0.1


def test_capital_increase_stake_and_ticket():
    r = compute_returns(DealInputs(structure="Kapitalerhöhung", enterprise_value=23.5, ebitda=3.4,
                                   ebitda_history=[3.0, 3.4], net_debt=-0.5, new_money=8), 0)
    assert r.equity_ticket == 8 and r.stake == pytest.approx(0.25)


def test_not_applicable_cases_explain_why():
    assert "fehlt" in compute_returns(DealInputs(enterprise_value=10), 0).summary()
    fund = compute_returns(DealInputs(applicable=False, reason="Fondsbeteiligung"), 0)
    assert fund.summary() == "nicht berechnet (Fondsbeteiligung)"


def test_summary_is_german_and_complete():
    r = compute_returns(DealInputs(enterprise_value=74.8, ebitda=9.7, ebitda_history=[10.2, 10.9, 11.5],
                                   stake=1, capex=1.2), 3.5)
    text = r.summary()
    assert "Ticket 43,8 Mio. €" in text and "7,7x" in text and "IRR" in text


def test_inputs_accept_null_for_optional_amounts():
    inputs = DealInputs.model_validate({
        "enterprise_value": 44.5, "ebitda": 7.1, "ebitda_history": None, "ebitda_plan": [7.4],
        "net_debt": None, "stake": 0.7, "new_money": None, "capex": None,
    })
    assert inputs.net_debt == 0.0 and inputs.new_money == 0.0 and inputs.ebitda_history == []


def test_exit_multiple_is_capped():
    inputs = dict(enterprise_value=180, ebitda=10, ebitda_history=[10, 10], capex=0, stake=1)
    capped = compute_returns(DealInputs(**inputs), 0)
    assert capped.entry_multiple == pytest.approx(18) and capped.exit_multiple == pytest.approx(8)
    assert capped.base.moic < 1          # 18x in, 8x out: money is lost
    assert "gedeckelt" in capped.summary()
    cheap = compute_returns(DealInputs(enterprise_value=70, ebitda=10, ebitda_history=[10, 10], capex=0, stake=1), 0)
    assert cheap.exit_multiple == pytest.approx(7) and "gedeckelt" not in cheap.summary()


def test_price_limit_reaches_target_exactly():
    inputs = DealInputs(enterprise_value=49, ebitda=2.6, ebitda_history=[1.9, 2.3, 2.6], stake=0.35)
    r = compute_returns(inputs, 0, target_irr=0.12)
    assert r.entry_multiple > r.max_entry_multiple          # asking price above the limit
    at_limit = compute_returns(inputs.model_copy(update={"enterprise_value": r.max_entry_multiple * 2.6}), 0)
    assert at_limit.base.irr == pytest.approx(0.12, abs=1e-4)
    assert "Preis zu hoch" in r.summary()


def test_price_limit_fits_and_unreachable():
    ok = compute_returns(DealInputs(enterprise_value=50, ebitda=10, ebitda_history=[10, 12], capex=0, stake=1),
                         0, target_irr=0.12)
    assert ok.max_entry_multiple > 5 and "Preis passt" in ok.summary()
    shrinking = DealInputs(enterprise_value=50, ebitda=10, ebitda_history=[10, 6], capex=10, stake=1)
    none = compute_returns(shrinking, 0, target_irr=0.12)
    assert none.max_entry_multiple is None and "nicht erreichbar" in none.summary()


def test_no_target_no_price_limit():
    r = compute_returns(DealInputs(enterprise_value=50, ebitda=10, ebitda_history=[10, 10], stake=1), 0)
    assert r.max_entry_multiple is None and "Preisgrenze" not in r.summary()


def test_price_limit_with_net_debt_above_one_turn():
    # Net debt 2x EBITDA: a 1x price leaves no equity, the search must start higher.
    r = compute_returns(DealInputs(enterprise_value=90, ebitda=10, ebitda_history=[10, 11], net_debt=20, capex=0,
                                   stake=1), 0, target_irr=0.12)
    assert r.max_entry_multiple is not None and r.max_entry_multiple > 2


def test_plain_text_reads_like_a_sentence():
    r = compute_returns(DealInputs(enterprise_value=49, ebitda=2.6, ebitda_history=[1.9, 2.3, 2.6], stake=0.35),
                        0, target_irr=0.12)
    text = r.plain_text()
    assert text.startswith("Rund ") and "Verlangt: 18,8-faches EBITDA." in text
    assert "Preisgrenze für 12 %" in text and text.endswith("Preis zu hoch.")


def test_assess_returns_adds_credit_only_for_majorities():
    from deal_screener.returns import DealInputs, assess_returns

    base = dict(enterprise_value=45, ebitda=7, ebitda_history=[6, 6.5, 7])
    majority = assess_returns(DealInputs(stake=0.7, **base), 0.0, 0.12)
    assert majority.leverage == 0 and majority.target_irr == 0.12
    assert majority.credit_irr > majority.base.irr and "mit Kredit" in majority.plain_text()
    minority = assess_returns(DealInputs(stake=0.3, **base), 0.0, 0.12)
    assert minority.credit_irr is None and "mit Kredit" not in minority.plain_text()


def test_price_at_the_limit_is_not_called_too_high():
    from deal_screener.returns import ReturnCase, ReturnResult

    r = ReturnResult(applicable=True, entry_multiple=9.0, max_entry_multiple=8.98, target_irr=0.12,
                     base=ReturnCase(growth=0.05, moic=1.75, irr=0.119))
    assert "genau an der Grenze" in r.plain_text() and "genau an der Grenze" in r.summary()


def test_roles_share_both_returns_but_not_the_yardstick():
    from deal_screener.returns import DealInputs, assess_returns
    from deal_screener.roles import FAMILY_OFFICE, PRIVATE_EQUITY

    deal = DealInputs(enterprise_value=45, ebitda=7, ebitda_history=[6, 6.5, 7], stake=0.7)
    fo, pe = (assess_returns(deal, r.leverage, r.target_irr) for r in (FAMILY_OFFICE, PRIVATE_EQUITY))
    assert fo.no_credit_irr == pe.no_credit_irr and fo.credit_irr == pe.credit_irr
    assert fo.base.irr == fo.no_credit_irr and pe.base.irr == pe.credit_irr
    assert "Preisgrenze für 12 %:" in fo.plain_text() and "Preisgrenze für 20 % mit Kredit:" in pe.plain_text()


def test_software_is_priced_on_recurring_revenue():
    saas = DealInputs(enterprise_value=48, ebitda=1.1, arr=6, arr_growth=0.24, grr=0.96, stake=1.0)
    r = assess_returns(saas, 0.0, 0.12)
    assert r.basis == "ARR" and r.entry_multiple == pytest.approx(8.0) and r.exit_multiple == 4.5
    assert r.base.growth == pytest.approx(0.18)                  # 75 % of last year's growth, then fading
    assert 4.5 < r.max_entry_multiple < 5.1 and r.price_verdict() == "Preis zu hoch"
    at_limit = assess_returns(saas.model_copy(update={"enterprise_value": 6 * r.max_entry_multiple}), 0.0, 0.12)
    assert at_limit.no_credit_irr == pytest.approx(0.12, abs=0.001)
    text = r.plain_text()
    assert "8,0-faches ARR" in text and "Rule of 40: 42 %" in text and "GRR 96 %" in text
    assert "nicht genannt: NRR, Bruttomarge, CAC-Payback" in text


def test_without_arr_growth_or_arr_the_ebitda_yardstick_stays():
    for extra in ({}, {"arr": 6}, {"arr_growth": 0.24}):
        r = assess_returns(DealInputs(enterprise_value=48, ebitda=6, stake=1.0, **extra), 0.0, 0.12)
        assert r.basis == "EBITDA" and not r.saas_kpis


KARTON = dict(enterprise_value=81, ebitda=10.8, ebitda_history=[9.5, 10.1, 10.8], net_debt=6, stake=0.8)


def test_pensions_count_as_part_of_the_price():
    plain = assess_returns(DealInputs(**KARTON), 0.0, 0.12)
    full = assess_returns(DealInputs(debt_like=[{"name": "Pensionen", "amount": 14.2}], **KARTON), 0.0, 0.12)
    assert full.asked_multiple == pytest.approx(7.5) and full.entry_multiple == pytest.approx(95.2 / 10.8)
    assert full.no_credit_irr < plain.no_credit_irr
    assert "8,8-faches EBITDA (7,5x laut Dokument plus Pensionen 14,2 Mio.)" in full.plain_text()
    credit = compute_returns(DealInputs(debt_like=[{"name": "Pensionen", "amount": 14.2}], **KARTON), 3.5)
    assert credit.debt_at_entry == pytest.approx(3.5 * 10.8 + 14.2)          # bank credit cannot replace pensions


def test_rents_count_only_if_ebitda_is_before_rent():
    gym = dict(enterprise_value=50.4, ebitda=7.2, ebitda_history=[5.5, 6.4, 7.2], stake=0.65, lease_obligations=22)
    unknown = assess_returns(DealInputs(**gym), 0.0, 0.12)
    assert unknown.entry_multiple == pytest.approx(7.0) and "wären es 10,1x" in unknown.plain_text()
    before = assess_returns(DealInputs(ebitda_before_rent=True, **gym), 0.0, 0.12)
    assert before.entry_multiple == pytest.approx(72.4 / 7.2) and "Mieten 22,0 Mio." in before.plain_text()
    after = assess_returns(DealInputs(ebitda_before_rent=False, **gym), 0.0, 0.12)
    assert after.entry_multiple == pytest.approx(7.0) and not after.rent_note


def test_paying_more_does_not_raise_the_exit():
    r = compute_returns(DealInputs(enterprise_value=50, ebitda=10, ebitda_history=[9, 10], stake=1), 0, target_irr=0.12)
    m = r.max_entry_multiple
    assert m > 5
    capped = compute_returns(DealInputs(enterprise_value=m * 10, ebitda=10, ebitda_history=[9, 10], stake=1), 0, max_exit_multiple=5)
    assert capped.base.irr == pytest.approx(0.12, abs=1e-4)


def test_no_growth_case_is_shown_only_when_the_base_case_grows():
    grows = compute_returns(DealInputs(**KARTON), 0)
    flat = compute_returns(DealInputs(**KARTON | {"ebitda_history": [10.8, 10.8]}), 0)
    assert grows.no_growth_irr == pytest.approx(flat.base.irr) and grows.no_growth_irr < grows.base.irr
    assert "Ohne Wachstum:" in grows.plain_text() and flat.no_growth_irr is None
