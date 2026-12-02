"""以 LogFlow 子进程捕获的节点核对一条龙账号归属和旧报告语义。"""

import asyncio
from datetime import datetime, timedelta

import pytest
from auto_mas_core.log_flow import FileInput, LogMonitor, analyze_logs

from zzzod_adapter.auto_proxy import _LogCursor
from zzzod_adapter.log_nodes import DECLARATION, ZzzOdNodes


@pytest.mark.parametrize("replacement", ("append", "rotate", "truncate"))
async def test_shared_file_monitor_drains_nodes_without_replaying_old_log(
    tmp_path, replacement
):
    path = tmp_path / "one-dragon.log"
    started = datetime.now().astimezone().replace(hour=12, minute=0, second=0)
    current = started + timedelta(seconds=1)
    seen = []
    ready = asyncio.Event()

    async def business_callback(lines, _time):
        seen.extend(lines)
        ready.set()

    monitor = LogMonitor((1, 13), "%H:%M:%S.%f", business_callback)
    # 上游行只有钟点，之前那轮若是昨天夜里，单靠钟点过滤会误收这条。
    path.write_text("[23:59:00.000] 指令[ 领取奖励 ] 执行失败\n", encoding="utf-8")
    cursor = _LogCursor.capture(path)
    assert cursor is not None
    async with analyze_logs(DECLARATION, monitor=monitor) as analysis:
        if replacement == "rotate":
            path.rename(path.with_suffix(".old"))
        elif replacement == "truncate":
            path.write_text("", encoding="utf-8")
        with path.open("a", encoding="utf-8") as stream:
            stream.write(
                f"[{current:%H:%M:%S}.001] 开始加载实例配置 101\n"
                f"[{current:%H:%M:%S}.002] 指令[ 领取奖励 ] 执行成功\n"
            )
        await monitor.start_monitor_file(lambda: path, started, cursor.offset_for(path))
        try:
            async with asyncio.timeout(5):
                await ready.wait()
            with path.open("a", encoding="utf-8") as stream:
                stream.write(f"[{current:%H:%M:%S}.003] 应用已完成 日常\n")
        finally:
            await monitor.stop()
    assert analysis.result is not None and analysis.result.complete
    nodes = ZzzOdNodes({"领取奖励", "日常"})
    nodes.record_attempt(analysis.result.nodes, (101,), started_at=started)
    assert [(node.status, node.text) for node in nodes.for_account({101: ""})] == [
        ("success", "领取奖励"),
        ("skipped", "日常"),
    ]
    assert "执行失败" not in "".join(seen)


async def test_logflow_attempts_keep_slot_ownership_and_real_terminal_results(tmp_path):
    path = tmp_path / "one-dragon.log"
    path.write_text(
        "开始加载实例配置 101\n指令[ 领取奖励 ] 执行失败\n", encoding="utf-8"
    )
    source = await FileInput(path=str(path)).capture_start()
    nodes = ZzzOdNodes({"体力刷本", "领取奖励", "通知"})
    started = datetime(2026, 12, 1, 8)

    async with analyze_logs(DECLARATION, file=source) as flow:
        with path.open("a", encoding="utf-8") as stream:
            stream.write(
                "开始加载实例配置 101\n"
                "指令[ 进入战斗 ] 执行失败 返回状态 驱动盘数量已达到可拥有上限\n"
                "[08:01:12.000] 指令[ 体力刷本 ] 执行成功 返回状态 剩余电量 60\n"
                "指令[ 通知 ] 执行失败 返回状态 有任务失败\n"
                "开始加载实例配置 102\n"
                "指令[ 领取奖励 ] 执行失败 返回状态 未找到奖励\n"
                "开始加载实例配置 999\n"
                "指令[ 领取奖励 ] 执行成功\n"
            )
    assert flow.result is not None and flow.result.complete
    nodes.record_attempt(flow.result.nodes, (101, 102), started_at=started)
    old_second = nodes.for_account({101: "A", 102: "B"})[-1]

    retry = await FileInput(path=str(path)).capture_start()
    async with analyze_logs(DECLARATION, file=retry) as flow:
        with path.open("a", encoding="utf-8") as stream:
            stream.write(
                "开始加载实例配置 101\n"
                "应用已完成 体力刷本\n"
                "开始加载实例配置 102\n"
                "应用已完成 领取奖励\n"
            )
    assert flow.result is not None and flow.result.complete
    nodes.record_attempt(flow.result.nodes, (101, 102), started_at=started)

    first = nodes.for_account({101: ""})
    second = nodes.for_account({102: ""})
    assert [(node.status, node.text) for node in first] == [
        ("success", "体力刷本"),
        ("exception", "体力刷本（驱动盘数量已达到可拥有上限）"),
        ("info", "🔋 剩余体力: 60"),
    ]
    assert first[0].timestamp == started.replace(minute=1, second=12).timestamp()
    assert [(node.status, node.text) for node in second] == [
        ("failed", "领取奖励（未找到奖励）")
    ]
    assert second[0].node_id == old_second.node_id
    assert second[0].revision == old_second.revision

    retry = await FileInput(path=str(path)).capture_start()
    async with analyze_logs(DECLARATION, file=retry) as flow:
        with path.open("a", encoding="utf-8") as stream:
            stream.write(
                "开始加载实例配置 101\n"
                "指令[ 领取奖励 ] 执行成功\n"
                "开始加载实例配置 102\n"
                "指令[ 领取奖励 ] 执行成功\n"
            )
    assert flow.result is not None and flow.result.complete
    preview = nodes.preview_attempt(flow.result.nodes, (101, 102), started_at=started)
    new_second = preview.for_account({101: "A", 102: "B"})[-1]
    assert new_second.sequence != old_second.sequence
    assert new_second.node_id == old_second.node_id
    assert new_second.revision == old_second.revision + 1
