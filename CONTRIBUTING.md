# Contributing

## Where to start

This repository is for developing schema that describe wind turbine power curves. These are intended for ultimate use in IEC documents.

If you'd like to suggest addion or alteration of terms, the best place to start is by raising an issue on this repository.

Please also bear in mind that we're volunteers running this, so be kind and if you'd like to help contribute, please do reach out via the issues board.

## Editing

Please fork this repository, modify as required then make a pull request for your modifications. Alternatively, ask for contributor access via an issue.

The maintainers will evaluate your PR, check it renders correctly and merge or close it as appropriate.

Please note the licensing terms (see `LICENSE`) which will apply to all contributions.

## Checks

Pull requests are checked automatically for the following. You can run the same checks locally before opening a pull request.

### Tests

The tests validate the examples against the schema, and check things that the schema itself can't express (for example, that array shapes match the declared axes). They need [uv](https://docs.astral.sh/uv/):

```sh
uv sync
uv run pytest
```

### Linting the schema

The schema is linted with the [JSON Schema CLI](https://github.com/sourcemeta/jsonschema). The version used is pinned in `.github/workflows/lint.yml`:

```sh
npx @sourcemeta/jsonschema@17.3.3 lint ./power-curve-schema/schema.json
```

A few lint rules are excluded, in the `lint.exclude` property of `jsonschema.json` at the root of the repository. JSON does not allow comments, so the reason for each is recorded here:

- `description_trailing_period` requires that no description ends with a full stop. This schema uses a different convention: a description containing more than one sentence ends with a full stop, and a description that is a single sentence or phrase does not.
- `top_level_examples` requires an `examples` array at the root of the schema. Embedding whole example documents would make the schema massive, so complete examples are provided as separate files in `power-curve-schema/examples` instead.
- `required_properties_in_properties` requires every property listed in `required` to be defined in `properties` of the same schema object. `acoustic_emissions` lists its required properties once at the outer level while defining them inside each of its `oneOf` branches (where they must sit alongside `additionalProperties: false`). This is valid JSON Schema, and gives a clearer error message when a required property is missing than repeating the list in every branch would.

If you exclude another rule, please add its reason to this list.

### Formatting

All JSON documents (the schema, the examples and configuration files) are formatted with [Prettier](https://prettier.io/). To check, or to fix, the formatting:

```sh
npx prettier@3.10.3 --check "**/*.json"
npx prettier@3.10.3 --write "**/*.json"
```

If you use Visual Studio Code, the recommended Prettier extension will do this when you format a document.

### Ordering of keywords in the schema

Keywords within each part of the schema follow the canonical order of the JSON Schema CLI formatter (`title`, `description`, `examples`, then `type`, `required`, `properties` and so on, with `$defs` last). The order of the properties themselves is not affected.

This order is not checked automatically, because the formatter's layout differs from Prettier's. Please follow the order of the surrounding schema when adding to it. If the ordering ever needs to be reapplied across the whole schema, run the formatter once and then Prettier:

```sh
npx @sourcemeta/jsonschema@17.3.3 fmt ./power-curve-schema/schema.json
npx prettier@3.10.3 --write ./power-curve-schema/schema.json
```
