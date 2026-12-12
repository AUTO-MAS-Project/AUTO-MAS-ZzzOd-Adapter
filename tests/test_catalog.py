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


def test_plugin_catalog_discovers_repo_nested_and_dev_layouts(tmp_path):
    """兼容上游 plugins/<repo>/<id>/、plugins/.dev/<id>/ 与 plugins/.dev/<repo>/<id>/ 布局。"""
    (tmp_path / "src/zzz_od/application").mkdir(parents=True)
    layouts = [
        (tmp_path / "plugins/store_repo/store_plugin", "store_plugin", "商店插件", 10),
        (tmp_path / "plugins/.dev/dev_direct", "dev_direct", "开发直装插件", 20),
        (
            tmp_path / "plugins/.dev/dev_repo/dev_nested",
            "dev_nested",
            "开发仓库插件",
            30,
        ),
        # 超过两层的目录不应被扫描（对齐上游只认两层）。
        (
            tmp_path / "plugins/store_repo/sub/too_deep",
            "too_deep",
            "过深目录",
            5,
        ),
    ]
    for plugin_dir, app_id, name, priority in layouts:
        plugin_dir.mkdir(parents=True)
        (plugin_dir / "const.py").write_text(
            f'APP_ID = "{app_id}"\nAPP_NAME = "{name}"\n'
            f"DEFAULT_GROUP = True\nPRIORITY = {priority}\n",
            encoding="utf-8",
        )
        (plugin_dir / "factory.py").write_text(
            "class P(ApplicationFactory):\n"
            "    def __init__(self):\n"
            "        super().__init__()\n",
            encoding="utf-8",
        )
    # 扁平插件目录下的子目录不应被当作仓库插件误收录。
    flat_dir = tmp_path / "plugins/flat_plugin"
    flat_dir.mkdir(parents=True)
    (flat_dir / "const.py").write_text(
        'APP_ID = "flat_plugin"\nAPP_NAME = "扁平插件"\n'
        "DEFAULT_GROUP = True\nPRIORITY = 15\n",
        encoding="utf-8",
    )
    (flat_dir / "factory.py").write_text(
        "class Flat(ApplicationFactory):\n    pass\n",
        encoding="utf-8",
    )
    flat_sub = flat_dir / "example_sub"
    flat_sub.mkdir()
    (flat_sub / "const.py").write_text(
        'APP_ID = "example_sub"\nAPP_NAME = "子目录示例"\n'
        "DEFAULT_GROUP = True\nPRIORITY = 1\n",
        encoding="utf-8",
    )
    (flat_sub / "factory.py").write_text(
        "class Sub(ApplicationFactory):\n    pass\n",
        encoding="utf-8",
    )

    # 同 APP_ID 在商店版与 .dev 并存时默认取商店版；env.yml 显式指定 plugin_use_dev_ids 时切到 .dev。
    dup_dir = tmp_path / "plugins/store_dev_repo/dev_direct"
    dup_dir.mkdir(parents=True)
    (dup_dir / "const.py").write_text(
        'APP_ID = "dev_direct"\nAPP_NAME = "商店版副本"\n'
        "DEFAULT_GROUP = True\nPRIORITY = 99\n",
        encoding="utf-8",
    )
    (dup_dir / "factory.py").write_text(
        "class Dup(ApplicationFactory):\n    pass\n",
        encoding="utf-8",
    )

    # 单个仓库内含多个插件目录时，按上游规则跳过整个仓库。
    for name in ("multi_a", "multi_b"):
        multi_dir = tmp_path / "plugins/multi_repo" / name
        multi_dir.mkdir(parents=True)
        (multi_dir / "const.py").write_text(
            f'APP_ID = "{name}"\nAPP_NAME = "{name}"\n'
            "DEFAULT_GROUP = True\nPRIORITY = 5\n",
            encoding="utf-8",
        )
        (multi_dir / "factory.py").write_text(
            "class M(ApplicationFactory):\n    pass\n",
            encoding="utf-8",
        )

    # 仓库根仅有单个 const.py（非完整扁平插件）时，仍应发现其下合法子插件。
    root_const_repo = tmp_path / "plugins/root_const_repo"
    root_const_child = root_const_repo / "child_plugin"
    root_const_child.mkdir(parents=True)
    (root_const_repo / "const.py").write_text('OTHER = "meta"\n', encoding="utf-8")
    (root_const_child / "const.py").write_text(
        'APP_ID = "child_plugin"\nAPP_NAME = "子插件"\n'
        "DEFAULT_GROUP = True\nPRIORITY = 25\n",
        encoding="utf-8",
    )
    (root_const_child / "factory.py").write_text(
        "class C(ApplicationFactory):\n    pass\n",
        encoding="utf-8",
    )

    catalog = list_app_catalog(tmp_path)
    assert [
        (item["app_id"], item["app_name"], item["priority"]) for item in catalog
    ] == [
        ("store_plugin", "商店插件", 10),
        ("flat_plugin", "扁平插件", 15),
        ("child_plugin", "子插件", 25),
        ("dev_nested", "开发仓库插件", 30),
        ("dev_direct", "商店版副本", 99),
    ]

    (tmp_path / "config").mkdir(parents=True, exist_ok=True)
    (tmp_path / "config/env.yml").write_text(
        "plugin_use_dev_ids:\n  - dev_direct\n",
        encoding="utf-8",
    )
    catalog_use_dev = list_app_catalog(tmp_path)
    assert [
        (item["app_id"], item["app_name"], item["priority"])
        for item in catalog_use_dev
    ] == [
        ("store_plugin", "商店插件", 10),
        ("flat_plugin", "扁平插件", 15),
        ("dev_direct", "开发直装插件", 20),
        ("child_plugin", "子插件", 25),
        ("dev_nested", "开发仓库插件", 30),
    ]
