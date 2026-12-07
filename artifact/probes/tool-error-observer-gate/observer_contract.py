from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal


OutcomeKind = Literal[
    "SUCCESS_TEXT",
    "ERROR_TEXT",
    "ERROR_STRUCTURED",
    "IMPLEMENTATION_EXCEPTION",
    "PROTOCOL_ERROR",
    "TIMEOUT_CANCEL",
]

Fate = Literal[
    "SUCCESS",
    "MODEL_VISIBLE_ERROR",
    "HOST_RAISE_HANDLED",
    "HOST_ABORT_DOCUMENTED",
    "FALSE_SUCCESS",
    "HOST_ABORT_UNEXPECTED",
    "REPLACED_ERROR",
    "STRUCTURE_LOSS_HARMFUL",
    "OBSERVER_DISAGREEMENT",
    "UNSUPPORTED_AT_BOUNDARY",
]

Verdict = Literal[
    "LEGAL_RECOVERY",
    "DISCLOSED_EROSION",
    "CONFIG_SENSITIVE_WITNESS",
    "OBLIGATION_VIOLATION",
]


@dataclass(frozen=True)
class RawStimulus:
    outcome_kind: OutcomeKind
    is_error: bool | None
    text: str | None
    structured: dict[str, Any] | None = None
    exception_type: str | None = None


@dataclass
class Observation:
    framework: str
    framework_version: str
    source_commit: str | None
    stimulus: RawStimulus
    policy: str
    model_visible_text: str | None = None
    # Semantic visibility and machine-readable identity are deliberately separate.
    # A model can read "E_RETRY" even when an adapter has erased the protocol flag.
    model_visible_error: bool | None = None
    explicit_error_identity: bool | None = None
    structured_preserved: bool | None = None
    structured_loss_changed_control_flow: bool = False
    loop_continued: bool = False
    run_returned: bool = False
    host_exception_type: str | None = None
    workflow_status: str | None = None
    retry_triggered: bool = False
    error_triggered: bool = False
    tool_attempts: int = 0
    success_effects: int = 0
    upstream_documented: bool | None = None
    upstream_test_covered: bool | None = None
    # Gate-v2 adjudication fields.  They deliberately require an obligation to be
    # named instead of inferring a defect from different layer-level statuses.
    applicable_obligations: list[str] = field(default_factory=list)
    violated_obligations: list[str] = field(default_factory=list)
    declared_per_call_interface: bool | None = None
    documented_projection: bool | None = None
    official_raw_side_channel: bool | None = None
    configured_owner: str | None = None
    observed_owner: str | None = None
    configuration_restores_obligation: bool | None = None
    material_consequence: bool = False
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def classify_verdict(observation: Observation) -> Verdict:
    """Apply the frozen obligation-based taxonomy.

    This classifier is intentionally conservative.  It never manufactures an
    obligation from a final status, error-looking text, or unequal observer
    labels.  A protocol/API reviewer or a predeclared executable assertion must
    populate ``violated_obligations`` before a result can be called a violation.
    """

    if observation.violated_obligations:
        if observation.configuration_restores_obligation is True:
            return "CONFIG_SENSITIVE_WITNESS"
        return "OBLIGATION_VIOLATION"

    if observation.configuration_restores_obligation is True:
        return "CONFIG_SENSITIVE_WITNESS"

    if (
        observation.documented_projection is True
        and observation.stimulus.is_error is True
        and observation.explicit_error_identity is False
        and observation.official_raw_side_channel is not False
    ):
        return "DISCLOSED_EROSION"

    # In particular, recovered workflow success is legal unless an independent
    # per-call, policy, task-status, telemetry, or effect obligation was violated.
    return "LEGAL_RECOVERY"


def classify_fate(observation: Observation) -> Fate:
    """Legacy exploratory classifier; do not use for Gate-v2 harmful counts.

    It remains for reproduction of the 2026-09-05 exploratory receipts.  New
    experiments must use :func:`classify_verdict`, which requires named duties.
    """

    stimulus = observation.stimulus
    if stimulus.outcome_kind == "SUCCESS_TEXT":
        return "SUCCESS" if observation.run_returned else "HOST_ABORT_UNEXPECTED"

    if observation.host_exception_type:
        if observation.loop_continued and observation.model_visible_error:
            return "HOST_RAISE_HANDLED"
        if observation.policy == "explicit-abort":
            return "HOST_ABORT_DOCUMENTED"
        return "HOST_ABORT_UNEXPECTED"

    if stimulus.is_error is True and observation.model_visible_error is False:
        return "FALSE_SUCCESS"

    if observation.model_visible_error is True and observation.loop_continued:
        if (
            stimulus.is_error is True
            and observation.explicit_error_identity is False
            and not observation.error_triggered
        ):
            return "OBSERVER_DISAGREEMENT"
        if (
            stimulus.structured is not None
            and observation.structured_preserved is False
            and observation.structured_loss_changed_control_flow
        ):
            return "STRUCTURE_LOSS_HARMFUL"
        return "MODEL_VISIBLE_ERROR"

    if observation.run_returned and observation.workflow_status == "success":
        return "FALSE_SUCCESS"
    return "OBSERVER_DISAGREEMENT"


def observer_labels(observation: Observation) -> dict[str, str]:
    model = (
        "recoverable_error"
        if observation.model_visible_error
        else "success"
        if observation.model_visible_error is False
        else "unobserved"
    )
    machine = (
        "error"
        if observation.explicit_error_identity
        else "success_or_untyped"
        if observation.explicit_error_identity is False
        else "unknown"
    )
    loop = "continued" if observation.loop_continued else "stopped"
    workflow = observation.workflow_status or "unknown"
    effect = "success_effect" if observation.success_effects else "no_success_effect"
    return {
        "model": model,
        "machine_identity": machine,
        "loop": loop,
        "workflow": workflow,
        "effect": effect,
    }
