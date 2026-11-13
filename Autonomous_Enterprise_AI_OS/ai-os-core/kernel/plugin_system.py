import importlib
import inspect
import logging
import os
import pkgutil
from typing import Any, Optional

from kernel.config import settings

logger = logging.getLogger(__name__)


class PluginMetadata:
    def __init__(self, name: str, version: str, description: str, author: str = "unknown"):
        self.name = name
        self.version = version
        self.description = description
        self.author = author
        self.enabled = False

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "author": self.author,
            "enabled": self.enabled,
        }


class BasePlugin:
    metadata: PluginMetadata

    async def on_load(self):
        pass

    async def on_unload(self):
        pass

    async def execute(self, action: str, params: dict) -> Any:
        raise NotImplementedError

    def get_tools(self) -> list[dict]:
        return []


class PluginSystem:
    def __init__(self):
        self.loaded: dict[str, BasePlugin] = {}
        self.plugin_dir = os.path.join(os.path.dirname(__file__), "..", "plugins")

    async def load_all(self):
        if not os.path.exists(self.plugin_dir):
            os.makedirs(self.plugin_dir, exist_ok=True)
            logger.info("Created plugin directory: %s", self.plugin_dir)

        for finder, name, is_pkg in pkgutil.iter_modules([self.plugin_dir]):
            try:
                await self.load(name)
            except Exception as e:
                logger.error("Failed to load plugin %s: %s", name, e)

        logger.info("PluginSystem: loaded %d plugins", len(self.loaded))

    async def load(self, plugin_name: str):
        if plugin_name in self.loaded:
            logger.warning("Plugin %s already loaded", plugin_name)
            return

        module = importlib.import_module(f"plugins.{plugin_name}")
        for _, obj in inspect.getmembers(module):
            if inspect.isclass(obj) and issubclass(obj, BasePlugin) and obj is not BasePlugin:
                instance = obj()
                await instance.on_load()
                instance.metadata.enabled = True
                self.loaded[plugin_name] = instance
                logger.info("Loaded plugin: %s v%s", plugin_name, instance.metadata.version)
                break

    async def unload(self, plugin_name: str):
        plugin = self.loaded.pop(plugin_name, None)
        if plugin:
            await plugin.on_unload()
            logger.info("Unloaded plugin: %s", plugin_name)

    async def unload_all(self):
        for name in list(self.loaded.keys()):
            await self.unload(name)

    async def execute(self, plugin_name: str, action: str, params: dict) -> Any:
        plugin = self.loaded.get(plugin_name)
        if not plugin:
            raise ValueError(f"Plugin not loaded: {plugin_name}")
        return await plugin.execute(action, params)

    def get_tool(self, plugin_name: str) -> Optional[list[dict]]:
        plugin = self.loaded.get(plugin_name)
        return plugin.get_tools() if plugin else None
