# Architecture Diagram

> Render this Mermaid diagram in any Mermaid viewer (GitHub renders it natively in `.md`).

```mermaid
flowchart TD
    U([User request]) --> RTR[Router Agent<br/>chain-of-thought intent + persona classify]

    RTR -->|confidence >= threshold| ELI[Elicitation Sub-agent<br/>JTBD jobs + constraints + weights]
    RTR -->|confidence < threshold| CLR[Clarifying question<br/>one decisive unknown]
    CLR --> ELI

    ELI --> H1[hook: post_elicit<br/>validate buyer_profile schema]
    H1 --> SCR[Scoring Sub-agent<br/>Kano must-be gate -> MCDA weighted]

    CAT[(phone_catalog.json)] -.lookup_phone_catalog.-> SCR
    SCR --> H2[hook: post_score<br/>min-candidates + spec_flag]
    H2 --> ECO{enable_ecosystem_tco?}
    ECO -->|yes| TCO[Ecosystem/TCO Sub-agent<br/>switching cost + TCO]
    ECO -->|no| REC
    TCO --> REC[Recommendation Sub-agent<br/>top_k + trade-offs + render]

    REC --> H3[hook: post_recommend<br/>guardrail_check + disclaimer + top_k]
    H3 --> OUT([Final Recommendation<br/>scored-recommendation JSON + Markdown])

    ERR[on_error hook<br/>graceful fallback] -.any sub-agent exception.-> OUT

    classDef agent fill:#e3f2fd,stroke:#1976d2;
    classDef hook fill:#fff3e0,stroke:#f57c00;
    classDef store fill:#e8f5e9,stroke:#388e3c;
    class RTR,ELI,SCR,TCO,REC,CLR agent;
    class H1,H2,H3,ERR hook;
    class CAT store;
```

## Data flow summary
1. **Router** classifies intent + persona and decides whether to ask one clarifying question or proceed.
2. **Elicitation** produces a schema-validated `buyer_profile`.
3. **Scoring** applies the Kano must-be gate, then weighted MCDA over catalog candidates.
4. **Ecosystem/TCO** (gated by feature flag) computes switching cost + TCO per surviving candidate.
5. **Recommendation** picks top_k, renders symmetric trade-offs, injects disclaimer.
6. **Hooks** enforce validation/guardrails at each boundary; **on_error** degrades gracefully.
```
