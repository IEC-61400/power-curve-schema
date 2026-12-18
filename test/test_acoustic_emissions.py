# Turn off pylint warnings unavoidable with pytest
# pylint: disable=redefined-outer-name, line-too-long, redefined-builtin, missing-module-docstring

import json
import os

import pytest
from jsonschema import validate
from jsonschema.exceptions import ValidationError

from .conftest import ROOT_DIR
from .helpers import get_array_shape, get_parameter_range, get_subschema

EXAMPLES_DIR = os.path.join(ROOT_DIR, "power-curve-schema", "examples")

# The fixtures in conftest.py that provide each of the three ways of giving acoustic emissions
ALL_FIXTURES = ["third_octave_noise", "octave_noise", "total_noise"]

# The fixtures in which sound power level is a matrix of wind speed against frequency band
BANDED_FIXTURES = ["third_octave_noise", "octave_noise"]

REQUIRED_PROPERTIES = ["margin", "weighting", "wind_speed", "sound_power_level"]


@pytest.fixture
def subschema(schema):
    """Provide a schema that requires only the power_curves part of the whole schema"""
    return get_subschema(schema, "power_curves")


def validate_acoustic_emissions(subschema, mode, acoustic_emissions):
    """Validate an operating mode carrying the given acoustic emissions"""
    mode["acoustic_emissions"] = acoustic_emissions
    validate(
        instance={
            "power_curves": {
                "default_operating_mode_label": mode["label"],
                "operating_modes": [mode],
            }
        },
        schema=subschema,
    )


def make_banded_emissions(number_of_bands):
    """Make acoustic emissions for two wind speeds with the given number of frequency bands"""
    return {
        "margin": 0,
        "weighting": "A",
        "wind_speed": [5, 6],
        "frequency": [10 * (band + 1) for band in range(number_of_bands)],
        "sound_power_level": [[90.0] * number_of_bands, [95.0] * number_of_bands],
    }


def assert_acoustic_emissions_are_consistent(acoustic_emissions):
    """Assert that the arrays in the acoustic emissions agree in size with each other: one row (or total)
    of sound power level per wind speed and, where bands are given, one value per frequency. This cannot
    be expressed in JSONSchema, so data that breaks it still passes validation against the schema.
    """
    shape = get_array_shape(acoustic_emissions["sound_power_level"])
    number_of_wind_speeds = len(acoustic_emissions["wind_speed"])

    if len(shape) == 1:
        assert shape == (number_of_wind_speeds,), "Should have one total sound power level per wind speed"
        assert "frequency" not in acoustic_emissions, "Should not give frequencies with total sound power levels"
    else:
        assert "frequency" in acoustic_emissions, "Should state the frequencies of the bands"
        assert shape == (
            number_of_wind_speeds,
            len(acoustic_emissions["frequency"]),
        ), "Should have one row of sound power levels per wind speed, with one value per frequency"


def assert_acoustic_emissions_span_wind_speed_range(mode):
    """Assert that the wind speeds at which acoustic emissions are given span the whole range of wind speeds
    for which the power curve of the mode is given. They may be coarser than the power curve, but shall start
    no higher and end no lower. This cannot be expressed in JSONSchema, so data that breaks it still passes
    validation against the schema.
    """
    lowest, highest = get_parameter_range(mode, "wind-speed")
    wind_speed = mode["acoustic_emissions"]["wind_speed"]
    assert (
        min(wind_speed) <= lowest
    ), f"Acoustic emissions in mode '{mode['label']}' should start at or below the lowest wind speed of the power curve"
    assert (
        max(wind_speed) >= highest
    ), f"Acoustic emissions in mode '{mode['label']}' should end at or above the highest wind speed of the power curve"


def _get_example_modes_with_acoustic_emissions():
    """Collect every operating mode that has acoustic emissions, from every example document"""
    cases = []
    for file_name in sorted(os.listdir(EXAMPLES_DIR)):
        if not file_name.endswith(".json"):
            continue
        with open(os.path.join(EXAMPLES_DIR, file_name), "r", encoding="utf-8") as fp:
            example = json.load(fp)
        for mode in example["power_curves"]["operating_modes"]:
            if "acoustic_emissions" in mode:
                cases.append(pytest.param(mode, id=f"{file_name}:{mode['label']}"))
    return cases


def _get_schema_acoustic_emissions_examples():
    """Collect the examples of acoustic emissions that are embedded in the schema itself"""
    with open(os.path.join(ROOT_DIR, "power-curve-schema", "schema.json"), "r", encoding="utf-8") as fp:
        schema = json.load(fp)
    acoustic_emissions = schema["properties"]["power_curves"]["properties"]["operating_modes"]["items"]["properties"][
        "acoustic_emissions"
    ]
    return [pytest.param(example, id=f"schema-example-{i}") for i, example in enumerate(acoustic_emissions["examples"])]


@pytest.mark.parametrize("fixture_name", ALL_FIXTURES)
def test_valid_acoustic_emissions(request, subschema, one_dimensional_mode, fixture_name):
    """Validation should pass for one-third-octave, full-octave and total sound power levels"""
    validate_acoustic_emissions(subschema, one_dimensional_mode, request.getfixturevalue(fixture_name))


def test_acoustic_emissions_are_optional(subschema, one_dimensional_mode):
    """Validation should pass for an operating mode that has no acoustic emissions"""
    assert "acoustic_emissions" not in one_dimensional_mode
    validate(
        instance={
            "power_curves": {
                "default_operating_mode_label": one_dimensional_mode["label"],
                "operating_modes": [one_dimensional_mode],
            }
        },
        schema=subschema,
    )


@pytest.mark.parametrize("fixture_name", ALL_FIXTURES)
@pytest.mark.parametrize("property", REQUIRED_PROPERTIES)
def test_missing_required_properties(request, subschema, one_dimensional_mode, fixture_name, property):
    """Validation should fail if any of the required properties is missing"""
    acoustic_emissions = request.getfixturevalue(fixture_name)
    del acoustic_emissions[property]
    with pytest.raises(ValidationError) as e:
        validate_acoustic_emissions(subschema, one_dimensional_mode, acoustic_emissions)
    assert f"'{property}' is a required property" in str(e)


@pytest.mark.parametrize("fixture_name", ALL_FIXTURES)
@pytest.mark.parametrize("property", ["total_sound_power_level", "reference", "one_third_octave"])
def test_additional_properties(request, subschema, one_dimensional_mode, fixture_name, property):
    """Validation should fail if properties are given that are not part of the schema"""
    acoustic_emissions = request.getfixturevalue(fixture_name)
    acoustic_emissions[property] = "anything"
    with pytest.raises(ValidationError):
        validate_acoustic_emissions(subschema, one_dimensional_mode, acoustic_emissions)


@pytest.mark.parametrize("weighting", ["A", "B", "C", "D", "None"])
def test_valid_weighting(subschema, one_dimensional_mode, total_noise, weighting):
    """Validation should pass for each of the allowed weighting filters, including the string "None" for unweighted levels"""
    total_noise["weighting"] = weighting
    validate_acoustic_emissions(subschema, one_dimensional_mode, total_noise)


@pytest.mark.parametrize("weighting", ["Z", "a", "", None, 1])
def test_invalid_weighting(subschema, one_dimensional_mode, total_noise, weighting):
    """Validation should fail for a weighting that is not one of the allowed filters"""
    total_noise["weighting"] = weighting
    with pytest.raises(ValidationError):
        validate_acoustic_emissions(subschema, one_dimensional_mode, total_noise)


@pytest.mark.parametrize("margin", [0, 2, 2.5])
def test_valid_margin(subschema, one_dimensional_mode, total_noise, margin):
    """Validation should pass for a zero or positive margin"""
    total_noise["margin"] = margin
    validate_acoustic_emissions(subschema, one_dimensional_mode, total_noise)


@pytest.mark.parametrize("margin", [-1, "2", None, [2]])
def test_invalid_margin(subschema, one_dimensional_mode, total_noise, margin):
    """Validation should fail for a margin that is negative or not a number"""
    total_noise["margin"] = margin
    with pytest.raises(ValidationError):
        validate_acoustic_emissions(subschema, one_dimensional_mode, total_noise)


@pytest.mark.parametrize("fixture_name", ALL_FIXTURES)
@pytest.mark.parametrize("wind_speed", [[], [-1, 6, 7, 8, 9, 10], ["5", 6, 7, 8, 9, 10], 5, None])
def test_invalid_wind_speed(request, subschema, one_dimensional_mode, fixture_name, wind_speed):
    """Validation should fail for wind speeds that are empty, negative, non-numeric or not an array"""
    acoustic_emissions = request.getfixturevalue(fixture_name)
    acoustic_emissions["wind_speed"] = wind_speed
    with pytest.raises(ValidationError):
        validate_acoustic_emissions(subschema, one_dimensional_mode, acoustic_emissions)


@pytest.mark.parametrize("fixture_name", BANDED_FIXTURES)
@pytest.mark.parametrize("invalid_value", [0, -100, "100"])
def test_invalid_frequency_values(request, subschema, one_dimensional_mode, fixture_name, invalid_value):
    """Validation should fail for frequencies that are zero, negative or non-numeric"""
    acoustic_emissions = request.getfixturevalue(fixture_name)
    acoustic_emissions["frequency"][0] = invalid_value
    with pytest.raises(ValidationError):
        validate_acoustic_emissions(subschema, one_dimensional_mode, acoustic_emissions)


@pytest.mark.parametrize("fixture_name", BANDED_FIXTURES)
def test_repeated_frequencies(request, subschema, one_dimensional_mode, fixture_name):
    """Validation should fail if the same frequency is given more than once"""
    acoustic_emissions = request.getfixturevalue(fixture_name)
    acoustic_emissions["frequency"][1] = acoustic_emissions["frequency"][0]
    with pytest.raises(ValidationError):
        validate_acoustic_emissions(subschema, one_dimensional_mode, acoustic_emissions)


@pytest.mark.parametrize("fixture_name", BANDED_FIXTURES)
def test_frequency_not_an_array(request, subschema, one_dimensional_mode, fixture_name):
    """Validation should fail if frequency is not an array"""
    acoustic_emissions = request.getfixturevalue(fixture_name)
    acoustic_emissions["frequency"] = 1000
    with pytest.raises(ValidationError):
        validate_acoustic_emissions(subschema, one_dimensional_mode, acoustic_emissions)


def test_frequency_with_total_sound_power_level(subschema, one_dimensional_mode, total_noise):
    """Validation should fail if frequencies are given alongside total sound power levels, which have no bands"""
    total_noise["frequency"] = [16, 31.5, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]
    with pytest.raises(ValidationError):
        validate_acoustic_emissions(subschema, one_dimensional_mode, total_noise)


@pytest.mark.parametrize("number_of_bands", [1, 11, 19, 20, 30, 36])
def test_number_of_bands(subschema, one_dimensional_mode, number_of_bands):
    """Validation should pass for any number of bands: up to 19 are treated as full-octave intervals, and 20 or more as one-third-octave intervals"""
    validate_acoustic_emissions(subschema, one_dimensional_mode, make_banded_emissions(number_of_bands))


def test_one_third_octave_frequencies_with_full_octave_levels(
    subschema, one_dimensional_mode, third_octave_noise, octave_noise
):
    """Validation should fail if 20 or more frequencies are given with fewer than 20 sound power levels per wind speed"""
    third_octave_noise["sound_power_level"] = octave_noise["sound_power_level"]
    with pytest.raises(ValidationError):
        validate_acoustic_emissions(subschema, one_dimensional_mode, third_octave_noise)


def test_full_octave_frequencies_with_one_third_octave_levels(
    subschema, one_dimensional_mode, third_octave_noise, octave_noise
):
    """Validation should fail if fewer than 20 frequencies are given with 20 or more sound power levels per wind speed"""
    octave_noise["sound_power_level"] = third_octave_noise["sound_power_level"]
    with pytest.raises(ValidationError):
        validate_acoustic_emissions(subschema, one_dimensional_mode, octave_noise)


@pytest.mark.parametrize("fixture_name", ALL_FIXTURES)
@pytest.mark.parametrize("sound_power_level", [[], 100, "100", None])
def test_invalid_sound_power_level(request, subschema, one_dimensional_mode, fixture_name, sound_power_level):
    """Validation should fail for sound power levels that are empty or not an array"""
    acoustic_emissions = request.getfixturevalue(fixture_name)
    acoustic_emissions["sound_power_level"] = sound_power_level
    with pytest.raises(ValidationError):
        validate_acoustic_emissions(subschema, one_dimensional_mode, acoustic_emissions)


@pytest.mark.parametrize("fixture_name", BANDED_FIXTURES)
@pytest.mark.parametrize("invalid_row", [[], 100, None])
def test_invalid_banded_sound_power_level_rows(request, subschema, one_dimensional_mode, fixture_name, invalid_row):
    """Validation should fail if any row of banded sound power levels is empty or not an array"""
    acoustic_emissions = request.getfixturevalue(fixture_name)
    acoustic_emissions["sound_power_level"][0] = invalid_row
    with pytest.raises(ValidationError):
        validate_acoustic_emissions(subschema, one_dimensional_mode, acoustic_emissions)


@pytest.mark.parametrize("fixture_name", BANDED_FIXTURES)
def test_non_numeric_banded_sound_power_level(request, subschema, one_dimensional_mode, fixture_name):
    """Validation should fail if any banded sound power level is not a number"""
    acoustic_emissions = request.getfixturevalue(fixture_name)
    acoustic_emissions["sound_power_level"][0][0] = "90"
    with pytest.raises(ValidationError):
        validate_acoustic_emissions(subschema, one_dimensional_mode, acoustic_emissions)


@pytest.mark.parametrize("fixture_name", BANDED_FIXTURES)
def test_negative_banded_sound_power_level(request, subschema, one_dimensional_mode, fixture_name):
    """Validation should pass for a negative sound power level in a band, which weighting can produce at the extremes of the frequency range"""
    acoustic_emissions = request.getfixturevalue(fixture_name)
    acoustic_emissions["sound_power_level"][0][0] = -5.5
    validate_acoustic_emissions(subschema, one_dimensional_mode, acoustic_emissions)


@pytest.mark.parametrize("invalid_value", [-1, "100", None])
def test_invalid_total_sound_power_level_values(subschema, one_dimensional_mode, total_noise, invalid_value):
    """Validation should fail if any total sound power level is negative or not a number"""
    total_noise["sound_power_level"][0] = invalid_value
    with pytest.raises(ValidationError):
        validate_acoustic_emissions(subschema, one_dimensional_mode, total_noise)


def test_mixed_total_and_banded_sound_power_level(subschema, one_dimensional_mode, octave_noise):
    """Validation should fail if sound power levels mix totals with rows of banded values"""
    octave_noise["sound_power_level"][0] = 101.7
    with pytest.raises(ValidationError):
        validate_acoustic_emissions(subschema, one_dimensional_mode, octave_noise)


@pytest.mark.parametrize("fixture_name", ALL_FIXTURES)
def test_fixture_acoustic_emissions_are_consistent(request, fixture_name):
    """The acoustic emissions fixtures should have arrays which agree in size with each other"""
    assert_acoustic_emissions_are_consistent(request.getfixturevalue(fixture_name))


@pytest.mark.parametrize("mode", _get_example_modes_with_acoustic_emissions())
def test_example_acoustic_emissions_are_consistent(mode):
    """The acoustic emissions in the example documents should have arrays which agree in size with each other"""
    assert_acoustic_emissions_are_consistent(mode["acoustic_emissions"])


@pytest.mark.parametrize("mode", _get_example_modes_with_acoustic_emissions())
def test_example_acoustic_emissions_span_wind_speed_range(mode):
    """The acoustic emissions in the example documents should span the range of wind speeds of the power curve"""
    assert_acoustic_emissions_span_wind_speed_range(mode)


def test_get_parameter_range():
    """Should give the range covered by a parameter however it is specified"""
    mode = {
        "label": "mode",
        "parameters": [
            {"label": "air-density", "value": 1.225},
            {"label": "vertical-shear-exponent", "min": 0.2, "max": 0.3},
            {"label": "turbulence-intensity", "axis": 0, "values": [{"min": 0, "max": 0.1}, {"min": 0.1, "max": 0.3}]},
            {"label": "wind-speed", "axis": 1, "values": [3, 4, 5, 25]},
        ],
    }
    assert get_parameter_range(mode, "air-density") == (1.225, 1.225)
    assert get_parameter_range(mode, "vertical-shear-exponent") == (0.2, 0.3)
    assert get_parameter_range(mode, "turbulence-intensity") == (0, 0.3)
    assert get_parameter_range(mode, "wind-speed") == (3, 25)
    with pytest.raises(ValueError):
        get_parameter_range(mode, "wind-veer")


def test_acoustic_emissions_span_wind_speed_range(one_dimensional_mode, total_noise):
    """Should accept acoustic wind speeds that are coarser than the power curve but span it, and reject any that fall short at either end"""
    one_dimensional_mode["acoustic_emissions"] = total_noise

    for spanning in ([3, 10, 25], [2, 14, 30]):
        total_noise["wind_speed"] = spanning
        assert_acoustic_emissions_span_wind_speed_range(one_dimensional_mode)

    for falling_short in ([5, 10, 25], [3, 10, 20], [5, 6, 7, 8, 9, 10]):
        total_noise["wind_speed"] = falling_short
        with pytest.raises(AssertionError):
            assert_acoustic_emissions_span_wind_speed_range(one_dimensional_mode)


@pytest.mark.parametrize("acoustic_emissions", _get_schema_acoustic_emissions_examples())
def test_schema_example_acoustic_emissions_are_consistent(acoustic_emissions):
    """The examples of acoustic emissions embedded in the schema should have arrays which agree in size with each other"""
    assert_acoustic_emissions_are_consistent(acoustic_emissions)


def test_at_least_one_example_has_acoustic_emissions():
    """At least one of the example documents should demonstrate acoustic emissions"""
    assert len(_get_example_modes_with_acoustic_emissions()) > 0
