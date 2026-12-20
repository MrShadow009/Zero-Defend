# Live architecture

The original review's human verification step is preserved. The operating system and application gateway provide independent evidence streams. CPU and aggregate throughput signals are never attributed to a specific account automatically.

## Deployment and context DFD

```mermaid
flowchart TD
  Admin[Administrator] -->|Start or stop| API[Django REST]
  API --> Worker[Single local sampler]
  OS[Host OS] -->|psutil metrics and sockets| Worker
  Worker -->|Snapshot| Memory[(Rolling in-memory window)]
  Worker --> Detector[Rules and model]
  User[Signed-in user] --> Vault[Encrypted file gateway]
  Vault -->|Metadata only| Detector
  Detector --> DB[(Events and incidents)]
  API --> DB
  API --> Memory
  API -->|Authorized snapshots| UI[React console]
  Worker -->|Channels refresh signal| UI
```

## Detailed response DFD

```mermaid
flowchart TD
  Signal[Observed activity] --> Review((Review evidence))
  Review -->|Host only| Close((Close investigation))
  Review -->|Applicable gateway control| Proposal[(Proposal)]
  Proposal --> Approve((Administrator decision))
  Approve -->|Reject| History[(Audit records)]
  Approve -->|Approve| Install((Apply policy))
  Install --> Verify((Verify matching rule or session removal))
  Verify -->|Failure| Rollback((Rollback savepoint))
  Verify -->|Success| Active[(Enforced action)]
  Active --> Gateway((Authorize next request))
  Rollback --> History
  Gateway --> History
```

## UML class relationships

```mermaid
classDiagram
  User "*" -- "*" Group
  Resource ..> User
  Event "1" -- "0..1" Incident
  Incident "1" -- "*" Approval
  Approval "1" -- "0..1" Action
  Incident "0..1" -- "*" Audit
  Policy ..> Action
  Monitor --> Baseline
  Baseline ..> ReviewedSample
  Monitor ..> Event
```

## UML monitoring sequence

```mermaid
sequenceDiagram
  participant A as Administrator
  participant S as Django
  participant M as Monitor
  participant H as Host
  A->>S: Start Monitoring
  S->>M: Create one worker
  loop While running
    M->>H: Read usage and endpoint metadata
    H-->>M: Measurements and visibility gaps
    M->>M: Calculate rates and evaluate signals
    M-->>A: WebSocket refresh
    A->>S: Fetch authenticated state
  end
  A->>S: Stop Monitoring
  S->>M: Cancel and join
  S-->>A: Frozen snapshot
```

The snapshot holds up to 300 samples and the latest process and socket lists. Network deltas exclude newly appeared interfaces until another reading. Negative counter changes are clamped to zero. The disk reading refers to the home volume root. An OS sandbox, VPN, virtual machine or container can affect attribution, visibility and totals.
