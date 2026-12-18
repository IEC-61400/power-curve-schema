# Turn off pylint warnings unavoidable with pytest
# pylint: disable=redefined-outer-name, line-too-long, redefined-builtin, missing-module-docstring

import json
import os

import pytest

from .conftest import ROOT_DIR
from .helpers import get_array_shape, get_declared_shape

EXAMPLES_DIR = os.path.join(ROOT_DIR, "power-curve-schema", "examples")

# The properties of an operating mode that are arrays sampled at the points described in its `parameters`
ARRAY_PROPERTIES = ["power", "thrust_coefficient", "rotor_rpm"]

# The fixtures in conftest.py that provide a single operating mode
MODE_FIXTURES = [
    "one_dimensional_mode",
    "two_dimensional_mode",
    "two_dimensional_mode_with_varied_parameters",
]


def _get_example_modes():
    """Collect every operating mode of every example document as a test case, so that new examples are covered automatically"""
    cases = []
    for file_name in sorted(os.listdir(EXAMPLES_DIR)):
        if not file_name.endswith(".json"):
            continue
        with open(os.path.join(EXAMPLES_DIR, file_name), "r", encoding="utf-8") as fp:
            example = json.load(fp)
        for mode in example["power_curves"]["operating_modes"]:
            cases.append(pytest.param(mode, id=f"{file_name}:{mode['label']}"))
    return cases


def assert_array_shapes_match_declared_axes(mode):
    """Assert that each array in the mode has one dimension per parameter with an `axis`, whose
    length is the number of `values` of that parameter. This cannot be expressed in JSONSchema,
    so documents that break it still pass validation against the schema.
    """
    declared_shape = get_declared_shape(mode)
    assert len(declared_shape) > 0, "Mode should declare at least one parameter with an axis"

    for property in ARRAY_PROPERTIES:
        if property in mode:
            assert (
                get_array_shape(mode[property]) == declared_shape
            ), f"Shape of `{property}` in mode '{mode['label']}' should match the axes declared in `parameters`"


def test_get_array_shape():
    """Should give the shape of nested lists and reject ragged ones"""
    assert get_array_shape([1, 2, 3]) == (3,)
    assert get_array_shape([[1, 2, 3], [4, 5, 6]]) == (2, 3)
    assert get_array_shape([[[1, 2, 3]], [[4, 5, 6]]]) == (2, 1, 3)
    with pytest.raises(ValueError):
        get_array_shape([[1, 2, 3], [4, 5]])
    with pytest.raises(ValueError):
        get_array_shape([[1, 2, 3], 4])


def test_get_declared_shape():
    """Should take the shape from parameters with an axis only, in axis order, and reject badly numbered axes"""
    wind_speed = {"label": "wind-speed", "axis": 1, "values": [3, 4, 5]}
    air_density = {"label": "air-density", "axis": 0, "values": [1.2, 1.225]}
    singleton = {"label": "vertical-shear-exponent", "min": 0.2, "max": 0.3}
    assert get_declared_shape({"parameters": [wind_speed, singleton, air_density]}) == (2, 3)
    with pytest.raises(ValueError):
        get_declared_shape({"parameters": [wind_speed]})
    with pytest.raises(ValueError):
        get_declared_shape({"parameters": [wind_speed, {**air_density, "axis": 1}]})


@pytest.mark.parametrize("mode", _get_example_modes())
def test_example_array_shapes_match_declared_axes(mode):
    """The arrays in each operating mode of each example should match the shape declared by its parameters"""
    assert_array_shapes_match_declared_axes(mode)


@pytest.mark.parametrize("fixture_name", MODE_FIXTURES)
def test_fixture_array_shapes_match_declared_axes(request, fixture_name):
    """The arrays in each operating mode fixture should match the shape declared by its parameters"""
    assert_array_shapes_match_declared_axes(request.getfixturevalue(fixture_name))
