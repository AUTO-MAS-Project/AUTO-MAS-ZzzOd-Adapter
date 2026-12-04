"""覆盖直控与独立模式的任务排序同步、临时项语义、账号增量保存与空表存底。"""

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from auto_mas_core.host.config import ConfigCollection, config_manager
from auto_mas_core.host.models_task import TaskItem, TaskScriptItem, TaskUserItem
from fastapi import FastAPI

from zzzod_adapter import api
from zzzod_adapter.auto_proxy import (
    ZzzOdAutoProxyWorker,
    parse_user_app_group,
    parse_user_apps,
)
from zzzod_adapter.config import ZzzOdConfig, ZzzOdUserConfig
from zzzod_adapter.expander import ZzzOdExpander
from zzzod_adapter.tools import (
    NativeTaskOrderConflictError,
    instance_dir,
    list_app_catalog,
    materialize_user_applist,
    read_app_group,
    read_game,
    read_game_account,
    read_native_tasks,
    reorder_native_tasks,
    save_native_tasks,
    toggle_native_task,
    write_app_group,
    write_game,
)
from zzzod_adapter.tools import (
    native_config as native_config_mod,
)


def _setup_onedragon(tmp_path):
    root = tmp_path / "onedragon"
    app_dir = root / "src" / "zzz_od" / "application"
    app_dir.mkdir(parents=True)
    for app_id, name, priority, default_group in [
        ("new_high", "新任务高", -5, True),
        ("new_low", "新任务低", 20, True),
        ("mail", "邮件", 10, True),
        ("coffee", "咖啡", None, True),
        ("tool_only", "独立工具", 1, False),
    ]:
        prio_line = "" if priority is None else f"PRIORITY = {priority}\n"
        (app_dir / f"{app_id}_const.py").write_text(
            f'APP_ID = "{app_id}"\nAPP_NAME = "{name}"\n'
            f"DEFAULT_GROUP = {default_group}\n{prio_line}",
            encoding="utf-8",
        )
    slot_dir = instance_dir(root, 1)
    slot_dir.mkdir(parents=True)
    (root / "config" / "one_dragon.yml").write_bytes(
        b"instance_list:\n  - idx: 1\n    name: Main\n    active: true\n"
    )
    return root, slot_dir


def test_native_tasks_toggle_reorder_and_replace_align_with_upstream(tmp_path):
    root, slot_dir = _setup_onedragon(tmp_path)
    write_app_group(
        slot_dir,
        [
            {"app_id": "removed_plugin", "enabled": True},
            {"app_id": "coffee", "enabled": True},
            {"app_id": "tool_only", "enabled": False},
            {"app_id": "mail", "enabled": False},
        ],
    )
    catalog = list_app_catalog(root)

    # 读取：隐藏未注册/非默认组项，未落盘新任务按目录顺序置前。
    tasks = read_native_tasks(root, 1, catalog)
    assert [(t["app_id"], t["enabled"], t["priority"]) for t in tasks] == [
        ("new_high", False, -5),
        ("new_low", False, 20),
        ("coffee", True, None),
        ("mail", False, 10),
    ]

    # 1. 切换已保存项开关：两个新任务仍未落盘，隐藏项和已有顺序不动。
    toggle_native_task(root, 1, "coffee", False, catalog=catalog)
    assert read_app_group(slot_dir) == [
        {"app_id": "removed_plugin", "enabled": True},
        {"app_id": "coffee", "enabled": False},
        {"app_id": "tool_only", "enabled": False},
        {"app_id": "mail", "enabled": False},
    ]

    # 2. 禁用未落盘新任务：no-op；不在默认组目录中的未知/隐藏 ID（即使已在磁盘）均应拒绝。
    toggle_native_task(root, 1, "new_low", False, catalog=catalog)
    assert "new_low" not in {item["app_id"] for item in read_app_group(slot_dir)}
    for invalid_id in ("ghost_app", "removed_plugin", "tool_only"):
        with pytest.raises(ValueError, match="不在默认一条龙目录"):
            toggle_native_task(root, 1, invalid_id, True, catalog=catalog)
        with pytest.raises(ValueError, match="不在默认一条龙目录"):
            reorder_native_tasks(root, 1, [invalid_id, "coffee"], catalog=catalog)

    # 3. 仅启用一个未落盘新任务：只将该项按头部位置纳入已保存序列，另一新任务仍未落盘。
    toggle_native_task(root, 1, "new_low", True, catalog=catalog)
    assert read_app_group(slot_dir) == [
        {"app_id": "removed_plugin", "enabled": True},
        {"app_id": "new_low", "enabled": True},
        {"app_id": "tool_only", "enabled": False},
        {"app_id": "coffee", "enabled": False},
        {"app_id": "mail", "enabled": False},
    ]
    assert [t["app_id"] for t in read_native_tasks(root, 1, catalog)] == [
        "new_high",
        "new_low",
        "coffee",
        "mail",
    ]

    # 4. 外部先开启 mail，随后 MAS 显式拖拽（只传 ID 顺序）：
    # 若期望基线与磁盘可见顺序不一致，应抛冲突且不写盘；基线一致时保留磁盘最新开关状态与隐藏项原位。
    write_app_group(
        slot_dir,
        [
            {"app_id": "removed_plugin", "enabled": True},
            {"app_id": "new_low", "enabled": True},
            {"app_id": "tool_only", "enabled": False},
            {"app_id": "coffee", "enabled": False},
            {"app_id": "mail", "enabled": True},
        ],
    )
    with pytest.raises(NativeTaskOrderConflictError):
        reorder_native_tasks(
            root,
            1,
            ["mail", "new_high", "coffee", "new_low"],
            catalog=catalog,
            expected_order=["new_high", "coffee", "new_low", "mail"],
        )
    assert read_app_group(slot_dir) == [
        {"app_id": "removed_plugin", "enabled": True},
        {"app_id": "new_low", "enabled": True},
        {"app_id": "tool_only", "enabled": False},
        {"app_id": "coffee", "enabled": False},
        {"app_id": "mail", "enabled": True},
    ]
    reorder_native_tasks(
        root,
        1,
        ["mail", "new_high", "coffee", "new_low"],
        catalog=catalog,
        expected_order=["new_high", "new_low", "coffee", "mail"],
    )
    assert read_app_group(slot_dir) == [
        {"app_id": "removed_plugin", "enabled": True},
        {"app_id": "mail", "enabled": True},
        {"app_id": "tool_only", "enabled": False},
        {"app_id": "new_high", "enabled": False},
        {"app_id": "coffee", "enabled": False},
        {"app_id": "new_low", "enabled": True},
    ]

    # 4b. reorder_native_tasks 仅读取一次 _group.yml 快照（避免校验与写回之间 TOCTOU 覆盖开关）。
    read_count = 0
    real_read_app_group = native_config_mod.read_app_group

    def counted_read(path):
        nonlocal read_count
        read_count += 1
        return real_read_app_group(path)

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(native_config_mod, "read_app_group", counted_read)
        reorder_native_tasks(
            root,
            1,
            ["mail", "new_high", "coffee", "new_low"],
            catalog=catalog,
            expected_order=["mail", "new_high", "coffee", "new_low"],
        )
    assert read_count == 1

    # 5. 原有 save_native_tasks 整表替换契约保持不变（传 [] 可清空）。
    save_native_tasks(root, 1, [])
    assert read_app_group(slot_dir) == []


async def test_native_config_api_toggle_order_account_and_legacy_tasks(
    tmp_path, monkeypatch
):
    root, slot_dir = _setup_onedragon(tmp_path)
    write_app_group(
        slot_dir,
        [
            {"app_id": "mail", "enabled": True},
            {"app_id": "coffee", "enabled": False},
        ],
    )
    scripts = ConfigCollection.build([ZzzOdConfig])
    await scripts.activate()
    sid = scripts.add(ZzzOdConfig, payload={"Info": {"RootPath": str(root)}})
    await scripts.commit()
    monkeypatch.setattr(
        api,
        "Config",
        SimpleNamespace(
            ScriptConfig=scripts, flush=config_manager.flush, add_user=AsyncMock()
        ),
    )
    app = FastAPI()
    app.include_router(api.router)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        # 外部改序后，在 MAS 只点账号保存（不传 tasks），不能覆盖外部 _group.yml。
        write_app_group(
            slot_dir,
            [
                {"app_id": "coffee", "enabled": True},
                {"app_id": "mail", "enabled": True},
            ],
        )
        res = await client.post(
            "/zzzod/native-config/save",
            json={
                "scriptId": str(sid),
                "instanceIdx": 1,
                "account": {"account": "user@example.com"},
            },
        )
        body = res.json()
        assert body["code"] == 200, body
        assert [t["app_id"] for t in body["tasks"]] == [
            "new_high",
            "new_low",
            "coffee",
            "mail",
        ]
        assert read_app_group(slot_dir) == [
            {"app_id": "coffee", "enabled": True},
            {"app_id": "mail", "enabled": True},
        ]

        # 通过 taskToggle 切换单个任务，同样基于磁盘最新顺序且不落盘未启用新任务。
        res = await client.post(
            "/zzzod/native-config/save",
            json={
                "scriptId": str(sid),
                "instanceIdx": 1,
                "taskToggle": {"app_id": "mail", "enabled": False},
            },
        )
        assert res.json()["code"] == 200
        assert read_app_group(slot_dir) == [
            {"app_id": "coffee", "enabled": True},
            {"app_id": "mail", "enabled": False},
        ]

        # 通过 taskOrder 携带过期 expectedTaskOrder（即便混合携带 account）：
        # 返回 409 且带回磁盘最新列表，既不覆盖 _group.yml 也不提前写入账号。
        stale_res = await client.post(
            "/zzzod/native-config/save",
            json={
                "scriptId": str(sid),
                "instanceIdx": 1,
                "account": {"account": "should_not_persist@example.com"},
                "taskOrder": ["mail", "new_high", "coffee", "new_low"],
                "expectedTaskOrder": ["new_high", "new_low", "mail", "coffee"],
            },
        )
        stale_body = stale_res.json()
        assert stale_body["code"] == 409, stale_body
        assert [t["app_id"] for t in stale_body["tasks"]] == [
            "new_high",
            "new_low",
            "coffee",
            "mail",
        ]
        assert read_app_group(slot_dir) == [
            {"app_id": "coffee", "enabled": True},
            {"app_id": "mail", "enabled": False},
        ]
        assert read_game_account(slot_dir).get("account") == "user@example.com"

        # 单字段 launchArgs 增量保存（只提交 dx12）不会覆盖磁盘已有高级参数。
        write_game(slot_dir, {"launch_argument_advance": "-custom-flag"})
        launch_res = await client.post(
            "/zzzod/native-config/save",
            json={
                "scriptId": str(sid),
                "instanceIdx": 1,
                "launchArgs": {"dx12": True},
            },
        )
        assert launch_res.json()["code"] == 200, launch_res.json()
        assert "-custom-flag" in str(
            read_game(slot_dir).get("launch_argument_advance") or ""
        )
        assert "-use-d3d12" in str(
            read_game(slot_dir).get("launch_argument_advance") or ""
        )

        # 通过 taskOrder 仅调整顺序（基线匹配），保留磁盘最新开关状态。
        res = await client.post(
            "/zzzod/native-config/save",
            json={
                "scriptId": str(sid),
                "instanceIdx": 1,
                "taskOrder": ["mail", "new_high", "coffee", "new_low"],
                "expectedTaskOrder": ["new_high", "new_low", "coffee", "mail"],
            },
        )
        assert res.json()["code"] == 200
        assert read_app_group(slot_dir) == [
            {"app_id": "mail", "enabled": False},
            {"app_id": "new_high", "enabled": False},
            {"app_id": "coffee", "enabled": True},
            {"app_id": "new_low", "enabled": False},
        ]

        # 互斥校验：tasks / taskOrder / taskToggle 不能同时提交。
        conflict = await client.post(
            "/zzzod/native-config/save",
            json={
                "scriptId": str(sid),
                "instanceIdx": 1,
                "tasks": [{"app_id": "mail", "enabled": True}],
                "taskToggle": {"app_id": "mail", "enabled": False},
            },
        )
        assert conflict.json()["code"] == 400

        # 旧版整表替换契约：tasks=[] 清空编排。
        cleared = await client.post(
            "/zzzod/native-config/save",
            json={"scriptId": str(sid), "instanceIdx": 1, "tasks": []},
        )
        assert cleared.json()["code"] == 200
        assert read_app_group(slot_dir) == []


async def test_independent_injection_and_empty_applist_materialization(tmp_path):
    root, _ = _setup_onedragon(tmp_path)
    slot_dir = instance_dir(root, 1001)
    slot_dir.mkdir(parents=True)
    full_apps = [
        {"app_id": "coffee", "enabled": False},
        {"app_id": "mail", "enabled": True},
    ]
    scripts = ConfigCollection.build([ZzzOdConfig])
    await scripts.activate()
    sid = scripts.add(
        ZzzOdConfig,
        payload={
            "Info": {"RootPath": str(root)},
            "Game": {"AccountSwitch": "多实例切换"},
        },
    )
    await scripts.commit()
    script = scripts[sid]
    uid = script.users.add(
        ZzzOdUserConfig,
        payload={
            "Info": {
                "Base": "independent",
                "SlotIdx": 1001,
                "Id": "user@example.com",
                "Password": "secret",
            },
            "OneDragon": {"AppList": json.dumps(full_apps)},
        },
    )
    nested_plugin_apps = [
        {"app_id": "nested_repo_plugin", "enabled": True},
        {"app_id": "mail", "enabled": False},
    ]
    uid_nested_plugin = script.users.add(
        ZzzOdUserConfig,
        payload={
            "Info": {
                "Base": "independent",
                "SlotIdx": 1002,
                "Id": "plugin@example.com",
                "Password": "secret",
            },
            "OneDragon": {"AppList": json.dumps(nested_plugin_apps)},
        },
    )
    uid_all_disabled = script.users.add(
        ZzzOdUserConfig,
        payload={
            "Info": {
                "Base": "independent",
                "SlotIdx": 1003,
                "Id": "disabled@example.com",
                "Password": "secret",
            },
            "OneDragon": {
                "AppList": json.dumps(
                    [
                        {"app_id": "coffee", "enabled": False},
                        {"app_id": "mail", "enabled": False},
                    ]
                )
            },
        },
    )
    await script.users.commit()
    user_cfg = script.users[uid]

    assert parse_user_apps(user_cfg) == [{"app_id": "mail", "enabled": True}]
    assert parse_user_app_group(user_cfg) == full_apps

    # 验证代理 worker 的多账号收集入口透传完整编排（含禁用项）并写入槽目录：
    # 仅启用静态目录未扫到的原生插件（如 plugins/<repo>/<plugin>）时不应误拦截，
    # 仅当没有任何 enabled 项时才跳过该账号。
    task = TaskItem()
    await task.activate()
    rid = task.scripts.add(TaskScriptItem, payload={"info": {"script_id": str(sid)}})
    await task.scripts.commit()
    run_script = task.scripts[rid]
    urid = run_script.users.add(TaskUserItem, payload={"info": {"user_id": str(uid)}})
    urid_plugin = run_script.users.add(
        TaskUserItem, payload={"info": {"user_id": str(uid_nested_plugin)}}
    )
    urid_disabled = run_script.users.add(
        TaskUserItem, payload={"info": {"user_id": str(uid_all_disabled)}}
    )
    await run_script.users.commit()
    user_item = run_script.users[urid]
    plugin_item = run_script.users[urid_plugin]
    disabled_item = run_script.users[urid_disabled]
    worker = ZzzOdAutoProxyWorker(
        ZzzOdExpander(run_script, script),
        user_item,
        user_cfg,
        participants=(user_item, plugin_item, disabled_item),
    )
    worker.script_root_path = root
    collected = await worker._collect_inject_users()
    assert len(collected) == 2
    assert collected[0][0] is user_item
    assert collected[0][2] == full_apps
    assert collected[1][0] is plugin_item
    assert collected[1][2] == nested_plugin_apps
    worker._inject_user_config(1001, user_cfg, collected[0][2])
    assert read_app_group(slot_dir) == full_apps

    # 仅显式合法 JSON 列表（含 "[]"）写盘；None / 空串 / 非法 JSON 不清空旧槽。
    assert materialize_user_applist(slot_dir, None) is False
    assert materialize_user_applist(slot_dir, "") is False
    assert read_app_group(slot_dir) == full_apps
    assert materialize_user_applist(slot_dir, "[]") is True
    assert read_app_group(slot_dir) == []
    write_app_group(slot_dir, full_apps)
    assert materialize_user_applist(slot_dir, "{invalid") is False
    assert read_app_group(slot_dir) == full_apps
