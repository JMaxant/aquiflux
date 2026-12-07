# Phase 0

### What I built:
* Pydantic Models (HubeauPage, HubeauMeasurement in adapters.hubeau)
* Models tests (TDD)

### New Python concepts:
* Pydantic models base usage (BaseModel, field aliases, model_validate/model_validate_json)
* One file = one module (vs PHP one file = one class)
* pytest fixtures & raises
* "spread" operator ({**MY_DICT, "my_value": "value"} vs PHP's `[...$my_array, 'my_value' => 'value']`)
* Fixtures are injected by name (somewhat comparable to Symfony's autowiring)
* Pydantic type conversion (`list[HubeauMeasurement]`) actually converts data to a list of HubeauMeasurement (while PHP
  would require a dedicated class such as HubeauMeasurementCollection, or would be typed as array with a dockblock)

### What surprised me or what I got wrong:


### Open questions

