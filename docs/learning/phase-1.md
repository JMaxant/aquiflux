# Phase 1

### What I built:

* Pydantic Models (HubeauPage, HubeauMeasurement in adapters.hubeau)
* Models tests (TDD)
* Generic `HubeauPage[T: BaseModel]` + aliases `HubeauMeasurementPage`, `HubeauStationPage`
  *`HubeauStation` (12 fields, nullable dates and `aquifer_codes`)
  *`ground_elevation`: `"-999.0"` sentinel → `None` (AfterValidator)
* BssId value object
* Chose bss_id vs code_bss (see ADR007)
* Generic pagination function `_iter_pages_data`
* `fetch_measurements_by_date_range(client, station, *, start=None, end=None)`: optional dates, explicit `sort=asc`, rejects a reversed period
* updated fixtures

### New Python concepts:

* Pydantic models base usage (BaseModel, field aliases, model_validate/model_validate_json)
* One file = one module (vs PHP one file = one class)
* pytest fixtures & raises
* "spread" operator ({**MY_DICT, "my_value": "value"} vs PHP's `[...$my_array, 'my_value' => 'value']`)
* Fixtures are injected by name (somewhat comparable to Symfony's autowiring)
* Pydantic type conversion (`list[HubeauMeasurement]`) actually converts data to a list of HubeauMeasurement (while PHP
  would require a dedicated class such as HubeauMeasurementCollection, or would be typed as array with a dockblock)
* Generics (PEP 695): `class Page[T]`; `T` is fixed by `Page[X]`, which builds a real class at runtime (PHP:
  `@template`, docblock only)
  * can be type bound by inheritance (i.e: `Collection[T: BaseItemClass]` where BaseItemClass can be a custom class or
     BaseModel)
  * can be type constrained (i.e: `Collection[T: (BaseItemClass, OtherBaseItemClass)]` T: **must** be either of those
      types
* Generic functions: `def first[T](seq: Sequence[T]) -> T`
  * the `[T]` after the name **declares** `T` for this function only (PHPStan: `@template T`); the other `T`s **use**
  it
  * `T` must appear in a parameter **and** in the return type: that is what links them. mypy infers `T` from the
  argument at each call
  * `X` = an instance of X, `type[X]` = the class X itself (PHP: `X $x` vs `class-string<X> $class`)
  * `type[...]` only goes in annotations: at the call site, pass the class itself (`HubeauStationPage`, not
  `type[HubeauStationPage]`)
  * applied in `_iter_pages_data[T: BaseModel](..., page_type: type[HubeauPage[T]]) -> Iterator[T]`: one pagination
  loop for every page model
  * `reveal_type(x)`: mypy prints the type it inferred; handy to watch `T` being resolved (try it
  on https://mypy-play.net)
  * `Protocol`: structural typing ("has the right shape") vs PHP nominal `implements`; ports in ADR 0005, fakes in ADR
0006
* `Any` (~ `@phpstan-ignore`) vs `object` (~ "strict" `mixed`)
* dict is invariant because it can be written to; Mapping is read-only, hence covariant: accept Mapping/Sequence in
  parameters, return dict/list.
* Naming: `_private`, `UPPER_CONSTANT`, `CapWords` for classes and aliases, `x_to_y` converters, singular noun adjuncts
  (`MeasurementPage`)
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
* Keyword-only parameters: everything after a bare `*` must be passed by name (`start=…, end=…`): two parameters of the same type can't be swapped by mistake
  * PHP 8 named arguments: the caller chooses; Python's `*`: the function enforces it
  *  `/` is the reverse: what comes before it is positional-only (`len(obj, /)`)
* `x is not None` vs `if x:`: test "was it given", not truthiness (PHP: `!== null` vs `if ($x)`)
* `ValueError` = right type, wrong value (PHP: `\InvalidArgumentException`)
* `date.isoformat()` rather than `strftime("%Y-%m-%d")`
* pytest-httpx:
  * `httpx_mock.get_request()` + `request.url.params`: check what was **sent**
  * comparing `QueryParams` as a whole also catches extra or empty parameters (order-insensitive)
  * no `add_response` = "no request may leave": the absence of a mock is an assertion (PHPUnit: `expects($this->never())`)
* pytest `FAILED` (the test body) vs `ERROR` (a fixture, before or after the test)
* `pytest.raises(X, match=...)`; `as exc_info` only when the exception must be inspected
* `dataclasses.replace(instance, field=value)`: returns a **copy** of a dataclass instance with some fields changed; the
  original is untouched, so it works with `frozen=True` (PHP: PSR-7 `withX()`)
  * takes an instance, not the class
  * in tests: one `_EXPECTED_STATION` constant, then `replace(_EXPECTED_STATION, aquifer_codes=None)` per case, the
    counterpart of `{**_VALID_STATION, "codes_bdlisa": None}` on the input side: each case reads "the valid one, except
    this field"
  * `copy.replace()` (Python 3.13+) does the same for any type that supports it (`datetime`, `namedtuple`…)

### What surprised me or what I got wrong:

* Pydantic validates the whole page: one `null` in station 14 broke the fixture for station 0
* httpx **does not** raise exception on http error (4xx/5xx), unlike Guzzle (more akin to go on the matter, where the
  error is the developer responsibility to handle)
  * Use `response.raise_for_status()` to raise exceptions/errors
  * does however raise error on transport failures (timeout, connection refused)
* Making the pagination generic took several tries:
  * annotated the parameter as a page instance (`HubeauPage[BaseModel]`) while passing the class
  * `model_validate_json` is a classmethod that **returns** a new instance (a named constructor), it does not fill the
  object it is called on: its result was discarded. mypy was green on that one, only the tests caught it
  * wrote `BaseModel` instead of `T` in the parameter: `T` only appeared in the return type, so nothing linked input
  and output
* `NotImplementedError` gives a real red test by test for a not implemented yet function
* Wanted to filter the fixture by date in the date tests: the API filters, the client only forwards the dates. Test the request, not a re-implementation of the API
* Hub'Eau has ~850,000 wells but ~23,000 stations: a valid `bss_id` with no data is normal

### Open questions

* When to split `adapters/hubeau.py` into a package
* Deeper look into OOP/inheritance, invariant/covariant/contravariant etc
* Practise generics outside the project, with `reveal_type`, and break each signature on purpose to read mypy's errors:
  `last(seq)`, `swap(pair)` (two type variables), `longest(a, b)` (bound `T: Sized`), a `Stack[T]` class,
  `create(cls)` (`type[T]` vs `T`), `my_map(func, items)` (`Callable[[T], R]`)
* Consider building a `DateRange` ValueObject 
