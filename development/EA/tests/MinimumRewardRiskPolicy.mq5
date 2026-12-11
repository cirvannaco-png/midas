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
              "BUY final target exactly 2.5R passes with earlier partial targets");
   buy.final_tp=102.49;
   AssertTrue(!risk.ValidateSetupAtEntry(buy,100.0,2.5,0.0,1.0),
              "BUY final target below 2.5R fails");

   TradeSetup sell=MakeSell();
   AssertTrue(risk.ValidateSetupAtEntry(sell,100.0,2.5,0.0,1.0),
              "SELL final target exactly 2.5R passes with earlier partial targets");
   sell.final_tp=97.51;
   AssertTrue(!risk.ValidateSetupAtEntry(sell,100.0,2.5,0.0,1.0),
              "SELL final target below 2.5R fails");
   MidasTestFinish("MinimumRewardRiskPolicy-tests.txt",failures);
  }
