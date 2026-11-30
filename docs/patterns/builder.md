# Builder Pattern — Phase 4

## Problem

A greenhouse location is more than a name. It contains one or more zones, and
each zone needs a moisture threshold range and an optional watering schedule.

If the API or repository accepted these fields one at a time, it would be easy
to save a location with no zones, a zone whose low threshold is above its high
threshold, or two zones with the same name. Those invalid configurations would
only fail later, when automation tried to read them.

## Intent

Build a valid `LocationConfig` step by step, and let the final `build()` call
reject an incomplete or inconsistent configuration. Callers describe *what*
greenhouse they want; the builder owns *whether that description is valid*.

## Where the pattern is used

| Part | Module |
|---|---|
| Builder and validation rules | `backend/src/domain/locations/config_builder.py` |
| Domain entities | `backend/src/domain/locations/entity.py` |
| Configuration errors | `backend/src/domain/locations/errors.py` |
| Application service | `backend/src/application/locations/config_service.py` |
| HTTP endpoint | `backend/src/interfaces/api/locations.py` (`POST /api/locations/config`) |
| UI panel | `frontend/src/features/locations/LocationConfiguration.tsx` |
| Unit tests | `backend/tests/test_location_config_builder.py` |
| HTTP + DB test | `backend/tests/test_phase14_api.py` |

## How it works

The API request is mapped into a `LocationConfigBuilder`:

```text
POST /api/locations/config
    -> LocationConfigService.create_config()
    -> LocationConfigBuilder
         .set_location_name(...)
         .add_zone(...) for each zone
         .build()
    -> LocationRepository.save_config()
    -> PostgreSQL
```

`build()` checks:

- the location name is not blank;
- at least one zone exists;
- every zone name is present;
- thresholds are between `0.0` and `1.0`;
- low is strictly less than high;
- zone names are unique within the location, case-insensitively.

A rejected configuration raises `ConfigurationError`, which the API returns as
HTTP 400. Nothing is written to the database, so a partially valid location is
never persisted.

The builder also trims the location name and zone names, so the stored values
are the ones the user meant.

## Why not a plain constructor?

A constructor with many positional arguments is easy to call in the wrong
order. A builder makes each step readable and gives the validation one clear
home. The HTTP layer does not need to repeat threshold checks, and tests can
exercise the rules without a database.

## Try this extension

Add a maximum zone count for a location.

1. Add `max_zones` to the builder (or pass it to `build()`).
2. Reject the configuration in `build()` when `len(self._zones) > max_zones`.
3. Return the message as HTTP 400 through the existing `ConfigurationError`
   handling in `interfaces/api/locations.py`.
4. Add a unit test in `backend/tests/test_location_config_builder.py`.

No repository or frontend change is required: the existing error path already
displays the API message. A second exercise is to validate the schedule shape
(for example, `watering_time` must be `HH:MM`) inside `validate_zone`.
