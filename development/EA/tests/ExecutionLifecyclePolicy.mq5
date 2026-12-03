//+------------------------------------------------------------------+
//| ExecutionLifecyclePolicy.mq5                                     |
//| Deterministic lifecycle/recovery tests; no broker orders.         |
//+------------------------------------------------------------------+
#property strict
#property version "1.00"

#include "../includes/Execution/TradeStateMachine.mqh"
#include "../includes/Execution/PositionManagementPolicy.mqh"
#include "../includes/Recovery/RecoveryStatePolicy.mqh"
#include "TestHarness.mqh"

int failures=0;

void AssertTrue(const bool condition,const string name)
  {
   if(!condition) { PrintFormat("FAIL: %s",name); failures++; }
   else PrintFormat("PASS: %s",name);
  }

void TestDirectionLifecycle(const bool isBuy,const long decisionId)
  {
   CTradeStateMachine machine;
   machine.Start(decisionId);
   AssertTrue(machine.State()==TS_DETECTED,"BUY/SELL lifecycle starts detected");
   AssertTrue(machine.Transition(TS_VALIDATED),"BUY/SELL setup validates");
   AssertTrue(machine.Transition(TS_PENDING),"BUY/SELL submitted order enters pending state");
   AssertTrue(machine.Transition(TS_FILLED),"BUY/SELL pending order fill is acknowledged");
   AssertTrue(machine.Transition(TS_PROTECTED),"BUY/SELL stop protection can be acknowledged");
   AssertTrue(machine.Transition(TS_PARTIAL),"BUY/SELL partial fill/close state is recorded");
   AssertTrue(machine.Transition(TS_RUNNER),"BUY/SELL remaining volume enters runner state");
   AssertTrue(machine.Transition(TS_CLOSED),"BUY/SELL runner can close");
   AssertTrue(machine.Transition(TS_ARCHIVED),"BUY/SELL closed position can be archived");
   AssertTrue(!machine.Transition(TS_FILLED),"BUY/SELL archived trade cannot resurrect");
  }

void TestPendingOrderCancellation()
  {
   CTradeStateMachine machine;
   machine.Start(3001);
   AssertTrue(machine.Transition(TS_VALIDATED),"pending-order path validates");
   AssertTrue(machine.Transition(TS_WAITING),"pending-order path enters waiting");
   AssertTrue(machine.Transition(TS_PENDING),"pending order is acknowledged by broker");
   AssertTrue(machine.Transition(TS_CANCELLED),"broker-cancelled pending order reaches terminal state");
   AssertTrue(!machine.Transition(TS_FILLED),"cancelled pending order cannot be resurrected as a fill");
  }

void TestRestartRecoveryInference()
  {
   // BUY: unchanged volume without a break-even stop restores as FILLED.
   AssertTrue(MidasInferRecoveredPositionState(1.0,1.0,1.1000,1.0950,true)==TS_FILLED,
              "BUY restart restores unprotected full position");
   // SELL: unchanged volume without a break-even stop restores as FILLED.
   AssertTrue(MidasInferRecoveredPositionState(1.0,1.0,1.1000,1.1050,false)==TS_FILLED,
              "SELL restart restores unprotected full position");
   AssertTrue(MidasInferRecoveredPositionState(1.0,1.0,1.1000,1.1000,true)==TS_PROTECTED,
              "BUY restart recognizes break-even-or-better stop");
   AssertTrue(MidasInferRecoveredPositionState(1.0,1.0,1.1000,1.1000,false)==TS_PROTECTED,
              "SELL restart recognizes break-even-or-better stop");
   AssertTrue(MidasInferRecoveredPositionState(1.0,0.4,1.1000,1.1000,true)==TS_RUNNER,
              "BUY partial volume after restart restores runner state");
   AssertTrue(MidasInferRecoveredPositionState(1.0,0.4,1.1000,1.1000,false)==TS_RUNNER,
              "SELL partial volume after restart restores runner state");
   AssertTrue(MidasInferRecoveredPositionState(1.0,1.0,1.1000,0.0,true)==TS_FILLED,
              "missing BUY stop fails closed to unprotected FILLED state");
   AssertTrue(MidasInferRecoveredPositionState(1.0,1.0,1.1000,0.0,false)==TS_FILLED,
              "missing SELL stop fails closed to unprotected FILLED state");

   CTradeStateMachine recovered;
   recovered.Start(3002);
   recovered.ForceState(MidasInferRecoveredPositionState(1.0,0.4,1.1000,1.1000,true));
   AssertTrue(recovered.State()==TS_RUNNER,"restart ForceState reconstructs partially closed runner");
   AssertTrue(recovered.Transition(TS_CLOSED),"recovered runner continues through legal close transition");
  }

void TestPartialCloseAndStopProtectionPolicy()
  {
   AssertTrue(ShouldTakePartialAtR(TS_FILLED,2.0,2.0),
              "filled position can take configured partial at target R");
   AssertTrue(ShouldTakePartialAtR(TS_PROTECTED,2.5,2.0),
              "protected position can take partial independently of stop-edit path");
   AssertTrue(!ShouldTakePartialAtR(TS_PARTIAL,3.0,2.0),
              "partial close cannot be executed twice");
   AssertTrue(!ShouldTakePartialAtR(TS_RUNNER,3.0,2.0),
              "runner cannot re-enter first partial-close path");
   AssertTrue(!ShouldTakePartialAtR(TS_CLOSED,3.0,2.0),
              "closed position cannot take partial");
  }

void OnStart()
  {
   TestDirectionLifecycle(true,3000);
   TestDirectionLifecycle(false,3001);
   TestPendingOrderCancellation();
   TestRestartRecoveryInference();
   TestPartialCloseAndStopProtectionPolicy();
   PrintFormat("ExecutionLifecyclePolicy tests: %d failure(s)",failures);
   MidasTestFinish("ExecutionLifecyclePolicy-tests.txt",failures);
  }
//+------------------------------------------------------------------+
