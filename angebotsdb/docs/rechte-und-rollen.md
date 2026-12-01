# Rechte und Rollen

[← Zurück zur Übersicht](../README.md)

Die Zugriffsteuerung basiert auf **Django-Gruppen** und dem Zusammenspiel von `UserProfile`, `OrgUnit` und `OrgUnitServicePermission`.

## Gruppen

| Gruppe             | Beschreibung                                                     |
| ------------------ | ---------------------------------------------------------------- |
| `angebotsdb_admin` | Vollzugriff auf alle Angebote, Stammdaten und Benutzerverwaltung |
| `angebotsdb_user`  | Eingeschränkter Zugriff, abhängig vom zugewiesenen Profil        |

## Rollen-Hierarchie

```mermaid
graph TD
    SU["<b>Superuser</b><br/>Vollzugriff auf alles"]
    ADMIN["<b>App-Admin</b><br/>(Gruppe: angebotsdb_admin)<br/>Vollzugriff innerhalb der App"]
    REVIEWER["<b>Reviewer / Verwaltung</b><br/>(UserProfile → OrgUnit)<br/>Prüft &amp; gibt Angebote frei"]
    PROVIDER_USER["<b>Träger-Nutzer</b><br/>(UserProfile → Provider)<br/>Erstellt &amp; bearbeitet eigene Angebote"]

    SU --- ADMIN
    ADMIN --- REVIEWER
    ADMIN --- PROVIDER_USER

    style SU fill:#d4edda,stroke:#155724
    style ADMIN fill:#fff3cd,stroke:#856404
    style REVIEWER fill:#cce5ff,stroke:#004085
    style PROVIDER_USER fill:#e2d9f3,stroke:#6f42c1
```

## Berechtigungsmatrix

| Aktion                      | Superuser | App-Admin | Reviewer (OrgUnit) | Träger-Nutzer (Provider) |
| --------------------------- | :-------: | :-------: | :----------------: | :----------------------: |
| Angebot erstellen           |     ✅     |     ✅     |         ❌          |            ✅             |
| Eigenes Angebot bearbeiten  |     ✅     |     ✅     |         ❌          |            ✅             |
| Fremdes Angebot bearbeiten  |     ✅     |     ✅     |         ❌          |            ❌             |
| Zur Prüfung einreichen      |     ✅     |     ✅     |         ❌          |            ✅             |
| Angebot prüfen (Review)     |     ✅     |     ✅     |         ✅          |            ❌             |
| Angebot freigeben/ablehnen  |     ✅     |     ✅     |         ✅          |            ❌             |
| Stammdaten verwalten        |     ✅     |     ✅     |         ✅          |            ❌             |
| Benutzerverwaltung          |     ✅     |     ✅     |         ❌          |            ❌             |

> **Hinweis:** Reviewer können nur Angebote prüfen, deren Typ über eine `OrgUnitServicePermission` ihrer Organisationseinheit zugeordnet ist.

## OrgUnit-Service-Berechtigungen

Die Zuordnung, welche OrgUnit welche Angebotstypen prüfen darf, wird über das Modell `OrgUnitServicePermission` gesteuert:

```mermaid
graph LR
    OE1["OrgUnit: Jugendamt"] -->|ChildrenYouthAndFamilyService| P1["Prüfberechtigung"]
    OE2["OrgUnit: Sozialamt"] -->|WoftGService| P3["Prüfberechtigung"]
    OE3["OrgUnit: MOiNS-Redaktion"] -->|MoinsService| P2["Prüfberechtigung"]

    style OE1 fill:#cce5ff,stroke:#004085
    style OE2 fill:#cce5ff,stroke:#004085
    style OE3 fill:#cce5ff,stroke:#004085
    style P1 fill:#d4edda,stroke:#155724
    style P2 fill:#d4edda,stroke:#155724
    style P3 fill:#d4edda,stroke:#155724
```

## Doppelrolle: Träger und OrgUnit

Eine Person kann gleichzeitig

- **Träger-Nutzer** sein (`UserProfile.provider` gesetzt, darf eigene Angebote erstellen und
  bearbeiten) und
- **Mitglied einer Organisationseinheit** sein (`UserProfile.organisational_unit` gesetzt).

Beide Angaben stehen im selben `UserProfile` und schließen sich nicht aus. Diese Doppelrolle ist
die Voraussetzung für die **Direktfreigabe**: Reicht die Person ein Angebot ein, prüft der Server,
ob ihre OrgUnit eine `OrgUnitServicePermission` für genau diesen `service_type` besitzt. Wenn ja,
wird das Angebot sofort veröffentlicht, ohne dass ein offener Prüfauftrag oder eine
Inbox-Nachricht entsteht.

Typische Einrichtung für MOiNS:

1. `Provider` anlegen (z. B. „MOiNS“) und im `UserProfile.provider` der Person setzen.
2. `OrgUnit` anlegen und im selben `UserProfile.organisational_unit` setzen.
3. `OrgUnitServicePermission(organisational_unit=..., service_type='moinsservice')` anlegen.

Eine **Admin-Rolle ist nicht nötig**. Fehlt die OrgUnit, die passende Permission oder betrifft
das Angebot einen anderen `service_type`, bleibt der reguläre Review-Ablauf aktiv. Sollen weitere
Angebotstypen direkt veröffentlicht werden, genügt eine weitere `OrgUnitServicePermission` für
den jeweiligen Typ – die Regel ist nicht auf MOiNS beschränkt.

Die Direktfreigabe ist damit **keine eigene Rolle**, sondern die Kombination aus
Angebots-Host (Provider) und zuständiger OrgUnit. Ein reiner Reviewer ohne Provider kann kein
Angebot einreichen; ein reiner Träger-Nutzer ohne zuständige OrgUnit löst weiterhin den Review aus.
