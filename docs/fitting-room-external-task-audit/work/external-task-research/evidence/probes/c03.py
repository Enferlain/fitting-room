import anyio
from anyio import wait_all_tasks_blocked

async def probe(capacity):
    send, original = anyio.create_memory_object_stream(capacity)
    answer = []
    async def listen(i, *, task_status=anyio.TASK_STATUS_IGNORED):
        async with original.clone() as port:
            with anyio.CancelScope() as scope:
                task_status.started(scope)
                answer.append((i, await port.receive()))
    async with send, original, anyio.create_task_group() as group:
        with anyio.fail_after(2):
            scopes = []
            for i in range(4):
                scopes.append(await group.start(listen, i))
                await wait_all_tasks_blocked()
            scopes[0].cancel()
            scopes[1].cancel()
            before = send.statistics()
            send.send_nowait("x")
            send.send_nowait("y")
            after = send.statistics()
        print("waiting:",before.tasks_waiting_receive,"buffer before/after:", before.current_buffer_used,after.current_buffer_used)
    print("capacity", capacity, "deliveries", answer)
for backend in ("asyncio", "trio"):
    for cap in (0, 1):
        print(backend)
        anyio.run(probe, cap, backend=backend)
