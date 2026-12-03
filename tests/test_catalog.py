"""插件声明只读：兼容原生文件名且不执行第三方代码。"""

import pytest

from zzzod_adapter.tools.catalog import list_app_catalog


def test_plugin_catalog_reads_native_metadata_without_executing_plugins(tmp_path):
    (tmp_path / "src/zzz_od/application").mkdir(parents=True)
    for directory, prefix, priority in [
        ("graphics_low", "", 50),
        ("legacy", "legacy_", 2900),
    ]:
        plugin = tmp_path / "plugins" / directory
        plugin.mkdir(parents=True)
        (plugin / f"{prefix}const.py").write_text(
            f'APP_ID = "{directory}"\nAPP_NAME = "中文名称"\nDEFAULT_GROUP = True\n',
            encoding="utf-8",
        )
        # 执行任一声明文件都应失败；排序只读取构造函数内的直接字面量。
        with (plugin / f"{prefix}const.py").open("a", encoding="utf-8") as stream:
            stream.write('raise RuntimeError("must not execute")\n')
        (plugin / f"{prefix}factory.py").write_text(
            'raise RuntimeError("must not execute")\n'
            "class PluginFactory(ApplicationFactory):\n"
            "    def __init__(self):\n"
            f"        self.priority: int | None = {priority}\n",
            encoding="utf-8",
        )
    catalog = list_app_catalog(tmp_path)
    assert [
        (item["app_id"], item["app_name"], item["priority"]) for item in catalog
    ] == [
        ("graphics_low", "中文名称", 50),
        ("legacy", "中文名称", 2900),
    ]
    assert all(item["is_plugin"] and item["default_group"] for item in catalog)


@pytest.mark.parametrize("expression, expected", [("-OFFSET", 75), ("-50", -50)])
def test_optional_factory_priority_preserves_plugin_metadata(
    tmp_path, expression, expected
):
    (tmp_path / "src/zzz_od/application").mkdir(parents=True)
    plugin = tmp_path / "plugins/example"
    plugin.mkdir(parents=True)
    (plugin / "const.py").write_text(
        'APP_ID="example"\nAPP_NAME="示例插件"\nDEFAULT_GROUP=True\nPRIORITY=75\n',
        encoding="utf-8",
    )
    (plugin / "factory.py").write_text(
        "from . import const\n"
        "OFFSET=50\n"
        "class Example(ApplicationFactory):\n"
        "    def __init__(self):\n"
        "        super().__init__(const)\n"
        f"        self.priority = {expression}\n",
        encoding="utf-8",
    )
    catalog = list_app_catalog(tmp_path)
    assert [
        (item["app_id"], item["app_name"], item["priority"]) for item in catalog
    ] == [("example", "示例插件", expected)]


def test_builtin_and_plugin_priority_ast_and_none_sorting(tmp_path):
    app_dir = tmp_path / "src/zzz_od/application"
    app_dir.mkdir(parents=True)
    # 负数、带类型注解、显式正号、大整数、省略/None 及 UTF-8 BOM 均应与上游排序键一致。
    (app_dir / "neg_const.py").write_text(
        'APP_ID = "neg"\nAPP_NAME = "负权重"\nDEFAULT_GROUP = True\nPRIORITY = -10\n',
        encoding="utf-8-sig",
    )
    (app_dir / "ann_const.py").write_text(
        'APP_ID: str = "ann"\nAPP_NAME: str = "注解负权重"\n'
        "DEFAULT_GROUP: bool = True\nPRIORITY: int = -5\n",
        encoding="utf-8",
    )
    (app_dir / "huge_const.py").write_text(
        'APP_ID = "huge"\nAPP_NAME = "超大权重"\nDEFAULT_GROUP = True\nPRIORITY = +10000\n',
        encoding="utf-8",
    )
    (app_dir / "none_a_const.py").write_text(
        'APP_ID = "none_a"\nAPP_NAME = "无权重A"\nDEFAULT_GROUP = True\n',
        encoding="utf-8",
    )
    (app_dir / "none_b_const.py").write_text(
        'APP_ID = "none_b"\nAPP_NAME = "无权重B"\nDEFAULT_GROUP = True\nPRIORITY = None\n',
        encoding="utf-8",
    )
    # 非 UTF-8 坏文件、非法布尔 PRIORITY 与冲突声明应单文件跳过，不阻断整体目录。
    (app_dir / "broken_const.py").write_bytes(b"\xff\xfeinvalid")
    (app_dir / "bool_prio_const.py").write_text(
        'APP_ID = "bool_prio"\nAPP_NAME = "布尔权重"\n'
        "DEFAULT_GROUP = True\nPRIORITY = True\n",
        encoding="utf-8",
    )
    (app_dir / "conflict_const.py").write_text(
        'APP_ID = "conflict"\nAPP_NAME = "冲突"\n'
        "DEFAULT_GROUP = True\nINTERNAL_APP = True\n",
        encoding="utf-8",
    )
    plugin = tmp_path / "plugins/plugin_none"
    plugin.mkdir(parents=True)
    (plugin / "const.py").write_text(
        'APP_ID = "plugin_none"\nAPP_NAME = "无权重插件"\nDEFAULT_GROUP = True\n',
        encoding="utf-8",
    )
    (plugin / "factory.py").write_text(
        "class PluginNone(ApplicationFactory):\n"
        "    def __init__(self):\n"
        "        super().__init__()\n",
        encoding="utf-8",
    )

    catalog = list_app_catalog(tmp_path)
    assert [(item["app_id"], item["priority"]) for item in catalog] == [
        ("neg", -10),
        ("ann", -5),
        ("huge", 10000),
        ("none_a", None),
        ("none_b", None),
        ("plugin_none", None),
    ]
