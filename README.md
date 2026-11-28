# CUL FS20 für Home Assistant

Empfängt FS20-Taster über einen **CUL (culfw, 868 MHz)** direkt in Home Assistant, ganz ohne FHEM.

Jeder Taster (Hauscode + Adresse) wird beim ersten Tastendruck als Gerät mit einer
**Event-Entität** angelegt.

## Installation

### Über HACS (empfohlen)
1. HACS → ⋮ → *Benutzerdefinierte Repositories*
2. URL `https://github.com/River-Ghost/HomeAssistant-CUL-FS20`, Typ **Integration**
3. „CUL FS20" installieren und Home Assistant neu starten
4. *Einstellungen → Geräte & Dienste → Integration hinzufügen → CUL FS20*

### Manuell
Den Ordner `custom_components/cul_fs20` nach `<config>/custom_components/` kopieren und neu starten.

## Funktionsweise

- Die Integration sendet beim Verbinden `X21` an den CUL. Dadurch meldet er empfangene Telegramme samt RSSI.
- Sobald du einen FS20-Taster drückst, entsteht automatisch ein Gerät mit einer **Event-Entität**
  (sofern die Option „Neue Taster automatisch hinzufügen" aktiviert ist, siehe unten).
  Der Name folgt der FHEM-Notation, z. B. `FS20 12131421 / 1112`, mit Hauscode und Taster-Adresse.
  Die Entität bleibt auch nach einem Neustart erhalten.
- Erkannte Ereignisse sind `on`, `off`, `toggle`, `dim_up`, `dim_down`, `dim_up_down`,
  `dim` (mit Prozentwert im Attribut `level`) und `other`.
- Zusätzlich feuert jedes Telegramm ein Bus-Event `cul_fs20_event` mit `device_id`, `housecode`,
  `address`, `event_type`, `rssi` und `raw`.
- Bei Verbindungsabbruch versucht die Integration alle 10 Sekunden, sich neu zu verbinden.

### Attribute der Event-Entität
`command`, `level`, `rssi`, `housecode`, `address` (FS20-Notation wie in FHEM).

## Neue Taster automatisch hinzufügen

Standardmäßig wird jeder empfangene FS20-Taster beim ersten Tastendruck als Gerät angelegt.
Das lässt sich unter *Einstellungen → Geräte & Dienste → CUL FS20 → Konfigurieren* abschalten
(„Neue Taster automatisch hinzufügen"). Dann werden unbekannte Sender ignoriert.

Empfohlener Ablauf: Option einschalten → eigene Taster einmal drücken → Option ausschalten.
Ein Gerät, das du löschst, kommt bei ausgeschalteter Option nicht wieder zurück.
Das Bus-Event `cul_fs20_event` wird weiterhin für alle empfangenen Telegramme ausgelöst.

## Beispiel-Automation
```yaml
trigger:
  - platform: state
    entity_id: event.fs20_12131421_1112
condition:
  - condition: template
    value_template: "{{ trigger.to_state.attributes.event_type == 'on' }}"
action:
  - service: light.turn_on
    target:
      entity_id: light.wohnzimmer
```

## Hinweise
- Der serielle Port kann nur von einem Programm genutzt werden. FHEM muss den CUL freigeben.
- Bei HA in VM/Container den USB-Port durchreichen und möglichst `/dev/serial/by-id/...` verwenden.

## Debugging
```yaml
logger:
  logs:
    custom_components.cul_fs20: debug
```
