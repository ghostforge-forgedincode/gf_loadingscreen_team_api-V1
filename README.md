# gf_loadingscreen_team_api

**GhostForge Loadingscreen Team API** ist ein Discord-Bot-Cog für `discord.py`, der deine Discord-Teamrollen als JSON-API bereitstellt.

Damit kann dein `gf_loadingscreen` die Teamliste direkt aus Discord laden, ohne dass du Namen doppelt pflegen musst.

---

## Features

- JSON-API für den Loadingscreen
- automatische Teamlisten aus Discord-Rollen
- feste Teamränge mit Priorität
- Zusatzrollen mit eigener Sortierung
- verhindert doppelte Einträge
- zeigt Avatar, Discord-Name, Displayname, Rolle, Badge und Rollenfarbe
- CORS-ready für Web-/NUI-Nutzung
- Debug-Endpoint zum Prüfen von Rollen
- Health-Endpoint für Statusprüfungen
- kompatibel mit `gf_loadingscreen`
- nutzbar neben `gf_status_sender`

---

## API-Endpunkte

| Endpoint | Beschreibung |
|---|---|
| `/loadingscreen/team` | Gibt die sortierte Teamliste als JSON zurück |
| `/loadingscreen/health` | Prüft, ob die API läuft |
| `/loadingscreen/debug?q=NAME` | Debug-Ausgabe für Mitglieder und Rollen |

Standardmäßig läuft die API auf:

```txt
http://127.0.0.1:8081
```

---

## Installation

# Wir empfehlen immer den letzten Release herunterzuladen!

### 1. Dateien kopieren

Kopiere den Cog in deinen Discord-Bot:

```txt
cogs/loadingscreen_team.py
```

Lege danach im Hauptordner deines Bots den Ordner `data` an.

```txt
data/
├── teamlist_config.json
└── zusatzrollen_config.json
```

Du kannst die Beispiel-Dateien aus diesem Repository verwenden:

```txt
data/teamlist_config.example.json
data/zusatzrollen_config.example.json
```

Benenne sie um zu:

```txt
teamlist_config.json
zusatzrollen_config.json
```

---

### 2. Requirements installieren

```bash
pip install -r requirements.txt
```

Benötigt:

```txt
discord.py
aiohttp
```

---

### 3. Cog im Bot laden

In deinem Bot muss der Cog geladen werden:

```python
await bot.load_extension("cogs.loadingscreen_team")
```

Falls du ein automatisches Cog-Loading nutzt, muss die Datei einfach im `cogs`-Ordner liegen.

---

## Environment-Variablen

Optional kannst du Host und Port ändern:

```env
LOADSCREEN_API_HOST=127.0.0.1
LOADSCREEN_API_PORT=8081
```

Für öffentliche Nutzung hinter NGINX sollte der Bot lokal bleiben und NGINX die Weiterleitung übernehmen. Öffentliche Python-Ports direkt ins Internet zu hängen ist mutig, aber so ist auch ein Toaster in der Badewanne.

---

## Verbindung mit gf_loadingscreen

Im `gf_loadingscreen` muss die Teamliste von dieser API geladen werden.

Beispiel:

```js
const TEAM_API_URL = "https://deine-domain.de/loadingscreen/team";

async function loadTeamList() {
  const response = await fetch(TEAM_API_URL, {
    method: "GET",
    cache: "no-store"
  });

  const data = await response.json();

  if (!data.ok) {
    console.error("Teamliste konnte nicht geladen werden:", data.error);
    return [];
  }

  return data.sections;
}
```

Die API liefert `sections`, also bereits gruppierte Ränge und Zusatzrollen.

---

## Verbindung mit gf_status_sender

`gf_status_sender` kann parallel laufen. Beide Systeme brauchen nur unterschiedliche Ports.

Empfohlen:

| System | Port |
|---|---:|
| `gf_loadingscreen_team_api` | `8081` |
| `gf_status_sender` | `8082` |

Beispiel-NGINX:

```nginx
location /loadingscreen/ {
    proxy_pass http://127.0.0.1:8081/loadingscreen/;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
}

location /status/ {
    proxy_pass http://127.0.0.1:8082/status/;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
}
```

Damit können beide Scripts sauber über dieselbe Domain laufen:

```txt
https://deine-domain.de/loadingscreen/team
https://deine-domain.de/status/...
```

---

## Beispiel-Response

```json
{
  "ok": true,
  "guild": "Server Name",
  "updated_at": "2026-05-08T00:00:00+00:00",
  "sections": [
    {
      "type": "rank",
      "name": "Projektleitung",
      "role_id": "01234568842187796",
      "role_name": "Projektleitung",
      "color": "#4d9de0",
      "members": [
        {
          "id": "11877979523",
          "name": "B2D2",
          "display_name": "B2D2",
          "raw_display_name": "[GF] | B2D2",
          "initial": "PL",
          "badge": "PL",
          "role_name": "Projektleitung",
          "role_key": "rank",
          "color": "#4d9de0",
          "avatar_url": "https://cdn.discordapp.com/..."
        }
      ]
    }
  ]
}
```

---

## Config: Teamränge

`data/teamlist_config.json`

```json
{
  "ranks": [
    {
      "name": "Projektleitung",
      "role_id": 01234568842187796
    }
  ]
}
```

Teamränge haben Vorrang vor Zusatzrollen. Wenn ein User einen Teamrang hat, wird er nicht nochmal bei Zusatzrollen angezeigt.

---

## Config: Zusatzrollen

`data/zusatzrollen_config.json`

```json
{
  "roles": [
    {
      "name": "Entwickler",
      "role_id": 11878787777744546
    }
  ]
}
```

Wenn ein User mehrere Zusatzrollen hat, wird die höchste Discord-Rolle verwendet.

## Credits

**Created by B2D2 | GhostForge**

Lizenziert unter der **GhostForge Free Use License (GF-FUL) v1.0**.
