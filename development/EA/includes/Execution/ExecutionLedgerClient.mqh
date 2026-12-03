//+------------------------------------------------------------------+
//| Execution/ExecutionLedgerClient.mqh                              |
//| Fail-closed HTTP client for bridge-side durable execution state. |
//+------------------------------------------------------------------+
#ifndef MIDAS_EXECUTIONLEDGERCLIENT_MQH
#define MIDAS_EXECUTIONLEDGERCLIENT_MQH

class CExecutionLedgerClient
  {
private:
   string m_baseUrl;
   string m_apiKey;
   string m_portfolioKey;
   string m_instanceKey;
   int    m_timeoutMs;
   bool   m_ready;
   bool   m_healthVerified;
   bool   m_admissionHealthy;

   string JsonSafe(string value)
     {
      // Keep identifiers JSON-safe. Server names/symbols should not contain
      // these characters, but sanitizing them prevents malformed request JSON.
      StringReplace(value,"\\","/");
      StringReplace(value,"\"","'");
      StringReplace(value,"\r"," ");
      StringReplace(value,"\n"," ");
      return value;
     }

   bool PostJson(const string path,const string &payload,const string expectedResponseToken="")
     {
      if(!m_ready) return false;

      char data[];
      int len=StringToCharArray(payload,data,0,WHOLE_ARRAY,CP_UTF8);
      if(len>0)
         ArrayResize(data,len-1); // remove the terminal NUL; HTTP body is UTF-8 JSON
      else
         ArrayResize(data,0);

      char result[];
      string resultHeaders;
      string headers="Content-Type: application/json\r\nX-API-Key: "+m_apiKey+"\r\n";
      ResetLastError();
      int status=WebRequest("POST",m_baseUrl+path,headers,m_timeoutMs,data,result,resultHeaders);
      if(status==-1)
        {
         m_healthVerified=false;
         m_admissionHealthy=false;
         PrintFormat("Midas execution ledger: POST %s failed at transport layer (error=%d); do not assume broker outcome.",path,GetLastError());
         return false;
        }
      if(status<200 || status>=300)
        {
         m_healthVerified=false;
         m_admissionHealthy=false;
         PrintFormat("Midas execution ledger: POST %s returned HTTP %d; response=%s",path,status,CharArrayToString(result));
         return false;
        }
      if(StringLen(expectedResponseToken)>0)
        {
         string responseBody=CharArrayToString(result,0,-1,CP_UTF8);
         if(StringFind(responseBody,expectedResponseToken)<0)
           {
            m_healthVerified=false;
            m_admissionHealthy=false;
            PrintFormat("Midas execution ledger: POST %s omitted required protocol confirmation; admission remains blocked. body=%s",path,responseBody);
            return false;
           }
        }
      return true;
     }

public:
    void Init(const string baseUrl,const string apiKey,const ulong magicNumber,int timeoutMs=5000)
      {
      m_baseUrl=baseUrl;
      while(StringLen(m_baseUrl)>0 && StringSubstr(m_baseUrl,StringLen(m_baseUrl)-1,1)=="/")
         m_baseUrl=StringSubstr(m_baseUrl,0,StringLen(m_baseUrl)-1);
      m_apiKey=apiKey;
      m_timeoutMs=MathMax(1000,timeoutMs);
      m_portfolioKey="";
      m_instanceKey="";
      m_ready=false;
      m_healthVerified=false;
      m_admissionHealthy=false;

       if(StringLen(m_baseUrl)<8 || StringLen(m_apiKey)==0)
         {
          Print("Midas execution ledger: base URL or bridge API key missing; remote execution ledger is not ready.");
          return;
         }

      string server=JsonSafe(AccountInfoString(ACCOUNT_SERVER));
      string login=IntegerToString((long)AccountInfoInteger(ACCOUNT_LOGIN));
      string magicText=IntegerToString((long)magicNumber);
      // One account-wide Midas book: all symbols and Midas instances share the
      // same broker-server/account key, regardless of chart magic number.
      m_portfolioKey=server+":"+login+":midas";
      // Keep idempotency keys instance-scoped even though risk admission is
      // account-scoped. ChartID prevents same-magic/same-symbol chart collisions.
      m_instanceKey=magicText+":"+StringSubstr(JsonSafe(_Symbol),0,12)+":"+
                    IntegerToString((int)_Period)+":"+IntegerToString((long)ChartID());
      if(StringLen(m_portfolioKey)>96 || StringLen(m_instanceKey)>72)
        {
         Print("Midas execution ledger: account or instance key exceeds safe request-ID budget.");
         m_portfolioKey="";
         m_instanceKey="";
         return;
        }
      m_ready=true;
      // Configuration is not proof of bridge/database readiness, and a healthy
      // database is not proof of broker reconciliation. Keep both gates separate.
      m_healthVerified=false;
      m_admissionHealthy=false;
     }

   bool CheckHealth()
     {
      // Every fresh health probe closes admission until broker/history reconciliation
      // is completed and MarkReconciled() is called in the same lifecycle.
      m_healthVerified=false;
      m_admissionHealthy=false;
      // MetaTrader explicitly disallows WebRequest inside Strategy Tester agents.
      // Research backtests must run with the bridge disconnected and ledger admission
      // explicitly disabled; demo/live operation remains fail-closed by default.
      if((bool)MQLInfoInteger(MQL_TESTER))
        {
         m_admissionHealthy=false;
         Print("Midas execution ledger: WebRequest is unavailable in Strategy Tester; disable ledger enforcement only for isolated backtests.");
         return false;
        }
      if(!m_ready)
        {
         m_admissionHealthy=false;
         return false;
        }
      char data[];
      ArrayResize(data,0);
      char result[];
      string resultHeaders;
      string headers="X-API-Key: "+m_apiKey+"\r\n";
      ResetLastError();
      int status=WebRequest("GET",m_baseUrl+"/execution-ledger/health",headers,
                            m_timeoutMs,data,result,resultHeaders);
      if(status!=200)
        {
         m_admissionHealthy=false;
         PrintFormat("Midas execution ledger: authenticated health probe failed (HTTP=%d, error=%d); new entries remain blocked.",
                     status,GetLastError());
         return false;
        }
      string body=CharArrayToString(result,0,-1,CP_UTF8);
      string quote=CharToString(34);
      string readinessToken=quote+"execution_ledger"+quote+":"+quote+"ready"+quote;
      string schemaToken=quote+"ledger_schema"+quote+":"+quote+"ready"+quote;
      string marginToken=quote+"margin_admission_version"+quote+":"+quote+"midas-account-margin-v1"+quote;
      if(StringFind(body,readinessToken)<0 || StringFind(body,schemaToken)<0 || StringFind(body,marginToken)<0)
        {
         m_admissionHealthy=false;
         PrintFormat("Midas execution ledger: health response did not confirm execution_ledger=ready, ledger_schema=ready, and margin_admission_version=midas-account-margin-v1; body=%s",body);
         return false;
        }
      m_healthVerified=true;
      // Health alone never opens admission. Only a successful reconciliation may.
      m_admissionHealthy=false;
      return true;
     }

   bool Ready() const { return m_ready; }
   bool AdmissionReady() const { return (m_ready && m_healthVerified && m_admissionHealthy); }
   void RequireReconciliation()
     {
      m_healthVerified=false;
      m_admissionHealthy=false;
     }
   void MarkReconciled()
     {
      m_admissionHealthy=(m_ready && m_healthVerified);
     }
   string PortfolioKey() const { return m_portfolioKey; }

   string RequestIdForDecision(const long decisionId,const int legIndex)
     {
      return m_instanceKey+":decision:"+IntegerToString(decisionId)+":leg:"+IntegerToString(legIndex);
     }

   string RequestIdForPosition(const ulong positionIdentifier)
     {
      return "position:"+m_portfolioKey+":"+IntegerToString((long)positionIdentifier);
     }

   string RequestIdForPendingOrder(const ulong orderTicket)
     {
      return "pending:"+m_portfolioKey+":"+IntegerToString((long)orderTicket);
     }

   bool Reserve(const long decisionId,const int legIndex,const string signalId,
                const string symbol,const string direction,const double riskR,
                const double volatility,const double requiredMargin,const double freeMargin,
                const long marginSnapshotEpoch,const string accountCurrency,string &requestId)
     {
      requestId=RequestIdForDecision(decisionId,legIndex);
      if(!AdmissionReady() || StringLen(requestId)>128 || riskR<=0.0 ||
         !MathIsValidNumber(riskR) || volatility<0.0 || !MathIsValidNumber(volatility) ||
         requiredMargin<=0.0 || !MathIsValidNumber(requiredMargin) ||
         freeMargin<=0.0 || !MathIsValidNumber(freeMargin) || marginSnapshotEpoch<=0 ||
         StringLen(accountCurrency)<3 || StringLen(accountCurrency)>8)
         return false;
      string payload=StringFormat(
         "{\"portfolio_key\":\"%s\",\"request_id\":\"%s\",\"signal_id\":\"%s\",\"symbol\":\"%s\",\"direction\":\"%s\",\"risk_r\":%.8f,\"volatility\":%.8f,\"free_margin\":%.8f,\"required_margin\":%.8f,\"margin_snapshot_epoch\":%I64d,\"account_currency\":\"%s\",\"margin_admission_version\":\"midas-account-margin-v1\",\"factors\":{},\"max_heat_r\":3.0,\"requested_by\":\"MT5_EA\"}",
         JsonSafe(m_portfolioKey),JsonSafe(requestId),JsonSafe(signalId),
         JsonSafe(symbol),JsonSafe(direction),riskR,volatility,freeMargin,requiredMargin,
         marginSnapshotEpoch,JsonSafe(accountCurrency));
      string quote=CharToString(34);
      string versionToken=quote+"margin_admission_version"+quote+":"+quote+"midas-account-margin-v1"+quote;
      return PostJson("/execution-ledger/reserve",payload,versionToken);
     }

   bool Transition(const string requestId,const string state,const string resultJson="{}")
     {
      if(!m_ready || StringLen(requestId)==0 || StringLen(resultJson)==0) return false;
      string payload=StringFormat("{\"request_id\":\"%s\",\"state\":\"%s\",\"result\":%s}",
                                  JsonSafe(requestId),JsonSafe(state),resultJson);
      return PostJson("/execution-ledger/transition",payload);
     }

   bool SyncPosition(const ulong positionIdentifier,const ulong orderId,const ulong dealId,
                     const string symbol,const string direction,const double riskR,
                     const double volatility,const string evidenceRef,
                     const string requestIdOverride="",const double stopLoss=0.0,const double takeProfit=0.0)
     {
      if(!m_ready || positionIdentifier==0 || riskR<0.0 || !MathIsValidNumber(riskR)) return false;
      string requestId=requestIdOverride;
      if(StringLen(requestId)==0) requestId=RequestIdForPosition(positionIdentifier);
      string orderIdJson=(orderId>0)?StringFormat("\"%I64u\"",orderId):"null";
      string dealIdJson=(dealId>0)?StringFormat("\"%I64u\"",dealId):"null";
      string payload=StringFormat(
         "{\"portfolio_key\":\"%s\",\"request_id\":\"%s\",\"broker_position_id\":\"%I64u\",\"broker_order_id\":%s,\"broker_deal_id\":%s,\"symbol\":\"%s\",\"direction\":\"%s\",\"risk_r\":%.8f,\"volatility\":%.8f,\"factors\":{},\"evidence_ref\":\"%s\",\"stop_loss\":%.10f,\"take_profit\":%.10f}",
         JsonSafe(m_portfolioKey),JsonSafe(requestId),positionIdentifier,orderIdJson,dealIdJson,
         JsonSafe(symbol),JsonSafe(direction),riskR,MathMax(0.0,volatility),JsonSafe(evidenceRef),stopLoss,takeProfit);
      return PostJson("/execution-ledger/sync-position",payload);
     }

   bool SyncPendingOrder(const ulong orderTicket,const string symbol,const string direction,
                         const double riskR,const double volatility,const double requiredMargin,
                         const string accountCurrency,const long marginSnapshotEpoch,
                         const string evidenceRef,const string requestIdOverride="")
     {
      if(!m_ready || orderTicket==0 || riskR<=0.0 || !MathIsValidNumber(riskR) ||
         requiredMargin<=0.0 || !MathIsValidNumber(requiredMargin) ||
         StringLen(accountCurrency)<3 || StringLen(accountCurrency)>8 || marginSnapshotEpoch<=0) return false;
      string requestId=requestIdOverride;
      if(StringLen(requestId)==0) requestId=RequestIdForPendingOrder(orderTicket);
      string payload=StringFormat(
         "{\"portfolio_key\":\"%s\",\"request_id\":\"%s\",\"broker_order_id\":\"%I64u\",\"symbol\":\"%s\",\"direction\":\"%s\",\"risk_r\":%.8f,\"volatility\":%.8f,\"required_margin\":%.8f,\"account_currency\":\"%s\",\"margin_snapshot_epoch\":%I64d,\"factors\":{},\"evidence_ref\":\"%s\"}",
         JsonSafe(m_portfolioKey),JsonSafe(requestId),orderTicket,
         JsonSafe(symbol),JsonSafe(direction),riskR,MathMax(0.0,volatility),
         requiredMargin,JsonSafe(accountCurrency),marginSnapshotEpoch,JsonSafe(evidenceRef));
      return PostJson("/execution-ledger/sync-pending-order",payload);
     }


   bool PreparePositionModification(const string eventId,const ulong positionIdentifier,
                                     const string symbol,const string direction,
                                     const double oldSL,const double oldTP,
                                     const double proposedSL,const double proposedTP,
                                     const string evidenceRef)
     {
      if(!AdmissionReady() || StringLen(eventId)==0 || positionIdentifier==0 ||
         oldSL<0.0 || oldTP<0.0 || proposedSL<=0.0 || proposedTP<0.0 ||
         !MathIsValidNumber(oldSL) || !MathIsValidNumber(oldTP) ||
         !MathIsValidNumber(proposedSL) || !MathIsValidNumber(proposedTP))
         return false;
      string payload=StringFormat(
         "{\"portfolio_key\":\"%s\",\"event_id\":\"%s\",\"broker_position_id\":\"%I64u\",\"symbol\":\"%s\",\"direction\":\"%s\",\"old_stop_loss\":%.10f,\"old_take_profit\":%.10f,\"proposed_stop_loss\":%.10f,\"proposed_take_profit\":%.10f,\"evidence_ref\":\"%s\",\"requested_by\":\"MT5_EA\"}",
         JsonSafe(m_portfolioKey),JsonSafe(eventId),positionIdentifier,JsonSafe(symbol),JsonSafe(direction),
         oldSL,oldTP,proposedSL,proposedTP,JsonSafe(evidenceRef));
      return PostJson("/execution-ledger/position-modification/prepare",payload);
     }

   bool ConfirmPositionModification(const string eventId,const double actualSL,const double actualTP,
                                    const double riskR,const double volatility,const string evidenceRef)
     {
      if(!m_ready || StringLen(eventId)==0 || actualSL<=0.0 || actualTP<0.0 ||
         riskR<0.0 || volatility<0.0 || !MathIsValidNumber(actualSL) ||
         !MathIsValidNumber(actualTP) || !MathIsValidNumber(riskR) || !MathIsValidNumber(volatility))
         return false;
      string payload=StringFormat(
         "{\"portfolio_key\":\"%s\",\"event_id\":\"%s\",\"actual_stop_loss\":%.10f,\"actual_take_profit\":%.10f,\"risk_r\":%.8f,\"volatility\":%.8f,\"evidence_ref\":\"%s\",\"requested_by\":\"MT5_EA\"}",
         JsonSafe(m_portfolioKey),JsonSafe(eventId),actualSL,actualTP,riskR,volatility,JsonSafe(evidenceRef));
      return PostJson("/execution-ledger/position-modification/confirm",payload);
     }

   bool UpdatePositionRisk(const ulong positionIdentifier,const string direction,
                           const double riskR,const double volatility,const string evidenceRef)
     {
      if(!m_ready || positionIdentifier==0 || riskR<0.0 || !MathIsValidNumber(riskR)) return false;
      string payload=StringFormat(
         "{\"portfolio_key\":\"%s\",\"broker_position_id\":\"%I64u\",\"direction\":\"%s\",\"risk_r\":%.8f,\"volatility\":%.8f,\"factors\":{},\"evidence_ref\":\"%s\"}",
         JsonSafe(m_portfolioKey),positionIdentifier,JsonSafe(direction),riskR,
         MathMax(0.0,volatility),JsonSafe(evidenceRef));
      return PostJson("/execution-ledger/position-risk",payload);
     }

   bool ClosePosition(const ulong positionIdentifier,const ulong closingDealId,const string evidenceRef,
                      const string requestIdOverride="")
     {
      if(!m_ready || positionIdentifier==0 || closingDealId==0) return false;
      string payload=StringFormat(
         "{\"portfolio_key\":\"%s\",\"request_id\":\"%s\",\"broker_position_id\":\"%I64u\",\"broker_deal_id\":\"%I64u\",\"evidence_ref\":\"%s\"}",
         JsonSafe(m_portfolioKey),JsonSafe(requestIdOverride),positionIdentifier,closingDealId,JsonSafe(evidenceRef));
      return PostJson("/execution-ledger/position-closed",payload);
     }


   bool SyncClosedPosition(const ulong positionIdentifier,const ulong closingDealId,const string evidenceRef,
                           const string requestIdOverride="")
     {
      if(!m_ready || positionIdentifier==0 || closingDealId==0) return false;
      string payload=StringFormat(
         "{\"portfolio_key\":\"%s\",\"request_id\":\"%s\",\"broker_position_id\":\"%I64u\",\"broker_deal_id\":\"%I64u\",\"evidence_ref\":\"%s\"}",
         JsonSafe(m_portfolioKey),JsonSafe(requestIdOverride),positionIdentifier,closingDealId,JsonSafe(evidenceRef));
      return PostJson("/execution-ledger/sync-closed-position",payload);
     }

   bool RecoverExpired()
     {
      return PostJson("/execution-ledger/recover-expired","{}");
     }


   bool DealEvent(const string requestId,const ulong dealId,const ulong orderId,
                  const ulong positionIdentifier,const string symbol,const string entryType,
                  const string dealType,const string positionDirection,const double volume,
                  const double price,const double profitCashflow,const double commissionCashflow,
                  const double swapCashflow,const double feeCashflow,const bool cashflowsKnown,
                  const bool positionOpen,const double remainingVolume,const double riskR,
                  const double volatility,const string evidenceRef)
     {
      if(!m_ready || StringLen(requestId)==0 || StringLen(requestId)>128 ||
         dealId==0 || positionIdentifier==0 || volume<=0.0 || price<=0.0 ||
         !MathIsValidNumber(volume) || !MathIsValidNumber(price) ||
         !MathIsValidNumber(profitCashflow) || !MathIsValidNumber(commissionCashflow) ||
         !MathIsValidNumber(swapCashflow) || !MathIsValidNumber(feeCashflow) ||
         !MathIsValidNumber(remainingVolume) || !MathIsValidNumber(riskR) ||
         !MathIsValidNumber(volatility) || remainingVolume<0.0 || riskR<0.0 || volatility<0.0)
         return false;
      if(positionOpen && (remainingVolume<=0.0 || riskR<0.0)) return false;
      string payload=StringFormat(
         "{\"portfolio_key\":\"%s\",\"request_id\":\"%s\",\"broker_deal_id\":\"%I64u\",\"broker_order_id\":\"%I64u\",\"broker_position_id\":\"%I64u\",\"symbol\":\"%s\",\"entry_type\":\"%s\",\"deal_type\":\"%s\",\"direction\":\"%s\",\"volume\":%.8f,\"price\":%.8f,\"profit_cashflow\":%.8f,\"commission_cashflow\":%.8f,\"swap_cashflow\":%.8f,\"fee_cashflow\":%.8f,\"cashflows_known\":%s,\"position_open\":%s,\"remaining_volume\":%.8f,\"risk_r\":%.8f,\"volatility\":%.8f,\"factors\":{},\"evidence_ref\":\"%s\"}",
         JsonSafe(m_portfolioKey),JsonSafe(requestId),dealId,orderId,positionIdentifier,
         JsonSafe(symbol),JsonSafe(entryType),JsonSafe(dealType),JsonSafe(positionDirection),
         volume,price,profitCashflow,commissionCashflow,swapCashflow,feeCashflow,
         cashflowsKnown?"true":"false",positionOpen?"true":"false",remainingVolume,
         riskR,volatility,JsonSafe(evidenceRef));
      return PostJson("/execution-ledger/deal-event",payload);
     }

   bool TerminalOrder(const ulong orderTicket,const string state,const string evidenceRef)
     {
      if(!m_ready || orderTicket==0 || (state!="CANCELLED" && state!="REJECTED")) return false;
      string payload=StringFormat(
         "{\"portfolio_key\":\"%s\",\"broker_order_id\":\"%I64u\",\"terminal_state\":\"%s\",\"evidence_ref\":\"%s\"}",
         JsonSafe(m_portfolioKey),orderTicket,JsonSafe(state),JsonSafe(evidenceRef));
      return PostJson("/execution-ledger/order-terminal",payload);
     }
  };

#endif
//+------------------------------------------------------------------+
