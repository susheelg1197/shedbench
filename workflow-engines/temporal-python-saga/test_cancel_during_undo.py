import asyncio, uuid
import pytest
from temporalio import activity
from temporalio.client import WorkflowFailureError
from temporalio.exceptions import ApplicationError
from test_saga import REQ, STEPS, env, start  # the sample's own helpers


def steps(done, attempts, undo_fails_first=False, undo_slow=False, reached=None):
    """add_bank_account fails, so undo starts. The first undo step either fails once with a
    retryable error, as during a short outage, or takes a moment to finish."""

    def make(name):
        @activity.defn(name=name)
        async def step(req) -> None:
            attempts.append(name)
            if name == "add_bank_account":
                raise ApplicationError("rejected", non_retryable=True)
            if name == "disconnect_bank_accounts":
                reached.set()
                if undo_fails_first and attempts.count(name) == 1:
                    raise ApplicationError("service unavailable, try again")
                if undo_slow:
                    await asyncio.sleep(1.5)
            done.append(name)

        return step

    return [make(n) for n in STEPS]


UNDO = ["disconnect_bank_accounts", "remove_client", "clear_postal_addresses"]


@pytest.mark.parametrize("cancel", [False, True])
@pytest.mark.parametrize("kind", ["undo_fails_first", "undo_slow"])
async def test_cancel_while_undo_runs(env, kind, cancel):
    done, attempts, reached = [], [], asyncio.Event()
    worker, handle = await start(env, steps(done, attempts, reached=reached, **{kind: True}))
    async with worker:
        await reached.wait()
        await asyncio.sleep(0.3)
        if cancel:
            await handle.cancel()
        with pytest.raises(WorkflowFailureError):
            await handle.result()
        await asyncio.sleep(3)  # longer than the first retry delay of 1 s
        st = (await handle.describe()).status.name
    undone = [n for n in done if n in UNDO]
    print(f"\nRESULT {kind} cancel={cancel} workflow={st} attempts={attempts.count(UNDO[0])} undone={undone}")
    assert undone == UNDO
