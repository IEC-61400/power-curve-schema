# Turn off pylint warnings unavoidable with pytest
# pylint: disable=redefined-outer-name, line-too-long, redefined-builtin, missing-module-docstring

from copy import deepcopy

import pytest
from jsonschema import validate
from jsonschema.exceptions import ValidationError

from .helpers import get_subschema


@pytest.fixture
def subschema(schema):
    """Provide a schema that requires only the turbine part of the whole schema"""
    return get_subschema(schema, "power_curves")


def test_missing_power_curves(subschema):
    """Validation should fail if there is no power_curves section"""
    with pytest.raises(ValidationError) as e:
        validate(instance={}, schema=subschema)
    assert "'power_curves' is a required property" in str(e)


def test_missing_default_mode(subschema, one_dimensional_mode):
    """Validation will not fail if there is no default_operating_mode_label value"""

    validate(
        instance={"power_curves": {"operating_modes": [one_dimensional_mode]}},
        schema=subschema,
    )


def test_blank_default_mode(subschema, one_dimensional_mode):
    """Validation should fail if default_operating_mode_label is blank"""
    with pytest.raises(ValidationError) as e:
        validate(
            instance={"power_curves": {"default_operating_mode_label": "", "operating_modes": [one_dimensional_mode]}},
            schema=subschema,
        )
    assert "does not match" in str(e)


def test_missing_modes(subschema):
    """Validation should fail if there is no modes section"""
    with pytest.raises(ValidationError) as e:
        validate(instance={"power_curves": {"default_operating_mode_label": ""}}, schema=subschema)
    assert "'operating_modes' is a required property" in str(e)


def test_invalid_modes(subschema):
    """Validation should fail if modes is not a list"""
    with pytest.raises(ValidationError) as e:
        validate(
            instance={"power_curves": {"default_operating_mode_label": "", "operating_modes": {}}},
            schema=subschema,
        )

    assert "is not of type 'array'" in str(e)


def test_one_dimensional_mode(subschema, one_dimensional_mode):

    validate(
        instance={
            "power_curves": {
                "default_operating_mode_label": "one_dimensional",
                "operating_modes": [one_dimensional_mode],
            }
        },
        schema=subschema,
    )


def test_two_dimensional_mode(subschema, two_dimensional_mode):

    validate(
        instance={
            "power_curves": {
                "default_operating_mode_label": "two_dimensional",
                "operating_modes": [two_dimensional_mode],
            }
        },
        schema=subschema,
    )


def test_missing_mode_properties(subschema, one_dimensional_mode):
    """Validation should fail if there is no overrides section in a mode"""

    for required in [
        "cuts",
        "parameters",
        "power",
        "thrust_coefficient",
    ]:
        partial = deepcopy(one_dimensional_mode)
        partial.pop(required)
        with pytest.raises(ValidationError) as e:
            validate(
                instance={
                    "power_curves": {
                        "default_operating_mode_label": "one_dimensional",
                        "operating_modes": [partial],
                    }
                },
                schema=subschema,
            )
        assert f"'{required}' is a required property" in str(e)


def test_invalid_cuts(subschema, one_dimensional_mode):
    """Validation should fail if cut type, speed or period is invalid"""

    invalid = [
        (
            {
                "cut_type": "not-a-cut",
                "wind_speed": 25,
                "period": 600,
            },
            "is not one of",
        ),
        (
            {
                "cut_type": "low-cut-in",
                "wind_speed": "not a speed",
                "period": 600,
            },
            "is not of type 'number'",
        ),
        (
            {
                "cut_type": "low-cut-in",
                "wind_speed": 20,
                "period": "not a period",
            },
            "is not of type 'number'",
        ),
    ]

    for cut, reason in invalid:
        one_dimensional_mode["cuts"][0] = cut

        with pytest.raises(ValidationError) as e:
            validate(
                instance={
                    "power_curves": {
                        "default_operating_mode_label": "one_dimensional",
                        "operating_modes": [one_dimensional_mode],
                    }
                },
                schema=subschema,
            )

        assert reason in str(e)


def test_invalid_overrides(subschema, one_dimensional_mode):
    """Validation should fail if overrides are invalid"""

    invalid = [
        (
            {"rated_power": -10},
            "is less than",
        ),
        (
            {
                "rated_rpm": "not an rpm value",
            },
            "is not of type 'number'",
        ),
        (
            {
                "cut_in_rpm": "not an rpm value",
            },
            "is not of type 'number'",
        ),
    ]

    for overrides, reason in invalid:
        one_dimensional_mode["overrides"] = overrides

        with pytest.raises(ValidationError) as e:
            validate(
                instance={
                    "power_curves": {
                        "default_operating_mode_label": "one_dimensional",
                        "operating_modes": [one_dimensional_mode],
                    }
                },
                schema=subschema,
            )

        assert reason in str(e)


@pytest.mark.parametrize(
    "restricted_to_hub_heights",
    [
        {"min": 100, "max": 140},
        {"min": 100},
        [100, 120, 140],
    ],
)
def test_restricted_to_hub_heights(subschema, one_dimensional_mode, restricted_to_hub_heights):
    """Restricted hub heights should be definable as a continuous range or as a list of numbers"""
    one_dimensional_mode["restricted_to_hub_heights"] = restricted_to_hub_heights
    validate(
        instance={
            "power_curves": {
                "default_operating_mode_label": "one_dimensional",
                "operating_modes": [one_dimensional_mode],
            }
        },
        schema=subschema,
    )


def test_invalid_restricted_to_hub_heights(subschema, one_dimensional_mode):
    """Validation should fail if restricted_to_hub_heights is invalid"""
    one_dimensional_mode["restricted_to_hub_heights"] = "not an array or hub heights dict"

    with pytest.raises(ValidationError) as e:
        validate(
            instance={
                "power_curves": {
                    "default_operating_mode_label": "one_dimensional",
                    "operating_modes": [one_dimensional_mode],
                }
            },
            schema=subschema,
        )

    assert "is not valid under any of the given schemas" in str(e)


def test_with_varied_parameters(subschema, two_dimensional_mode_with_varied_parameters):
    """Parameters which do not have an `axis` property are informational
    and do not relate to an axis of the power curve nd-array. Test that they are acceptable."""

    validate(
        instance={
            "power_curves": {
                "default_operating_mode_label": "two_dimensional_with_varied_parameters",
                "operating_modes": [two_dimensional_mode_with_varied_parameters],
            }
        },
        schema=subschema,
    )


def test_wind_speed_reference(subschema, one_dimensional_mode):
    """Ensure all three kinds of wind speed reference location are encompassed"""
    rotor_averaged = {
        "reference_type": "rotor-averaged",
    }

    distance = {
        "reference_type": "distance",
        "distance": 2.5,
    }

    anemometer = {
        "reference_type": "anemometer",
    }

    for reference in [rotor_averaged, distance, anemometer]:
        one_dimensional_mode["wind_speed_reference"] = reference
        validate(
            instance={
                "power_curves": {
                    "default_operating_mode_label": "one_dimensional",
                    "operating_modes": [one_dimensional_mode],
                }
            },
            schema=subschema,
        )


def test_rotor_rpm(subschema, one_dimensional_mode, two_dimensional_mode):
    """Ensure rotor_rpm is optional and validates correctly for 1D and 2D arrays"""
    # fmt: off
    # 1D rotor_rpm array matching the wind-speed axis (45 values)
    one_d_rotor_rpm = [
        1.0, 1.31, 1.63, 1.94, 2.25, 2.56, 2.88, 3.19, 3.5, 3.81, 4.13, 4.44, 4.75, 5.06, 5.38, 5.69, 6.0,
        6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0,
        6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0
    ]

    # 2D rotor_rpm array (8 air densities x 55 wind speeds)
    two_d_rotor_rpm = [
        [1.0, 1.31, 1.63, 1.94, 2.25, 2.56, 2.88, 3.19, 3.5, 3.81, 4.13, 4.44, 4.75, 5.06, 5.38, 5.69, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0],
        [1.0, 1.31, 1.63, 1.94, 2.25, 2.56, 2.88, 3.19, 3.5, 3.81, 4.13, 4.44, 4.75, 5.06, 5.38, 5.69, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0],
        [1.0, 1.31, 1.63, 1.94, 2.25, 2.56, 2.88, 3.19, 3.5, 3.81, 4.13, 4.44, 4.75, 5.06, 5.38, 5.69, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0],
        [1.0, 1.31, 1.63, 1.94, 2.25, 2.56, 2.88, 3.19, 3.5, 3.81, 4.13, 4.44, 4.75, 5.06, 5.38, 5.69, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0],
        [1.0, 1.31, 1.63, 1.94, 2.25, 2.56, 2.88, 3.19, 3.5, 3.81, 4.13, 4.44, 4.75, 5.06, 5.38, 5.69, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0],
        [1.0, 1.31, 1.63, 1.94, 2.25, 2.56, 2.88, 3.19, 3.5, 3.81, 4.13, 4.44, 4.75, 5.06, 5.38, 5.69, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0],
        [1.0, 1.31, 1.63, 1.94, 2.25, 2.56, 2.88, 3.19, 3.5, 3.81, 4.13, 4.44, 4.75, 5.06, 5.38, 5.69, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0],
        [1.0, 1.31, 1.63, 1.94, 2.25, 2.56, 2.88, 3.19, 3.5, 3.81, 4.13, 4.44, 4.75, 5.06, 5.38, 5.69, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0]
    ]
    # fmt: on

    # Test 1D mode with rotor_rpm
    one_dimensional_mode["rotor_rpm"] = [one_d_rotor_rpm]
    validate(
        instance={
            "power_curves": {
                "default_operating_mode_label": "one_dimensional",
                "operating_modes": [one_dimensional_mode],
            }
        },
        schema=subschema,
    )

    # Test 2D mode with rotor_rpm
    two_dimensional_mode["rotor_rpm"] = two_d_rotor_rpm
    validate(
        instance={
            "power_curves": {
                "default_operating_mode_label": "two_dimensional",
                "operating_modes": [two_dimensional_mode],
            }
        },
        schema=subschema,
    )


def test_rotor_rpm_invalid(subschema, one_dimensional_mode):
    """Validation should fail if rotor_rpm contains invalid values"""
    one_dimensional_mode["rotor_rpm"] = "not an array"

    with pytest.raises(ValidationError) as e:
        validate(
            instance={
                "power_curves": {
                    "default_operating_mode_label": "one_dimensional",
                    "operating_modes": [one_dimensional_mode],
                }
            },
            schema=subschema,
        )

    assert "is not valid under any of the given schemas" in str(e)
