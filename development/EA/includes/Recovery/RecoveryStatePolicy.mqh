//+------------------------------------------------------------------+
//| RecoveryStatePolicy.mqh                                          |
//| Pure state reconstruction from broker volume/SL evidence.        |
//+------------------------------------------------------------------+
#ifndef MIDAS_RECOVERY_STATE_POLICY_MQH
#define MIDAS_RECOVERY_STATE_POLICY_MQH

#include "../Execution/TradeStateMachine.mqh"

ENUM_TRADE_STATE MidasInferRecoveredPositionState(const double submittedVolume,
                                                   const double currentVolume,
                                                   const double entryPrice,
                                                   const double currentSL,
                                                   const bool isBuy)
  {
   bool partialTaken=(submittedVolume>0.0 && currentVolume<submittedVolume-0.0000001);
   bool atOrPastBreakEven=isBuy?(currentSL>=entryPrice-0.0000001):(currentSL<=entryPrice+0.0000001);
   if(currentSL==0.0) atOrPastBreakEven=false;
   if(partialTaken) return TS_RUNNER;
   if(atOrPastBreakEven) return TS_PROTECTED;
   return TS_FILLED;
  }

#endif
//+------------------------------------------------------------------+
