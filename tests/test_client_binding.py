from auto_mas_core import GameEntry
from auto_mas_core.host.config import RefField

from zzzod_adapter.client_binding import AccountClientBinding, ClientBinding


async def test_client_options_and_account_inheritance():
    client = GameEntry.build(payload={"info": {"type": "client"}})
    emulator = GameEntry.build(payload={"info": {"type": "emulator"}})
    await client.activate()
    await emulator.activate()
    for binding in (ClientBinding, AccountClientBinding):
        spec = next(
            item
            for item in binding.model_fields["game_id"].metadata
            if isinstance(item, RefField)
        )
        assert spec.accepts(client)
        assert not spec.accepts(emulator)
        assert spec.default == "-"
        assert ("@parent" in spec.allow_values) == (binding is AccountClientBinding)
        assert spec.on_delete_callback is not None
