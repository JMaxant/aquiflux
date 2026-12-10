# Phase 1

### What I built:
* Pydantic Models (HubeauPage, HubeauMeasurement in adapters.hubeau)
* Models tests (TDD)
* Generic `HubeauPage[T: BaseModel]` + aliases `HubeauMeasurementPage`, `HubeauStationPage`
*`HubeauStation` (12 fields, nullable dates and `aquifer_codes`)
*`ground_elevation`: `"-999.0"` sentinel → `None` (AfterValidator)

### New Python concepts:
* Pydantic models base usage (BaseModel, field aliases, model_validate/model_validate_json)
* One file = one module (vs PHP one file = one class)
* pytest fixtures & raises
* "spread" operator ({**MY_DICT, "my_value": "value"} vs PHP's `[...$my_array, 'my_value' => 'value']`)
* Fixtures are injected by name (somewhat comparable to Symfony's autowiring)
* Pydantic type conversion (`list[HubeauMeasurement]`) actually converts data to a list of HubeauMeasurement (while PHP
  would require a dedicated class such as HubeauMeasurementCollection, or would be typed as array with a dockblock)
* Generics (PEP 695): `class Page[T]`; `T` is fixed by `Page[X]`, which builds a real class at runtime (PHP: `@template`, docblock only)
* * can be type bound by inheritance (i.e: `Collection[T: BaseItemClass]` where BaseItemClass can be a custom class or BaseModel)
* * can be type constrained (i.e: `Collection[T: (BaseItemClass, OtherBaseItemClass)]` T: **must** be either of those types
* * `Protocol`: structural typing ("has the right shape") vs PHP nominal `implements`; ports in ADR 0005, fakes in ADR 0006
*  `Any` (~ `@phpstan-ignore`) vs `object` (~ "strict" `mixed`)
* dict is invariant because it can be written to; Mapping is read-only, hence covariant: accept Mapping/Sequence in parameters, return dict/list. 
* Naming: `_private`, `UPPER_CONSTANT`, `CapWords` for classes and aliases, `x_to_y` converters, singular noun adjuncts (`MeasurementPage`)
* Pydantic validators: `Annotated[T, AfterValidator(f)]`; after = value already converted, before = raw input
* `pytest.param(..., id=...)`
* usage of http_mock to :
* * add payloads or exceptions to mocked requests
* * test requests per URL (providing a url param to .add_response) or any request (no param in .add_response)
* usage of generator (which is very similar to PHP's generator)
* `exc_info` in pytest.raises to evaluate raised exception
* * `__cause__` property 
* `raise ... from exc` which sets the `__cause__` property
* `is` vs `==` : basically `===` vs `==` in PHP

### What surprised me or what I got wrong:
* Pydantic validates the whole page: one `null` in station 14 broke the fixture for station 0
* httpx **does not** raise exception on http error (4xx/5xx), unlike Guzzle (more akin to go on the matter, where the error is the developer responsibility to handle)
* * Use `response.raise_for_status()` to raise exceptions/errors
* * does however raise error on transport failures (timeout, connection refused)

### Open questions
* When to split `adapters/hubeau.py` into a package
* Deeper look into OOP/inheritance, invariant/covariant/contravariant etc
