#property strict
#include "../includes/Execution/PositionManagementPolicy.mqh"
#include "TestHarness.mqh"

int failures=0;
void AssertTrue(bool condition,string name)
  {
   if(!condition) { PrintFormat("FAIL: %s",name); failures++; }
   else PrintFormat("PASS: %s",name);
  }

void OnStart()
  {
   AssertTrue(ShouldTakePartialAtR(TS_FILLED,2.0,2.0),"filled position reaches partial target without a trailing-stop edit");
   AssertTrue(ShouldTakePartialAtR(TS_PROTECTED,2.5,2.0),"protected position reaches partial target");
   AssertTrue(!ShouldTakePartialAtR(TS_FILLED,1.99,2.0),"partial close does not occur below target");
   AssertTrue(!ShouldTakePartialAtR(TS_PARTIAL,3.0,2.0),"partial position cannot enter first partial path twice");
   AssertTrue(!ShouldTakePartialAtR(TS_RUNNER,3.0,2.0),"runner is not eligible for the first partial close");
   AssertTrue(!ShouldTakePartialAtR(TS_FILLED,3.0,0.0),"invalid partial target fails closed");
   AssertTrue(!ShouldTakePartialAtR(TS_PROTECTED,1.99,2.0),"protected position below partial target stays whole");
   AssertTrue(!ShouldTakePartialAtR(TS_CLOSED,3.0,2.0),"closed position is not eligible for partial close");
   AssertTrue(ClassifyEarlyResponse(0.20,0.90,0.50)==ERS_STRONG,"early positive acceptance is strong");
   AssertTrue(ClassifyEarlyResponse(-0.20,0.10,0.40)==ERS_FAILED,"negative signed response is failed");
   AssertTrue(ClassifyEarlyResponse(0.00,0.20,0.10)==ERS_NEUTRAL,"mixed response remains neutral");
   AssertTrue(ClassifyEarlyResponse(0.20,0.20,0.50)==ERS_FAILED,"adverse excursion dominance is failed");
   AssertTrue(ClassifyEarlyResponse(0.20,-0.10,0.20)==ERS_UNAVAILABLE,"negative excursion input fails closed");
   AssertTrue(ClassifyEarlyResponse(0.20,0.10,0.20)==ERS_NEUTRAL,"classifier is deterministic");
   PrintFormat("PositionManagementPolicy tests: %d failure(s)",failures);
   MidasTestFinish("PositionManagementPolicy-tests.txt",failures);
  }
