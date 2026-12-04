#   AUTO-MAS: A Multi-Script, Multi-Config Management and Automation Software
#   Copyright © 2025-2026 AUTO-MAS Team
#
#   This file is part of AUTO-MAS.
#
#   AUTO-MAS is free software: you can redistribute it and/or modify
#   it under the terms of the GNU Affero General Public License
#   as published by the Free Software Foundation, either version 3 of
#   the License, or (at your option) any later version.
#
#   AUTO-MAS is distributed in the hope that it will be useful,
#   but WITHOUT ANY WARRANTY; without even the implied warranty of
#   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
#   GNU Affero General Public License for more details.
#
#   You should have received a copy of the GNU Affero General Public License
#   along with AUTO-MAS. If not, see <https://www.gnu.org/licenses/>.

"""一条龙应用目录静态解析。

内置应用和 ``plugins/*`` 的声明合并到同一目录。第三方声明单独容错，
只读取常量、不执行代码，供前端「一条龙任务配置」展示可选任务。
"""

import ast
from pathlib import Path, PureWindowsPath

import yaml
from auto_mas_core.host.utils import get_logger

logger = get_logger("绝区零一条龙目录")
# 一条龙入口应用自身不能嵌套进任务列表，排除
_EXCLUDED_APP_IDS = frozenset({"one_dragon"})
_CONST_DECLARATION_NAMES = frozenset(
    {"APP_ID", "APP_NAME", "DEFAULT_GROUP", "INTERNAL_APP", "PRIORITY"}
)


def _read_const_declarations(path: Path, *, strict: bool) -> dict:
    """静态 AST 读取 const 文件的顶层字面量声明，不执行目标代码。"""

    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    declarations: dict = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target, value = node.targets[0], node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            target, value = node.target, node.value
        else:
            continue
        if isinstance(target, ast.Name) and target.id in _CONST_DECLARATION_NAMES:
            try:
                declarations[target.id] = ast.literal_eval(value)
            except (ValueError, TypeError):
                if strict:
                    raise
    return declarations


def _catalog_sort_key(item: dict) -> tuple[bool, int, str]:
    """与上游 ApplicationFactoryManager.discover_factories 对齐的默认排序键。"""

    priority = item.get("priority")
    return (
        priority is None,
        priority if priority is not None else 0,
        str(item["app_id"]),
    )


def _parse_const_file(path: Path) -> dict | None:
    """解析单个 ``*_const.py``，返回应用信息；非应用 const（无 APP_ID）返回 None。"""

    try:
        declarations = _read_const_declarations(path, strict=False)
    except (OSError, SyntaxError, UnicodeDecodeError) as exc:
        logger.warning(f"内置应用声明解析失败，已跳过：{path}: {exc}")
        return None
    app_id = declarations.get("APP_ID")
    if not isinstance(app_id, str) or not app_id.strip():
        return None
    default_group = declarations.get("DEFAULT_GROUP") is True
    internal_app = declarations.get("INTERNAL_APP") is True
    if default_group and internal_app:
        logger.warning(f"内置应用声明冲突（同时为默认组与内部应用），已跳过：{path}")
        return None
    raw_name = declarations.get("APP_NAME")
    app_name = raw_name if isinstance(raw_name, str) and raw_name else app_id
    if "PRIORITY" in declarations:
        raw_priority = declarations["PRIORITY"]
        if raw_priority is not None and type(raw_priority) is not int:
            logger.warning(f"内置应用 PRIORITY 声明无效，已跳过：{path}")
            return None
        priority = raw_priority
    else:
        priority = None
    return {
        "app_id": app_id,
        "app_name": app_name,
        "default_group": default_group,
        "priority": priority,
    }


def list_app_catalog(root: Path, *, include_plugins: bool = True) -> list[dict]:
    """扫描应用 const 文件，返回按 PRIORITY 升序的应用目录。

    元素含 app_id / app_name（中文名）/ default_group（是否默认进一条龙）/
    priority（zzz-od 原生排序，None 置底，对齐上游 discover_factories）。
    """

    app_dir = root / "src" / "zzz_od" / "application"
    if not app_dir.is_dir():
        raise ValueError(f"{root} 下未找到 src/zzz_od/application, 请确认安装目录")

    apps: list[dict] = []
    for path in sorted(app_dir.rglob("*_const.py")):
        info = _parse_const_file(path)
        if info is None or info["app_id"] in _EXCLUDED_APP_IDS:
            continue
        apps.append(info)
    # 插件是可选扩展：单个目录损坏、更新中或权限异常不能影响内置目录。
    known = {item["app_id"].casefold() for item in apps}
    for info in _list_plugin_catalog(root) if include_plugins else []:
        if info["app_id"].casefold() in known:
            logger.warning(f"插件应用 ID 重复，保留先注册的应用：{info['app_id']}")
            continue
        known.add(info["app_id"].casefold())
        apps.append(info)
    apps.sort(key=_catalog_sort_key)
    return apps


def _find_plugin_decl_files(directory: Path) -> tuple[list[Path], list[Path]]:
    """查找目录直属的 factory 与 const 声明文件（仅单层，不递归）。"""
    factories = [
        path
        for path in directory.glob("*.py")
        if path.name == "factory.py" or path.name.endswith("_factory.py")
    ]
    constants = [
        path
        for path in directory.glob("*.py")
        if path.name == "const.py" or path.name.endswith("_const.py")
    ]
    return factories, constants


def _is_repo_plugin_dir(directory: Path) -> bool:
    """判断目录是否是具备 factory/const 声明的插件根。"""
    if directory.is_symlink() or not directory.is_dir():
        return False
    factories, constants = _find_plugin_decl_files(directory)
    return bool(factories and constants)


def _iter_repo_plugin_subdirs(repo_dir: Path) -> list[Path]:
    """收集仓库容器目录下一层的插件目录（不深入超过两层，跳过隐藏目录与符号链接）。"""
    if repo_dir.is_symlink() or not repo_dir.is_dir():
        return []
    try:
        children = sorted(repo_dir.iterdir())
    except OSError:
        return []
    return [
        child
        for child in children
        if not child.name.startswith(".") and _is_repo_plugin_dir(child)
    ]


def _read_plugin_use_dev_ids(root: Path) -> set[str]:
    """读取上游 ``config/env.yml`` 中的 ``plugin_use_dev_ids``（缺省或异常返回空集）。"""
    env_file = root / "config" / "env.yml"
    try:
        if env_file.is_symlink() or not env_file.is_file():
            return set()
        raw = yaml.safe_load(env_file.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError):
        return set()
    if not isinstance(raw, dict):
        return set()
    ids = raw.get("plugin_use_dev_ids")
    if not isinstance(ids, list):
        return set()
    return {
        str(item).strip().casefold()
        for item in ids
        if isinstance(item, str) and item.strip()
    }


def _collect_plugin_directories(plugin_root: Path) -> tuple[list[Path], list[Path]]:
    """按上游 ``one_dragon_context.application_plugin_dirs`` 收集商店与开发版候选插件目录。

    支持：
    - 商店版：``plugins/<id>/`` 与 ``plugins/<repo>/<id>/``
    - 开发版：``plugins/.dev/<id>/`` 与 ``plugins/.dev/<repo>/<id>/``
    父目录本身已是扁平插件（含 factory/const）时不再深入其子目录。
    """
    try:
        top_entries = sorted(plugin_root.iterdir())
    except OSError as exc:
        logger.warning(f"插件目录读取失败，继续使用内置任务：{plugin_root}: {exc}")
        return [], []

    direct_candidates: list[Path] = []
    repo_candidates: list[Path] = []
    dev_candidates: list[Path] = []

    for entry in top_entries:
        if entry.is_symlink() or not entry.is_dir() or entry.name.startswith("."):
            continue
        factories, constants = _find_plugin_decl_files(entry)
        if not (factories and constants):
            nested = _iter_repo_plugin_subdirs(entry)
            if len(nested) == 1:
                # 仓库容器目录（plugins/<repo>/<id>/）：不把容器根当损坏插件
                repo_candidates.append(nested[0])
                continue
            if len(nested) > 1:
                names = ", ".join(p.name for p in nested)
                logger.warning(
                    f"插件仓库 {entry} 包含多个插件目录（{names}），按上游规则跳过整个仓库"
                )
                continue
        direct_candidates.append(entry)

    dev_dir = plugin_root / ".dev"
    if dev_dir.is_dir() and not dev_dir.is_symlink():
        try:
            dev_entries = sorted(dev_dir.iterdir())
        except OSError:
            dev_entries = []
        dev_repo_candidates: list[Path] = []
        for entry in dev_entries:
            if entry.is_symlink() or not entry.is_dir() or entry.name.startswith("."):
                continue
            factories, constants = _find_plugin_decl_files(entry)
            if not (factories and constants):
                nested = _iter_repo_plugin_subdirs(entry)
                if len(nested) == 1:
                    dev_repo_candidates.append(nested[0])
                    continue
                if len(nested) > 1:
                    names = ", ".join(p.name for p in nested)
                    logger.warning(
                        f"插件仓库 {entry} 包含多个插件目录（{names}），按上游规则跳过整个仓库"
                    )
                    continue
            dev_candidates.append(entry)
        dev_candidates.extend(dev_repo_candidates)

    return direct_candidates + repo_candidates, dev_candidates


def _parse_plugin_dir(directory: Path) -> dict | None:
    """只读解析单个插件目录声明，失败时记录警告并返回 ``None``。"""
    try:
        if directory.is_symlink() or not directory.is_dir():
            return None
        factories, constants = _find_plugin_decl_files(directory)
        if len(factories) != 1 or len(constants) != 1:
            raise ValueError("插件根必须各有一个 factory 和 const 文件")
        if factories[0].is_symlink() or constants[0].is_symlink():
            raise ValueError("插件声明文件不能是符号链接")
        declarations = _read_const_declarations(constants[0], strict=True)
        app_id = declarations.get("APP_ID")
        name = declarations.get("APP_NAME")
        default = declarations.get("DEFAULT_GROUP")
        internal = declarations.get("INTERNAL_APP", False)
        priority = declarations.get("PRIORITY")
        # 原生允许工厂构造时覆写排序；仅读取直接声明的整数，不执行插件。
        factory_tree = ast.parse(factories[0].read_text(encoding="utf-8-sig"))
        for cls in factory_tree.body:
            if not isinstance(cls, ast.ClassDef) or not any(
                isinstance(base, ast.Name) and base.id == "ApplicationFactory"
                for base in cls.bases
            ):
                continue
            for method in cls.body:
                if (
                    not isinstance(method, ast.FunctionDef)
                    or method.name != "__init__"
                ):
                    continue
                for statement in method.body:
                    if isinstance(statement, ast.AnnAssign):
                        targets, value = [statement.target], statement.value
                    elif isinstance(statement, ast.Assign):
                        targets, value = statement.targets, statement.value
                    else:
                        continue
                    if any(
                        isinstance(target, ast.Attribute)
                        and isinstance(target.value, ast.Name)
                        and target.value.id == "self"
                        and target.attr == "priority"
                        for target in targets
                    ) and isinstance(value, (ast.Constant, ast.UnaryOp)):
                        try:
                            priority = ast.literal_eval(value)
                        except (ValueError, TypeError):
                            # 动态表达式交给原生执行，保留 const 名称与排序声明。
                            continue
        if (
            not isinstance(app_id, str)
            or not app_id.strip()
            or not isinstance(name, str)
            or not name.strip()
            or app_id != app_id.strip()
            or any(c in app_id for c in '<>:"/\\|?*')
            or any(ord(c) < 32 for c in app_id)
            or app_id.endswith((".", " "))
            or PureWindowsPath(app_id).is_reserved()
            or app_id in {".", ".."}
        ):
            raise ValueError("应用 ID 和名称必须是非空文本")
        if type(default) is not bool or type(internal) is not bool:
            raise ValueError("插件入口声明必须是布尔值")
        if (priority is not None and type(priority) is not int) or (
            default and internal
        ):
            raise ValueError("插件排序或入口声明无效")
        if app_id in _EXCLUDED_APP_IDS:
            raise ValueError("插件不能覆盖一条龙入口")
        return {
            "app_id": app_id,
            "app_name": name,
            "default_group": default,
            "priority": priority,
            "is_plugin": True,
        }
    except Exception as exc:
        logger.warning(f"插件声明读取失败，跳过该插件并继续内置任务：{directory}: {exc}")
        return None


def _list_plugin_catalog(root: Path) -> list[dict]:
    """只读插件目录声明（兼容单层、仓库二级与 .dev 布局），不导入或执行第三方代码。"""
    plugin_root = root / "plugins"
    try:
        if not plugin_root.exists():
            return []
    except OSError as exc:
        logger.warning(f"插件目录读取失败，继续使用内置任务：{plugin_root}: {exc}")
        return []
    market_dirs, dev_dirs = _collect_plugin_directories(plugin_root)
    use_dev_ids = _read_plugin_use_dev_ids(root)

    market_apps: dict[str, dict] = {}
    for directory in market_dirs:
        info = _parse_plugin_dir(directory)
        if info is None:
            continue
        key = info["app_id"].casefold()
        if key in market_apps:
            logger.warning(f"插件应用 ID 重复，保留先注册的应用：{info['app_id']}")
            continue
        market_apps[key] = info

    dev_apps: dict[str, dict] = {}
    for directory in dev_dirs:
        info = _parse_plugin_dir(directory)
        if info is None:
            continue
        key = info["app_id"].casefold()
        if key in dev_apps:
            logger.warning(f"插件应用 ID 重复，保留先注册的应用：{info['app_id']}")
            continue
        dev_apps[key] = info

    # 对齐上游 ApplicationFactoryManager：商店版与 .dev 并存时默认取商店版，
    # 仅在 env.yml plugin_use_dev_ids 中显式指定时切换为 .dev 副本。
    merged: list[dict] = []
    for key, info in market_apps.items():
        if key in dev_apps and key in use_dev_ids:
            merged.append(dev_apps[key])
        else:
            merged.append(info)
    for key, info in dev_apps.items():
        if key not in market_apps:
            merged.append(info)
    return merged
