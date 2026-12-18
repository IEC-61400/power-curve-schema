def get_subschema(schema, section):
    """Get a schema with only one of the top-level sections in it, allowing anything in other sections to pass unvalidated.
    This is useful for testing because it allows us to reuse fixtures more flexibly and focus on only modifying data under test.
    """

    schema["required"] = [section] if section in schema["required"] else []
    for key in [*schema["properties"].keys()]:
        if key not in [section]:
            schema["properties"].pop(key, None)

    # Ensure that top level properties pass unnoticed if we only care about the subschema
    schema["additionalProperties"] = True

    return schema


def get_array_shape(array):
    """Get the shape of a nested list as a tuple, like numpy's `shape`, eg `[[1, 2, 3], [4, 5, 6]]` gives `(2, 3)`.
    Raises a ValueError if the array is ragged (ie sibling sub-arrays differ in shape, or arrays are mixed with numbers).
    """
    if not isinstance(array, list):
        return ()

    shapes = {get_array_shape(item) for item in array}
    if len(shapes) > 1:
        raise ValueError(f"Ragged array: sibling elements have differing shapes {sorted(shapes)}")

    return (len(array), *(shapes.pop() if shapes else ()))


def get_declared_shape(mode):
    """Get the array shape declared by the `parameters` of an operating mode, ie the number of `values`
    of each parameter that has an `axis`, in axis order. Parameters with a single `value` or a `min`/`max`
    validity range do not contribute an axis.
    Raises a ValueError if the axes are not numbered contiguously from 0 without repeats.
    """
    lengths = {}
    for parameter in mode["parameters"]:
        if "axis" in parameter:
            if parameter["axis"] in lengths:
                raise ValueError(f"Axis {parameter['axis']} is declared by more than one parameter")
            lengths[parameter["axis"]] = len(parameter["values"])

    if sorted(lengths) != list(range(len(lengths))):
        raise ValueError(f"Axes should be numbered contiguously from 0, got {sorted(lengths)}")

    return tuple(lengths[axis] for axis in sorted(lengths))


def get_parameter_range(mode, label):
    """Get the (minimum, maximum) covered by the parameter with the given label in an operating mode, whether
    the parameter is given as a single `value`, a `min`/`max` validity range or a list of `values` along an
    axis (each of which may itself be a number or a `min`/`max` bin).
    Raises a ValueError if the mode has no parameter with that label.
    """
    for parameter in mode["parameters"]:
        if parameter["label"] != label:
            continue
        if "value" in parameter:
            return (parameter["value"], parameter["value"])
        if "values" not in parameter:
            return (parameter["min"], parameter["max"])
        lows = [value["min"] if isinstance(value, dict) else value for value in parameter["values"]]
        highs = [value["max"] if isinstance(value, dict) else value for value in parameter["values"]]
        return (min(lows), max(highs))

    raise ValueError(f"Mode '{mode.get('label')}' has no '{label}' parameter")
