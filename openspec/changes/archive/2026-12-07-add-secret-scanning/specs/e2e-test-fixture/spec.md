## ADDED Requirements

### Requirement: Verification asserts secret scanning

The fixture SHALL enable `secret_scanning` and `secret_scanning_push_protection` on one public repository, and
`tests/verify_e2e.py` SHALL assert through the GitHub API that both are enabled on it. The e2e organization is on
the free plan, where public repositories get both features at no cost.

#### Scenario: Public fixture repository has secret scanning

- **WHEN** verification runs after a successful apply
- **THEN** the repository configured with both keys reports secret scanning and push protection as enabled
