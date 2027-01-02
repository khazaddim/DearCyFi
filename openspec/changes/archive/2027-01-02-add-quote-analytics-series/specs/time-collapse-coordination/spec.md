## ADDED Requirements

### Requirement: Explicit Elapsed-Time-Only Chart Policy

DearCyFi SHALL offer an opt-in runtime policy that retains elapsed time.
While active it SHALL disable collapse activation in the context menu and
reject direct collapse requests and collapsed snapshot restoration with clear
feedback before changing chart state. Opening an uncollapsed snapshot SHALL
NOT enable collapse. Default charts SHALL retain all existing collapse
behavior.

#### Scenario: Preserve elapsed time in an inspection pane
- **GIVEN** an inspection pane configured to stay on elapsed time with a registered source
- **WHEN** a host calls either collapse method or attempts to open a collapsed snapshot
- **THEN** the pane reports that collapse is unavailable and keeps the existing data and view
- **AND** the chart menu cannot activate collapse.
