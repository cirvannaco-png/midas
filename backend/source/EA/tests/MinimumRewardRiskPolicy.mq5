//+------------------------------------------------------------------+
//| EA/tests/MinimumRewardRiskPolicy.mq5                              |
//| Final-target R:R floor; TP1 and TP2 may remain earlier partials.  |
//+------------------------------------------------------------------+
#property strict

#include "../includes/Trading/RiskEngine.mqh"

TradeSetup MakeBuy()
  {
   TradeSetup s;
   ZeroMemory(s);
   s.active=true;
   s.type=ORDER_TYPE_BUY;
   s.stop_loss=99.0;
   s.tp1=100.5;
   s.tp2=102.0;
   s.final_tp=102.5;
   return s;
  }

TradeSetup MakeSell()
  {
   TradeSetup s;
   ZeroMemory(s);
   s.active=true;
   s.type=ORDER_TYPE_SELL;
   s.stop_loss=101.0;
   s.tp1=99.5;
   s.tp2=98.0;
   s.final_tp=97.5;
   return s;
  }

void OnStart()
  {
   CRiskEngine risk;
   bool ok=true;

   TradeSetup buy=MakeBuy();
   if(!risk.ValidateSetupAtEntry(buy,100.0,2.5,0.0,1.0))
     { Print("FAIL: BUY final target at exactly 2.5R must pass"); ok=false; }

   buy.final_tp=102.49;
   if(risk.ValidateSetupAtEntry(buy,100.0,2.5,0.0,1.0))
     { Print("FAIL: BUY final target below 2.5R must fail"); ok=false; }

   TradeSetup sell=MakeSell();
   if(!risk.ValidateSetupAtEntry(sell,100.0,2.5,0.0,1.0))
     { Print("FAIL: SELL final target at exactly 2.5R must pass"); ok=false; }

   sell.final_tp=97.51;
   if(risk.ValidateSetupAtEntry(sell,100.0,2.5,0.0,1.0))
     { Print("FAIL: SELL final target below 2.5R must fail"); ok=false; }

   if(!ok) ExpertRemove();
   else Print("PASS: minimum final-target reward/risk policy");
  }
//+------------------------------------------------------------------+
