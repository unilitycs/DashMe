# 🛠️ Report Tecnico ETL e Normalizzazione Dati su Tableau
**File Workbook Tableau:** `dati_trasformati_tableau.twb`  
**Dataset Sorgente:** `Usa_recalls.xlsx` (U.S. FDA Enforcement Reports — 104.537 record, 17 colonne)  
**Estrazione Dati Locale:** `Usa_recalls.hyper`  

---

## Indice
1. [Obiettivi dell'Intervento ETL](#1-obiettivi-dellintervento-etl)
2. [Tabella Riepilogativa dei Campi Creati e Trasformati](#2-tabella-riepilogativa-dei-campi-creati-e-trasformati)
3. [Regola Fondamentale di Tableau: Nomi Colonna, Alias e Valori Grezzi](#3-regola-fondamentale-di-tableau-nomi-colonna-alias-e-valori-grezzi)
4. [ETL 1: Traduzione in Italiano e Bonifica di `Città Notificante`](#4-etl-1-traduzione-in-italiano-e-bonifica-di-città-notificante)
5. [ETL 2: Categorizzazione Semantica di `Ragione di Richiamo`](#5-etl-2-categorizzazione-semantica-di-ragione-di-richiamo)
6. [ETL 3: Eliminazione degli Attributi Multivalore e Composti (1NF)](#6-etl-3-eliminazione-degli-attributi-multivalore-e-composti-1nf)
7. [ETL 4: Data Quality, Entity Resolution e Sistemazione Connessione](#7-etl-4-data-quality-entity-resolution-e-sistemazione-connessione)

---

## 1. Obiettivi dell'Intervento ETL

L'attività di **ETL (Extract, Transform, Load)** eseguita direttamente all'interno del modello dati di Tableau (`dati_trasformati_tableau.twb`) ha avuto quattro obiettivi principali:
1. **Localizzazione e Traduzione in Italiano:** Ridenominazione delle 17 colonne originali inglesi in italiano, configurazione degli alias per le variabili categoriche a bassa cardinalità e creazione di un campo calcolato per tradurre e bonificare i nomi delle città (`Città Notificante (IT)`).
2. **Classificazione Testuale (Text Mining) delle Cause di Richiamo:** Raggruppamento delle 15.587 descrizioni testuali libere del campo `Ragione di Richiamo` nelle 6 macro-categorie di rischio richieste (*Allergeni non dichiarati*, *Listeria*, *Salmonella*, *E.Coli*, *Corpi estranei*, *adulterazioni farmaci*, più *Altro*).
3. **Eliminazione degli Attributi Multivalore e Composti (Prima Forma Normale - 1NF):** Scomposizione delle colonne che contenevano più informazioni concatenate nella stessa cella (`Tipo Prodotto`, `Modello di distribuzione`, `Ragione di Richiamo`, `Descrizione Prodotto`) in attributi atomici analizzabili singolarmente nei grafici.
4. **Data Cleaning ed Entity Resolution:** Rimozione di segnaposto sporchi (`"-"`, `"Unknown"`, `"N/A"`, `"_x000D_"`), unificazione delle ragioni sociali aziendali duplicate (`Inc.`, `LLC`, `Corp.`) e correzione dei percorsi di connessione multipiattaforma (`Usa_recalls.xlsx` e `Usa_recalls.hyper`).

---

## 2. Tabella Riepilogativa dei Campi Creati e Trasformati

### 2.1 Ridenominazione Colonne Originali e Alias
| Campo Originale (Excel) | Nome in Tableau (Italiano) | Tipo Intervento | Dettagli |
|---|---|---|---|
| `FEI Number` | `Numero FEI` | Ridenominazione | Codice stabilimento FDA |
| `Recalling Firm Name` | `Ragione Sociale Notificante` | Ridenominazione | Nome azienda notificante |
| `Product Type` | `Tipo Prodotto` | Ridenominazione + Alias | *Prodotti Biologici, Dispositivi, Medicinali, Cibo/Cosmetici, Tabacco, Prodotti per Animali* |
| `Product Classification` | `Classe Prodotto` | Ridenominazione + Alias | *Classe I, Classe II, Classe III* |
| `Status` | `Stato` | Ridenominazione + Alias | *Completato, In corso, Terminato* |
| `Distribution Pattern` | `Modello di distribuzione` | Ridenominazione | Testo libero distribuzione |
| `Recalling Firm City` | `Città Notificante` | Ridenominazione + Ruolo Geo | Ruolo Geografico: *Città* |
| `Recalling Firm State` | `Stato Notificante` | Ridenominazione + Alias | *District of Columbia* $\rightarrow$ *Distretto della Columbia* |
| `Recalling Firm Country` | `Nazione Notificante` | Ridenominazione + Alias | 38 Nazioni tradotte in italiano (unificata *Corea del Sud*, aggiunte *Figi* e *Hong Kong*) |
| `Center Classification Date` | `Data Centro Classificazione` | Ridenominazione + Tipo Data | Data di classificazione FDA |
| `Reason for Recall` | `Ragione di Richiamo` | Ridenominazione | Descrizione causa del richiamo |
| `Product Description` | `Descrizione Prodotto` | Ridenominazione | Descrizione merceologica e lotto |
| `Event ID` | `ID Evento` | Ridenominazione | Identificativo evento di richiamo |
| `Event Classification` | `Classificazione Evento` | Ridenominazione + Alias | *Classe I, Classe II, Classe III* |
| `Product ID` | `ID Prodotto` | Ridenominazione | Identificativo singolo prodotto |
| `Center` | `Centro` | Ridenominazione | Centro FDA competente |
| `Recall Details` | *(Nascosto)* | Campo nascosto | URL scheda tecnica FDA |

### 2.2 Nuovi Campi Calcolati ETL Aggiunti nel Workbook (`.twb`)
| # | Nome Campo Calcolato | Campo Sorgente | Scopo ETL |
|---|---|---|---|
| **1** | `Categoria Ragione di Richiamo` | `[Ragione di Richiamo]` | Categorizzazione nelle 6 classi di pericolo richieste + *Altro* |
| **2** | `Città Notificante (IT)` | `[Città Notificante]`, `[Nazione Notificante]` | Traduzione in italiano, risoluzione omonimie USA/UE e correzione refusi |
| **3** | `Tipo Prodotto (Atomico)` | `[Tipo Prodotto]`, `[Descrizione Prodotto]` | Elimina il multivalore `"Cibo/Cosmetici"` separando *Cibo e Bevande* da *Cosmetici* |
| **4** | `Portata Distributiva` | `[Modello di distribuzione]` | Sintetizza le liste di Stati in *Internazionale*, *Nazionale*, *Regionale*, *Locale* |
| **5** | `Distribuzione - Suddivisione 1` | `[Modello di distribuzione]` | 1° elemento estratto dalla lista separata da virgole (con pulizia `_x000D_`) |
| **6** | `Distribuzione - Suddivisione 2` | `[Modello di distribuzione]` | 2° elemento estratto dalla lista separata da virgole |
| **7** | `Distribuzione - Suddivisione 3` | `[Modello di distribuzione]` | 3° elemento estratto dalla lista separata da virgole |
| **8** | `Dettaglio Allergene` | `[Ragione di Richiamo]` | Isola lo specifico allergene o segnala `"Più Allergeni Contemporaneamente"` |
| **9** | `Numero Allergeni Coinvolti` | `[Ragione di Richiamo]` | Conta quanti allergeni distinti co-occorrono nella stessa riga (`0, 1, 2...`) |
| **10** | `Tipo Packaging` | `[Descrizione Prodotto]` | Scompone il confezionamento (*Vetro, Plastica, Lattina/Metallo, Cartone*) |
| **11** | `Modalità Conservazione` | `[Descrizione Prodotto]` | Scompone il regime termico (*Surgelato, Refrigerato/Fresco, Ambiente*) |
| **12** | `Stato Notificante (Pulito)` | `[Stato Notificante]` | Converte i 5.407 trattini `"-"` in `NULL` e traduce *Distretto della Columbia* |
| **13** | `Ragione Sociale (Pulita)` | `[Ragione Sociale Notificante]` | Unifica i nomi delle aziende rimuovendo punteggiatura e suffissi (`INC`, `LLC`, `CORP`) |

---

## 3. Regola Fondamentale di Tableau: Nomi Colonna, Alias e Valori Grezzi

Quando si scrivono formule nei **Campi Calcolati di Tableau**, occorre tenere presente il funzionamento interno del motore Tableau:
* **Nomi delle Colonne tra parentesi quadre `[...]`:** Nell'editor di Tableau si utilizzano i **nomi tradotti in italiano** (`[Ragione di Richiamo]`, `[Città Notificante]`, `[Nazione Notificante]`, `[Tipo Prodotto]`, `[Descrizione Prodotto]`, `[Modello di distribuzione]`).
* **Valori tra virgolette `"..."` nelle condizioni `IF / CASE / CONTAINS`:** In Tableau gli **Alias** modificano esclusivamente la visualizzazione grafica ma **non modificano il valore grezzo letto dalle formule**. Pertanto:
  * Per testare la nazione o il tipo prodotto dentro un `IF`, la formula deve confrontare il valore originale del file Excel (es. `[Nazione Notificante] = "Italy"` o `[Tipo Prodotto] = "Food/Cosmetics"`), altrimenti il confronto restituisce sempre *Falso*.
  * Per analizzare i campi a testo libero (`[Ragione di Richiamo]`, `[Descrizione Prodotto]`), la funzione `CONTAINS` cerca la parola chiave inglese nel testo originale della FDA (es. `"milk"`, `"frozen"`, `"glass"`) e restituisce dopo il `THEN` l'etichetta tradotta in **italiano**.

---

## 4. ETL 1: Traduzione in Italiano e Bonifica di `Città Notificante`

### Criticità Rilevate nei Dati
1. **Il rischio delle omonimie tra Città USA e Città Europee:**
   Nel dataset FDA molti comuni statunitensi portano il nome di città europee o italiane:
   * **`Warsaw`:** compare **1.774 volte negli Stati Uniti** (*Warsaw, Indiana*, polo mondiale delle protesi ortopediche) e **0 volte in Polonia**. Tradurre `"Warsaw"` in `"Varsavia"` senza verificare la nazione sposterebbe erroneamente 1.774 richiami americani in Polonia.
   * **`Berlin`:** 22 record negli USA (*Connecticut, Wisconsin*) contro 17 in Germania.
   * **`Geneva`:** 8 record negli USA (*Illinois*) contro 8 in Svizzera (`Geneva` e `Geneva 15`).
   * **`Paris`:** 6 record negli USA (*Texas, Illinois*) contro 14 in Francia (`Paris`, `Paris France`, `Paris 12e Arrondissement`).
   * **`Belgrade`:** 19 record negli USA (*Montana*) contro 3 in Serbia.
   * **`Rome` (8), `Venice` (21), `Naples` (54), `Syracuse` (18), `Athens` (171):** nel dataset appartengono **tutte agli Stati Uniti** (*Georgia, Florida, New York, Ohio, Texas*).
2. **Refusi, ripetizioni e codici postali/provinciali incorporati:**
   * Ripetizioni: `"Veronaverona"` (31 righe) $\rightarrow$ `"Verona"`, `"Haifahaifa"` (2) $\rightarrow$ `"Haifa"`, `"Yangjiangyangjiang"` (1) $\rightarrow$ `"Yangjiang"`.
   * Caratteri corrotti: `"Malm¿"` (4) $\rightarrow$ `"Malmö"`, `"Stenl?se"` (1) $\rightarrow$ `"Stenløse"`.
   * Suffissi provinciali/postali: `"Saluggia, VC"` (10) $\rightarrow$ `"Saluggia"`, `"Solbiate Olona (VA)"` (3) $\rightarrow$ `"Solbiate Olona"`, `"IMOLA, BO"` (1) $\rightarrow$ `"Imola"`, `"Geneva 15"` (7) $\rightarrow$ `"Ginevra"`, `"Dublin 15"` / `"Dublin 12"` (3) $\rightarrow$ `"Dublino"`, `"Prague 10"` (2) $\rightarrow$ `"Praga"`.
3. **Valori nulli mascherati:** Presenza di stringhe `"-"`, `"Unknown"`, `"N/A"`, convertite in `NULL` per non generare punti geografici fittizi.

### Formula Implementata (`Città Notificante (IT)`)
```tableau
IF TRIM([Città Notificante]) = "-"
    OR TRIM([Città Notificante]) = "Unknown"
    OR TRIM([Città Notificante]) = "N/A"
    OR TRIM([Città Notificante]) = "" THEN
    NULL

// --- ITALIA ---
ELSEIF [Nazione Notificante] = "Italy" THEN
    CASE LOWER(TRIM([Città Notificante]))
        WHEN "veronaverona" THEN "Verona"
        WHEN "milan" THEN "Milano"
        WHEN "milano" THEN "Milano"
        WHEN "genoa" THEN "Genova"
        WHEN "genova" THEN "Genova"
        WHEN "saluggia, vc" THEN "Saluggia"
        WHEN "solbiate olona (va)" THEN "Solbiate Olona"
        WHEN "olgiate olona varese" THEN "Olgiate Olona"
        WHEN "imola, bo" THEN "Imola"
        WHEN "sovicille" THEN "Sovicille"
        WHEN "san daniele del friuli" THEN "San Daniele del Friuli"
        ELSE TRIM([Città Notificante])
    END

// --- GERMANIA ---
ELSEIF [Nazione Notificante] = "Germany" THEN
    CASE LOWER(TRIM([Città Notificante]))
        WHEN "hamburg" THEN "Amburgo"
        WHEN "munich" THEN "Monaco di Baviera"
        WHEN "munchen" THEN "Monaco di Baviera"
        WHEN "freiburg im breisgau" THEN "Friburgo in Brisgovia"
        WHEN "freiburg" THEN "Friburgo in Brisgovia"
        WHEN "berlin" THEN "Berlino"
        WHEN "stuttgart" THEN "Stoccarda"
        WHEN "dresden" THEN "Dresda"
        WHEN "lubeck" THEN "Lubecca"
        WHEN "koeln" THEN "Colonia"
        WHEN "ratisbon" THEN "Ratisbona"
        WHEN "marburg" THEN "Marburgo"
        WHEN "dusseldorf" THEN "Düsseldorf"
        WHEN "wickede (ruhr)" THEN "Wickede"
        ELSE TRIM([Città Notificante])
    END

// --- SVIZZERA ---
ELSEIF [Nazione Notificante] = "Switzerland" THEN
    CASE LOWER(TRIM([Città Notificante]))
        WHEN "geneva" THEN "Ginevra"
        WHEN "geneva 15" THEN "Ginevra"
        WHEN "zurich" THEN "Zurigo"
        WHEN "basel" THEN "Basilea"
        WHEN "basel town" THEN "Basilea"
        WHEN "bern" THEN "Berna"
        WHEN "lausanne" THEN "Losanna"
        WHEN "schaffhausen" THEN "Sciaffusa"
        WHEN "neuchatel" THEN "Neuchâtel"
        WHEN "therwil, baselland" THEN "Therwil"
        WHEN "4106 therwil" THEN "Therwil"
        ELSE TRIM([Città Notificante])
    END

// --- FRANCIA ---
ELSEIF [Nazione Notificante] = "France" THEN
    CASE LOWER(TRIM([Città Notificante]))
        WHEN "paris" THEN "Parigi"
        WHEN "paris 12e arrondissement" THEN "Parigi"
        WHEN "paris france" THEN "Parigi"
        WHEN "orleans" THEN "Orléans"
        WHEN "orleans cedex 2" THEN "Orléans"
        WHEN "besancon" THEN "Besançon"
        ELSE TRIM([Città Notificante])
    END

// --- REGNO UNITO ---
ELSEIF [Nazione Notificante] = "United Kingdom" THEN
    CASE LOWER(TRIM([Città Notificante]))
        WHEN "london" THEN "Londra"
        WHEN "edinburgh" THEN "Edimburgo"
        ELSE TRIM([Città Notificante])
    END

// --- SVEZIA ---
ELSEIF [Nazione Notificante] = "Sweden" THEN
    CASE LOWER(TRIM([Città Notificante]))
        WHEN "stockholm" THEN "Stoccolma"
        WHEN "goteborg" THEN "Göteborg"
        WHEN "gothenburg" THEN "Göteborg"
        WHEN "malmo" THEN "Malmö"
        WHEN "malm¿" THEN "Malmö"
        ELSE TRIM([Città Notificante])
    END

// --- STATI UNITI ---
ELSEIF [Nazione Notificante] = "United States" THEN
    CASE LOWER(TRIM([Città Notificante]))
        WHEN "baltimore" THEN "Baltimora"
        WHEN "philadelphia" THEN "Filadelfia"
        WHEN "new orleans" THEN "New Orleans"
        ELSE TRIM([Città Notificante])
    END

// --- RESTO DEL MONDO ---
ELSE
    CASE LOWER(TRIM([Città Notificante]))
        WHEN "beijing" THEN "Pechino"
        WHEN "guangzhou" THEN "Canton"
        WHEN "shanghaishi" THEN "Shanghai"
        WHEN "yangjiangyangjiang" THEN "Yangjiang"
        WHEN "jerusalem" THEN "Gerusalemme"
        WHEN "caesarea" THEN "Cesarea"
        WHEN "haifahaifa" THEN "Haifa"
        WHEN "vienna" THEN "Vienna"
        WHEN "wien" THEN "Vienna"
        WHEN "barcelona" THEN "Barcellona"
        WHEN "louvain la neuve" THEN "Lovanio la Nuova"
        WHEN "louvain-la-neuve" THEN "Lovanio la Nuova"
        WHEN "ottignies-louvain-la-neuve" THEN "Lovanio la Nuova"
        WHEN "mechelen" THEN "Malines"
        WHEN "kortrijk" THEN "Courtrai"
        WHEN "dublin 15" THEN "Dublino"
        WHEN "dublin 12" THEN "Dublino"
        WHEN "prague 10" THEN "Praga"
        WHEN "zagreb" THEN "Zagabria"
        WHEN "belgrade" THEN "Belgrado"
        WHEN "seoul" THEN "Seul"
        WHEN "new delhi" THEN "Nuova Delhi"
        WHEN "ciudad de mexico" THEN "Città del Messico"
        WHEN "sao paulo" THEN "San Paolo"
        WHEN "stenl?se" THEN "Stenløse"
        WHEN "fin-33520 tampere" THEN "Tampere"
        WHEN "toronto, on" THEN "Toronto"
        ELSE TRIM([Città Notificante])
    END
END
```

---

## 5. ETL 2: Categorizzazione Semantica di `Ragione di Richiamo`

### Scelte Progettuali e Prevenzione Falsi Positivi
Per classificare `[Ragione di Richiamo]` nelle 6 categorie richieste (`"Allergeni non dichiarati"`, `"Listeria"`, `"Salmonella"`, `"E.Coli"`, `"Corpi estranei"`, `"adulterazioni farmaci"`), l'ordine delle clausole `IF / ELSEIF` è stato progettato per evitare due errori comuni:
1. **Priorità ai principi attivi farmaceutici non dichiarati rispetto a `"undeclared"`:** Nel dataset sono presenti **540 casi** di integratori alimentari contaminati da farmaci sintetici descritti con la frase *"contains undeclared sildenafil / tadalafil / steroids"*. Posizionando il controllo sui farmaci (`sildenafil`, `tadalafil`, `steroid`, `undeclared drug`, `undeclared active`) **prima** del controllo generico su `"undeclared"`, questi 540 casi vengono correttamente attribuiti ad **`"adulterazioni farmaci"`** anziché ad `"Allergeni non dichiarati"`.
2. **Esclusione di `"contains"` generico:** Invece di cercare la sola parola `"contains"` (presente anche in *"Product contains Listeria"* o *"contains metal fragments"*), sono stati specificati i pattern esatti degli allergeni (`"contains milk"`, `"contains peanut"`, `"contains soy"`, `"contains wheat"`, `"contains egg"`, ecc.).

### Formula Implementata (`Categoria Ragione di Richiamo`)
```tableau
IF CONTAINS(LOWER([Ragione di Richiamo]), "listeria") THEN
    "Listeria"
ELSEIF CONTAINS(LOWER([Ragione di Richiamo]), "salmonella") THEN
    "Salmonella"
ELSEIF CONTAINS(LOWER([Ragione di Richiamo]), "e. coli")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "e.coli")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "escherichia") THEN
    "E.Coli"
ELSEIF CONTAINS(LOWER([Ragione di Richiamo]), "sildenafil")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "tadalafil")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "vardenafil")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "sibutramine")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "phenolphthalein")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "dapoxetine")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "diclofenac")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "dexamethasone")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "steroid")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "pharmaceutical")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "unapproved new drug")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "undeclared active")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "undeclared drug")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "drug substance") THEN
    "adulterazioni farmaci"
ELSEIF CONTAINS(LOWER([Ragione di Richiamo]), "allergen")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "undeclared")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "contains milk")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "contains peanut")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "contains soy")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "contains egg")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "contains wheat")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "contains almond")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "contains walnut")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "contains cashew")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "contains pecan")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "contains hazelnut")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "contains pistachio")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "contains coconut")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "contains tree nut")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "contains fish")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "contains shellfish")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "contains sesame")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "sulfite")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "sulphite") THEN
    "Allergeni non dichiarati"
ELSEIF CONTAINS(LOWER([Ragione di Richiamo]), "foreign")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "metal")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "plastic")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "glass")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "wood")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "rubber")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "stone")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "rock")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "insect")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "rodent")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "bone")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "fragment")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "shaving")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "wire") THEN
    "Corpi estranei"
ELSEIF CONTAINS(LOWER([Ragione di Richiamo]), "adulterat")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "cgmp")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "subpotent")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "superpotent")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "impurity")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "impurities")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "ndma")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "nitrosamine")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "dissolution")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "sterility")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "penicillin")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "cross-contamination")
    OR CONTAINS(LOWER([Ragione di Richiamo]), "cross contamination") THEN
    "adulterazioni farmaci"
ELSE
    "Altro"
END
```

---

## 6. ETL 3: Eliminazione degli Attributi Multivalore e Composti (1NF)

Un **attributo multivalore** (o **composto**) si verifica quando una singola cella contiene più valori distinti (es. liste di Stati separate da virgola, più allergeni contemporaneamente o più caratteristiche merceologiche fuse insieme), violando la **Prima Forma Normale (1NF)**. Di seguito sono riportati i 4 interventi strutturali implementati nel workbook.

---

### 6.1 Separazione dell'Attributo Multivalore `Tipo Prodotto` (`"Food/Cosmetics"`)
* **Problema:** La categoria originale `"Food/Cosmetics"` (`"Cibo/Cosmetici"`, 29.907 righe) unisce due comparti merceologici distinti: **Alimenti** (25.910 righe) e **Cosmetici / Cura della persona** (3.997 righe tra creme, shampoo, saponi, collutori e inchiostri per tatuaggi).
* **Soluzione (`Tipo Prodotto (Atomico)`):** Scinde `"Food/Cosmetics"` analizzando la descrizione del prodotto.

```tableau
IF [Tipo Prodotto] = "Food/Cosmetics" THEN
    IF CONTAINS(LOWER([Descrizione Prodotto]), "cosmetic")
       OR CONTAINS(LOWER([Descrizione Prodotto]), "shampoo")
       OR CONTAINS(LOWER([Descrizione Prodotto]), "lotion")
       OR CONTAINS(LOWER([Descrizione Prodotto]), "soap")
       OR CONTAINS(LOWER([Descrizione Prodotto]), "tattoo")
       OR CONTAINS(LOWER([Descrizione Prodotto]), "mouthwash")
       OR CONTAINS(LOWER([Descrizione Prodotto]), "toothpaste")
       OR CONTAINS(LOWER([Descrizione Prodotto]), "sunscreen")
       OR CONTAINS(LOWER([Descrizione Prodotto]), "eyebrow")
       OR CONTAINS(LOWER([Descrizione Prodotto]), "cleanser")
       OR CONTAINS(LOWER([Descrizione Prodotto]), "moisturizer") THEN
        "Cosmetici"
    ELSE
        "Cibo e Bevande"
    END
ELSEIF [Tipo Prodotto] = "Devices" THEN "Dispositivi"
ELSEIF [Tipo Prodotto] = "Drugs" THEN "Medicinali"
ELSEIF [Tipo Prodotto] = "Biologics" THEN "Prodotti Biologici"
ELSEIF [Tipo Prodotto] = "Veterinary" THEN "Prodotti per Animali"
ELSEIF [Tipo Prodotto] = "Tobacco" THEN "Tabacco"
ELSE [Tipo Prodotto]
END
```

---

### 6.2 Scomposizione di `Modello di distribuzione` (`Portata Distributiva` e `Suddivisione 1..3`)
* **Problema:** Il campo `Modello di distribuzione` contiene **10.453 combinazioni testuali diverse**, con elenchi di Stati separati da virgola (es. `"MD, PA, DE, NY, DC, NJ"`) e caratteri sporchi `_x000D_`.
* **Soluzione A (`Portata Distributiva`):** Classifica ogni riga in un livello geografico atomico:
```tableau
IF CONTAINS(LOWER([Modello di distribuzione]), "worldwide")
   OR CONTAINS(LOWER([Modello di distribuzione]), "internat")
   OR CONTAINS(LOWER([Modello di distribuzione]), "canada")
   OR CONTAINS(LOWER([Modello di distribuzione]), "mexico")
   OR CONTAINS(LOWER([Modello di distribuzione]), "foreign") THEN
    "Internazionale / Export"
ELSEIF CONTAINS(LOWER([Modello di distribuzione]), "nationwide")
   OR CONTAINS(LOWER([Modello di distribuzione]), "national") THEN
    "Nazionale (Tutti gli USA)"
ELSEIF CONTAINS([Modello di distribuzione], ",")
   OR CONTAINS(LOWER([Modello di distribuzione]), " and ") THEN
    "Regionale (Multi-Stato)"
ELSE
    "Locale (Singolo Stato)"
END
```
* **Soluzione B (`Distribuzione - Suddivisione 1, 2, 3`):** Estrae tramite `SPLIT` i singoli elementi separati da virgola previa rimozione di `_x000D_`:
```tableau
TRIM(SPLIT(REPLACE([Modello di distribuzione], "_x000D_", " "), ",", 1))
```

---

### 6.3 Gestione degli Allergeni Multipli in `Ragione di Richiamo` (`Dettaglio Allergene` e `Numero Allergeni Coinvolti`)
* **Problema:** In **3.339 record** la cella `Ragione di Richiamo` elenca più allergeni contemporaneamente (es. *"Undeclared Egg, Milk, and Wheat"*). Una semplice catena `IF/ELSEIF` restituirebbe solo il primo allergene testato, occultando la natura multi-allergene del richiamo.
* **Soluzione (`Numero Allergeni Coinvolti` e `Dettaglio Allergene`):**
  1. `Numero Allergeni Coinvolti` somma i flag binari (`1/0`) di ciascuna famiglia allergenica per contare quanti allergeni sono presenti nella stessa riga.
  2. `Dettaglio Allergene` distingue i richiami mono-allergene da quelli con **`"Più Allergeni Contemporaneamente"`**:

```tableau
IF (IIF(CONTAINS(LOWER([Ragione di Richiamo]), "milk") OR CONTAINS(LOWER([Ragione di Richiamo]), "dairy"), 1, 0) +
    IIF(CONTAINS(LOWER([Ragione di Richiamo]), "peanut"), 1, 0) +
    IIF(CONTAINS(LOWER([Ragione di Richiamo]), "soy"), 1, 0) +
    IIF(CONTAINS(LOWER([Ragione di Richiamo]), "wheat") OR CONTAINS(LOWER([Ragione di Richiamo]), "gluten"), 1, 0) +
    IIF(CONTAINS(LOWER([Ragione di Richiamo]), "egg"), 1, 0) +
    IIF(CONTAINS(LOWER([Ragione di Richiamo]), "nut") OR CONTAINS(LOWER([Ragione di Richiamo]), "almond") OR CONTAINS(LOWER([Ragione di Richiamo]), "walnut") OR CONTAINS(LOWER([Ragione di Richiamo]), "cashew") OR CONTAINS(LOWER([Ragione di Richiamo]), "pecan"), 1, 0) +
    IIF(CONTAINS(LOWER([Ragione di Richiamo]), "sesame"), 1, 0)) > 1 THEN
    "Più Allergeni Contemporaneamente"
ELSEIF CONTAINS(LOWER([Ragione di Richiamo]), "milk") OR CONTAINS(LOWER([Ragione di Richiamo]), "dairy") THEN "Latte / Latticini"
ELSEIF CONTAINS(LOWER([Ragione di Richiamo]), "peanut") THEN "Arachidi"
ELSEIF CONTAINS(LOWER([Ragione di Richiamo]), "nut") OR CONTAINS(LOWER([Ragione di Richiamo]), "almond") OR CONTAINS(LOWER([Ragione di Richiamo]), "walnut") OR CONTAINS(LOWER([Ragione di Richiamo]), "cashew") OR CONTAINS(LOWER([Ragione di Richiamo]), "pecan") THEN "Frutta a guscio"
ELSEIF CONTAINS(LOWER([Ragione di Richiamo]), "soy") THEN "Soia"
ELSEIF CONTAINS(LOWER([Ragione di Richiamo]), "wheat") OR CONTAINS(LOWER([Ragione di Richiamo]), "gluten") THEN "Grano / Glutine"
ELSEIF CONTAINS(LOWER([Ragione di Richiamo]), "egg") THEN "Uova"
ELSEIF CONTAINS(LOWER([Ragione di Richiamo]), "sesame") THEN "Sesamo"
ELSEIF CONTAINS(LOWER([Ragione di Richiamo]), "fish") OR CONTAINS(LOWER([Ragione di Richiamo]), "shrimp") OR CONTAINS(LOWER([Ragione di Richiamo]), "crab") THEN "Pesce / Crostacei"
ELSEIF CONTAINS(LOWER([Ragione di Richiamo]), "sulfite") OR CONTAINS(LOWER([Ragione di Richiamo]), "sulphite") THEN "Solfiti"
ELSE "Non applicabile / Altro"
END
```

---

### 6.4 Scomposizione dell'Attributo Composto `Descrizione Prodotto` (`Tipo Packaging` e `Modalità Conservazione`)
* **Problema:** La colonna `Descrizione Prodotto` concatena in un unico testo il nome commerciale, il materiale della confezione, la modalità di conservazione termica, il peso netto (in 31.144 righe) e il codice UPC (in 14.894 righe).
* **Soluzione A (`Tipo Packaging`):** Estrae il materiale di confezionamento primario per correlarlo ai rischi fisici (*Corpi estranei*):
```tableau
IF CONTAINS(LOWER([Descrizione Prodotto]), "glass") OR CONTAINS(LOWER([Descrizione Prodotto]), "jar") OR CONTAINS(LOWER([Descrizione Prodotto]), "bottle") THEN "Vetro / Bottiglia / Barattolo"
ELSEIF CONTAINS(LOWER([Descrizione Prodotto]), "plastic") OR CONTAINS(LOWER([Descrizione Prodotto]), "pouch") OR CONTAINS(LOWER([Descrizione Prodotto]), "bag") THEN "Plastica / Busta"
ELSEIF CONTAINS(LOWER([Descrizione Prodotto]), "can") OR CONTAINS(LOWER([Descrizione Prodotto]), "aluminum") OR CONTAINS(LOWER([Descrizione Prodotto]), "metal") THEN "Lattina / Metallo"
ELSEIF CONTAINS(LOWER([Descrizione Prodotto]), "box") OR CONTAINS(LOWER([Descrizione Prodotto]), "carton") OR CONTAINS(LOWER([Descrizione Prodotto]), "paper") THEN "Cartone / Scatola"
ELSE "Altro / Non specificato"
END
```
* **Soluzione B (`Modalità Conservazione`):** Estrae il regime termico del prodotto per correlarlo ai patogeni psicrotrofi (*Listeria monocytogenes*):
```tableau
IF CONTAINS(LOWER([Descrizione Prodotto]), "frozen") OR CONTAINS(LOWER([Descrizione Prodotto]), "ice cream") THEN "Surgelato"
ELSEIF CONTAINS(LOWER([Descrizione Prodotto]), "refrigerat") OR CONTAINS(LOWER([Descrizione Prodotto]), "keep cold") OR CONTAINS(LOWER([Descrizione Prodotto]), "fresh") THEN "Refrigerato / Fresco"
ELSE "Temperatura Ambiente / Altro"
END
```

---

## 7. ETL 4: Data Quality, Entity Resolution e Sistemazione Connessione

1. **Entity Resolution su `Ragione Sociale (Pulita)`:**
   * Nel dataset grezzo, **292 grandi aziende** risultano frammentate in più voci a causa di virgole, punti o forme societarie diverse (es. `'Newly Weds Foods, Inc.'` [219] vs `'Newly Weds Foods Inc'` [438]; `'ICU Medical, Inc.'` [610] vs `'ICU Medical Inc'` [318]; 12 varianti di `'CSL Plasma'`).
   * Il campo calcolato `Ragione Sociale (Pulita)` normalizza il testo in maiuscolo rimuovendo punteggiatura e suffissi (`INCORPORATED`, `CORPORATION`, `INC`, `LLC`), permettendo aggregazioni e classifiche Top-N accurate:
```tableau
TRIM(
    REPLACE(
    REPLACE(
    REPLACE(
    REPLACE(
    REPLACE(
    REPLACE(
        UPPER([Ragione Sociale Notificante]),
        ",", ""),
        ".", ""),
        " INCORPORATED", ""),
        " CORPORATION", ""),
        " INC", ""),
        " LLC", "")
)
```

2. **Bonifica Geografica su `Stato Notificante (Pulito)`:**
   * Tutte le **5.407 righe** relative ad aziende non statunitensi presentavano il carattere `"-"` nel campo `Stato Notificante`. Il campo `Stato Notificante (Pulito)` converte `"-"`, `"N/A"` e `""` in `NULL` e traduce `"District of Columbia"` in `"Distretto della Columbia"`.

3. **Riallineamento Alias `Nazione Notificante`:**
   * Le due voci separate presenti nel file Excel per la Corea del Sud (`"Korea (the Republic of)"` [54 righe] e `"Korea, Republic Of (South)"` [1 riga]) sono state unificate sotto il medesimo alias **`"Corea del Sud"`** (rimuovendo il vecchio alias `"Corea "` con spazio finale). Sono stati inoltre aggiunti gli alias italiani per `"Fiji"` ($\rightarrow$ `"Figi"`) e `"Hong Kong SAR"` ($\rightarrow$ `"Hong Kong"`).

4. **Ripristino Connessione ed Estrazione Locale (`.hyper`):**
   * Il file `.twb` puntava originariamente a percorsi temporanei Windows (`C:/Users/redak/AppData/Local/Temp/...hyper` e `C:/Users/redak/Downloads/Usa_recalls.xlsx`) che impedivano l'apertura del database e il calcolo delle regole di confronto (*collation*) su macOS.
   * L'estrazione Hyper è stata consolidata nella directory di progetto (`Usa_recalls.hyper`) e i puntatori XML in `dati_trasformati_tableau.twb` sono stati aggiornati ai percorsi locali della workstation.
