#!/usr/bin/env python3
"""Static structural checks for flattened MQL5 source; not a compiler."""
import collections, hashlib, json, re, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; EA=ROOT/"development"/"EA"/"MedisTouch_v2.8.mq5"; MANIFEST=ROOT/"SOURCE_MANIFEST.json"
def mask(text):
    out=[]; i=0; state="normal"; quote=""
    while i<len(text):
        c=text[i]; n=text[i+1] if i+1<len(text) else ""
        if state=="normal":
            if c=="/" and n=="/": out.extend("  "); i+=2; state="line"; continue
            if c=="/" and n=="*": out.extend("  "); i+=2; state="block"; continue
            if c in ('"',"'"): quote=c; out.append(" "); i+=1; state="string"; continue
            out.append(c); i+=1; continue
        if state=="line":
            if c=="\n": out.append("\n"); state="normal"
            else: out.append(" ")
            i+=1; continue
        if state=="block":
            if c=="*" and n=="/": out.extend("  "); i+=2; state="normal"
            else: out.append("\n" if c=="\n" else " "); i+=1
            continue
        if state=="string":
            if c=="\\": out.extend("  "); i+=2; continue
            if c==quote: out.append(" "); i+=1; state="normal"; continue
            out.append("\n" if c=="\n" else " "); i+=1
    return "".join(out)
def ranges_for_classes(code):
    ranges=[]; rx=re.compile(r'\b(?:class|struct)\s+[A-Za-z_]\w*\s*(?:final\s*)?(?:\:\s*[^{}]+)?\{')
    for match in rx.finditer(code):
        depth=1; i=match.end()
        while i<len(code) and depth:
            if code[i]=="{": depth+=1
            elif code[i]=="}": depth-=1
            i+=1
        if depth==0: ranges.append((match.start(),i))
    return ranges
def main():
    if not EA.is_file(): raise SystemExit("FAIL: development/EA/MedisTouch_v2.8.mq5 missing")
    raw=EA.read_text(encoding="utf-8-sig")
    code=mask(raw); fail=[]
    bridge_checks={
        "authenticated execution-ledger health request":r'WebRequest\s*\(\s*"GET"\s*,\s*m_baseUrl\s*\+\s*"/execution-ledger/health"',
        "exact execution_ledger readiness token":r'readinessToken\s*=\s*quote\s*\+\s*"execution_ledger"\s*\+\s*quote\s*\+\s*":"\s*\+\s*quote\s*\+\s*"ready"\s*\+\s*quote',
        "exact ledger_schema readiness token":r'schemaToken\s*=\s*quote\s*\+\s*"ledger_schema"\s*\+\s*quote\s*\+\s*":"\s*\+\s*quote\s*\+\s*"ready"\s*\+\s*quote',
        "Strategy Tester WebRequest guard":r'bool\s+CheckHealth\s*\(\s*\)\s*\{[\s\S]{0,700}MQLInfoInteger\(MQL_TESTER\)',
        "health success does not directly open admission":r'm_healthVerified\s*=\s*true\s*;[\s\S]{0,180}m_admissionHealthy\s*=\s*false\s*;',
        "entry admission requires health and reconciliation":r'bool\s+AdmissionReady\s*\(\)\s*const\s*\{\s*return\s*\(m_ready\s*&&\s*m_healthVerified\s*&&\s*m_admissionHealthy\)\s*;\s*\}',
        "reconciliation alone reopens an authenticated healthy ledger":r'void\s+MarkReconciled\s*\(\)\s*\{\s*m_admissionHealthy\s*=\s*\(m_ready\s*&&\s*m_healthVerified\)\s*;\s*\}',
        "transport failure invalidates health and admission":r'm_healthVerified\s*=\s*false\s*;\s*m_admissionHealthy\s*=\s*false\s*;\s*PrintFormat\("Midas execution ledger: POST',
        "startup probes configured ledger before testing admission":r'if\s*\(InpEnableExecution\s*&&\s*g_executionLedger\.Ready\(\)\s*\)[\s\S]{0,450}g_executionLedgerHealthy\s*=\s*g_executionLedger\.CheckHealth\(\)\s*&&\s*ReconcileBrokerStateSnapshot\(\)[\s\S]{0,150}g_executionLedger\.MarkReconciled\(\)',
        "recovery requires health and reconciliation":r'if\s*\(!\(bool\)MQLInfoInteger\(MQL_TESTER\)[\s\S]{0,700}g_executionLedgerHealthy\s*=\s*g_executionLedger\.CheckHealth\(\)\s*&&\s*ReconcileBrokerStateSnapshot\(\)',
        "retry time persisted before retry":r'g_lastLedgerReconcileAttempt\s*=\s*localNow\s*;',
        "three qualified winning trades target":r'input\s+int\s+InpMinimumQualifiedTradesPerDay\s*=\s*3\s*;',
        "minimum qualifying result threshold":r'input\s+double\s+InpMinimumQualifiedTradeR\s*=\s*0\.25\s*;',
        "daily counter accepts only fully closed positive qualifying R on weekdays":r'void\s+OnQualifiedClose\(datetime\s+at,double\s+realizedR,ulong\s+positionId\)\s*\{[\s\S]{0,320}realizedR\s*<=\s*0\.0[\s\S]{0,100}realizedR\s*\+\s*1e-9\s*<\s*m_minQualifiedR[\s\S]{0,100}!IsWeekday\(at\)',
        "daily counter called only after complete qualified position finalization":r'if\s*\(tracked\s*&&\s*!stillOpen\s*&&\s*g_tracker\.LastFinalizedQualified\(\)\)\s*g_dailyTradeTarget\.OnQualifiedClose',
        "daily target reports no forced entries":r'continuing normal setup search, no entries forced',
        "daily objective does not gate setup evaluation":r'g_dailyTradeTarget\.LogSearchProgress\(\);[\s\S]{0,350}TradeSetup\s+buySetup\s*=\s*g_decision\.GenerateBuySetup\(\)',
        "KES Gold stop-risk input defaults to 7.50":r'input\s+double\s+InpSmallGoldMaxStopRiskKES\s*=\s*7\.50\s*;',
        "KES FX quote freshness defaults to five minutes":r'input\s+int\s+InpKESConversionMaxQuoteAgeSeconds\s*=\s*300\s*;',
        "Gold cash cap applies independently of selected profile":r'bool\s+ResolveSmallAccountOrderRisk\(double\s+&effectiveRiskPercent,double\s+&goldCashCapMoney,string\s+&reasonOut\)\s*\{[\s\S]{0,250}!IsGoldRiskLimitedSymbol\(_Symbol\)\)',
        "Strategy Tester FX conversion requires explicit input":r'if\s*\(\(bool\)MQLInfoInteger\(MQL_TESTER\)\)[\s\S]{0,350}InpAccountCurrencyPerKES\s*<=\s*0\.0[\s\S]{0,180}return\s+false',
        "live FX conversion scans direct and inverse KES pairs":r'for\s*\(int\s+direction\s*=\s*0\s*;\s*direction\s*<\s*2[\s\S]{0,1500}bool\s+direct\s*=\s*\(baseCurrency\s*==\s*"KES"[\s\S]{0,250}bool\s+inverse\s*=\s*\(baseCurrency\s*==\s*accountCurrency[\s\S]{0,500}SymbolInfoTick\(candidate,tick\)',
        "live conversion quotes must be fresh":r'age\s*=\s*\(long\)now\s*-\s*\(long\)tick\.time\s*;[\s\S]{0,100}age\s*>\s*maxAge',
        "live conversion calls the tested direct/inverse quote policy":r'ResolveKESConversionFactorFromQuote\(tick\.bid,tick\.ask,direct,[\s\S]{0,100}tick\.time,now,maxAge,candidateRate\)',
        "Gold risk percent is capped by KES-derived account money":r'ResolveRiskPercentWithCashCap\(equity,g_activeRiskLimits\.riskPercentPerTrade[\s\S]{0,160}goldCashCapMoney,true,effectiveRiskPercent',
        "Gold exception is isolated from other symbols":r'!IsGoldRiskLimitedSymbol\(_Symbol\)',
        "automated sizing uses capped risk percent":r'CalculateLotSize\(_Symbol,effectiveRiskPercent\*fraction',
        "automated Gold sizing uses worst permitted adverse entry":r'riskEntry\s*=\s*\(decision\.setup\.type\s*==\s*ORDER_TYPE_BUY\s*\?\s*entry\s*\+\s*maxDeviation\s*:\s*entry\s*-\s*maxDeviation\)',
        "automated stop risk is measured at worst permitted fill":r'CalculateLotSize\(_Symbol,effectiveRiskPercent\*fraction,riskEntry[\s\S]{0,250}RiskAmountForLots\(_Symbol,legLots\[leg\],riskEntry',
        "automated multi-leg risk is capped as one signal":r'GoldStopRiskWithinCashCap\(totalProposedRisk,goldCashCapMoney\)',
        "automated cash cap enforced for non-small profiles too":r'if\s*\(g_activeRiskLimits\.profile\s*==\s*ACCOUNT_RISK_PROFILE_SMALL_ACCOUNT\s*\|\|\s*goldCashCapMoney\s*>\s*0\.0\)',
        "manual cash cap enforced for non-small profiles too":r'if\s*\(g_activeRiskLimits\.profile\s*==\s*ACCOUNT_RISK_PROFILE_SMALL_ACCOUNT\s*\|\|\s*goldCashCapMoney\s*>\s*0\.0\)',
        "manual sizing uses capped risk percent":r'CalculateLotSize\(_Symbol,effectiveRiskPercent,riskEntry,setup\.stop_loss',
        "manual Gold sizing uses worst permitted adverse entry":r'riskEntry\s*=\s*\(isBuy\s*\?\s*entry\s*\+\s*maxDeviation\s*:\s*entry\s*-\s*maxDeviation\)',
        "manual stop risk is measured at worst permitted fill":r'RiskAmountForLots\(_Symbol,lots,riskEntry,setup\.stop_loss\)',
        "manual Gold cash risk is capped":r'GoldStopRiskWithinCashCap\(proposedRisk,goldCashCapMoney\)',
        "Gold cap exception does not bypass zero-risk rejection":r'bool\s+SmallAccountRiskFloorSatisfied[\s\S]{0,280}plannedRiskPercent\s*<=\s*0\.0[\s\S]{0,100}if\s*\(goldCashCapApplies\)',
    }
    policy_test_path=ROOT/"development"/"EA"/"tests"/"AccountRiskProfilePolicy.mq5"
    policy_test=policy_test_path.read_text(encoding="utf-8-sig") if policy_test_path.is_file() else ""
    policy_test_checks={
        "Gold policy tests cover KES cap overflow":r'GoldStopRiskWithinCashCap\(7\.51,7\.50\)',
        "Gold policy tests retain non-Gold risk":r'ResolveRiskPercentWithCashCap\(1500\.0,20\.0,7\.50,false',
        "Gold policy tests cover cash-cap conversion":r'ResolveRiskPercentWithCashCap\(1500\.0,20\.0,7\.50,true',
        "Gold policy tests cap higher legacy/prop risk targets":r'ResolveRiskPercentWithCashCap\(1500\.0,1\.0,7\.50,true',
        "KES tests cover direct conversion":r'ResolveKESConversionFactorFromQuote\(0\.0065,0\.0066,true',
        "KES tests cover inverse conversion":r'ResolveKESConversionFactorFromQuote\(150\.0,151\.0,false',
        "KES tests reject stale quotes":r'"stale KES conversion ticks are rejected"'
    }
    tester_export_checks = {
        "tester export requires an explicit server UTC offset": r'input int InpTesterServerUtcOffsetMinutes=99999',
        "tester export rejects unknown timezone offsets": r'm_enabled=\(enabled && \(bool\)MQLInfoInteger\(MQL_TESTER\) && validOffset\)',
        "tester export emits an explicit ISO offset": r'return stamp\+zone;',
        "tester export records timestamp provenance": r'timestamp_basis.*broker_wall_clock_with_explicit_offset',
        "tester export does not falsely label tester time as UTC": r'TimeIsoWithOffset\(row\.deal_time\)',
        "tester export reconciles terminal history before completion": r"ValidateHistoryCoverage",
        "tester export marks output incomplete on missing deals": r"exportComplete\s*=\s*\(historyComplete",
        "tester metadata carries reconciliation counts": r"history_expected_deals",
        "tester export completion requires metadata write": r"exportComplete\s*&&\s*metadataWritten",
    }
    for name,pattern in tester_export_checks.items():
        if not re.search(pattern,raw): fail.append("tester export regression: "+name)
    risk_reward_checks = {
        "minimum planned final-target reward remains 4.2R": r'input\s+double\s+InpMinRiskReward\s*=\s*4\.2\s*;',
        "manual final target remains 4.5R": r'input\s+double\s+InpManualRiskReward\s*=\s*4\.5\s*;',
        "final target, not TP1, determines minimum reward risk": r'double\s+tpDist\s*=\s*MathAbs\(setup\.final_tp-entry\)',
    }
    for name,pattern in risk_reward_checks.items():
        if not re.search(pattern,raw): fail.append("risk/reward regression: "+name)
    native_deal_attribution_checks = {
        "tester export records decision, strategy, direction, session and stop lineage": r'"decision_id","strategy","regime","direction","session","initial_stop_price"',
        "deal rows preserve strategy and regime": r'm_rows\[count\]\.strategy\s*=\s*resolvedStrategy;[\s\S]{0,100}m_rows\[count\]\.regime\s*=\s*resolvedRegime;',
        "position attribution is keyed by stable position identifier": r'AttributionIndex\(const ulong positionId\)',
        "netting reversals invalidate single-position strategy lineage": r'else if\s*\(entry==DEAL_ENTRY_INOUT\)[\s\S]{0,500}m_attributions\[attribution\]\.strategy="CONFLICT"',
        "netting reversal slippage remains explicitly unknown": r'entry!=DEAL_ENTRY_INOUT\s*&&\s*\(buyMatch\s*\|\|\s*sellMatch\)',
        "exit slippage cash reverses to the exposure direction": r'if\s*\(entry\s*==\s*DEAL_ENTRY_OUT\s*\|\|\s*entry\s*==\s*DEAL_ENTRY_OUT_BY\)[\s\S]{0,180}slippageCalcType\s*=\s*\(historicalOrderType\s*==\s*ORDER_TYPE_BUY\s*\?\s*ORDER_TYPE_SELL\s*:\s*ORDER_TYPE_BUY\)',
        "slippage uses historical market-order requested price": r'HistoryOrderGetDouble\(exportOrder,ORDER_PRICE_OPEN\)[\s\S]{0,1400}OrderCalcProfit\(slippageCalcType,_Symbol,dealVolume',
        "pending order triggers are not mislabeled as market slippage": r'Pending stop/limit triggers are deliberately left unknown',
        "unknown slippage is exported as blank numeric fields": r'row\.slippage_known\?DoubleToString\(row\.slippage_cost_cash,8\):""',
        "position rows retain direction and session": r'm_rows\[count\]\.direction=resolvedDirection;[\s\S]{0,120}m_rows\[count\]\.session=resolvedSession;',
        "tester export records initial stop geometry and deal reason": r'initial_stop_distance_points.*deal_reason',
        "tester export records immutable entry-order planned target": r'HistoryOrderGetDouble\(exportOrder,ORDER_TP\)[\s\S]{0,120}plannedTargetPrice=entryTarget',
        "tester deal export carries planned target on each position row": r'm_rows\[count\]\.planned_target_price=resolvedPlannedTargetPrice',
        "tester export records observed deal spread": r'spread_points_observed[\s\S]*spread_observed',
        "outcome export adds stable decision, session and run join keys": r'"DecisionID", "Session", "RunID"',
        "outcome export isolates each tester run": r'MedisTouch_Outcomes_v3_.*safeRunId',
        "tester session classifier uses explicit server UTC offset": r'CurrentGMT[\s\S]{0,600}ServerTimeToGMT\(TimeCurrent\(\),m_testerServerUtcOffsetMinutes\)',
        "missing tester UTC offset produces unknown session": r'return SESSION_UNKNOWN',
        "tester session conversion is a pure validated helper": r'ServerTimeToGMT\(datetime serverTime,int offsetMinutes\)',
        "DST-aware session classifier is independently testable": r'SessionAtGMT\(datetime nowGmt\)',
        "automatic and manual session filters receive tester offset": r'g_scoring.ConfigureSessionFilter[\s\S]{0,200}InpTesterServerUtcOffsetMinutes[\s\S]{0,160}g_operatorSessionFilter.SetTesterServerUtcOffsetMinutes'
    }
    for name,pattern in native_deal_attribution_checks.items():
        if not re.search(pattern,raw): fail.append("native deal attribution regression: "+name)
    position_manager_checks = {
        "live PositionManager initializer has no obsolete stop arguments": r'void\s+CPositionManager::Init\(COrderManager\*\s*orders\s*,\s*CBrokerAdapter\*\s*broker\s*,\s*double\s+partialAtR\s*,\s*double\s+partialFraction\s*,\s*CSwingDetector\*\s*structureSwings',
        "manager declaration removes obsolete break-even and trail args": r'void\s+Init\(COrderManager\*\s*orders\s*,\s*CBrokerAdapter\*\s*broker\s*,\s*double\s+partialAtR\s*,\s*double\s+partialFraction\s*,\s*CSwingDetector\*\s*structureSwings',
        "live dynamic-stop activation, break-even and ATR remain canonical": r'cfg\.activateAtR\s*=\s*InpDynamicStopActivateAtR\s*;[\s\S]{0,100}cfg\.breakevenAtR\s*=\s*InpDynamicStopBreakevenAtR\s*;[\s\S]{0,100}cfg\.atrMultiplier\s*=\s*InpDynamicStopATRMult\s*;',
        "manager interval uses canonical dynamic-stop input": r'm_minModifyIntervalSec\s*=\s*MathMax\(0\s*,\s*InpDynamicStopModifyIntervalSec\s*\)',
        "position manager receives only live partial-exit controls": r'g_positions\.Init\(\s*&g_orders\s*,\s*&g_broker\s*,\s*InpPartialAtR\s*,\s*InpPartialFraction\s*,\s*&g_chartCtx\.swings',
        "legacy break-even and trail inputs remain simulator-only": r'g_tracker\.ConfigureSimulation\([^;]*InpBreakEvenAtR\s*,\s*InpPartialAtR\s*,\s*InpPartialFraction\s*,\s*InpTrailATRMult\s*,',
        "live partial-close threshold remains 2R": r'input\s+double\s+InpPartialAtR\s*=\s*2\.0\s*;',
        "live partial-close fraction remains 50 percent": r'input\s+double\s+InpPartialFraction\s*=\s*0\.5\s*;'
    }
    for name,pattern in position_manager_checks.items():
        if not re.search(pattern,raw): fail.append("position-manager configuration regression: "+name)
    for name,pattern in bridge_checks.items():
        if not re.search(pattern,raw): fail.append("bridge/control regression: "+name)
    for name,pattern in policy_test_checks.items():
        if not re.search(pattern,policy_test):
            fail.append("Gold risk policy test missing: "+name)

    compact_ea="".join(raw.split())
    mtf_final=compact_ea.find("g_topDownMTF.AdjustSetup(sellSetup);")
    buy_diagnostic=compact_ea.find("if(buySetup.active)g_scoring.PopulateConfidenceDiagnostics(buySetup.reasons,buySetup.confidence);")
    sell_diagnostic=compact_ea.find("if(sellSetup.active)g_scoring.PopulateConfidenceDiagnostics(sellSetup.reasons,sellSetup.confidence);")
    direction_selection=compact_ea.find("TradeSetupchosen;")
    if not (0<=mtf_final<buy_diagnostic<sell_diagnostic<direction_selection):
        fail.append("confidence diagnostics must run for BUY and SELL after final MTF adjustment and before direction selection")

    publisher_path=ROOT/"development"/"EA"/"includes"/"Signals"/"SignalPublisher.mqh"
    publisher=publisher_path.read_text(encoding="utf-8-sig") if publisher_path.is_file() else ""
    tracker_path=ROOT/"development"/"EA"/"includes"/"Trading"/"OutcomeTrackerLive.mqh"
    tracker=tracker_path.read_text(encoding="utf-8-sig") if tracker_path.is_file() else ""
    for field in ("contradiction_penalty","env_score","exec_score","env_exec_confidence"):
        if field not in publisher:
            fail.append("signal publishing omits confidence diagnostic field: "+field)

    if "confidence_diagnostics" not in tracker:
        fail.append("outcome environment payload omits the confidence_diagnostics object")
    for field in ("contradiction_penalty","env_score","exec_score","env_exec_confidence"):
        if field not in tracker:
            fail.append("published outcome history omits confidence diagnostic field: "+field)
    if "p.barsToFill=p.decayBars;ApplyConfidenceDecay(p);" not in tracker:
        fail.append("simulated fills must preserve pre-fill signal age and freeze confidence decay")

    outcome_route_path=ROOT/"backend"/"source"/"telegram-bridge"/"app"/"routes.py"
    outcome_route=outcome_route_path.read_text(encoding="utf-8-sig") if outcome_route_path.is_file() else ""
    if "environment: dict | None = Field(default=None)" not in outcome_route or "row.environment = payload.environment" not in outcome_route:
        fail.append("outcome bridge must accept and persist the confidence_diagnostics environment object")

    # Confidence diagnostics must remain separate from the live router. The
    # router may use raw confidence and existing environment policy, but not
    # the candidate multiplicative/contradiction diagnostic fields.
    decision_engine_path=ROOT/"development"/"EA"/"includes"/"Decision"/"DecisionEngine.mqh"
    decision_engine=decision_engine_path.read_text(encoding="utf-8-sig") if decision_engine_path.is_file() else ""
    if "setup.confidence" not in decision_engine:
        fail.append("decision router no longer references the raw setup confidence")
    for diagnostic_field in ("env_exec_confidence","contradiction_penalty","env_score","exec_score"):
        if diagnostic_field in decision_engine:
            fail.append("diagnostic field leaked into live decision router: "+diagnostic_field)

    # Live confidence decay is signal-age telemetry: it advances while pending,
    # is recomputed at first fill, and is never updated during the open position.
    update_match=re.search(r'void\s+Update\(CTFContext\*\s*ctx\)([\s\S]*?)bool\s+GetFillState',tracker)
    update_body=update_match.group(1) if update_match else ""
    if not update_match:
        fail.append("live outcome tracker Update method missing")
    else:
        if not re.search(r'if\s*\(!p\.filled\s*&&\s*p\.lastBarTime!=bar\.time\)[\s\S]{0,180}p\.decayBars\+\+;[\s\S]{0,100}ApplyConfidenceDecay\(p\)',update_body):
            fail.append("confidence decay must advance only in the unfilled-signal branch")
        if update_body.count("ApplyConfidenceDecay(p)")!=1:
            fail.append("confidence decay must be computed exactly once per pending bar")
        sim_fill_index=update_body.find("if(!p.filled && !m_liveExecution")
        if sim_fill_index<0 or update_body.find("ApplyConfidenceDecay(p)")>sim_fill_index:
            fail.append("pending signal decay must be applied before simulated fill detection")
        if "p.confidenceDecayed=p.confidenceAtSignal*MathPow" in update_body:
            fail.append("post-fill path contains direct confidence-decay mutation")
    if not re.search(r'p\.fillTime=t;[\s\S]{0,500}p\.barsToFill=p\.decayBars;[\s\S]{0,120}ApplyConfidenceDecay\(p\);',tracker):
        fail.append("first live fill must reconcile and freeze pre-fill confidence age")
    if "void ApplyConfidenceDecay(PendingSetup &p) const" not in tracker:
        fail.append("live outcome tracker confidence-decay helper missing")
    if "void SimFill(PendingSetup &p,double price,datetime t)" not in tracker:
        fail.append("simulated fill must mutate the caller's pending-setup record")
    if "if(touched) SimFill(p,p.entryRef,bar.time);" not in update_body or "SimFill(i," in update_body:
        fail.append("simulated fill must not write through a tracker index while Update holds a stale local copy")

    # Offline comparison is intentionally read-only. Recalibrated weights
    # cannot silently enter the MQL5 router or alter production thresholds.
    research_tool_path=ROOT/"backend"/"source"/"tools"/"medistouch_retrain.py"
    research_tool=research_tool_path.read_text(encoding="utf-8-sig") if research_tool_path.is_file() else ""
    if "It does not fit weights" not in research_tool or "does not write anything back into the EA" not in research_tool:
        fail.append("offline confidence comparison must remain read-only pending validated OOS evidence")
    if re.search(r'^\s*#include\s*"',code,re.MULTILINE): fail.append("custom quoted include remains")
    system=re.findall(r'^\s*#include\s*<([^>]+)>',code,re.MULTILINE)
    if not system: fail.append("standard MQL5 library include missing")
    if any(x.replace("/", "\\").lower()!="trade\\trade.mqh" for x in system): fail.append(f"unexpected system includes: {system}")
    type_matches=list(re.finditer(r'\b(class|struct|enum)\s+([A-Za-z_]\w*)\s*(?:final\s*)?(?:\:\s*[^{};]+)?\{',code))
    type_names=[m.group(2) for m in type_matches]
    dup_types=sorted(k for k,v in collections.Counter(type_names).items() if v>1)
    if dup_types: fail.append(f"duplicate type definitions: {dup_types}")
    inputs=re.findall(r'^\s*input\s+(?!group\b)[^;\r\n=]*?\b([A-Za-z_]\w*)\s*=',code,re.MULTILINE)
    dup_inputs=sorted(k for k,v in collections.Counter(inputs).items() if v>1)
    if dup_inputs: fail.append(f"duplicate input names: {dup_inputs}")
    class_ranges=ranges_for_classes(code)
    events=("OnInit","OnDeinit","OnTick","OnTimer","OnTradeTransaction","OnChartEvent"); counts={}
    for event in events:
        rx=re.compile(r'^\s*(?:void|int|bool)\s+'+event+r'\s*\([^;]*?\)\s*\{',re.MULTILINE)
        found=[m for m in rx.finditer(code) if not any(a<m.start()<b for a,b in class_ranges)]
        counts[event]=len(found)
        if counts[event]!=1: fail.append(f"{event}: expected one global handler, found {counts[event]}")
    safeties={
        "dynamic stop":r'\binput\s+bool\s+InpEnableDynamicStop\s*=\s*true\b',
        "execution ledger":r'\binput\s+bool\s+InpRequireExecutionLedger\s*=\s*true\b',
        "opposing-position policy":r'\binput\s+bool\s+InpAllowConcurrentOpposingPositions\s*=\s*true\b'}
    for name,pattern in safeties.items():
        if not re.search(pattern,code): fail.append("required safety default missing: "+name)
    manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))
    snapshot=manifest.get("current_source_snapshot",{})
    snapshot_files=snapshot.get("files",[])
    source_root=ROOT/"development"/"EA"
    if not snapshot_files:
        fail.append("current staged EA source snapshot missing from SOURCE_MANIFEST.json")
    else:
        expected={item["path"]:item for item in snapshot_files}
        actual={p.relative_to(ROOT).as_posix():p for p in source_root.rglob("*") if p.is_file() and p.resolve()!=EA.resolve()}
        missing=sorted(set(expected)-set(actual))
        extra=sorted(set(actual)-set(expected))
        if missing: fail.append("staged source files missing from manifest: "+", ".join(missing))
        if extra: fail.append("unmanifested staged source files: "+", ".join(extra))
        for rel,item in expected.items():
            path=actual.get(rel)
            if path is None: continue
            data=path.read_bytes()
            blob=hashlib.sha1(b"blob "+str(len(data)).encode("ascii")+b"\0"+data).hexdigest()
            if blob!=item.get("git_blob_sha"):
                fail.append("staged source hash mismatch: "+rel)
            if len(data)!=item.get("size_bytes"):
                fail.append("staged source size mismatch: "+rel)
    print("Upstream baseline:",manifest["source_repository"]+"@"+manifest["source_commit"])
    print("Staged source snapshot:",snapshot.get("repository","")+"@"+snapshot.get("commit",""))
    print("Staged source files:",len(snapshot_files),"expected;",len(actual) if 'actual' in locals() else 0,"found")
    print("Named type definitions:",len(type_names),"; duplicates:",len(dup_types))
    print("Input declarations:",len(inputs),"; duplicate names:",len(dup_inputs))
    print("Standard includes:",system)
    print("Global event handlers:",counts)
    if fail:
        for message in fail: print("FAIL:",message,file=sys.stderr)
        return 1
    print("PASS: static structure and safety-default checks")
    print("NOTICE: not a MetaEditor compile, Strategy Tester run, or demo execution")
    return 0
if __name__=="__main__": sys.exit(main())
