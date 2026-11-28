# CUL FS20 für Home Assistant

Empfängt FS20-Taster über einen **CUL (culfw, 868 MHz)** direkt in Home Assistant, ganz ohne FHEM.

Jeder Taster (Hauscode + Adresse) wird beim ersten Tastendruck automatisch als Gerät mit einer
**Event-Entität** angelegt.

## Installation

### Über HACS (empfohlen)
1. HACS → ⋮ → *Benutzerdefinierte Repositories*
2. URL `[https://github.com/River-Ghost/HomeAssistant-CUL-FS20]`, Typ **Integration**
3. „CUL FS20" installieren und Home Assistant neu starten
4. *Einstellungen → Geräte & Dienste → Integration hinzufügen → CUL FS20*

### Manuell
Den Ordner `custom_components/cul_fs20` nach `<config>/custom_components/` kopieren und neu starten.

## Hinweise
- Der serielle Port kann nur von einem Programm genutzt werden. FHEM muss den CUL freigeben.
- Bei HA in VM/Container den USB-Port durchreichen und möglichst `/dev/serial/by-id/...` verwenden.

## Ereignisse
`on`, `off`, `toggle`, `dim_up`, `dim_down`, `dim_up_down`, `dim` (Attribut `level` in %), `other`.
Attribute: `command`, `level`, `rssi`, `housecode`, `address` (FS20-Notation wie in FHEM).

Zusätzlich wird für jedes Telegramm das Bus-Event `cul_fs20_event` ausgelöst.

### Beispiel-Automation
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

## Debugging
```yaml
logger:
  logs:
    custom_components.cul_fs20: debug
```
