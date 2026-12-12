"""The Enigma2 Remote Control integration."""
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.const import (
    CONF_HOST,
    CONF_PASSWORD,
    CONF_PORT,
    CONF_USERNAME,
    Platform,
)

from .const import (
    CONF_ENABLE_BUTTONS,
    CONF_SSL,
    DEFAULT_ENABLE_BUTTONS,
    DEFAULT_PORT,
    DEFAULT_SSL,
    DOMAIN,
)
from .device import Enigma2Device
from .frontend import Enigma2CardRegistration

_LOGGER = logging.getLogger(__name__)

ALL_PLATFORMS = [Platform.REMOTE, Platform.BUTTON]


def _platforms(entry: ConfigEntry) -> list[Platform]:
    """Return the platforms to load; button entities are opt-in."""
    platforms = [Platform.REMOTE]
    if entry.options.get(CONF_ENABLE_BUTTONS, DEFAULT_ENABLE_BUTTONS):
        platforms.append(Platform.BUTTON)
    return platforms


type Enigma2RemoteConfigEntry = ConfigEntry[Enigma2Device]


async def async_setup_entry(hass: HomeAssistant, entry: Enigma2RemoteConfigEntry) -> bool:
    """Set up Enigma2 Remote Control from a config entry."""
    entry.runtime_data = Enigma2Device(
        hass,
        entry.data[CONF_HOST],
        entry.data.get(CONF_PORT, DEFAULT_PORT),
        entry.data.get(CONF_SSL, DEFAULT_SSL),
        entry.data.get(CONF_USERNAME, ""),
        entry.data.get(CONF_PASSWORD, ""),
    )

    platforms = _platforms(entry)
    if Platform.BUTTON not in platforms:
        # Buttons were switched off: drop their registry entries again.
        registry = er.async_get(hass)
        for ent in er.async_entries_for_config_entry(registry, entry.entry_id):
            if ent.domain == Platform.BUTTON:
                registry.async_remove(ent.entity_id)

    await hass.config_entries.async_forward_entry_setups(entry, platforms)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))

    cards = Enigma2CardRegistration(hass)
    await cards.async_register()

    return True


async def async_unload_entry(hass: HomeAssistant, entry: Enigma2RemoteConfigEntry) -> bool:
    """Unload a config entry.

    Always unload every platform: on an options change the new options are
    already active here, so they cannot tell which platforms were loaded.
    """
    unload_ok = await hass.config_entries.async_unload_platforms(entry, ALL_PLATFORMS)

    cards = Enigma2CardRegistration(hass)
    await cards.async_unregister()

    return unload_ok


async def _async_options_updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload the entry when the options change."""
    await hass.config_entries.async_reload(entry.entry_id)
