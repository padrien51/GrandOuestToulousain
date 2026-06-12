"""Sensor platform for Grand Ouest Toulousain Ecocito."""
import logging
from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import EcocitoDataCoordinator

_LOGGER = logging.getLogger(__name__)

async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up the sensor platform."""
    coordinator: EcocitoDataCoordinator = hass.data[DOMAIN][entry.entry_id]
    
    # On s'assure que les données sont disponibles avant d'ajouter les capteurs
    if coordinator.data:
        async_add_entities([
            GrandOuestToulousainSensor(coordinator, "Ordures Ménagères"),
            GrandOuestToulousainSensor(coordinator, "Collecte Sélective"),
            GrandOuestToulousainSensor(coordinator, "Biodéchets"),
            GrandOuestToulousainSensor(coordinator, "Déchets verts"),
            GrandOuestToulousainSensor(coordinator, "Verre"),
        ])

class GrandOuestToulousainSensor(CoordinatorEntity, SensorEntity):
    """grandouest_toulousain Sensor class."""

    def __init__(self, coordinator: EcocitoDataCoordinator, waste_type: str):
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.waste_type = waste_type
        
        # Générer un ID unique et un nom pour le capteur
        slug = f"{coordinator.email}_{self.waste_type}".replace("@", "_").replace(".", "_").replace(" ", "_").lower()
        self._attr_unique_id = f"ecocito_{slug}"
        self._attr_name = f"Levées {self.waste_type}"
        self._attr_attribution = "Données fournies par Grand Ouest Toulousain Ecocito"

    @property
    def native_value(self):
        """Return the native value of the sensor."""
        return self.coordinator.data.get(self.waste_type)

    @property
    def unit_of_measurement(self):
        """Return the unit of measurement."""
        return "levées"

    @property
    def icon(self):
        """Return the icon to use in the frontend."""
        if "Sélective" in self.waste_type:
            return "mdi:recycle"
        if "Biodéchets" in self.waste_type:
            return "mdi:compost"
        if "Déchets verts" in self.waste_type:
            return "mdi:leaf"
        if "Verre" in self.waste_type:
            return "mdi:bottle-wine"
        return "mdi:trash-can"
    
    @property
    def device_info(self):
        """Return device information."""
        return {
            "identifiers": {(DOMAIN, self.coordinator.email)},
            "name": f"Ecocito ({self.coordinator.email})",
            "manufacturer": "Grand Ouest Toulousain",
            "model": "Collecte de déchets",
            "entry_type": "service",
        }