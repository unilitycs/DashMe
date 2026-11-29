# Report Tecnico ETL: Script di Caricamento Qlik Cloud per il Dataset RASFF

**Script analizzato:** [`ETL_RASFF_qlik`](file:///Users/serenastefano/Documents/UNIVERSITA/UNIVPM_ANCONA/Magistrale/Primo_anno/Project%20Management%20e%20Business%20Intelligence/Progetto/DashMe/docs/Qlik/ETL_RASFF_qlik) (609 righe)  
**Sorgente dati:** `lib://DataFiles/RASFF_window.csv` (14 colonne originali del sistema europeo RASFF)  
**Output prodotti:** `Notifiche.csv`, `Bridge_Distribution.csv`, `Bridge_Origin.csv`, `Bridge_Hazards.csv`

---

## 1. Panoramica Generale

Lo script [`ETL_RASFF_qlik`](file:///Users/serenastefano/Documents/UNIVERSITA/UNIVPM_ANCONA/Magistrale/Primo_anno/Project%20Management%20e%20Business%20Intelligence/Progetto/DashMe/docs/Qlik/ETL_RASFF_qlik) implementa la pipeline **ETL (Extract, Transform, Load)** su **Qlik Cloud** per trasformare il file CSV grezzo delle allerte alimentari europee (`RASFF_window.csv`) in un modello dati associativo pulito, normalizzato in lingua italiana e privo di ridondanze, salvando infine le tabelle risultanti su file CSV separati.

Le quattro operazioni principali svolte dallo script sono:
1. **Lettura e parsing robusto del CSV sorgente** (gestione di caratteri speciali, ritorni a capo e doppi apici escaped `\"` che causerebbero slittamenti di colonna nel parser standard).
2. **Traduzione e normalizzazione linguistica/geografica** tramite 9 tabelle di lookup in memoria (`MAPPING LOAD` + `ApplyMap`).
3. **Scomposizione `1:N` degli attributi multivalore** nelle sole 3 tabelle ponte analiticamente essenziali (`[Bridge_Distribution]`, `[Bridge_Origin]`, `[Bridge_Hazards]`), scartando le colonne multivalore secondarie (`forAttention`, `forFollowUp`, `operator`).
4. **Pulizia dei campi tecnici ed esportazione (`STORE`)** delle 4 tabelle finali in formato CSV in `lib://DataFiles/`.

```mermaid
flowchart TD
    CSV["Sorgente: lib://DataFiles/RASFF_window.csv (14 colonne)"] --> RAW["Fase 2: Tabella temporanea Raw (parsing robusto a 3 livelli)"]
    MAPS["Fase 1: 9 Dizionari MAPPING LOAD INLINE"] -.->|"ApplyMap()"| NOTIF
    MAPS -.->|"ApplyMap()"| BD
    MAPS -.->|"ApplyMap()"| BO
    MAPS -.->|"ApplyMap()"| BH
    RAW -->|"RESIDENT Raw + DROP TABLE Raw"| NOTIF["Fase 3: Tabella dei fatti Notifiche"]
    NOTIF -->|"SubField _distribution"| BD["Fase 4: Bridge_Distribution (LOAD DISTINCT)"]
    NOTIF -->|"SubField _origin"| BO["Fase 4: Bridge_Origin (LOAD DISTINCT)"]
    NOTIF -->|"Parsing 4 livelli _hazards"| BH["Fase 5: Bridge_Hazards"]
    NOTIF -->|"Fase 6: DROP FIELDS _distribution, _origin, _hazards"| CLEAN["Modello Associativo Finale"]
    BD --> CLEAN
    BO --> CLEAN
    BH --> CLEAN
    CLEAN --> STORE["Fase 7: STORE in CSV su lib://DataFiles/"]
```

---

## 2. Configurazione dell'Ambiente di Caricamento (righe 14–20)

All'apertura dello script vengono impostate quattro variabili di sistema e percorso:

| Istruzione | Valore | Effetto sullo script |
|---|---|---|
| `SET AutoCreateGeoField` | `0` | Disabilita la generazione automatica ridondante dei campi geografici da parte di Qlik, lasciando il controllo esplicito delle geometrie cartografiche al campo `*_Geometria` calcolato tramite `Map_Paesi_Geometria`. |
| `SET MonthNames` | `'gen;feb;mar;apr;mag;giu;lug;ago;set;ott;nov;dic'` | Imposta i nomi abbreviati dei mesi in italiano per le funzioni temporali di Qlik. |
| `SET LongMonthNames` | `'Gennaio;Febbraio;...;Dicembre'` | Imposta i nomi estesi dei mesi in italiano usati da `Month()` e `Date(_data, 'MMMM')` nel calcolo del campo `Mese`. |
| `SET vDataFile` | `'lib://DataFiles/RASFF_window.csv'` | Centralizza il percorso del file CSV sorgente nella variabile `$(vDataFile)`. |

---

## 3. Fase 1 — Dizionari di Traduzione e Normalizzazione Cartografica (righe 23–465)

Lo script definisce **9 tabelle di mapping** tramite il costrutto:

```qlik
MAPPING LOAD * INLINE [
    EN | IT
    ...
] (delimiter is '|', no quotes);
```

In Qlik, le tabelle `MAPPING LOAD` sono strutture temporanee a due colonne (chiave di ricerca, valore restituito) mantenute in RAM durante l'esecuzione per essere interrogate via `ApplyMap('NomeMappa', valore, fallback)` ed eliminate automaticamente al termine del caricamento. L'uso di `delimiter is '|', no quotes` evita conflitti con virgole e apostrofi presenti nei nomi inglesi e italiani (es. `nuts, nut products and seeds`, `Côte d'Ivoire`).

### Riepilogo dei 9 Dizionari

| Nome tabella | Righe script | N. voci | Dominio e scopo |
|---|---:|---:|---|
| `Map_Rischio` | 27–36 | 6 | Traduzione del livello di gravità del rischio (`risk_decision`). |
| `Map_TipoNotifica` | 38–45 | 4 | Traduzione della classe procedurale di notifica (`classification`). |
| `Map_TipoProdotto` | 47–55 | 5 | Traduzione del macro-comparto merceologico (`type`). |
| `Map_CategoriaProdotto` | 57–97 | 37 | Traduzione delle categorie di prodotto (`category`). |
| `Map_CategoriaPericolo` | 99–130 | 28 | Traduzione delle famiglie di pericolo estratte da `hazards`. |
| `Map_Qualifica` | 132–180 | 45 | Traduzione delle qualifiche del pericolo (incluse varianti ortografiche UK/US come `unauthorised` e `unauthorized`). |
| `Map_Sostanza` | 182–240 | 55 | Traduzione e consolidamento di sostanze contaminanti con chiavi interamente in minuscolo (`Lower(_sost)`). |
| `Map_Paesi` | 242–456 | 211 | Traduzione in italiano di Paesi, territori, autorità/reti sovranazionali e del valore sentinella `unknown origin`. |
| `Map_Paesi_Geometria` | 459–465 | 3 | Normalizzazione dei nomi geografici verso il formato riconosciuto dal motore cartografico (APCL) di Qlik. |

### Dettaglio completo dei dizionari compatti

**`Map_Rischio` (6 voci)**

| Valore originale (`EN`) | Valore tradotto (`IT`) |
|---|---|
| `serious` | `Grave` |
| `not serious` | `Non grave` |
| `potentially serious` | `Potenzialmente grave` |
| `potential risk` | `Rischio potenziale` |
| `no risk` | `Nessun rischio` |
| `undecided` | `Non deciso` |

**`Map_TipoNotifica` (4 voci)**

| Valore originale (`EN`) | Valore tradotto (`IT`) |
|---|---|
| `alert notification` | `Notifica di allerta` |
| `information notification for attention` | `Informazione per attenzione` |
| `information notification for follow-up` | `Informazione per follow-up` |
| `border rejection notification` | `Respingimento al confine` |

**`Map_TipoProdotto` (5 voci)**

| Valore originale (`EN`) | Valore tradotto (`IT`) |
|---|---|
| `food` | `Alimenti` |
| `feed` | `Mangimi` |
| `food contact material` | `Materiali a contatto con alimenti (MOCA)` |
| `animals` | `Animali vivi` |
| `other` | `Altro` |

**`Map_Paesi_Geometria` (3 voci)**

| Valore originale (`EN`) | Entità cartografica (`GEO`) |
|---|---|
| `United Kingdom (Northern Ireland)` | `United Kingdom` |
| `West Bank and Gaza Strip` | `Palestine` |
| `Sint Eustatius and Saba` | `Netherlands` |

### Esempi e particolarità dei dizionari estesi

- **`Map_CategoriaProdotto` (37 voci):** mappa tutte le categorie merceologiche del CSV, ad esempio `fruits and vegetables` → `Frutta e verdura`, `poultry meat and poultry meat products` → `Pollame e derivati`, `dietetic foods, food supplements and fortified foods` → `Integratori e dietetici`, `food contact materials` → `Materiali MOCA`.
- **`Map_CategoriaPericolo` (28 voci):** traduce le macro-classi di pericolo (es. `pathogenic micro-organisms` → `Microrganismi patogeni`, `pesticide residues` → `Residui di pesticidi`, `mycotoxins` → `Micotossine`, `heavy metals` → `Metalli pesanti`, `labelling absent/incomplete/incorrect` → `Etichettatura errata`).
- **`Map_Qualifica` (45 voci):** traduce i qualificatori di gravità/stato analitico (es. `unauthorised substance` → `sostanza non autorizzata`, `too high content` → `contenuto troppo elevato`, `residue level above MRL` → `residui sopra il limite LMR`), gestendo entrambe le grafie `unauthorised` e `unauthorized` → `non autorizzato`.
- **`Map_Sostanza` (55 voci):** le chiavi sono tutte in minuscolo per consentire il lookup case-insensitive tramite `Lower(_sost)`. Inoltre unifica sinonimi e varianti di scrittura:
  - `aflatoxin b1` e `aflatoxins b1` → `Aflatossina B1`
  - `e.coli` e `escherichia coli` → `Escherichia coli`
  - `salmonella spp.` e `salmonella spp` → `Salmonella spp.` (mantenendo distinta la voce generica `salmonella` → `Salmonella`)
- **`Map_Paesi` (211 voci):** copre sia Stati sovrani e territori (es. `Türkiye` → `Turchia`, `Netherlands` → `Paesi Bassi`, `United Kingdom (Northern Ireland)` → `Regno Unito (Irlanda del Nord)`), sia entità istituzionali/reti (`European Commission` → `Commissione Europea`, `EFSA Member` → `Membro EFSA`, `EFTA Surveillance Authority` → `Autorità di vigilanza EFTA`, `INFOSAN` → `INFOSAN`), oltre al segnaposto `unknown origin` → `Origine sconosciuta`.

---

## 4. Fase 2 — Lettura Grezza e Parsing Robusto del CSV (`[Raw]`, righe 468–485)

### Problema risolto
Nel file `RASFF_window.csv`, i campi testuali (in particolare `subject`) possono contenere doppi apici escaped (`\"`) e caratteri speciali. Un caricamento CSV tradizionale basato su virgole e virgolette standard interpreta in modo errato gli apici interni, causando lo slittamento delle colonne successive verso destra.

### Meccanismo a 3 livelli (Preceding Load)
Lo script risolve il problema caricando la tabella temporanea `[Raw]` con tre `LOAD` impilati (che Qlik esegue dal basso verso l'alto):

1. **Livello inferiore (lettura grezza a riga intera, righe 480–484):**
   - Legge `$(vDataFile)` con `(txt, utf8, no labels, delimiter is '¦', no quotes, no eof)`.
   - Poiché il carattere `¦` non viene usato come separatore di colonna nel CSV e `no quotes` disabilita la gestione standard delle virgolette, **l'intera riga viene letta in un unico campo posizionale `@1`**.
   - `PurgeChar(@1, Chr(13) & Chr(10)) AS _riga` rimuove eventuali caratteri di ritorno a capo (`CR` e `LF`).
   - `WHERE Left(@1, 1) = '"'` seleziona esclusivamente le righe dati che iniziano con `"` (scartando l'intestazione non quotata ed eventuali righe vuote o spurie).
2. **Livello intermedio (rimozione virgolette esterne, righe 478–479):**
   - `Mid(_riga, 2, Len(_riga) - 2) AS _inner` elimina il primo e l'ultimo carattere di ogni riga (le virgolette `"` di apertura della prima colonna e di chiusura dell'ultima colonna).
3. **Livello superiore (normalizzazione separatori e apici interni, righe 476–477):**
   - `Replace(_inner, '\"', Chr(39))` sostituisce ogni sequenza `\"` con l'apice singolo `'` (`Chr(39)`).
   - `Replace(..., '","', Chr(254)) AS _riga_pulita` converte il delimitatore di colonna `","` nel carattere singolo `Chr(254)` (`þ`), garantendo che la successiva funzione `SubField()` possa isolare ogni colonna per posizione senza ambiguità dovute a virgole interne ai testi.

### Esempio concettuale di trasformazione

```text
Riga grezza (@1):
"2024.6416","fruits and vegetables","food","Pesticide \"chlorpyrifos\" in peppers","15-10-2024 12:00:00",...

1) Dopo Mid(_riga, 2, Len(_riga) - 2) -> _inner:
2024.6416","fruits and vegetables","food","Pesticide \"chlorpyrifos\" in peppers","15-10-2024 12:00:00",...

2) Dopo Replace(Replace(_inner, '\"', Chr(39)), '","', Chr(254)) -> _riga_pulita:
2024.6416þfruits and vegetablesþfoodþPesticide 'chlorpyrifos' in peppersþ15-10-2024 12:00:00þ...
```

---

## 5. Fase 3 — Costruzione della Tabella Principale `[Notifiche]` (righe 487–526)

La tabella dei fatti `[Notifiche]` viene popolata tramite un preceding load a 2 stadi a partire da `RESIDENT [Raw]`. Al termine del caricamento, `[Raw]` viene rimossa dalla memoria con `DROP TABLE [Raw];` (riga 525).

1. **Stadio inferiore (righe 511–523):** estrae i singoli campi posizionali da `_riga_pulita` tramite `SubField(_riga_pulita, Chr(254), N)` e converte la data/ora testuale con `Timestamp#(..., 'DD-MM-YYYY hh:mm:ss')`.
2. **Stadio superiore (righe 494–509):** applica le traduzioni con `ApplyMap(..., val, val)` (dove il terzo argomento garantisce che un eventuale valore non censito nel dizionario venga preservato invariato anziché perso) e calcola gli attributi temporali derivati.

### Mappatura completa delle 14 colonne del CSV sorgente

*(I nomi delle colonne originali del tracciato `RASFF_window.csv` seguono il dizionario dati documentato in [`02_methodology.tex`](file:///Users/serenastefano/Documents/UNIVERSITA/UNIVPM_ANCONA/Magistrale/Primo_anno/Project%20Management%20e%20Business%20Intelligence/Progetto/DashMe/docs/thesis/sections/02_methodology.tex#L24-L40).)*

| Pos. CSV | Colonna originale | Campo temporaneo | Campo finale in `[Notifiche]` | Trasformazione applicata nello script |
|---:|---|---|---|---|
| 1 | `reference` | — | `NotificationID` | Estratto direttamente (`SubField(..., 1)`). |
| 2 | `category` | `_cat` | `CategoriaProdotto` | `ApplyMap('Map_CategoriaProdotto', _cat, _cat)` |
| 3 | `type` | `_type` | `TipoProdotto` | `ApplyMap('Map_TipoProdotto', _type, _type)` |
| 4 | `subject` | `_subject` | `OggettoAllerta` | Rinominato direttamente da `_subject`. |
| 5 | `date` | `_data` | `DataNotifica` | `Timestamp#` in `'DD-MM-YYYY hh:mm:ss'`, poi `Date(Floor(_data), 'DD/MM/YYYY')`. |
| 5 | `date` *(derivato)* | `_data` | `Anno` | `Year(_data)` |
| 5 | `date` *(derivato)* | `_data` | `Mese` | `Dual(Date(_data, 'MMMM'), Num(Month(_data)))` *(testo italiano con valore numerico 1–12 per ordinamento cronologico)*. |
| 5 | `date` *(derivato)* | `_data` | `AnnoMese` | `Date(MonthStart(_data), 'YYYY-MM')` |
| 6 | `notifying_country` | `_notif` | `PaeseNotificante` | `ApplyMap('Map_Paesi', _notif, _notif)` |
| 7 | `classification` | `_class` | `TipoNotifica` | `ApplyMap('Map_TipoNotifica', _class, _class)` |
| 8 | `risk_decision` | `_risk` | `LivelloRischio` | `ApplyMap('Map_Rischio', _risk, _risk)` |
| 9 | `distribution` | `_distribution` | *(eliminato in Fase 6)* | Mantenuto temporaneamente per popolare `[Bridge_Distribution]`. |
| 10 | `forAttention` | — | *(non estratto)* | Escluso dal caricamento. |
| 11 | `forFollowUp` | — | *(non estratto)* | Escluso dal caricamento. |
| 12 | `operator` | — | *(non estratto)* | Escluso dal caricamento. |
| 13 | `origin` | `_origin` | *(eliminato in Fase 6)* | Mantenuto temporaneamente per popolare `[Bridge_Origin]`. |
| 14 | `hazards` | `_hazards` | *(eliminato in Fase 6)* | Mantenuto temporaneamente per popolare `[Bridge_Hazards]`. |

---

## 6. Fase 4 — Tabelle Ponte Geografiche: `[Bridge_Distribution]` e `[Bridge_Origin]` (righe 528–556)

I campi `_distribution` e `_origin` contengono elenchi di uno o più Paesi separati da virgola (es. `"Italy, France, Germany"`). Per evitare sia campi concatenati non filtrabili sia duplicazioni delle righe dei fatti in `[Notifiche]`, lo script genera due tabelle ponte collegate sulla chiave `NotificationID`.

Entrambe adottano esattamente la stessa struttura a 2 livelli su `RESIDENT [Notifiche]`:

1. **Livello inferiore (esplosione `1:N`):**
   - `WHERE Len(Trim(_distribution)) > 0` (o `_origin`) esclude i record privi di valore.
   - `Trim(SubField(..., ',')) AS _paese` genera una riga per ogni elemento della lista, rimuovendo gli spazi iniziali/finali attorno alle virgole.
2. **Livello superiore (`LOAD DISTINCT`):**
   - Deduplica eventuali ripetizioni dello stesso Paese all'interno della medesima notifica.
   - Produce l'attributo descrittivo italiano tramite `ApplyMap('Map_Paesi', _paese, _paese)`:
     - `PaeseDestinazione` in `[Bridge_Distribution]`
     - `PaeseOrigine` in `[Bridge_Origin]`
   - Produce l'attributo per la geocodifica sulle mappe Qlik:
     ```qlik
     If(_paese = 'unknown origin', Null(), ApplyMap('Map_Paesi_Geometria', _paese, _paese))
     ```
     - `PaeseDestinazione_Geometria` in `[Bridge_Distribution]`
     - `PaeseOrigine_Geometria` in `[Bridge_Origin]`

> **Perché separare il campo geometrico?**  
> Quando nel CSV compare `unknown origin`, il campo testuale mostra `"Origine sconosciuta"` nelle tabelle e nei filtri, mentre il campo `*_Geometria` viene forzato a `Null()` per impedire al motore cartografico di tentare una geocodifica errata. Inoltre `Map_Paesi_Geometria` mantiene in inglese le denominazioni cartografiche e normalizza le 3 entità non standard (`United Kingdom (Northern Ireland)`, `West Bank and Gaza Strip`, `Sint Eustatius and Saba`).

---

## 7. Fase 5 — Tabella Ponte Pericoli: `[Bridge_Hazards]` (righe 558–590)

Il campo `_hazards` presenta una struttura testuale composta del tipo:

```text
sostanza  qualifica - {categoria}, sostanza2  qualifica2 - {categoria2}
```

Poiché sia i nomi delle sostanze sia le categorie possono contenere virgole o trattini interni (es. `3-monochlor-1,2-propanediol (3-mcpd)`), uno split ingenuo su `,` o `-` spezzerebbe i record in modo errato. Lo script implementa quindi un **preceding load a 4 stadi** su `RESIDENT [Notifiche]` (eseguito dal basso verso l'alto):

1. **Stadio 1 — Split sicuro dei singoli pericoli (righe 585–589):**
   - Filtra `WHERE Len(Trim(_hazards)) > 0`.
   - Sostituisce `},` con `}¦` e applica `SubField(..., '¦') AS _tok`: in questo modo la separazione tra un pericolo e il successivo avviene esclusivamente in corrispondenza della chiusura della graffa `}` seguita da virgola, lasciando intatte le virgole interne ai nomi chimici.
2. **Stadio 2 — Separazione di categoria e parte sinistra (righe 578–583):**
   - `_cat`: se `_tok` contiene `{` (`Index(_tok, '{') > 0`), estrae la seconda parte dopo `{` e rimuove `}` con `PurgeChar(SubField(_tok, '{', 2), '}')` e `Trim`; altrimenti assegna `'Non specificata'`.
   - `_left`: prende la parte che precede `{` (`Trim(SubField(_tok, '{', 1))`), le accoda il carattere sentinella `'§'`, sostituisce `' -§'` con `''` e infine rimuove `'§'`. Questa tecnica rimuove **esclusivamente** il suffisso `' -'` finale prima della parentesi graffa, senza alterare eventuali trattini presenti all'interno del nome della sostanza (come `3-mcpd` o `e220- sulfur dioxide`).
3. **Stadio 3 — Separazione tra sostanza e qualifica (righe 572–576):**
   - Verifica la presenza del **doppio spazio** `'  '` (`Index(_left, '  ') > 0`):
     - se presente: `_sost = Trim(Left(_left, Index(_left, '  ') - 1))` e `_qual = Trim(Mid(_left, Index(_left, '  ') + 2))`;
     - se assente: `_sost = Trim(_left)` e `_qual = ''`.
4. **Stadio 4 — Traduzione e filtro di qualità (righe 564–570):**
   - `ApplyMap('Map_CategoriaPericolo', _cat, _cat) AS CategoriaPericolo`
   - `ApplyMap('Map_Sostanza', Lower(_sost), _sost) AS SostanzaContaminante`
   - `ApplyMap('Map_Qualifica', _qual, _qual) AS QualificaPericolo`
   - Filtro finale: `WHERE Len(Trim(_sost)) > 0 AND _sost <> '-' AND _cat <> '-';` per escludere token vuoti o segnaposti `-`.

### Esempio passo-passo su una stringa `_hazards` composta

Supponiamo un record con `NotificationID = '2024.1234'` e:
`_hazards = "3-monochlor-1,2-propanediol (3-mcpd)  too high content - {industrial contaminants}, Salmonella spp.  presence - {pathogenic micro-organisms}"`

| Stadio | Operazione | Risultato intermedio / finale |
|---|---|---|
| **1 (split `},` → `}¦`)** | `SubField(..., '¦')` | `_tok[1] = "3-monochlor-1,2-propanediol (3-mcpd)  too high content - {industrial contaminants}"`<br>`_tok[2] = " Salmonella spp.  presence - {pathogenic micro-organisms}"` |
| **2 (estrazione `_cat` e `_left`)** | `SubField(_tok, '{', ...)` + sentinella `'§'` | Per `_tok[1]`: `_cat = "industrial contaminants"`, `_left = "3-monochlor-1,2-propanediol (3-mcpd)  too high content"`<br>Per `_tok[2]`: `_cat = "pathogenic micro-organisms"`, `_left = "Salmonella spp.  presence"` |
| **3 (split su `'  '`)** | `Index(_left, '  ')` + `Left`/`Mid` | Riga 1: `_sost = "3-monochlor-1,2-propanediol (3-mcpd)"`, `_qual = "too high content"`<br>Riga 2: `_sost = "Salmonella spp."`, `_qual = "presence"` |
| **4 (`ApplyMap` + `WHERE`)** | Lookup sui 3 dizionari (`Lower(_sost)` per `Map_Sostanza`) | Riga 1: `CategoriaPericolo = "Contam. industriali"`, `SostanzaContaminante = "3-monocloropropandiolo (3-MCPD)"`, `QualificaPericolo = "contenuto troppo elevato"`<br>Riga 2: `CategoriaPericolo = "Microrganismi patogeni"`, `SostanzaContaminante = "Salmonella spp."`, `QualificaPericolo = "presenza"` |

---

## 8. Fase 6 — Pulizia Finale e Modello Dati Risultante (righe 592–598)

Una volta popolate le tre tabelle ponte, l'istruzione:

```qlik
DROP FIELDS _distribution, _origin, _hazards FROM [Notifiche];
```

rimuove i tre campi temporanei di appoggio da `[Notifiche]`, lasciando esclusivamente le colonne ufficiali del modello dati. In Qlik, le 4 tabelle risultano automaticamente associate attraverso il campo chiave comune `NotificationID`.

```mermaid
erDiagram
    Notifiche ||--o{ Bridge_Distribution : "NotificationID (1:N)"
    Notifiche ||--o{ Bridge_Origin : "NotificationID (1:N)"
    Notifiche ||--o{ Bridge_Hazards : "NotificationID (1:N)"

    Notifiche {
        string NotificationID PK
        string CategoriaProdotto
        string TipoProdotto
        string OggettoAllerta
        date DataNotifica
        number Anno
        dual Mese
        date AnnoMese
        string PaeseNotificante
        string TipoNotifica
        string LivelloRischio
    }

    Bridge_Distribution {
        string NotificationID FK
        string PaeseDestinazione
        string PaeseDestinazione_Geometria
    }

    Bridge_Origin {
        string NotificationID FK
        string PaeseOrigine
        string PaeseOrigine_Geometria
    }

    Bridge_Hazards {
        string NotificationID FK
        string CategoriaPericolo
        string SostanzaContaminante
        string QualificaPericolo
    }
```

### Schema riepilogativo delle 4 tabelle finali

| Tabella | N. colonne | Elenco esatto delle colonne |
|---|---:|---|
| `[Notifiche]` | 11 | `NotificationID`, `CategoriaProdotto`, `TipoProdotto`, `OggettoAllerta`, `DataNotifica`, `Anno`, `Mese`, `AnnoMese`, `PaeseNotificante`, `TipoNotifica`, `LivelloRischio` |
| `[Bridge_Distribution]` | 3 | `NotificationID`, `PaeseDestinazione`, `PaeseDestinazione_Geometria` |
| `[Bridge_Origin]` | 3 | `NotificationID`, `PaeseOrigine`, `PaeseOrigine_Geometria` |
| `[Bridge_Hazards]` | 4 | `NotificationID`, `CategoriaPericolo`, `SostanzaContaminante`, `QualificaPericolo` |

---

## 9. Fase 7 — Esportazione dei Dataset Puliti (`STORE`, righe 601–609)

Nella sezione conclusiva, lo script persiste le quattro tabelle in memoria su file CSV distinti all'interno dello spazio dati `lib://DataFiles/` utilizzando il formato testo `(txt)`:

| Tabella in memoria | Istruzione `STORE` | File CSV generato |
|---|---|---|
| `[Notifiche]` | `STORE [Notifiche] INTO [lib://DataFiles/Notifiche.csv] (txt);` | `lib://DataFiles/Notifiche.csv` |
| `[Bridge_Distribution]` | `STORE [Bridge_Distribution] INTO [lib://DataFiles/Bridge_Distribution.csv] (txt);` | `lib://DataFiles/Bridge_Distribution.csv` |
| `[Bridge_Origin]` | `STORE [Bridge_Origin] INTO [lib://DataFiles/Bridge_Origin.csv] (txt);` | `lib://DataFiles/Bridge_Origin.csv` |
| `[Bridge_Hazards]` | `STORE [Bridge_Hazards] INTO [lib://DataFiles/Bridge_Hazards.csv] (txt);` | `lib://DataFiles/Bridge_Hazards.csv` |

---

## 10. Osservazioni Tecniche e Implicazioni Analitiche

- **Dipendenza del filtro `WHERE Left(@1, 1) = '"'` sull'intestazione:** lo script scarta l'intestazione del file CSV assumendo che la riga di header non inizi con `"` (mentre tutte le righe dati valide iniziano e terminano con `"`). Eventuali righe dati prive di virgolette esterne verrebbero anch'esse escluse.
- **Comportamento di fallback di `ApplyMap`:** in tutti i lookup viene passato il valore originale come terzo parametro di fallback. Di conseguenza:
  - per `Map_Sostanza` (55 voci), le sostanze non comprese nel dizionario (es. `Listeria monocytogenes` o altri contaminanti meno frequenti/sierotipi specifici non mappati) vengono mantenute intatte con la denominazione presente nel CSV;
  - analogamente, per `Map_Qualifica` e `Map_Paesi`, eventuali nuovi valori non censiti non generano errori né `Null`, ma restano leggibili in lingua originale.
- **Deduplicazione selettiva nelle tabelle ponte:** `[Bridge_Distribution]` e `[Bridge_Origin]` utilizzano `LOAD DISTINCT` per eliminare duplicati geografici sulla stessa notifica; `[Bridge_Hazards]` usa invece `LOAD` semplice (senza `DISTINCT`) dopo il filtro `WHERE Len(Trim(_sost)) > 0 AND _sost <> '-' AND _cat <> '-'`.
- **Prevenzione dei doppi conteggi nei KPI:** poiché una singola notifica può associarsi a più righe in `[Bridge_Distribution]`, `[Bridge_Origin]` e `[Bridge_Hazards]` (cardinalità `1:N`), qualsiasi conteggio volumetrico delle allerte nei fogli Qlik Sense deve aggregare sulla chiave tramite `Count(DISTINCT NotificationID)`.
