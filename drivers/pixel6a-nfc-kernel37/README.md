# NFC support for exact kernel 37

The driver extends the original Bluejay direct NCI transport. Patch0
adds the documented ST HAL NFC On command, reset handling, and a second
core initialization. Normal ST idle bytes do not stop the interrupt.
The patch keeps its GPL-2.0-only license. It contains no firmware or
card data.

Native build, mode setup, and a five-second ISO 14443 polling start and
stop test pass. Physical card detection is in progress. NFC bus activation
stays manual. Keep installed kernel 33 recovery and timed RAM tests.
Keep audio muted. No partitions were flashed.
