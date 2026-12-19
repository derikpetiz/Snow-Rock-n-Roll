# Testing notes

Run the self-contained tests from the project root:

~~~powershell
python tests/test_protocol.py
python tests/test_client_write.py
python tests/test_ir_write_safety.py
~~~

These tests cover software behavior and simulated write flows. They do not replace controlled validation on a physical Cube Baby.

Before any real write:
1. Confirm the exact destination bank/slot.
2. Confirm the device is connected and stable.
3. Preserve a backup of the previous contents.
4. Do not disconnect USB during the operation.
5. Verify the result through device readback when supported.