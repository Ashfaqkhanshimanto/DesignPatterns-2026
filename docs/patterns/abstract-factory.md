# Abstract Factory Pattern — Phase 3

## Problem

A greenhouse can run in different environments. In simulation mode the devices
should use simulated protocols and settings; on the edge they should use
hardware-oriented settings such as Modbus, I²C, or GPIO.

Creating sensors and actuators one by one makes it easy to mix families: a
simulation sensor could end up next to an edge pump. We want one matching set
of devices for the selected environment.

## Intent

Provide one factory interface that creates a complete, compatible device
family. The client chooses `simulation` or `edge` and receives four devices
that all belong to that family, without knowing how each device is configured.

## Where the pattern is used

| Part | Module |
|---|---|
| Abstract factory and concrete factories | `backend/src/domain/devices/family_factory.py` |
| Device entity | `backend/src/domain/devices/entity.py` |
| Application service | `backend/src/application/devices/family_service.py` |
| HTTP endpoints | `backend/src/interfaces/api/devices.py` (`POST /api/devices/provision`, `GET /api/devices`) |
| Database | `backend/src/infrastructure/persistence/device_repository.py` |
| UI family switcher | `frontend/src/features/devices/DeviceFamilySwitcher.tsx` |
| UI device list | `frontend/src/features/devices/DeviceList.tsx` |
| Unit tests | `backend/tests/test_device_family_factory.py` |

## The two families

Both factories create the same four product types:

- moisture sensor
- light sensor
- water pump
- grow light

The difference is their configuration:

| Product | Simulation | Edge |
|---|---|---|
| Moisture sensor | `protocol = simulation` | `protocol = modbus` |
| Light sensor | `protocol = simulation` | `protocol = i2c` |
| Water pump | `protocol = simulation` | `protocol = gpio` |
| Grow light | `protocol = simulation` | `protocol = gpio` |

The edge values are example hardware settings. The project does not control
real GPIO devices yet.

## Factory Method and Abstract Factory together

Phase 2 introduced Factory Method creators such as `MoistureSensorCreator` and
`LightSensorCreator`. They decide how one sensor type is built.

Phase 3 does not replace them. `SimulationDeviceFamilyFactory` and
`EdgeDeviceFamilyFactory` use the Phase 2 creators for the sensor products and
add the actuator products, so the family factory composes the smaller factories
rather than duplicating their defaults.

In short:

- Factory Method creates one kind of product.
- Abstract Factory creates a family of related products.

## Database and API

The existing `devices` table is reused. Phase 3 adds the `device_family`
column; existing sensors were migrated to `simulation`.

`POST /api/devices/provision?family=simulation` creates and saves the complete
family. `GET /api/devices?family=edge` lists only devices from that family.
The response DTO is separate from the domain entity so the domain layer does
not depend on FastAPI or Pydantic.

## Try this extension

Add an `industrial` family.

1. Create `IndustrialDeviceFamilyFactory` in
   `backend/src/domain/devices/family_factory.py`.
2. Return the same four product types with industrial protocols and settings.
3. Register the factory under the `industrial` key.
4. Add a test in `backend/tests/test_device_family_factory.py` asserting four
   devices and a protocol set that differs from `simulation`.
5. Add `industrial` to the frontend family selector.

The API, repository, and database schema do not change.
