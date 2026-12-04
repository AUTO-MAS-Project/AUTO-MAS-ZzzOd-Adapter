"""将插件配置、执行器和专项路由注册到 MAS。"""

from dataclasses import fields
from typing import Literal

from auto_mas_core import Config, ScriptAdapterPlugin, ScriptEntry, ScriptTypeDecl
from fastapi import APIRouter

from .api import panel_router, router
from .api_service import get_service
from .config import ZzzOdConfig, ZzzOdUserConfig
from .expander import ZzzOdExpander
from .removal import ZzzOdRemoval
from .tools.restore_service import RESTORE_POOLS

_api = APIRouter()
_api.include_router(router, prefix="/api/scripts", tags=["脚本管理"])
_api.include_router(router, prefix="/api/plugin/zzzod_adapter", include_in_schema=False)
_api.include_router(panel_router, prefix="/api/plugin/zzzod_adapter")


def _desktop_session_reason(
    _config: ScriptEntry, elevated: bool
) -> Literal["admin_required"] | None:
    return None if elevated else "admin_required"


def _new_user_defaults() -> dict:
    return {"Info": {"Base": "native", "IfQuickConfig": False}}


_user_defaults = (
    {"new_user_defaults": _new_user_defaults}
    if any(field.name == "new_user_defaults" for field in fields(ScriptTypeDecl))
    else {}
)


class ZzzOdAdapter(ScriptAdapterPlugin):
    _removal: ZzzOdRemoval | None = None
    script_type_key = "ZzzOd"
    api_router = _api
    decl = ScriptTypeDecl(
        script_type=ZzzOdConfig,
        user_type=ZzzOdUserConfig,
        expander_class=ZzzOdExpander,
        activity_game="zenless",
        game_kinds=("client",),
        desktop_session_check=_desktop_session_reason,
        restore_pools=tuple(RESTORE_POOLS),
        **_user_defaults,
    )

    async def pre_enable(self) -> None:
        self._removal = ZzzOdRemoval(get_service(Config).context)
        self._removal.bind()

    async def on_disable(self) -> None:
        # 宿主先移除配置类型，集合的守卫和提交回调仍可使用这一实例。
        if self._removal is not None:
            self._removal.unbind()
            self._removal = None

    async def on_fail_cleanup(self, during, lifecycle_context, exc) -> None:
        if Config.ScriptConfig.entry_types.get(ZzzOdConfig.__name__) is not ZzzOdConfig:
            await self.on_disable()
