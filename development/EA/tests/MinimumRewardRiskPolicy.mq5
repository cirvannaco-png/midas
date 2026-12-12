#property strict
#include "../includes/Trading/RiskEngine.mqh"
#include "TestHarness.mqh"

int failures=0;
void AssertTrue(bool condition,string name)
  {
   if(!condition) { PrintFormat("FAIL: %s",name); failures++; }
   else PrintFormat("PASS: %s",name);
  }

TradeSetup MakeBuy()
  {
   TradeSetup s; ZeroMemory(s);
   s.active=true; s.type=ORDER_TYPE_BUY;
   s.stop_loss=99.0; s.tp1=100.5; s.tp2=102.0; s.final_tp=102.5;
   return s;
  }

TradeSetup MakeSell()
  {
   TradeSetup s; ZeroMemory(s);
   s.active=true; s.type=ORDER_TYPE_SELL;
   s.stop_loss=101.0; s.tp1=99.5; s.tp2=98.0; s.final_tp=97.5;
   return s;
  }

void OnStart()
  {
   CRiskEngine risk;
   TradeSetup buy=MakeBuy();
   AssertTrue(risk.ValidateSetupAtEntry(buy,100.0,2.5,0.0,1.0),
              "BUY 2.5R final target passes with ordered partial targets");
   buy.final_tp=102.49;
   AssertTrue(!risk.ValidateSetupAtEntry(buy,100.0,2.5,0.0,1.0),
              "BUY final target below 2.5R fails");

   buy=MakeBuy(); buy.tp1=buy.final_tp;
   AssertTrue(!risk.ValidateSetupAtEntry(buy,100.0,2.5,0.0,1.0),
              "BUY TP1 equal to final target fails");
   buy=MakeBuy(); buy.tp1=102.6;
   AssertTrue(!risk.ValidateSetupAtEntry(buy,100.0,2.5,0.0,1.0),
              "BUY TP1 beyond final target fails");
   buy=MakeBuy(); buy.tp2=buy.final_tp;
   AssertTrue(!risk.ValidateSetupAtEntry(buy,100.0,2.5,0.0,1.0),
              "BUY TP2 equal to final target fails");
   buy=MakeBuy(); buy.tp2=102.6;
   AssertTrue(!risk.ValidateSetupAtEntry(buy,100.0,2.5,0.0,1.0),
              "BUY TP2 beyond final target fails");
   buy=MakeBuy(); buy.tp2=100.4;
   AssertTrue(!risk.ValidateSetupAtEntry(buy,100.0,2.5,0.0,1.0),
              "BUY reversed TP1/TP2 order fails");
   buy=MakeBuy(); buy.tp2=0.0;
   AssertTrue(risk.ValidateSetupAtEntry(buy,100.0,2.5,0.0,1.0),
              "BUY TP2 may be disabled while TP1 remains before final target");

   TradeSetup sell=MakeSell();
   AssertTrue(risk.ValidateSetupAtEntry(sell,100.0,2.5,0.0,1.0),
              "SELL 2.5R final target passes with ordered partial targets");
   sell.final_tp=97.51;
   AssertTrue(!risk.ValidateSetupAtEntry(sell,100.0,2.5,0.0,1.0),
              "SELL final target below 2.5R fails");

   sell=MakeSell(); sell.tp1=sell.final_tp;
   AssertTrue(!risk.ValidateSetupAtEntry(sell,100.0,2.5,0.0,1.0),
              "SELL TP1 equal to final target fails");
   sell=MakeSell(); sell.tp1=97.4;
   AssertTrue(!risk.ValidateSetupAtEntry(sell,100.0,2.5,0.0,1.0),
              "SELL TP1 beyond final target fails");
   sell=MakeSell(); sell.tp2=sell.final_tp;
   AssertTrue(!risk.ValidateSetupAtEntry(sell,100.0,2.5,0.0,1.0),
              "SELL TP2 equal to final target fails");
   sell=MakeSell(); sell.tp2=97.4;
   AssertTrue(!risk.ValidateSetupAtEntry(sell,100.0,2.5,0.0,1.0),
              "SELL TP2 beyond final target fails");
   sell=MakeSell(); sell.tp2=99.6;
   AssertTrue(!risk.ValidateSetupAtEntry(sell,100.0,2.5,0.0,1.0),
              "SELL reversed TP1/TP2 order fails");
   sell=MakeSell(); sell.tp2=0.0;
   AssertTrue(risk.ValidateSetupAtEntry(sell,100.0,2.5,0.0,1.0),
              "SELL TP2 may be disabled while TP1 remains before final target");

   MidasTestFinish("MinimumRewardRiskPolicy-tests.txt",failures);
  }
