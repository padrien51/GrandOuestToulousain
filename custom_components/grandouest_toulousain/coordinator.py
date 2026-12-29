import logging
import re
from datetime import timedelta
from homeassistant.helpers.httpx_client import create_async_httpx_client
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

SCAN_INTERVAL = timedelta(days=1)

LOGIN_URL = "https://grandouesttoulousain.ecocito.com/Usager/Profil/Connexion"
DATA_URL = "https://grandouesttoulousain.ecocito.com/Usager/Collecte/GetStatistiquesCollecte"
TOKEN_RE = re.compile(r'name="__RequestVerificationToken"[^>]*value="([^"]+)"')

class EcocitoDataCoordinator(DataUpdateCoordinator):
    """Class to manage fetching data from the Ecocito website."""

    def __init__(self, hass, email, password):
        """Initialize the data coordinator."""
        self.hass = hass
        self.email = email
        self.password = password
        self._client = create_async_httpx_client(hass, timeout=15.0)

        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
        )

    async def _async_login(self) -> None:
        """Log in to Ecocito, sending the anti-forgery token of the login form."""
        # Repartir d'une session vierge : si l'ancienne est encore ouverte, le site
        # redirige (302) la page de connexion vers /Usager et la mise à jour échoue.
        self._client.cookies.clear()
        page = await self._client.get(LOGIN_URL)
        page.raise_for_status()
        match = TOKEN_RE.search(page.text)

        login_data = {
            "Identifiant": self.email,
            "MotDePasse": self.password,
            "MaintenirConnexion": "false",
            "returnUrl": "",
        }
        if match:
            login_data["__RequestVerificationToken"] = match.group(1)
        else:
            _LOGGER.warning("Anti-forgery token not found on the Ecocito login page.")

        response = await self._client.post(LOGIN_URL, data=login_data)

        # Un login réussi redirige (302) hors de la page de connexion ;
        # un échec réaffiche le formulaire (200 avec le champ mot de passe).
        if response.status_code == 200 and 'name="MotDePasse"' in response.text:
            raise UpdateFailed("Ecocito login failed: invalid email or password.")
        if response.status_code >= 400:
            response.raise_for_status()

    async def _async_get_waste_data(self, id_matiere: int) -> int:
        """Fetch the number of collections this year for a specific waste type."""
        now = dt_util.now()
        params = {
            "annee": now.year,
            "idMatiere": id_matiere,
            "_": int(now.timestamp() * 1000),
        }
        response = await self._client.get(DATA_URL, params=params)
        if response.is_redirect:
            raise UpdateFailed(
                "Ecocito redirected the data request (session not authenticated?)."
            )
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
            await self._async_login()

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
