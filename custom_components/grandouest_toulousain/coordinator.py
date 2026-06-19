import logging
from datetime import date, timedelta, datetime
import httpx
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

SCAN_INTERVAL = timedelta(days=1)

LOGIN_URL = "https://grandouesttoulousain.ecocito.com/Usager/Profil/Connexion"
DATA_URL = "https://grandouesttoulousain.ecocito.com/Usager/Json/ObtenirStatistiqueLeveesMensuel"

class EcocitoDataCoordinator(DataUpdateCoordinator):
    """Class to manage fetching data from the Ecocito website."""

    def __init__(self, hass, email, password):
        """Initialize the data coordinator."""
        self.hass = hass
        self.email = email
        self.password = password
        self._client = httpx.AsyncClient(timeout=15.0)

        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
        )
    
    async def async_shutdown(self):
        """Close the httpx client when the coordinator is stopped."""
        await self._client.aclose()

    async def _async_get_waste_data(self, id_matiere: int) -> int:
        """Fetch waste data for a specific waste type."""
        now_utc = datetime.utcnow()
        start_of_year_utc = now_utc.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)

        params = {
            "dateDebut": start_of_year_utc.strftime('%Y-%m-%dT%H:%M:%S.000Z'),
            "dateFin": now_utc.strftime('%Y-%m-%dT%H:%M:%S.000Z'),
            "idMatiere": id_matiere,
            "_": int(now_utc.timestamp() * 1000),
        }
        response = await self._client.get(DATA_URL, params=params)
        response.raise_for_status()
        data = response.json()

        total_collections = 0
        if isinstance(data, list):
            for item in data:
                total_collections += item.get("Nombre", 0)
        
        return total_collections

    async def _async_update_data(self):
        """Fetch the latest data from Ecocito."""
        notification_id = f"{DOMAIN}_update_error"

        try:
            # Étape 1: Se connecter
            login_data = {
                "Identifiant": self.email,
                "MotDePasse": self.password,
            }
            response = await self._client.post(LOGIN_URL, data=login_data)

            if "L\'adresse e-mail ou le mot de passe est incorrect" in response.text:
                raise UpdateFailed("Ecocito login failed: Invalid email or password.")

            _LOGGER.info("Successfully logged in to Ecocito.")

            # Étape 2: Récupérer les données de collecte
            found_data = {}
            found_data["Ordures Ménagères"] = await self._async_get_waste_data(id_matiere=1)
            found_data["Collecte Sélective"] = await self._async_get_waste_data(id_matiere=2)
            found_data["Biodéchets"] = await self._async_get_waste_data(id_matiere=4)
            found_data["Déchets verts"] = await self._async_get_waste_data(id_matiere=3)
            found_data["Verre"] = await self._async_get_waste_data(id_matiere=5)
            
            if not found_data:
                _LOGGER.warning("No waste collection data found.")

            _LOGGER.debug("Fetched data: %s", found_data)

            # En cas de succès, on supprime une éventuelle notification d'erreur précédente
            await self.hass.services.async_call(
                "persistent_notification", "dismiss", {"notification_id": notification_id}
            )

            return found_data

        except Exception as e:
            _LOGGER.error("Error updating data: %r", e)
            await self.hass.services.async_call(
                "persistent_notification",
                "create",
                {
                    "notification_id": notification_id,
                    "title": "Erreur de l'intégration Grand Ouest Toulousain",
                    "message": (
                        "La mise à jour des données a échoué. Le site web a peut-être changé. "
                        f"Veuillez vérifier les journaux pour plus de détails. Erreur: {e!r}"
                    ),
                },
            )
            raise UpdateFailed(f"Error communicating with API: {e!r}") from e
