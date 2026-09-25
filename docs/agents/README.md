# Capability topology

## Status

**TARGET specification — not implemented.** CRM currently has no `agent_runtime`, LangGraph, Gemini SDK, Celery, Django Ninja, PostgreSQL/pgvector or target domain services. See [AI delivery status](../site/ai-delivery-status.md).

## Topology

```text
Django control plane
  Agent 0: deterministic policy/audit
  Agent 1: ingress/run/proposal coordination
            ↕ authenticated versioned contract
LLM sidecar
  Agent 2: knowledge retrieval
  Agent 6: staff copilot/conversation capability
  Agent 3: bounded operations capability
  Agent 4/5/7/8: deferred capabilities within nodes
```

Django is business truth. Sidecar owns no CRM database credential, ORM or ModelAdmin access. Capabilities do not call each other directly; sidecar returns a structured read result, draft, proposal, handoff request or failure.

## Status matrix

| Component | Status | Initial delivery mode |
|---|---|---|
| Agent 0 policy/audit | TARGET | blocks/records proposals; no business mutation |
| Agent 1 run/sidecar coordinator | TARGET | read-only shadow |
| Agent 2 knowledge | TARGET | local retrieval, citations, approved corpus |
| Agent 3 operations | TARGET | dedup and workflow proposals only |
| Agent 4 sales intelligence | TARGET | read-only explanations and recommendations |
| Agent 5 task capability | TARGET | memo/task drafts only |
| Agent 6 copilot/handoff | TARGET | internal drafts; no external send |
| Agent 7 VoIP | TARGET, Phase 3B | deferred |
| Agent 8 marketing | TARGET, later | draft/approval only |

## Shared gates

1. Authenticated actor and record authorization are derived server-side.
2. Tool schemas/version and action risk come from a static registry.
3. One durable proposal/execution ledger entry uses unique `(run_id, tool_call_id)`.
4. Required evidence has immutable source IDs/revisions.
5. Approval claims one proposal atomically; replay returns stored outcome.
6. Timeout after uncertain mutation enters `NEEDS_ATTENTION`; no blind retry.
7. PII is allowlisted/redacted before logs, checkpoints and provider context.
8. High-risk/external/destructive actions are never bounded-auto.

## Existing CRM seams

- Request flow: `crm/models/request.py:172`, `crm/site/requestadmin.py:256`.
- Deal flow: `crm/site/dealadmin.py:419`.
- Task rules: `tasks/models/task.py:53`, `tasks/models/task.py:78`.
- Knowledge sources: `help/models.py:89`, `crm/models/product.py:29`.
- Chat: `chat/models.py:12`.
- Quality event: `quality/models/transaction_quality.py:30`.
- VoIP webhook: `voip/views/voipwebhook.py:22`.
- Massmail: `massmail/utils/sendmassmail.py:82`.

## Spokes

- [Agent 0 policy](agent_0_supervisor.md)
- [Agent 1 coordinator](agent_1_orchestrator.md)
- [Agent 2 knowledge](agent_2_graphrag_knowledge.md)
- [Agent 3 operations](agent_3_operations.md)
- [Agent 4 sales intelligence](agent_4_sales_intelligence.md)
- [Agent 5 task capability](agent_5_task_management.md)
- [Agent 6 copilot](agent_6_omnichannel_copilot.md)
- [Agent 7 VoIP](agent_7_voip_telephony.md)
- [Agent 8 marketing](agent_8_marketing.md)
