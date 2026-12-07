from observer_contract import Observation, RawStimulus, classify_fate, classify_verdict


def base_error() -> RawStimulus:
    return RawStimulus("ERROR_TEXT", True, "retry with id=good")


def test_model_visible_error():
    obs = Observation(
        framework="x",
        framework_version="1",
        source_commit=None,
        stimulus=base_error(),
        policy="default",
        model_visible_error=True,
        explicit_error_identity=True,
        loop_continued=True,
        run_returned=True,
        workflow_status="success",
    )
    assert classify_fate(obs) == "MODEL_VISIBLE_ERROR"


def test_false_success():
    obs = Observation(
        framework="x",
        framework_version="1",
        source_commit=None,
        stimulus=base_error(),
        policy="default",
        model_visible_error=False,
        explicit_error_identity=False,
        loop_continued=True,
        run_returned=True,
        workflow_status="success",
    )
    assert classify_fate(obs) == "FALSE_SUCCESS"


def test_unexpected_abort():
    obs = Observation(
        framework="x",
        framework_version="1",
        source_commit=None,
        stimulus=base_error(),
        policy="default",
        host_exception_type="ToolExecutionException",
    )
    assert classify_fate(obs) == "HOST_ABORT_UNEXPECTED"


def test_implementation_exception_recovered_for_model():
    obs = Observation(
        framework="x",
        framework_version="1",
        source_commit=None,
        stimulus=RawStimulus(
            "IMPLEMENTATION_EXCEPTION", None, None, exception_type="RuntimeError"
        ),
        policy="default",
        model_visible_error=True,
        explicit_error_identity=True,
        loop_continued=True,
        run_returned=True,
        workflow_status="success",
    )
    assert classify_fate(obs) == "MODEL_VISIBLE_ERROR"


def test_semantic_error_with_erased_machine_identity_is_observer_disagreement():
    obs = Observation(
        framework="x",
        framework_version="1",
        source_commit=None,
        stimulus=base_error(),
        policy="default",
        model_visible_text="E_RETRY: retry with id=good",
        model_visible_error=True,
        explicit_error_identity=False,
        loop_continued=True,
        run_returned=True,
        workflow_status="success",
        error_triggered=False,
    )
    assert classify_fate(obs) == "OBSERVER_DISAGREEMENT"


def test_structure_loss_without_control_flow_consequence_is_not_called_harmful():
    obs = Observation(
        framework="x",
        framework_version="1",
        source_commit=None,
        stimulus=RawStimulus(
            "ERROR_STRUCTURED",
            True,
            "E_RETRY: retry with id=good",
            {"retryable": True},
        ),
        policy="default",
        model_visible_error=True,
        explicit_error_identity=True,
        structured_preserved=False,
        structured_loss_changed_control_flow=False,
        loop_continued=True,
        run_returned=True,
        error_triggered=True,
    )
    assert classify_fate(obs) == "MODEL_VISIBLE_ERROR"


def test_v2_recovered_success_is_legal_without_a_named_violation():
    obs = Observation(
        framework="x",
        framework_version="1",
        source_commit=None,
        stimulus=base_error(),
        policy="model-visible",
        model_visible_error=True,
        explicit_error_identity=True,
        loop_continued=True,
        run_returned=True,
        workflow_status="success",
        applicable_obligations=["O2", "O7"],
    )
    assert classify_verdict(obs) == "LEGAL_RECOVERY"


def test_v2_documented_loss_with_raw_side_channel_is_disclosed_erosion():
    obs = Observation(
        framework="x",
        framework_version="1",
        source_commit=None,
        stimulus=base_error(),
        policy="documented-text-projection",
        model_visible_error=True,
        explicit_error_identity=False,
        documented_projection=True,
        official_raw_side_channel=True,
    )
    assert classify_verdict(obs) == "DISCLOSED_EROSION"


def test_v2_official_configuration_that_repairs_duty_is_config_sensitive():
    obs = Observation(
        framework="x",
        framework_version="1",
        source_commit=None,
        stimulus=base_error(),
        policy="default",
        violated_obligations=["O5"],
        configuration_restores_obligation=True,
        material_consequence=True,
    )
    assert classify_verdict(obs) == "CONFIG_SENSITIVE_WITNESS"


def test_v2_named_api_violation_is_a_violation():
    obs = Observation(
        framework="x",
        framework_version="1",
        source_commit=None,
        stimulus=base_error(),
        policy="default",
        declared_per_call_interface=True,
        violated_obligations=["O3", "O8"],
        material_consequence=True,
    )
    assert classify_verdict(obs) == "OBLIGATION_VIOLATION"


def test_v2_final_success_never_creates_a_violation_by_itself():
    obs = Observation(
        framework="x",
        framework_version="1",
        source_commit=None,
        stimulus=base_error(),
        policy="default",
        explicit_error_identity=False,
        loop_continued=True,
        run_returned=True,
        workflow_status="success",
    )
    assert classify_verdict(obs) == "LEGAL_RECOVERY"
