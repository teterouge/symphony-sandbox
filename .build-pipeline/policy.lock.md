# policy.lock.md - resolved execution policy

policy_hash: sha256:7c190b52cf7ed585

## 1. Which policy is active
- family: **general**
- layers merged: shared/defaults, families/general

## 2. Why it was chosen (source chain)
- no explicit/project/global family -> built-in default general

## 3. Which overrides apply (per-field provenance)
| field | value | set by |
|---|---|---|
| assumptions.allow_continue | True | shared/defaults |
| assumptions.always_pause_if | [{'irreversible': True}, {'downstream_impact': 'high'}, {'family_check_required': True}] | shared/defaults |
| assumptions.min_confidence | 0.7 | shared/defaults |
| assurance.default | thin | shared/defaults |
| assurance.full_when | [{'state': ['PHASE_ARCH', 'PROGRAM_INIT']}, {'risk': 'high'}, {'lifecycle': ['release']}, {'touched': ['security', 'data_migration']}] | shared/defaults |
| auditor_directed_transcription.min_cycle | 3 | shared/defaults |
| author_auditor_separation | True | shared/defaults |
| build_audit.proof_requirements | ['proof_sufficiency', 'invariant_coverage', 'negative_path_coverage', 'receipt_integrity'] | shared/defaults |
| build_audit.theater_detection | True | shared/defaults |
| caps.approach_break | 2 | shared/defaults |
| caps.arch | 3 | shared/defaults |
| caps.build_audit | 5 | shared/defaults |
| caps.plan | 3 | shared/defaults |
| caps.program | 3 | shared/defaults |
| caps.spec | 3 | shared/defaults |
| codex | final-gate-only | shared/defaults |
| codex_path_available | True | shared/defaults |
| context.compact_pause_pct | 80 | shared/defaults |
| context.compact_threshold_pct | 65 | shared/defaults |
| context.on_compact_recommended | continue | shared/defaults |
| definition_of_enough.BUILD.required_outputs | ['code', 'tests'] | shared/defaults |
| definition_of_enough.BUILD.required_tests | ['tier_2'] | shared/defaults |
| definition_of_enough.BUILD.stop_when | tier passes AND ACs covered | shared/defaults |
| definition_of_enough.BUILD_AUDIT.acceptable_deferrals | ['warnings->receipts'] | shared/defaults |
| definition_of_enough.BUILD_AUDIT.required_audits | ['build-acceptance'] | shared/defaults |
| definition_of_enough.BUILD_AUDIT.stop_when | structured pass | shared/defaults |
| definition_of_enough.DOCUMENT.required_outputs | ['docs-delta'] | shared/defaults |
| definition_of_enough.DOCUMENT.skip_if | document==skip | shared/defaults |
| definition_of_enough.DOCUMENT.stop_when | public surface documented | shared/defaults |
| definition_of_enough.SPEC.required_audits | ['spec-audit'] | shared/defaults |
| definition_of_enough.SPEC.required_outputs | ['spec.md'] | shared/defaults |
| definition_of_enough.SPEC.stop_when | blockers==0 | shared/defaults |
| document | thin | shared/defaults |
| family | general | no explicit/project/global family -> built-in default general |
| family_checks | [] | shared/defaults |
| gates.BRIEF_PRD.type | blocker_gated | shared/defaults |
| gates.BUILD_AUDIT.terminal_type | clean_gated | shared/defaults |
| gates.BUILD_AUDIT.type | blocker_gated | shared/defaults |
| gates.BUILD_PLAN.type | clean_gated | shared/defaults |
| gates.PHASE_ARCH.type | blocker_gated | shared/defaults |
| gates.PROGRAM_INIT.halting_verdicts | ['tripwire', 'non_conformance'] | shared/defaults |
| gates.PROGRAM_INIT.type | blocker_gated | shared/defaults |
| gates.SPEC.min_tier | tier_1 | shared/defaults |
| gates.SPEC.type | blocker_gated | shared/defaults |
| lineage_retention | full | shared/defaults |
| model_routing.adversarial_audit | codex | shared/defaults |
| model_routing.architecture | opus | shared/defaults |
| model_routing.documentation | haiku | shared/defaults |
| model_routing.governance | opus | shared/defaults |
| model_routing.implementation | sonnet | shared/defaults |
| model_routing.invariant_consult | codex | shared/defaults |
| model_routing.low_risk_prose | haiku | shared/defaults |
| model_routing.orchestration | opus | shared/defaults |
| model_routing.orientation | sonnet | shared/defaults |
| model_routing.planning_inventory | sonnet | shared/defaults |
| model_routing.review | sonnet | shared/defaults |
| model_routing.security | opus | shared/defaults |
| model_routing.summary | haiku | shared/defaults |
| model_routing.testing | sonnet | shared/defaults |
| pause_contract | ['destructive_operation', 'credential_exposure', 'conflicting_source_of_truth', 'repeated_identical_blocker', 'execution_budget_exhausted'] | shared/defaults |
| proof_obligation.always | False | shared/defaults |
| repair.attempts.docs_prose | 3 | shared/defaults |
| repair.attempts.high_risk_implementation | 6 | shared/defaults |
| repair.attempts.implementation | 5 | shared/defaults |
| repair.attempts.planning_spec_arch | 3 | shared/defaults |
| repair.invariant_receipt_required_before_fix | True | shared/defaults |
| repair.recurring_family_action | codex-architect-consult | shared/defaults |
| repair.recurring_family_consult_after | 2 | shared/defaults |
| repair.repeated_blocker_pause_after | 2 | shared/defaults |
| repair.require_progress | True | shared/defaults |
| schema_version | 1 | shared/defaults |
| terminal.assurance | full | shared/defaults |
| terminal.codex | required | shared/defaults |
| terminal.tier | tier_5 | shared/defaults |
| validation.default_max_per_loop | tier_2 | shared/defaults |
| validation.escalation.on_constitutional_touch | tier_5 | shared/defaults |
| validation.escalation.on_failed_prior_validation | 1 | shared/defaults |
| validation.escalation.on_high_risk_surface | tier_4 | shared/defaults |
| validation.escalation.on_security_touch | tier_5 | shared/defaults |
| validation.phase_boundary | tier_4 | shared/defaults |
| validation.release_boundary | tier_5 | shared/defaults |
| validation.tier_commands.tier_0 | ['<formatter --check>', '<artifact/schema lint>'] | shared/defaults |
| validation.tier_commands.tier_1 | ['<lint changed>', '<typecheck changed>'] | shared/defaults |
| validation.tier_commands.tier_2 | ['<test changed-module>'] | shared/defaults |
| validation.tier_commands.tier_3 | ['<test package>'] | shared/defaults |
| validation.tier_commands.tier_4 | ['<test workspace>'] | shared/defaults |
| validation.tier_commands.tier_5 | ['<cold full build+test+lint+typecheck>', '<adversarial audit>'] | shared/defaults |
| validation.touched_map.data_migration | ['**/migrations/**'] | shared/defaults |
| validation.touched_map.governed_state | ['**/kernel/**', '**/identity/**', '**/governance/**'] | shared/defaults |
| validation.touched_map.security | ['**/auth/**', '**/*secret*', '**/crypto/**'] | shared/defaults |
| validation_discipline.allow_parallel_workspace | False | shared/defaults |
| validation_discipline.allow_workspace_in_repair | False | shared/defaults |

## 4. Active validation / audit rules
- caps: {'spec': 3, 'plan': 3, 'arch': 3, 'program': 3, 'build_audit': 5, 'approach_break': 2}
- gates: {'PROGRAM_INIT': {'type': 'blocker_gated', 'halting_verdicts': ['tripwire', 'non_conformance']}, 'BRIEF_PRD': {'type': 'blocker_gated'}, 'PHASE_ARCH': {'type': 'blocker_gated'}, 'SPEC': {'type': 'blocker_gated', 'min_tier': 'tier_1'}, 'BUILD_PLAN': {'type': 'clean_gated'}, 'BUILD_AUDIT': {'type': 'blocker_gated', 'terminal_type': 'clean_gated'}}
- validation ladder: default=tier_2, phase=tier_4, release=tier_5
- assurance: thin (full_when: [{'state': ['PHASE_ARCH', 'PROGRAM_INIT']}, {'risk': 'high'}, {'lifecycle': ['release']}, {'touched': ['security', 'data_migration']}])
- terminal contract: {'assurance': 'full', 'tier': 'tier_5', 'codex': 'required'}
- family_checks: []

## 5. What would cause a pause
- destructive_operation
- credential_exposure
- conflicting_source_of_truth
- repeated_identical_blocker
- execution_budget_exhausted

## 6. Models used by role
- orchestration: opus
- architecture: opus
- governance: opus
- security: opus
- implementation: sonnet
- testing: sonnet
- review: sonnet
- orientation: sonnet
- planning_inventory: sonnet
- documentation: haiku
- low_risk_prose: haiku
- summary: haiku
- adversarial_audit: codex
- invariant_consult: codex
- codex scheduling: final-gate-only

