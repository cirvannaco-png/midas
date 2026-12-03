//+------------------------------------------------------------------+
//| Execution/PositionManagementPolicy.mqh                            |
//| Pure policy helpers for independently testable position handling. |
//+------------------------------------------------------------------+
#ifndef POSITIONMANAGEMENTPOLICY_MQH
#define POSITIONMANAGEMENTPOLICY_MQH

#include "../Core/Config.mqh"
#include "TradeStateMachine.mqh"

// Frozen research classifier. Observational only: it must never submit orders.
ENUM_EARLY_RESPONSE_STATE ClassifyEarlyResponse(const double signedATR,const double mfeATR,const double maeATR)
  {
   if(!MathIsValidNumber(signedATR) || !MathIsValidNumber(mfeATR) ||
      !MathIsValidNumber(maeATR) || mfeATR<0.0 || maeATR<0.0)
      return ERS_UNAVAILABLE;
   if(signedATR<=-0.15 || maeATR>=mfeATR+0.15)
      return ERS_FAILED;
   if(signedATR>=0.15 && mfeATR>=0.8*maeATR)
      return ERS_STRONG;
   return ERS_NEUTRAL;
  }

// Partial profit-taking is an exit policy, not a side effect of trailing
// stop modification. A filled position can reach its partial target even
// when dynamic trailing is disabled or a broker rejects a stop edit.
// Recovery must restore trade state and remaining volume before this policy
// is evaluated; this helper intentionally does not infer broker fills.
bool ShouldTakePartialAtR(ENUM_TRADE_STATE state,double r,double partialAtR)
  {
   if(!MathIsValidNumber(r) || !MathIsValidNumber(partialAtR)) return false;
   if(partialAtR<=0.0 || r<partialAtR) return false;
   return (state==TS_FILLED || state==TS_PROTECTED);
  }

#endif
//+------------------------------------------------------------------+
