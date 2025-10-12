# Intégration Grand Ouest Toulousain Ecocito pour Home Assistant

Cette intégration pour Home Assistant vous permet de suivre votre production de déchets en récupérant le nombre de levées de vos bacs (Ordures Ménagères et Collecte Sélective) depuis le site [Ecocito du Grand Ouest Toulousain](https://grandouesttoulousain.ecocito.com/).

## Fonctionnalités

-   Crée des capteurs pour le nombre de levées des **Ordures Ménagères**, de la **Collecte Sélective**, des **Biodéchets**, des **Déchets verts** et du **Verre**.
-   Les données sont récupérées une fois par jour pour minimiser la charge sur le serveur.
-   Une **notification d'alerte** est automatiquement créée dans Home Assistant si la récupération des données échoue (par exemple, en cas de changement sur le site web). La notification disparaît lorsque le problème est résolu.
-   Configuration simple via l'interface utilisateur de Home Assistant.

## Installation

### Méthode 1 : HACS (Home Assistant Community Store) - Recommandé

Si vous avez [HACS](https://hacs.xyz/) installé, vous pouvez ajouter cette intégration comme un dépôt personnalisé :

1.  Allez dans **HACS > Intégrations**.
2.  Cliquez sur les trois points en haut à droite et sélectionnez **"Dépôts personnalisés"**.
3.  Dans le champ "Dépôt", collez l'URL de votre dépôt GitHub.
4.  Dans la catégorie, sélectionnez **"Intégration"**.
5.  Cliquez sur **"Ajouter"**.
6.  L'intégration "Grand Ouest Toulousain Ecocito" apparaîtra dans la liste. Cliquez sur **"Installer"**.
7.  Redémarrez Home Assistant.

### Méthode 2 : Installation manuelle

1.  Téléchargez la dernière version de l'intégration depuis la page "Releases" de votre dépôt GitHub.
2.  Décompressez l'archive et copiez le dossier `grandouest_toulousain` (qui se trouve dans `custom_components`) dans le dossier `custom_components` de votre installation Home Assistant. Si le dossier `custom_components` n'existe pas, créez-le à la racine de votre dossier de configuration.
3.  Redémarrez Home Assistant.

## Configuration

Une fois l'intégration installée, vous pouvez l'ajouter à Home Assistant :

1.  Allez dans **Paramètres > Appareils et services**.
2.  Cliquez sur le bouton **"+ AJOUTER UNE INTÉGRATION"** en bas à droite.
3.  Recherchez **"Grand Ouest Toulousain Ecocito"**.
4.  Entrez l'**email** et le **mot de passe** que vous utilisez pour vous connecter au site Ecocito.
5.  Cliquez sur **"Valider"**.

L'intégration sera ajoutée et les capteurs correspondants seront créés.

## Automatisation (Optionnel)

Par défaut, les données sont mises à jour une fois par jour. Si vous souhaitez forcer la mise à jour à une heure précise (par exemple, à 13h00), vous pouvez créer l'automatisation suivante :

```yaml
- alias: "Mise à jour des levées Grand Ouest Toulousain à 13h"
  trigger:
    - platform: time
      at: "13:00:00"
  action:
    - service: homeassistant.update_entity
      target:
        # Remplacez les entity_id ci-dessous par les noms exacts de vos capteurs
        entity_id:
          - sensor.levees_ordures_menageres
          - sensor.levees_collecte_selective
          - sensor.levees_biodechets
          - sensor.levees_dechets_verts
          - sensor.levees_verre
```

## Avertissement

Cette intégration dépend du site web de Ecocito. Toute modification majeure de leur site ou de leur API peut potentiellement casser cette intégration. Grâce au système de notification, vous serez cependant alerté si un tel problème survient.
