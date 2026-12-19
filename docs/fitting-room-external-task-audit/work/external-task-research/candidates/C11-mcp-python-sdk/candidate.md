# C11 · MCP Python SDK · Carry map annotations through tool output

## Baseline research

**Source and date.** MCP Python SDK [#3756](https://github.com/modelcontextprotocol/python-sdk/commit/5a3a23af65def4d636864d55701ff9395cad92d0), [#3758](https://github.com/modelcontextprotocol/python-sdk/pull/3758) · Oct 24.

**Area.** Tool protocol compatibility. **Size.** Medium. **Grading.** `new_test`.

**C11 · modelcontextprotocol/python-sdk** · Snapshot [`77001c96f9507be0f4d009b83210a384a5e08bda`](https://github.com/modelcontextprotocol/python-sdk/commit/77001c96f9507be0f4d009b83210a384a5e08bda) (2026-11-05). Source event [Treat `typing.Dict[str, X]` return annotations like `dict[str, X]` (#3756)][C11-event] (2026-10-24). [`func_metadata.py`](https://github.com/modelcontextprotocol/python-sdk/blob/77001c96f9507be0f4d009b83210a384a5e08bda/src/mcp/server/mcpserver/utilities/func_metadata.py#L493) · [`test_func_metadata.py`](https://github.com/modelcontextprotocol/python-sdk/blob/77001c96f9507be0f4d009b83210a384a5e08bda/tests/server/mcpserver/test_func_metadata.py) · [`structured-output.md`](https://github.com/modelcontextprotocol/python-sdk/blob/77001c96f9507be0f4d009b83210a384a5e08bda/docs/servers/structured-output.md).

**Baseline setup.** Python, Pydantic.

**Audit disposition.** Drop the current formulation from authoring.

The SDK normalizes annotated return types, dispatches to `_create_output_model`, and uses a cached `TypeAdapter` for schema and data. The string-keyed generic path selects the stripped type, and bare `dict` builds its own normalized type. The public patches normalized spelling and bare collection behavior. The current source comments already point at the generic-path omission. [typed-map change](https://github.com/modelcontextprotocol/python-sdk/commit/5a3a23af65def4d636864d55701ff9395cad92d0) · [bare collections](https://github.com/modelcontextprotocol/python-sdk/pull/3758) · [schema and result code](https://github.com/modelcontextprotocol/python-sdk/blob/77001c96f9507be0f4d009b83210a384a5e08bda/src/mcp/server/mcpserver/utilities/func_metadata.py#L493) · [tests](https://github.com/modelcontextprotocol/python-sdk/blob/77001c96f9507be0f4d009b83210a384a5e08bda/tests/server/mcpserver/test_func_metadata.py) · [guide](https://github.com/modelcontextprotocol/python-sdk/blob/77001c96f9507be0f4d009b83210a384a5e08bda/docs/servers/structured-output.md)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 3 | 4 | 3 | 2 | 2 | 3 |

Public event risk **high**. Proposed variant risk **medium**. Setup cost runs from 1 (light) to 5 (heavy).
