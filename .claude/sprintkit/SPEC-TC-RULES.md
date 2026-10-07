# Sprintkit spec and TC rules

Use this reference in implement/review/sync workflows.

## Spec readiness

- If a sprint has a Spec line, read the spec before implementation or review.
- If spec status is not ready, stop and surface open questions/constraints instead of guessing.

## Test case mapping

- Implement one test per TC in the spec when TCs are defined.
- Include TC IDs in test names.
- Include covered TC IDs in PR/MR descriptions.

## Partial completion signaling

When a criterion or TC cannot be completed in the current sprint:

- Mark it explicitly as deferred
- Provide reason and forward pointer to follow-up sprint/story
- Keep reporting deterministic so sprintkit-sync can reconcile status safely
