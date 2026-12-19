# Architecture overview

## Application layers

- UI: PySide6 desktop interface.
- Device client: USB/MIDI communication and operation orchestration.
- Protocol: packet structures, memory addresses and acknowledgements.
- Preset layer: preset JSON parsing, validation and serialization.
- IR layer: WAV decoding, sample conversion and device-sector preparation.
- Catalog layer: amplifier metadata and suggested cabinet references.

## Memory model

The project deliberately separates two different resources on the Cube Baby:

- A/B/C: three music preset banks.
- IR 1–8: eight user cabinet impulse-response positions.

A preset can select an IR position already stored on the pedal. It must not write or overwrite the IR memory. IR installation must target one of the eight IR positions and must not modify A/B/C.

## Device protocol caution

Parts of the Cube Baby communication flow are based on protocol investigation and reverse engineering. Simulated tests are useful for regression control but do not prove compatibility with every hardware revision or firmware.