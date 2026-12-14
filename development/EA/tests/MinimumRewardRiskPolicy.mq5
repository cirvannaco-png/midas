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
   s.stop_loss=99.0; s.tp1=101.0; s.tp2=102.5; s.final_tp=103.8;
   return s;
  }

TradeSetup MakeSell()
  {
   TradeSetup s; ZeroMemory(s);
   s.active=true; s.type=ORDER_TYPE_SELL;
   s.stop_loss=101.0; s.tp1=99.0; s.tp2=97.5; s.final_tp=96.2;
   return s;
  }

void OnStart()
  {
   CRiskEngine risk;
   TradeSetup buy=MakeBuy();
   AssertTrue(risk.ValidateSetupAtEntry(buy,100.0,3.8,0.0,1.0),
              "BUY 3.8R final target passes with ordered partial targets");
   buy.final_tp=103.79;
   AssertTrue(!risk.ValidateSetupAtEntry(buy,100.0,3.8,0.0,1.0),
              "BUY final target below 3.8R fails");

   buy=MakeBuy(); buy.tp1=buy.final_tp;
   AssertTrue(!risk.ValidateSetupAtEntry(buy,100.0,3.8,0.0,1.0),
              "BUY TP1 equal to final target fails");
   buy=MakeBuy(); buy.tp1=103.9;
   AssertTrue(!risk.ValidateSetupAtEntry(buy,100.0,3.8,0.0,1.0),
              "BUY TP1 beyond final target fails");
   buy=MakeBuy(); buy.tp2=buy.final_tp;
   AssertTrue(!risk.ValidateSetupAtEntry(buy,100.0,3.8,0.0,1.0),
              "BUY TP2 equal to final target fails");
   buy=MakeBuy(); buy.tp2=103.9;
   AssertTrue(!risk.ValidateSetupAtEntry(buy,100.0,3.8,0.0,1.0),
              "BUY TP2 beyond final target fails");
   buy=MakeBuy(); buy.tp2=100.5;
   AssertTrue(!risk.ValidateSetupAtEntry(buy,100.0,3.8,0.0,1.0),
              "BUY reversed TP1/TP2 order fails");
   buy=MakeBuy(); buy.tp2=0.0;
   AssertTrue(risk.ValidateSetupAtEntry(buy,100.0,3.8,0.0,1.0),
              "BUY TP2 may be disabled while TP1 remains before final target");

   TradeSetup sell=MakeSell();
   AssertTrue(risk.ValidateSetupAtEntry(sell,100.0,3.8,0.0,1.0),
              "SELL 3.8R final target passes with ordered partial targets");
   sell.final_tp=96.21;
   AssertTrue(!risk.ValidateSetupAtEntry(sell,100.0,3.8,0.0,1.0),
              "SELL final target below 3.8R fails");

   sell=MakeSell(); sell.tp1=sell.final_tp;
   AssertTrue(!risk.ValidateSetupAtEntry(sell,100.0,3.8,0.0,1.0),
              "SELL TP1 equal to final target fails");
   sell=MakeSell(); sell.tp1=96.1;
   AssertTrue(!risk.ValidateSetupAtEntry(sell,100.0,3.8,0.0,1.0),
              "SELL TP1 beyond final target fails");
   sell=MakeSell(); sell.tp2=sell.final_tp;
   AssertTrue(!risk.ValidateSetupAtEntry(sell,100.0,3.8,0.0,1.0),
              "SELL TP2 equal to final target fails");
   sell=MakeSell(); sell.tp2=96.1;
   AssertTrue(!risk.ValidateSetupAtEntry(sell,100.0,3.8,0.0,1.0),
              "SELL TP2 beyond final target fails");
   sell=MakeSell(); sell.tp2=99.5;
   AssertTrue(!risk.ValidateSetupAtEntry(sell,100.0,3.8,0.0,1.0),
              "SELL reversed TP1/TP2 order fails");
   sell=MakeSell(); sell.tp2=0.0;
   AssertTrue(risk.ValidateSetupAtEntry(sell,100.0,3.8,0.0,1.0),
              "SELL TP2 may be disabled while TP1 remains before final target");

   MidasTestFinish("MinimumRewardRiskPolicy-tests.txt",failures);
  }
