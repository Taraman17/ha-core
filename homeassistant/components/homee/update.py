"""The homee update platform."""

from typing import override

from pyHomee.const import WarningCode
from pyHomee.model import HomeeWarning

from homeassistant.components.update import UpdateDeviceClass, UpdateEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import HomeeConfigEntry
from .const import DOMAIN

PARALLEL_UPDATES = 0

UPDATE_CODES = [
    WarningCode.UPDATE_AVAILABLE,
    WarningCode.UPDATE_DOWNLOADING,
    WarningCode.UPDATE_INSTALLING,
    WarningCode.UPDATE_IN_PROGRESS,
    WarningCode.UPDATE_SUCCESSFUL,
    WarningCode.UPDATE_CONNECTION_FAILED,
    WarningCode.UPDATE_DOWNLOAD_FAILED,
    WarningCode.UPDATE_INSTALLATION_FAILED,
    WarningCode.UPDATE_PREPARING,
]


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: HomeeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the homee update platform."""
    warning = await config_entry.runtime_data.get_update()

    async_add_entities([HomeeFirmwareUpdate(warning, config_entry)])


class HomeeFirmwareUpdate(UpdateEntity):
    """Representation of a homee update entity."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_device_class = UpdateDeviceClass.FIRMWARE
    # _attr_supported_features = [UpdateEntityFeature.RELEASE_NOTES]
    # _attr_release_notes_messages = (RELEASE_NOTES_MESSAGE_DO_NOT_INTERRUPT)

    def __init__(self, warning: HomeeWarning, entry: HomeeConfigEntry) -> None:
        """Set up the update entity."""
        self._homee = entry.runtime_data
        self._warning = warning
        self._attr_unique_id = f"{entry.unique_id}_firmware"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.runtime_data.settings.uid)},
        )

    @override
    async def async_added_to_hass(self) -> None:
        """Add the homee update entity to home assistant."""
        self.async_on_remove(
            self._homee.warning.add_on_changed_listener(self._on_warning_updated)
        )

    @override
    @property
    def installed_version(self) -> str:
        """Return the installed firmware version."""
        return self._homee.settings.version

    @override
    @property
    def latest_version(self) -> str:
        """Return the newest firmware version."""
        if self._warning.code == WarningCode.UPDATE_AVAILABLE:
            return self._warning.message

        return self._homee.settings.version

    @override
    @property
    def has_update(self) -> bool:
        """Return whether an update is available."""
        return self._warning.code == WarningCode.UPDATE_AVAILABLE

    @override
    @property
    def in_progress(self) -> bool:
        """Return whether the firmware is being installed."""
        return self._warning.code in [
            WarningCode.UPDATE_INSTALLING,
            WarningCode.UPDATE_IN_PROGRESS,
            WarningCode.UPDATE_DOWNLOADING,
            WarningCode.UPDATE_PREPARING,
        ]

    def _on_warning_updated(self, warning: HomeeWarning) -> None:
        """Update entity, if new warning from homee received."""
        if warning.code in UPDATE_CODES:
            self._warning = warning
            self.schedule_update_ha_state()
