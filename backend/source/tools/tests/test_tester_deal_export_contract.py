"""Contract checks for native Strategy Tester deal evidence export."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def test_deal_export_is_hard_disabled_outside_strategy_tester():
    ea = read("EA/MedisTouch_v2.8.mq5")
    exporter = read("EA/includes/Execution/TesterDealExport.mqh")

    assert "input string InpTesterExportRunId=" in ea
    assert "input int InpTesterServerUtcOffsetMinutes=99999" in ea
    assert "g_testerDealExport.Init(InpTesterExportRunId,_Symbol,InpMagicNumber," in ea
    assert "InpTesterServerUtcOffsetMinutes" in ea
    assert "m_enabled=(enabled && (bool)MQLInfoInteger(MQL_TESTER) && validOffset);" in exporter
    assert "serverUtcOffsetMinutes>=-840 && serverUtcOffsetMinutes<=840" in exporter
    assert "g_testerDealExport.Finalize();" in ea


def test_export_retains_costs_and_position_level_risk_basis():
    ea = read_modular("MedisTouch_v2.8.source.mq5")
    exporter = read_modular("includes/Execution/TesterDealExport.mqh")

    assert "HistoryDealGetDouble(trans.deal,DEAL_PROFIT)" in ea
    assert "HistoryDealGetDouble(trans.deal,DEAL_COMMISSION)" in ea
    assert "HistoryDealGetDouble(trans.deal,DEAL_SWAP)" in ea
    assert "HistoryDealGetDouble(trans.deal,DEAL_FEE)" in ea
    assert "entryRiskCash=g_risk.RiskAmountForLots" in ea
    assert 'FileWrite(handle,"position_id","time","entry","volume","profit","commission"' in exporter
    assert '(row.entry=="IN"?DoubleToString(row.entry_risk_cash,8):"0")' in exporter
    assert 'row.entry_risk_cash' in exporter
    assert re_search_lane_ea(exporter)


def re_search_lane_ea(exporter: str) -> bool:
    return '                    "EA",' in exporter


def test_export_observes_spread_and_preserves_unique_run_identity():
    ea = read("EA/MedisTouch_v2.8.mq5")
    exporter = read("EA/includes/Execution/TesterDealExport.mqh")

    assert "g_testerDealExport.ObserveSpread(_Symbol);" in ea
    assert 'm_runId=SafeName(runId+"_"+IntegerToString((long)GetTickCount()));' in exporter
    assert "spread_points_mean" in exporter
    assert "spread_points_max" in exporter
    assert "TimeIsoWithOffset" in exporter
    assert "broker_wall_clock_with_explicit_offset" in exporter
    assert "return stamp+zone;" in exporter
    assert 'return stamp+"Z";' not in exporter


def read_modular(path: str) -> str:
    repo_root = ROOT.parents[1]
    return (repo_root / "development" / "EA" / path).read_text(encoding="utf-8")


def test_native_export_carries_decision_strategy_regime_and_slippage_provenance():
    ea = read_modular("MedisTouch_v2.8.mq5")
    exporter = read_modular("includes/Execution/TesterDealExport.mqh")
    tracker = read_modular("includes/Trading/OutcomeTrackerLive.mqh")

    assert "bool GetAttribution(long decisionId,string &strategy,string &regime,string &session," in tracker
    assert "ParseManagedOrderComment(orderComment,exportDecisionId,exportLegIndex)" in ea
    assert "g_tracker.GetAttribution(exportDecisionId,exportStrategy,exportRegime," in ea
    assert "HistoryOrderGetDouble(exportOrder,ORDER_PRICE_OPEN)" in ea
    assert "OrderCalcProfit(slippageCalcType,_Symbol,dealVolume" in ea
    assert "entry!=DEAL_ENTRY_INOUT && (buyMatch || sellMatch)" in ea
    assert "historicalOrderType==ORDER_TYPE_BUY" in ea
    assert "historicalOrderType==ORDER_TYPE_SELL" in ea
    assert "Pending stop/limit triggers are deliberately left unknown" in ea
    assert "slippage_known" in exporter
    assert '"decision_id","strategy","regime","direction","session"' in exporter
    assert '"requested_price","slippage_points"' in exporter
    assert "RememberAttribution(positionId,decisionId,strategy,regime,direction,session," in exporter


def test_unknown_slippage_is_blank_not_zero_and_labels_follow_position_id():
    exporter = read_modular("includes/Execution/TesterDealExport.mqh")
    assert '(row.slippage_known?DoubleToString(row.slippage_cost_cash,8):"")' in exporter
    assert 'm_attributions[attribution].strategy' in exporter
    assert 'm_attributions[attribution].regime' in exporter
    assert 'm_attributions[index].strategy="CONFLICT"' in exporter


def test_only_opening_orders_resolve_strategy_decision_identity():
    ea = read_modular("MedisTouch_v2.8.mq5")
    assert "if(entry==DEAL_ENTRY_IN &&" in ea



def test_exit_slippage_cash_uses_position_direction_not_deal_direction():
    ea = read_modular("MedisTouch_v2.8.mq5")
    assert "ENUM_ORDER_TYPE slippageCalcType=historicalOrderType;" in ea
    assert "if(entry==DEAL_ENTRY_OUT || entry==DEAL_ENTRY_OUT_BY)" in ea
    assert "slippageCalcType=(historicalOrderType==ORDER_TYPE_BUY?ORDER_TYPE_SELL:ORDER_TYPE_BUY);" in ea
    assert "OrderCalcProfit(slippageCalcType,_Symbol,dealVolume" in ea



def test_netting_reversal_invalidates_position_lineage():
    exporter = read_modular("includes/Execution/TesterDealExport.mqh")
    assert "else if(entry==DEAL_ENTRY_INOUT)" in exporter
    assert 'm_attributions[attribution].decision_id=0;' in exporter
    assert 'm_attributions[attribution].strategy="CONFLICT";' in exporter
    assert 'm_attributions[attribution].regime="CONFLICT";' in exporter
    assert 'resolvedStrategy="CONFLICT";' in exporter
    assert 'resolvedRegime="CONFLICT";' in exporter



def test_export_completion_requires_full_history_reconciliation_and_all_artifacts():
    exporter = read_modular("includes/Execution/TesterDealExport.mqh")
    assert "bool ValidateHistoryCoverage(int &expectedDeals,int &missingDeals)" in exporter
    assert "if(!DealWasSeen(dealId))" in exporter
    assert "missingDeals++;" in exporter
    assert "bool exportComplete=(historyComplete && dealsWritten && openPositionsWritten && !m_writeFailed);" in exporter
    assert 'string status=(complete?"complete":"incomplete");' in exporter
    assert "history_expected_deals" in exporter
    assert "history_recorded_deals" in exporter
    assert "history_missing_deals" in exporter
    assert "deals_file_written" in exporter
    assert "open_positions_file_written" in exporter
    assert "if(exportComplete && metadataWritten)" in exporter
    assert "MIDAS_TEST_EXPORT_INCOMPLETE" in exporter


def test_export_metadata_contains_deal_level_cashflow_totals():
    exporter = read_modular("includes/Execution/TesterDealExport.mqh")
    assert "double dealProfitTotal=0.0;" in exporter
    assert "double dealCommissionTotal=0.0;" in exporter
    assert "double dealSwapTotal=0.0;" in exporter
    assert "double dealFeeTotal=0.0;" in exporter
    assert "dealProfitTotal+=m_rows[i].profit;" in exporter
    assert "dealCommissionTotal+=m_rows[i].commission;" in exporter
    assert "dealSwapTotal+=m_rows[i].swap;" in exporter
    assert "dealFeeTotal+=m_rows[i].fee;" in exporter
    assert "dealNetCashflowTotal=dealProfitTotal+dealCommissionTotal+" in exporter
    assert "deal_profit_total" in exporter
    assert "deal_commission_total" in exporter
    assert "deal_swap_total" in exporter
    assert "deal_fee_total" in exporter
    assert "deal_net_cashflow_total" in exporter


def test_early_response_export_uses_same_unique_tester_run_identity():
    ea = read_modular("MedisTouch_v2.8.source.mq5")
    logger = read_modular("includes/Core/SignalLogger.mqh")
    exporter = read_modular("includes/Execution/TesterDealExport.mqh")

    assert "string RunId() const { return (m_enabled?m_runId:\"\"); }" in exporter
    assert "g_logger.Init(_Symbol,InpSessionGMTOffsetOverride,g_testerDealExport.RunId());" in ea
    assert 'm_earlyResponseFilename = "MedisTouch_EarlyResponse_v1_" + symbol + runSuffix + ".csv";' in logger
    assert 'FileWrite(handle,"SignalID","RunID","DecisionID","PositionIdentifier"' in logger
    assert "FileWrite(handle,signalId,m_earlyResponseRunId,(long)p.decisionId" in logger


def test_outcome_export_adds_stable_decision_and_session_join_keys():
    logger = read_modular("includes/Core/SignalLogger.mqh")
    assert '\"DecisionID\", \"Session\", \"RunID\"' in logger
    assert 'm_outcomeFilename = \"MedisTouch_Outcomes_v3_\" + symbol + \"_\" + safeRunId + \".csv\";' in logger
    assert 'FileWrite(handle,signalId,m_earlyResponseRunId' in logger
    assert 'm_outcomeRunId);' in logger


def test_native_deal_export_contains_direction_session_stop_reason_and_spread():
    ea = read_modular("MedisTouch_v2.8.source.mq5")
    exporter = read_modular("includes/Execution/TesterDealExport.mqh")
    tracker = read_modular("includes/Trading/OutcomeTrackerLive.mqh")
    assert 'g_tracker.GetAttribution(exportDecisionId,exportStrategy,exportRegime,' in ea
    assert 'exportSession,exportDirection,initialStopDistancePoints' in ea
    assert 'observedSpreadPoints,spreadObserved' in ea
    assert 'EnumToString((ENUM_DEAL_REASON)HistoryDealGetInteger(trans.deal,DEAL_REASON))' in ea
    for field in ('direction','session','initial_stop_price','initial_stop_distance_points','deal_reason','spread_points_observed','spread_observed'):
        assert field in exporter
    assert 'initialStopDistancePoints' in tracker


def test_tester_session_filter_uses_verified_server_utc_offset_and_unknown_fails_closed():
    session = read_modular("includes/Core/SessionFilter.mqh")
    config = read_modular("includes/Core/Config.mqh")
    ea = read_modular("MedisTouch_v2.8.source.mq5")
    assert 'SESSION_UNKNOWN' in config
    assert 'ServerTimeToGMT(datetime serverTime,int offsetMinutes)' in session
    assert 'return ServerTimeToGMT(TimeCurrent(),m_testerServerUtcOffsetMinutes);' in session
    assert 'if(nowGmt<=0) return SESSION_UNKNOWN;' in session
    assert 'NthSunday(t.year, 3, -1) + 3600' in session
    assert 'NthSunday(t.year, 10, -1) + 3600' in session
    assert 'NthSunday(t.year, 3, 2) + 7*3600' in session
    assert 'NthSunday(t.year, 11, 1) + 6*3600' in session
    assert 'InpTesterServerUtcOffsetMinutes);g_operatorSessionFilter.Configure' in ea
    assert 'g_operatorSessionFilter.SetTesterServerUtcOffsetMinutes(InpTesterServerUtcOffsetMinutes);' in ea


def test_entry_export_preserves_immutable_planned_target_and_risk_geometry():
    ea = read_modular("MedisTouch_v2.8.source.mq5")
    exporter = read_modular("includes/Execution/TesterDealExport.mqh")
    assert "HistoryOrderGetDouble(exportOrder,ORDER_TP)" in ea
    assert "plannedTargetPrice=entryTarget" in ea
    assert '"planned_target_price"' in exporter
    assert "m_rows[count].planned_target_price=resolvedPlannedTargetPrice" in exporter
    assert "plannedTargetPrice>0.0 && m_attributions[index].planned_target_price>0.0" in exporter
