"""Compatibility for pytest -p spike.prioritize, including installed entry points."""
from failfirst import plugin


def pytest_addhooks(pluginmanager):
    if not pluginmanager.hasplugin("failfirst"):
        pluginmanager.register(plugin, "failfirst")
