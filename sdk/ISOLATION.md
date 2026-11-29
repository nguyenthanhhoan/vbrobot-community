# Isolation status — 0.1.0

A.06 is scope-closed, not security-certified. Default untrusted execution remains disabled. No automatic fallback is permitted. Explicit --trust-local runs trusted developer code in a separate Python -I process with user permissions; this is not OS isolation. The SDK mediates simulation operations, not arbitrary Python filesystem or network access. Physical release is always denied.

CI may exercise contributed code only on disposable GitHub-hosted pull_request runners with read-only contents permissions, no supplied secrets and no persisted checkout credentials. Never use pull_request_target or self-hosted runners for this purpose. Future untrusted local execution requires independently reviewed OS isolation and adversarial tests.
