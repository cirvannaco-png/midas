#!/usr/bin/env python3
"""Position-level MT5 deal-ledger metrics; partial closes count as one position.

CSV requires position_id, time, entry (DEAL_ENTRY), volume, and profit.
Optional monetary columns: commission, swap, fee, risk_cash, lane.
For partial fills, risk_cash is per opening deal and is summed across entry fills;
exit-row risk_cash values are ignored. Drawdown is settlement-by-completed-position,
not MT5 tick-level equity drawdown.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ALIASES = {
    "position_id": ("position_id", "position", "position_identifier", "identifier", "deal_position_id", "positionid"),
    "deal_id": ("deal_id", "deal", "ticket", "deal_ticket"),
    "time": ("time", "deal_time", "close_time", "timestamp", "date", "dealtime"),
    "entry": ("entry", "deal_entry", "entry_type", "dealentry"),
    "volume": ("volume", "lots", "deal_volume", "size"),
    "profit": ("profit", "deal_profit", "pnl", "realized_pnl"),
    "commission": ("commission", "deal_commission"),
    "swap": ("swap", "deal_swap"),
    "fee": ("fee", "deal_fee"),
    "risk_cash": ("risk_cash", "initial_risk_cash", "planned_risk", "risk_amount"),
    "lane": ("lane", "risk_lane", "entry_lane"),
    "symbol": ("symbol", "instrument", "pair"),
    "strategy": ("strategy", "selected_strategy", "strategy_name"),
    "regime": ("regime", "market_regime"),
    "decision_id": ("decision_id", "decision", "trade_decision_id"),
    "requested_price": ("requested_price", "order_requested_price"),
    "slippage_points": ("slippage_points", "execution_slippage_points"),
    "slippage_cost_cash": ("slippage_cost_cash", "slippage_cash", "execution_slippage_cost"),
    "slippage_known": ("slippage_known", "execution_slippage_known"),
}
IN = {"in", "deal_entry_in", "entry_in", "0"}
OUT = {"out", "deal_entry_out", "entry_out", "1"}
OUT_BY = {"out_by", "outby", "deal_entry_out_by", "entry_out_by", "3"}
INOUT = {"inout", "in_out", "deal_entry_inout", "entry_inout", "2"}
EPS = 1e-7


class LedgerError(ValueError):
    pass


def norm(value):
    return re.sub(r"[^a-z0-9]+", "", (value or "").strip().lower())


def number(value, field, row_num, default=None):
    if value is None or str(value).strip() == "":
        if default is not None:
            return default
        raise LedgerError(f"row {row_num}: missing {field}")
    raw = str(value).strip().replace(" ", "")
    if "," in raw and "." in raw:
        raw = raw.replace(",", "")
    try:
        result = float(raw)
    except ValueError as exc:
        raise LedgerError(f"row {row_num}: invalid {field} value {value!r}") from exc
    if not math.isfinite(result):
        raise LedgerError(f"row {row_num}: non-finite {field}")
    return result


def optional_number(value, field, row_num):
    if value is None or str(value).strip() == "":
        return None
    return number(value, field, row_num)


def parse_time(value, row_num):
    raw = (value or "").strip()
    for fmt in (None, "%Y.%m.%d %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y.%m.%d", "%Y-%m-%d", "%d.%m.%Y %H:%M:%S"):
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00")) if fmt is None else datetime.strptime(raw, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc)
        except ValueError:
            continue
    raise LedgerError(f"row {row_num}: unsupported timestamp {raw!r}")


def resolve_columns(fieldnames, required):
    if not fieldnames:
        raise LedgerError("CSV is missing a header")
    by_norm = {norm(name): name for name in fieldnames}
    result = {}
    for canonical, options in ALIASES.items():
        for option in options:
            if norm(option) in by_norm:
                result[canonical] = by_norm[norm(option)]
                break
    missing = [key for key in required if key not in result]
    if missing:
        raise LedgerError("missing required CSV columns: " + ", ".join(missing))
    return result


def read_deals(path):
    deals = []
    seen_deal_ids = set()
    with open(path, newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        cols = resolve_columns(reader.fieldnames, ("position_id", "time", "entry", "volume", "profit"))
        for row_num, row in enumerate(reader, 2):
            pid = str(row.get(cols["position_id"], "")).strip()
            entry = re.sub(r"[\s-]+", "_", str(row.get(cols["entry"], "")).strip().lower())
            if not pid:
                raise LedgerError(f"row {row_num}: blank position identifier")
            if entry not in IN | OUT | OUT_BY | INOUT:
                raise LedgerError(f"row {row_num}: unknown entry type {row.get(cols['entry'])!r}")
            volume = number(row.get(cols["volume"]), "volume", row_num)
            if volume < 0:
                raise LedgerError(f"row {row_num}: negative volume")
            deal_id = str(row.get(cols["deal_id"], "")).strip() if "deal_id" in cols else ""
            if deal_id and deal_id in seen_deal_ids:
                raise LedgerError(f"row {row_num}: duplicate deal identifier {deal_id!r}")
            if deal_id:
                seen_deal_ids.add(deal_id)
            item = {
                "deal_id": deal_id,
                "position_id": pid, "time": parse_time(row.get(cols["time"], ""), row_num),
                "entry": entry, "volume": volume,
                "profit": number(row.get(cols["profit"]), "profit", row_num),
                "commission": number(row.get(cols["commission"]) if "commission" in cols else None, "commission", row_num, 0.0),
                "swap": number(row.get(cols["swap"]) if "swap" in cols else None, "swap", row_num, 0.0),
                "fee": number(row.get(cols["fee"]) if "fee" in cols else None, "fee", row_num, 0.0),
                # Missing cost columns or blank per-deal values are unknown, not zero.
                "cashflows_complete": all(
                    key in cols and row.get(cols[key]) is not None and str(row.get(cols[key])).strip() != ""
                    for key in ("commission", "swap", "fee")
                ),
                "risk_cash": number(row.get(cols["risk_cash"]) if "risk_cash" in cols else None, "risk_cash", row_num, 0.0),
                "lane": str(row.get(cols["lane"], "")).strip().upper() if "lane" in cols else "",
                "symbol": str(row.get(cols["symbol"], "")).strip().upper() if "symbol" in cols else "",
                "strategy": str(row.get(cols["strategy"], "")).strip().upper() if "strategy" in cols else "",
                "regime": str(row.get(cols["regime"], "")).strip().upper() if "regime" in cols else "",
                "decision_id": (str(row.get(cols["decision_id"], "")).strip() if "decision_id" in cols and str(row.get(cols["decision_id"], "")).strip() not in {"", "0"} else ""),
                "requested_price": optional_number(row.get(cols["requested_price"]) if "requested_price" in cols else None, "requested_price", row_num),
                "slippage_points": optional_number(row.get(cols["slippage_points"]) if "slippage_points" in cols else None, "slippage_points", row_num),
                "slippage_cost_cash": optional_number(row.get(cols["slippage_cost_cash"]) if "slippage_cost_cash" in cols else None, "slippage_cost_cash", row_num),
                "slippage_known": (str(row.get(cols["slippage_known"], "")).strip().lower() in {"1", "true", "yes"} if "slippage_known" in cols else False),
                "source_row": row_num,
            }
            if item["risk_cash"] < 0.0:
                raise LedgerError(f"row {row_num}: risk_cash cannot be negative")
            if item["slippage_known"]:
                if item["requested_price"] is None or item["requested_price"] <= 0:
                    raise LedgerError(f"row {row_num}: known slippage requires a positive requested_price")
                if item["slippage_points"] is None or item["slippage_cost_cash"] is None:
                    raise LedgerError(f"row {row_num}: known slippage requires points and cash cost")
                if item["slippage_cost_cash"] < 0:
                    raise LedgerError(f"row {row_num}: slippage_cost_cash cannot be negative")
            else:
                item["requested_price"] = None
                item["slippage_points"] = None
                item["slippage_cost_cash"] = None
            deals.append(item)
    if not deals:
        raise LedgerError("CSV contains no deal rows")
    return deals


def read_open_ids(path):
    if not path:
        return set()
    with open(path, newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        cols = resolve_columns(reader.fieldnames, ("position_id",))
        return {str(row.get(cols["position_id"], "")).strip() for row in reader if str(row.get(cols["position_id"], "")).strip()}


def reconstruct_positions(deals, open_ids=None):
    grouped = defaultdict(list)
    for deal in deals:
        grouped[deal["position_id"]].append(deal)
    ignored = {"open_position": 0, "incomplete_volume": 0, "inout_ambiguous": 0, "incomplete_cashflows": 0}
    positions = []
    for pid, rows in grouped.items():
        rows.sort(key=lambda r: (r["time"], r["source_row"]))
        if pid in (open_ids or set()):
            ignored["open_position"] += 1
            continue
        if any(r["entry"] in INOUT for r in rows):
            ignored["inout_ambiguous"] += 1
            continue
        entries = [r for r in rows if r["entry"] in IN]
        exits = [r for r in rows if r["entry"] in OUT | OUT_BY]
        opened = sum(r["volume"] for r in entries)
        closed = sum(r["volume"] for r in exits)
        tolerance = max(EPS, opened * 1e-5)
        if not entries or not exits or opened <= 0 or closed + tolerance < opened:
            ignored["incomplete_volume"] += 1
            continue
        # Validate the position's volume path, not only its final totals. A CSV
        # with an exit before any opening fill or an over-close followed by a
        # later opening could otherwise pass a simple sum(open) == sum(close).
        live_volume = 0.0
        invalid_path = False
        for row in rows:
            if row["entry"] in IN:
                live_volume += row["volume"]
            elif row["entry"] in OUT | OUT_BY:
                if row["volume"] > live_volume + tolerance:
                    invalid_path = True
                    break
                live_volume -= row["volume"]
                if live_volume < 0.0 and abs(live_volume) <= tolerance:
                    live_volume = 0.0
        if invalid_path or abs(live_volume) > tolerance:
            ignored["incomplete_volume"] += 1
            continue
        # Do not calculate a supposedly net outcome when any deal-level cost
        # component is absent. A blank commission/swap/fee is not evidence of zero.
        if any(not row.get("cashflows_complete", True) for row in rows):
            ignored["incomplete_cashflows"] += 1
            continue
        # The native MT5 exporter records risk_cash per opening deal/fill.
        # Partial entry fills therefore carry separate risk amounts; sum them
        # to recover position-level initial risk. Exit rows may repeat a legacy
        # risk value, so they are deliberately excluded from this aggregation.
        entry_risks = [r["risk_cash"] for r in entries]
        risk_cash_complete = bool(entry_risks) and all(value > 0.0 for value in entry_risks)
        position_risk_cash = sum(entry_risks) if risk_cash_complete else None
        lanes = {r["lane"] for r in rows if r.get("lane")}
        if len(lanes) > 1:
            raise LedgerError(f"position {pid}: conflicting lane labels {sorted(lanes)}")
        symbols = {r["symbol"] for r in rows if r.get("symbol")}
        strategies = {r["strategy"] for r in rows if r.get("strategy")}
        regimes = {r["regime"] for r in rows if r.get("regime")}
        decisions = {r["decision_id"] for r in rows if r.get("decision_id")}
        if len(symbols) > 1:
            raise LedgerError(f"position {pid}: conflicting symbol labels {sorted(symbols)}")
        if len(strategies) > 1:
            raise LedgerError(f"position {pid}: conflicting strategy labels {sorted(strategies)}")
        if len(regimes) > 1:
            raise LedgerError(f"position {pid}: conflicting regime labels {sorted(regimes)}")
        if len(decisions) > 1:
            raise LedgerError(f"position {pid}: conflicting decision IDs {sorted(decisions)}")
        net = sum(r["profit"] + r["commission"] + r["swap"] + r["fee"] for r in rows)
        positions.append({
            "position_id": pid, "opened_at": min(r["time"] for r in entries),
            "closed_at": max(r["time"] for r in exits), "opening_volume": opened,
            "closing_volume": closed, "rows": len(rows), "exit_rows": len(exits),
            "gross_profit": sum(r["profit"] for r in rows),
            "commission": sum(r["commission"] for r in rows),
            "swap": sum(r["swap"] for r in rows), "fee": sum(r["fee"] for r in rows),
            "net_pnl": net, "risk_cash": position_risk_cash,
            "lane": next(iter(lanes), "UNTAGGED"),
            "symbol": next(iter(symbols), "UNKNOWN"),
            "strategy": next(iter(strategies), "UNTAGGED"),
            "regime": next(iter(regimes), "UNTAGGED"),
            "decision_id": next(iter(decisions), ""),
            "slippage_complete": all(r.get("slippage_known", False) for r in rows),
            "slippage_cost_cash": (sum(r["slippage_cost_cash"] for r in rows) if all(r.get("slippage_known", False) for r in rows) else None),
            "volume_weighted_slippage_points": (sum(r["slippage_points"] * r["volume"] for r in rows) / sum(r["volume"] for r in rows) if rows and all(r.get("slippage_known", False) for r in rows) and sum(r["volume"] for r in rows) > 0 else None),
        })
    positions.sort(key=lambda p: (p["closed_at"], p["position_id"]))
    return positions, ignored


def wilson_interval(successes: int, trials: int, z: float = 1.959963984540054):
    """Two-sided 95% Wilson score interval for a binomial proportion."""
    if trials <= 0:
        return None
    if successes < 0 or successes > trials:
        raise LedgerError("wins must be between zero and the number of non-breakeven positions")
    proportion = successes / trials
    z2 = z * z
    denominator = 1.0 + z2 / trials
    center = (proportion + z2 / (2.0 * trials)) / denominator
    margin = (
        z * math.sqrt((proportion * (1.0 - proportion) / trials) + z2 / (4.0 * trials * trials))
        / denominator
    )
    return {
        "lower_pct": round(100.0 * max(0.0, center - margin), 2),
        "upper_pct": round(100.0 * min(1.0, center + margin), 2),
        "method": "wilson_score_95",
    }


def _streak_diagnostics(positions):
    """Summarize chronological completed-position win/loss runs; flats break a run."""
    ordered = sorted(positions, key=lambda p: (p["closed_at"], p["position_id"]))
    max_wins = max_losses = current_wins = current_losses = 0
    win_streak_count = loss_streak_count = 0
    win_streak_lengths = {}
    loss_streak_lengths = {}
    current_outcome = "none"
    current_length = 0

    def close_run(outcome, length):
        if outcome == "win" and length:
            win_streak_lengths[length] = win_streak_lengths.get(length, 0) + 1
        elif outcome == "loss" and length:
            loss_streak_lengths[length] = loss_streak_lengths.get(length, 0) + 1

    for position in ordered:
        pnl = position["net_pnl"]
        outcome = "win" if pnl > EPS else "loss" if pnl < -EPS else "flat"
        if outcome == current_outcome and outcome in {"win", "loss"}:
            current_length += 1
        else:
            close_run(current_outcome, current_length)
            current_outcome = outcome
            current_length = 1 if outcome in {"win", "loss"} else 0
        if outcome == "win":
            current_wins = current_length
            current_losses = 0
            max_wins = max(max_wins, current_wins)
        elif outcome == "loss":
            current_losses = current_length
            current_wins = 0
            max_losses = max(max_losses, current_losses)
        else:
            current_wins = current_losses = 0
    close_run(current_outcome, current_length)
    win_streak_count = sum(win_streak_lengths.values())
    loss_streak_count = sum(loss_streak_lengths.values())
    return {
        "max_consecutive_wins": max_wins,
        "max_consecutive_losses": max_losses,
        "win_streak_count": win_streak_count,
        "loss_streak_count": loss_streak_count,
        "win_streak_lengths": {str(k): win_streak_lengths[k] for k in sorted(win_streak_lengths)},
        "loss_streak_lengths": {str(k): loss_streak_lengths[k] for k in sorted(loss_streak_lengths)},
        "current_streak_outcome": current_outcome,
        "current_streak_length": current_length,
        "current_consecutive_wins": current_wins,
        "current_consecutive_losses": current_losses,
    }


def calculate_metrics(positions, initial_balance=10000.0, ignored=None):
    if not math.isfinite(initial_balance) or initial_balance <= 0:
        raise LedgerError("initial balance must be finite and positive")
    wins = [p for p in positions if p["net_pnl"] > EPS]
    losses = [p for p in positions if p["net_pnl"] < -EPS]
    flats = [p for p in positions if abs(p["net_pnl"]) <= EPS]
    gross_win = sum(p["net_pnl"] for p in wins)
    gross_loss = abs(sum(p["net_pnl"] for p in losses))
    pnl = sum(p["net_pnl"] for p in positions)
    streaks = _streak_diagnostics(positions)
    balance, peak, max_dd, max_dd_pct = initial_balance, initial_balance, 0.0, 0.0
    equity = [{"time": None, "balance": initial_balance, "position_id": None}]
    for p in positions:
        balance += p["net_pnl"]
        peak = max(peak, balance)
        dd = peak - balance
        dd_pct = 100 * dd / peak if peak > 0 else (100.0 if dd > 0 else 0.0)
        max_dd, max_dd_pct = max(max_dd, dd), max(max_dd_pct, dd_pct)
        equity.append({"time": p["closed_at"].isoformat(), "balance": round(balance, 8), "position_id": p["position_id"]})
    lanes = {}
    for lane in sorted({p["lane"] for p in positions}):
        rows = [p for p in positions if p["lane"] == lane]
        lane_w = [p for p in rows if p["net_pnl"] > EPS]
        lane_l = [p for p in rows if p["net_pnl"] < -EPS]
        lp = sum(p["net_pnl"] for p in lane_w)
        ll = abs(sum(p["net_pnl"] for p in lane_l))
        lane_streaks = _streak_diagnostics(rows)
        lane_r_w = [p["net_pnl"] / p["risk_cash"] for p in lane_w if p.get("risk_cash") and p["risk_cash"] > 0]
        lane_r_l = [-p["net_pnl"] / p["risk_cash"] for p in lane_l if p.get("risk_cash") and p["risk_cash"] > 0]
        lane_avg_win_r = sum(lane_r_w) / len(lane_r_w) if lane_r_w else None
        lane_avg_loss_r = sum(lane_r_l) / len(lane_r_l) if lane_r_l else None
        lanes[lane] = {
            "positions": len(rows),
            "wins": len(lane_w),
            "losses": len(lane_l),
            "net_pnl": round(sum(p["net_pnl"] for p in rows), 2),
            "expectancy_per_position": round(sum(p["net_pnl"] for p in rows) / len(rows), 4) if rows else None,
            "average_win": round(sum(p["net_pnl"] for p in lane_w) / len(lane_w), 2) if lane_w else None,
            "average_loss": round(sum(p["net_pnl"] for p in lane_l) / len(lane_l), 2) if lane_l else None,
            "average_win_R": round(lane_avg_win_r, 4) if lane_avg_win_r is not None else None,
            "average_loss_R_abs": round(lane_avg_loss_r, 4) if lane_avg_loss_r is not None else None,
            "payoff_ratio_R": round(lane_avg_win_r / lane_avg_loss_r, 4) if lane_avg_win_r is not None and lane_avg_loss_r is not None and lane_avg_loss_r > 0 else None,
            "max_consecutive_wins": lane_streaks["max_consecutive_wins"],
            "max_consecutive_losses": lane_streaks["max_consecutive_losses"],
            "win_streak_count": lane_streaks["win_streak_count"],
            "loss_streak_count": lane_streaks["loss_streak_count"],
            "win_streak_lengths": lane_streaks["win_streak_lengths"],
            "loss_streak_lengths": lane_streaks["loss_streak_lengths"],
            "current_streak_outcome": lane_streaks["current_streak_outcome"],
            "current_streak_length": lane_streaks["current_streak_length"],
            "win_rate_pct_excluding_flats": round(100 * len(lane_w) / (len(lane_w) + len(lane_l)), 2) if lane_w or lane_l else None,
            "profit_factor": round(lp / ll, 4) if ll else (None if not lp else "no_losses"),
        }
    r_positions = [p for p in positions if p.get("risk_cash") and p["risk_cash"] > 0]
    r_values = [p["net_pnl"] / p["risk_cash"] for p in r_positions]
    win_r = [p["net_pnl"] / p["risk_cash"] for p in wins if p.get("risk_cash") and p["risk_cash"] > 0]
    loss_r_abs = [-p["net_pnl"] / p["risk_cash"] for p in losses if p.get("risk_cash") and p["risk_cash"] > 0]
    avg_win_r = sum(win_r) / len(win_r) if win_r else None
    avg_loss_r_abs = sum(loss_r_abs) / len(loss_r_abs) if loss_r_abs else None
    payoff_ratio_r = avg_win_r / avg_loss_r_abs if avg_win_r is not None and avg_loss_r_abs is not None and avg_loss_r_abs > 0 else None
    break_even_win_rate = (
        100.0 * avg_loss_r_abs / (avg_win_r + avg_loss_r_abs)
        if avg_win_r is not None and avg_loss_r_abs is not None and avg_win_r + avg_loss_r_abs > 0
        else None
    )
    slippage_complete_positions = [p for p in positions if p.get("slippage_complete")]
    attributed_strategy = [p for p in positions if p.get("strategy") not in {"", "UNTAGGED", "UNKNOWN", "CONFLICT"}]
    attributed_regime = [p for p in positions if p.get("regime") not in {"", "UNTAGGED", "UNKNOWN", "CONFLICT"}]
    attributed_decision = [p for p in positions if p.get("decision_id")]
    by_symbol_strategy_regime = {}
    group_keys = sorted({
        (position.get("symbol", "UNKNOWN"), position.get("strategy", "UNTAGGED"),
         position.get("regime", "UNTAGGED"))
        for position in positions
    })
    for symbol, strategy, regime in group_keys:
        group = [
            position for position in positions
            if (position.get("symbol", "UNKNOWN"), position.get("strategy", "UNTAGGED"),
                position.get("regime", "UNTAGGED")) == (symbol, strategy, regime)
        ]
        group_wins = [position for position in group if position["net_pnl"] > EPS]
        group_losses = [position for position in group if position["net_pnl"] < -EPS]
        group_gross_win = sum(position["net_pnl"] for position in group_wins)
        group_gross_loss = abs(sum(position["net_pnl"] for position in group_losses))
        group_r = [
            position["net_pnl"] / position["risk_cash"]
            for position in group
            if position.get("risk_cash") and position["risk_cash"] > 0
        ]
        key = f"{symbol}|{strategy}|{regime}"
        by_symbol_strategy_regime[key] = {
            "symbol": symbol, "strategy": strategy, "regime": regime,
            "positions": len(group), "wins": len(group_wins),
            "losses": len(group_losses),
            "net_pnl": round(sum(position["net_pnl"] for position in group), 2),
            "expectancy_per_position": round(sum(position["net_pnl"] for position in group) / len(group), 4),
            "win_rate_pct_excluding_flats": round(100 * len(group_wins) / (len(group_wins) + len(group_losses)), 2)
                if group_wins or group_losses else None,
            "profit_factor": round(group_gross_win / group_gross_loss, 4)
                if group_gross_loss else (None if not group_gross_win else "no_losses"),
            "average_realized_R": round(sum(group_r) / len(group_r), 4) if group_r else None,
            "positions_with_risk_cash": len(group_r),
            "slippage_complete_positions": sum(1 for position in group if position.get("slippage_complete")),
            "slippage_unknown_positions": sum(1 for position in group if not position.get("slippage_complete")),
            "slippage_cost_cash_known_positions": (round(sum(position["slippage_cost_cash"] for position in group if position.get("slippage_complete")), 8) if any(position.get("slippage_complete") for position in group) else None),
        }

    return {
        "status": "completed" if positions else "no_complete_positions",
        "initial_balance": round(initial_balance, 2), "final_balance": round(balance, 2),
        "net_pnl": round(pnl, 2), "account_return_pct": round(100 * pnl / initial_balance, 4),
        "completed_positions": len(positions), "partial_exit_rows_collapsed": sum(max(0, p["exit_rows"] - 1) for p in positions),
        "wins": len(wins), "losses": len(losses), "breakeven_positions": len(flats),
        "position_win_rate_pct_including_flats": round(100 * len(wins) / len(positions), 2) if positions else None,
        "win_rate_pct_excluding_flats": round(100 * len(wins) / (len(wins) + len(losses)), 2) if wins or losses else None,
        "position_win_rate_95ci_pct": wilson_interval(len(wins), len(wins) + len(losses)),
        "win_rate_denominator_excludes_breakeven": True,
        "gross_profit": round(gross_win, 2), "gross_loss_abs": round(gross_loss, 2),
        "profit_factor": round(gross_win / gross_loss, 4) if gross_loss else (None if not gross_win else "no_losses"),
        "average_win": round(sum(p["net_pnl"] for p in wins) / len(wins), 2) if wins else None,
        "average_loss": round(sum(p["net_pnl"] for p in losses) / len(losses), 2) if losses else None,
        "average_win_R": round(avg_win_r, 4) if avg_win_r is not None else None,
        "average_loss_R_abs": round(avg_loss_r_abs, 4) if avg_loss_r_abs is not None else None,
        "payoff_ratio_R": round(payoff_ratio_r, 4) if payoff_ratio_r is not None else None,
        "break_even_win_rate_pct_from_avg_R": round(break_even_win_rate, 2) if break_even_win_rate is not None else None,
        "positions_with_win_risk_cash": len(win_r),
        "positions_with_loss_risk_cash": len(loss_r_abs),
        "average_position_pnl": round(pnl / len(positions), 2) if positions else None,
        "net_expectancy_per_completed_position": round(pnl / len(positions), 4) if positions else None,
        **streaks,
        "max_closed_position_drawdown_cash": round(max_dd, 2), "max_closed_position_drawdown_pct": round(max_dd_pct, 4),
        "average_realized_R": round(sum(r_values) / len(r_values), 4) if r_values else None,
        "positions_with_risk_cash": len(r_values),
        "positions_with_strategy_attribution": len(attributed_strategy),
        "strategy_attribution_coverage_pct": round(100.0 * len(attributed_strategy) / len(positions), 2) if positions else None,
        "positions_with_regime_attribution": len(attributed_regime),
        "regime_attribution_coverage_pct": round(100.0 * len(attributed_regime) / len(positions), 2) if positions else None,
        "positions_with_decision_attribution": len(attributed_decision),
        "decision_attribution_coverage_pct": round(100.0 * len(attributed_decision) / len(positions), 2) if positions else None,
        "slippage_complete_positions": len(slippage_complete_positions),
        "slippage_unknown_positions": len(positions) - len(slippage_complete_positions),
        "slippage_coverage_pct": round(100.0 * len(slippage_complete_positions) / len(positions), 2) if positions else None,
        "slippage_cost_cash_known_positions": (round(sum(p["slippage_cost_cash"] for p in slippage_complete_positions), 8) if slippage_complete_positions else None),
        "by_lane": lanes,
        "by_symbol_strategy_regime": by_symbol_strategy_regime, "ignored_groups": ignored or {},
        "drawdown_basis": "closed-position settlement sequence, not tick-level equity",
        "equity_curve": equity,
    }


def reject_reserved_oos_entries(deals: list[dict]) -> None:
    """Withhold every registered locked-OOS interval from the standard ledger CLI.

    Reservation files are immutable experiment records. A consumed interval remains
    withheld from ordinary research/training reports so it cannot be recycled as
    development data after its one-shot evaluation.
    """
    docs_path = Path(__file__).resolve().parents[1] / "docs"
    reservation_paths = sorted(docs_path.glob("LOCKED_OOS_RESERVATION_*.json"))
    if not reservation_paths:
        raise LedgerError(f"no locked-OOS reservation files found in {docs_path}")

    valid_statuses = {
        "reserved_unscored",
        "consumed_evaluation_started",
        "consumed_evaluation_complete",
    }
    intervals: list[tuple[datetime, datetime, str]] = []
    required_fields = {
        "schema_version",
        "reservation_id",
        "status",
        "locked_oos_start",
        "locked_oos_end",
        "maturity_end",
        "external_freshness_attestation_required",
    }

    def parse_reservation_time(value: object) -> datetime:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("reservation timestamps must be ISO-8601 strings")
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError("reservation timestamps must include a UTC offset")
        return parsed.astimezone(timezone.utc)

    for reservation_path in reservation_paths:
        try:
            reservation = json.loads(reservation_path.read_text(encoding="utf-8"))
            if not isinstance(reservation, dict) or set(reservation) != required_fields:
                raise ValueError("reservation has missing or unsupported fields")
            if reservation["schema_version"] != 1:
                raise ValueError("unsupported reservation schema")
            if not isinstance(reservation["reservation_id"], str) or not reservation["reservation_id"].strip():
                raise ValueError("reservation_id must be a non-empty string")
            if reservation["status"] not in valid_statuses:
                raise ValueError("reservation status is not an active or consumed lock")
            if reservation["external_freshness_attestation_required"] is not True:
                raise ValueError("external freshness attestation must remain required")

            start = parse_reservation_time(reservation["locked_oos_start"])
            end = parse_reservation_time(reservation["locked_oos_end"])
            maturity = parse_reservation_time(reservation["maturity_end"])
            if not start < end <= maturity:
                raise ValueError("invalid locked-OOS interval or maturity cut")
        except (
            OSError,
            UnicodeDecodeError,
            json.JSONDecodeError,
            AttributeError,
            KeyError,
            TypeError,
            ValueError,
        ) as exc:
            raise LedgerError(
                f"cannot validate locked-OOS reservation file: {reservation_path}"
            ) from exc

        intervals.append((start, end, reservation["reservation_id"]))

    for deal in deals:
        if deal.get("entry") in IN or deal.get("entry") in INOUT:
            trade_time = deal.get("time")
            if isinstance(trade_time, datetime):
                if trade_time.tzinfo is None or trade_time.utcoffset() is None:
                    raise LedgerError(
                        "deal timestamps must be timezone-aware to enforce locked-OOS protection"
                    )
                trade_time = trade_time.astimezone(timezone.utc)
                for start, end, reservation_id in intervals:
                    if start <= trade_time < end:
                        raise LedgerError(
                            "deal CSV includes entries from registered locked-OOS window "
                            f"{reservation_id} ({start.isoformat()} to {end.isoformat()}); "
                            "standard ledger CLI withholds these outcomes."
                        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deals_csv")
    parser.add_argument("--open-positions", help="optional CSV of current position IDs to exclude")
    parser.add_argument("--initial-balance", type=float, default=10000.0)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        deals = read_deals(args.deals_csv)
        reject_reserved_oos_entries(deals)
        positions, ignored = reconstruct_positions(deals, read_open_ids(args.open_positions))
        report = calculate_metrics(positions, args.initial_balance, ignored)
    except (OSError, LedgerError) as exc:
        print(f"position_ledger_metrics: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, indent=2, allow_nan=False))
    else:
        print("POSITION-LEVEL PERFORMANCE")
        print(f"Balance: {report['initial_balance']:.2f} -> {report['final_balance']:.2f}")
        print(f"Net P&L: {report['net_pnl']:+.2f} ({report['account_return_pct']:+.2f}%)")
        print(f"Closed positions: {report['completed_positions']} | partial exit rows collapsed: {report['partial_exit_rows_collapsed']}")
        print(f"Win rate (exclude flats): {report['win_rate_pct_excluding_flats']}% | Profit factor: {report['profit_factor']}")
        print(f"Average win/loss: {report['average_win']} / {report['average_loss']}")
        print(f"Closed-position drawdown: {report['max_closed_position_drawdown_cash']:.2f} ({report['max_closed_position_drawdown_pct']:.2f}%)")
        print("No accuracy or return target is inferred by this ledger; use the reported realized metrics.")
        print("Warning: drawdown is closed-position based, not tick-level equity drawdown.")
    return 0 if positions else 1


if __name__ == "__main__":
    raise SystemExit(main())
