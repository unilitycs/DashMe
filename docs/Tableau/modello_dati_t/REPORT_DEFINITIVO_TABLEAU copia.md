# 📊 Report Definitivo di Progetto: Analisi & Design Dashboard Tableau
**Workbook Tableau:** `dati_trasformati_tableau.twb`  
**Dataset Sorgente:** `Usa_recalls.xlsx` (Estratto locale: `Usa_recalls.hyper`)  
**Benchmark di Confronto:** `RASFF_window.csv` (Progetto Qlik Sense)  
**Perimetro:** 104.537 Lotti/Prodotti (`ID Prodotto`) &bull; 37.848 Eventi di Crisi (`ID Evento`) &bull; Periodo 2012–2026

---

## Indice
1. [Descrizione del Dataset e Confronto con Qlik (RASFF)](#1-descrizione-del-dataset-e-confronto-con-qlik-rasff)
   - [1.1 Identikit Numerico di `Usa_recalls.xlsx`](#11-identikit-numerico-di-usa_recallsxlsx)
   - [1.2 Granularità, Classi di Gravità e Ciclo di Vita](#12-granularità-classi-di-gravità-e-ciclo-di-vita)
   - [1.3 Differenze Strutturali e Filosofiche: FDA (Tableau) vs RASFF (Qlik)](#13-differenze-strutturali-e-filosofiche-fda-tableau-vs-rasff-qlik)
   - [1.4 Dizionario Dati dei 17 Campi Originali Tradotti](#14-dizionario-dati-dei-17-campi-originali-tradotti)
2. [Operazioni di ETL e Normalizzazione Dati (1NF) in `dati_trasformati_tableau.twb`](#2-operazioni-di-etl-e-normalizzazione-dati-1nf-in-dati_trasformati_tableautwb)
   - [2.1 Perché è stato necessario l'ETL](#21-perché-è-stato-necessario-letl)
   - [2.2 La Regola d'Oro di Tableau: Nomi Colonna, Alias e Valori Grezzi](#22-la-regola-doro-di-tableau-nomi-colonna-alias-e-valori-grezzi)
   - [2.3 Panoramica dei 13 Campi Calcolati ETL](#23-panoramica-dei-13-campi-calcolati-etl)
   - [2.4 Dettaglio dei 4 Pilastri ETL e delle Formule](#24-dettaglio-dei-4-pilastri-etl-e-delle-formule)
3. [Strategia Visiva: Come Non Ripetere Qlik e Produrre Nuove Informazioni](#3-strategia-visiva-come-non-ripetere-qlik-e-produrre-nuove-informazioni)
4. [Le 3 Dashboard da Realizzare e i 10 Grafici nel Dettaglio](#4-le-3-dashboard-da-realizzare-e-i-10-grafici-nel-dettaglio)
   - [Dashboard 1: Geografia Industriale, Settori e Responsabilità Aziendale](#dashboard-1-geografia-industriale-settori-e-responsabilità-aziendale)
   - [Dashboard 2: Epidemiologia delle Cause, Focus Allergeni e Trend Storico](#dashboard-2-epidemiologia-delle-cause-focus-allergeni-e-trend-storico)
   - [Dashboard 3: Governance Operativa, Portata Distributiva, Conservazione e Packaging](#dashboard-3-governance-operativa-portata-distributiva-conservazione-e-packaging)
5. [Checklist Finale di Assemblaggio e Interattività in Tableau](#5-checklist-finale-di-assemblaggio-e-interattività-in-tableau)

---

## 1. Descrizione del Dataset e Confronto con Qlik (RASFF)

### 1.1 Identikit Numerico di `Usa_recalls.xlsx`
Il dataset proviene dai bollettini ufficiali **FDA Enforcement Reports** della *U.S. Food and Drug Administration* e raccoglie tutti i richiami di mercato registrati dal **08/06/2012 al 09/10/2026**. A differenza del RASFF europeo (focalizzato solo su alimenti, mangimi e MOCA), l'archivio FDA copre l'intero spettro dei prodotti regolamentati a tutela della salute pubblica negli Stati Uniti:

* **Totale Record (Lotti / Prodotti Ritirati):** `104.537` righe identificate univocamente da `ID Prodotto` (*Product ID*).
* **Eventi di Richiamo Distinti:** `37.848` eventi madre identificati da `ID Evento` (*Event ID*) — in media **2,76 prodotti richiamati per ogni crisi**, con eventi industriali a effetto valanga (*Blast Radius*) che arrivano a coinvolgere centinaia di referenze sotto lo stesso evento.
* **Imprese Coinvolte:** `10.991` ragioni sociali grezze (`10.113` aziende unificate dopo l'Entity Resolution su `Ragione Sociale (Pulita)`), distribuite su `10.275` stabilimenti produttivi censiti (`Numero FEI`).
* **Copertura Geografica:** `57` Nazioni di sede aziendale (`99.130` record negli **Stati Uniti**, pari al **94,8%** del totale, seguiti da *Canada* 945, *Germania* 494, *Cina* 379, *Regno Unito* 358, *Paesi Bassi* 341, *India* 319, *Svizzera* 319, *Israele* 298, *Svezia* 296), `53` Stati/Territori USA puliti e `3.511` città grezze.
* **Ripartizione per Macro-Settore Originale (`Tipo Prodotto`):**
  * **`Dispositivi` (`Devices`):** `40.311` record (`38,6%`) — protesi ortopediche, pompe infusionali, kit chirurgici, diagnostici.
  * **`Cibo/Cosmetici` (`Food/Cosmetics`):** `29.907` record (`28,6%`) — attributo **multivalore** che l'ETL scinde in `Cibo e Bevande` (`29.737`) e `Cosmetici` (`170`).
  * **`Medicinali` (`Drugs`):** `18.048` record (`17,3%`) — farmaci da banco, su prescrizione, sterili e integratori adulterati.
  * **`Prodotti Biologici` (`Biologics`):** `12.598` record (`12,1%`) — plasma, emocomponenti, vaccini.
  * **`Prodotti per Animali` (`Veterinary`):** `3.664` record (`3,5%`) — mangimi, pet food, farmaci veterinari.
  * **`Tabacco` (`Tobacco`):** `9` record (`0,01%`).

### 1.2 Granularità, Classi di Gravità e Ciclo di Vita

1. **Granularità (`ID Evento` vs `ID Prodotto`):**  
   Ogni riga del file rappresenta **un singolo prodotto/lotto ritirato** (`ID Prodotto`), ma più lotti contaminati dallo stesso incidente condividono il medesimo `ID Evento`. Usare `CNT(ID Prodotto)` misura l'**impatto commerciale a scaffale** (quanti prodotti diversi spariscono dal mercato), mentre `CNTD(ID Evento)` misura il numero di **crisi/incidenti distinti**.
2. **Gravità Clinica (`Classe Prodotto`):**
   * **`Classe I` (`20.165` record totali — `19,3%`):** Massima gravità; esposizione al prodotto con ragionevole probabilità di **gravi conseguenze per la salute o morte** (es. *Listeria*, *Salmonella*, allergeni mortali non dichiarati, fallimenti salvavita). **Dato chiave:** nel comparto `Cibo e Bevande`, la quota `Classe I` schizza al **43,6%** (`12.957` casi su `29.737`), generando da sola il **64,3%** di tutti i richiami mortali dell'intera FDA!
   * **`Classe II` (`75.339` record — `72,1%`):** Rischio medio; può causare effetti avversi **temporanei o clinicamente reversibili** (domina nei `Dispositivi` all'`88,3%` e nei `Medicinali` all'`80,8%`).
   * **`Classe III` (`9.033` record — `8,6%`):** Rischio lieve o formale; violazione normativa (es. difetto di etichetta o confezionamento) senza probabilità di danno sanitario.
3. **Ciclo di Vita Operativo (`Stato`):**
   * **`Terminato` (`84.502` record — `80,8%`):** Richiamo ufficialmente chiuso dopo verifica FDA di recupero, distruzione o rietichettatura completa.
   * **`In corso` (`18.555` record — `17,7%`):** Allerta attiva; i prodotti sono ancora in fase di ritiro dal mercato.
   * **`Completato` (`1.480` record — `1,4%`):** L'azienda ha terminato le operazioni di ritiro sul campo ed è in attesa della chiusura formale da parte dell'ispettorato FDA.

### 1.3 Differenze Strutturali e Filosofiche: FDA (Tableau) vs RASFF (Qlik)

| Dimensione di Confronto | Progetto Qlik (`RASFF_window.csv` — UE) | Progetto Tableau (`Usa_recalls.xlsx` — USA) | Impatto sull'Analisi |
|---|---|---|---|
| **Soggetto Notificante** | Autorità pubbliche degli Stati Membri e Dogane | Aziende produttrici/distributrici (`Ragione Sociale`) sotto vigilanza FDA | In Tableau emerge la **responsabilità aziendale** (chi commette più errori), assente in Qlik. |
| **Momento del Controllo** | Pre-mercato alle frontiere (`Border Rejection` 11%) + mercato interno | Post-mercato (`Voluntary/Mandatory Recall` su merce già distribuita) | In Tableau possiamo misurare il **raggio di diffusione** (`Portata Distributiva`) e i lotti aperti (`In corso`). |
| **Perimetro Merceologico** | Solo Alimenti, Mangimi, MOCA (`11.788` notifiche) | Tutti i prodotti regolamentati FDA: Cibo, Dispositivi, Farmaci, Biologici, Veterinari (`104.537` lotti) | Permette di confrontare la severità letale (`Classe I`) tra settori industriali diversi. |
| **Granularità Riga** | 1 riga = 1 Notifica di allerta (con liste multivalore esplose in 3 *Bridge Table* su Qlik) | 1 riga = 1 Prodotto/Lotto ritirato (`ID Prodotto`) dentro un `ID Evento` | In Tableau le liste multivalore vengono rese **atomiche (1NF)** con campi calcolati per evitare duplicazioni nei conteggi. |
| **Tassonomia Pericoli** | Strutturata nel campo `hazards` tra graffe `{categoria}` | Testo libero clinico/legale in `Ragione di Richiamo` e `Descrizione Prodotto` | Necessario **Text Mining** su Tableau per estrarre le 6 cause, gli allergeni, il packaging e la catena del freddo. |

### 1.4 Dizionario Dati dei 17 Campi Originali Tradotti

| # | Nome Originale (Excel) | Nome in Tableau (IT) | Alias Configurati | Ruolo & Tipo | Significato di Business |
|---|---|---|---|---|---|
| 1 | `FEI Number` | `Numero FEI` | — | Dimensione (Testo) | Codice univoco stabilimento registrato presso FDA (`10.275` stabilimenti) |
| 2 | `Recalling Firm Name` | `Ragione Sociale Notificante` | — | Dimensione (Testo) | Nome grezzo dell'azienda che emette il richiamo (`10.991` voci grezze) |
| 3 | `Product Type` | `Tipo Prodotto` | *Cibo/Cosmetici, Dispositivi, Medicinali, Prodotti Biologici, Prodotti per Animali, Tabacco* | Dimensione (Testo) | Macro-comparto originale FDA (contiene il multivalore `Food/Cosmetics`) |
| 4 | `Product Classification` | `Classe Prodotto` | *Classe I, Classe II, Classe III* | Dimensione (Testo) | Gravità clinica del prodotto (`Classe I` = pericolo di morte) |
| 5 | `Status` | `Stato` | *Terminato, In corso, Completato* | Dimensione (Testo) | Stato di avanzamento della bonifica del richiamo |
| 6 | `Distribution Pattern` | `Modello di distribuzione` | — | Dimensione (Testo) | Testo libero multivalore con Stati/Paesi raggiunti (`10.453` varianti) |
| 7 | `Recalling Firm City` | `Città Notificante` | — | Geo (Città) | Città grezza dell'azienda (`3.511` voci, con refusi e omonimie USA/UE) |
| 8 | `Recalling Firm State` | `Stato Notificante` | *Distretto della Columbia* | Geo (Stato/Provincia) | Stato federale USA (contiene `5.407` trattini `"-"` per record esteri) |
| 9 | `Recalling Firm Country` | `Nazione Notificante` | 38 Nazioni tradotte in IT | Geo (Nazione) | Nazione della sede aziendale (`Stati Uniti` al 94,8%) |
| 10 | `Center Classification Date` | `Data Centro Classificazione` | — | Data (Dimensione) | Data ufficiale di classificazione FDA (`08/06/2012` – `09/10/2026`) |
| 11 | `Reason for Recall` | `Ragione di Richiamo` | — | Dimensione (Testo) | Descrizione tecnica della causa del richiamo (`33.701` testi unici) |
| 12 | `Product Description` | `Descrizione Prodotto` | — | Dimensione (Testo) | Testo composto con prodotto, confezione, temperatura, peso, lotto |
| 13 | `Event ID` | `ID Evento` | — | Dimensione (Intero) | Identificativo dell'incidente/crisi madre (`37.848` eventi) |
| 14 | `Event Classification` | `Classificazione Evento` | *Classe I, Classe II, Classe III* | Dimensione (Testo) | Gravità complessiva assegnata all'evento |
| 15 | `Product ID` | `ID Prodotto` | — | Dimensione (Intero) | Chiave primaria del singolo lotto/prodotto (`104.537` record) |
| 16 | `Center` | `Centro` | — | Dimensione (Testo) | Centro FDA competente (`CDRH`, `CFSAN`, `CDER`, `CBER`, `CVM`, `HFP`, `OCS`, `CTP`) |
| 17 | `Recall Details` | *(Nascosto)* | — | Testo (URL) | Link alla scheda web ufficiale sul portale FDA |

---

## 2. Operazioni di ETL e Normalizzazione Dati (1NF) in `dati_trasformati_tableau.twb`

### 2.1 Perché è stato necessario l'ETL
Il file grezzo `Usa_recalls.xlsx` non era pronto per costruire visualizzazioni affidabili per quattro motivi critici:
1. **Violazione della Prima Forma Normale (1NF — Attributi Multivalore e Composti):** colonne come `Tipo Prodotto` (`"Food/Cosmetics"`), `Modello di distribuzione` (liste di Stati separati da virgola), `Ragione di Richiamo` (più allergeni citati nella stessa frase) e `Descrizione Prodotto` (materiale, temperatura, lotto fusi insieme) contenevano più informazioni in una sola cella.
2. **Testo non strutturato ad altissima cardinalità:** oltre `33.700` frasi libere per le cause e `10.453` stringhe di distribuzione rendevano impossibile qualsiasi grafico aggregato senza Text Mining.
3. **Omonimie geografiche e sporcizia nei dati:** città statunitensi omonime di capitali europee (es. `Warsaw`, Indiana), `5.407` trattini `"-"` negli stati esteri, caratteri XML residui (`_x000D_`) e `292` grandi aziende sdoppiate da punteggiatura (`Inc.` vs `INC`).
4. **Mancanza di localizzazione italiana:** nomi colonna, valori categorici, nazioni e città erano interamente in inglese.

### 2.2 La Regola d'Oro di Tableau: Nomi Colonna, Alias e Valori Grezzi
Quando si ispezionano le formule dei campi calcolati in `dati_trasformati_tableau.twb`:
* **I nomi delle colonne (`[...]`)** possono essere letti e scritti con la loro traduzione italiana nell'interfaccia di Tableau (internamente l'XML usa i nomi originali come `[Reason for Recall]`, mostrati all'utente come `[Ragione di Richiamo]`).
* **Gli Alias modificano solo la resa grafica a schermo**, non il dato grezzo letto dal motore di calcolo: per questo le condizioni `IF` o `CONTAINS` testano sempre i valori originali inglesi (es. `"United States"`, `"Food/Cosmetics"`, `"milk"`, `"frozen"`) e restituiscono dopo il `THEN` l'etichetta pulita in **italiano**.

### 2.3 Panoramica dei 13 Campi Calcolati ETL

| # | Campo Calcolato in Tableau | Campi Sorgente | Problema Risolto | Valori Prodotti |
|---|---|---|---|---|
| 1 | `Categoria Ragione di Richiamo` | `Ragione di Richiamo` | Raggruppa `33.701` testi liberi nelle 6 cause richieste + `Altro` | `adulterazioni farmaci`, `Listeria`, `Allergeni non dichiarati`, `Corpi estranei`, `Salmonella`, `E.Coli`, `Altro` |
| 2 | `Città Notificante (IT)` | `Città Notificante`, `Nazione Notificante` | Traduce in IT, corregge refusi, evita falsi spostamenti USA $\rightarrow$ UE | `Verona`, `Milano`, `Monaco di Baviera`, `Baltimora`, `Filadelfia`... |
| 3 | `Tipo Prodotto (Atomico)` | `Tipo Prodotto`, `Descrizione Prodotto` | Elimina il multivalore `Cibo/Cosmetici` (1NF) | `Dispositivi`, `Cibo e Bevande`, `Medicinali`, `Prodotti Biologici`, `Prodotti per Animali`, `Cosmetici`, `Tabacco` |
| 4 | `Portata Distributiva` | `Modello di distribuzione` | Trasforma `10.453` liste testuali in 4 livelli geografici | `Internazionale / Export`, `Nazionale (Tutti gli USA)`, `Regionale (Multi-Stato)`, `Locale (Singolo Stato)` |
| 5 | `Distribuzione - Suddivisione 1` | `Modello di distribuzione` | Estrae il 1° stato/destinazione pulendo `_x000D_` | Primo elemento della lista |
| 6 | `Distribuzione - Suddivisione 2` | `Modello di distribuzione` | Estrae il 2° stato/destinazione | Secondo elemento della lista |
| 7 | `Distribuzione - Suddivisione 3` | `Modello di distribuzione` | Estrae il 3° stato/destinazione | Terzo elemento della lista |
| 8 | `Dettaglio Allergene` | `Ragione di Richiamo` | Isola i singoli allergeni e i casi multi-allergene | `Latte / Latticini`, `Più Allergeni Contemporaneamente`, `Frutta a guscio`, `Arachidi`, `Soia`, `Grano / Glutine`, `Uova`, `Pesce / Crostacei`, `Solfiti`, `Sesamo` |
| 9 | `Numero Allergeni Coinvolti` | `Ragione di Richiamo` | Conta quanti allergeni distinti co-occorrono per riga | `0, 1, 2, 3, 4, 5, 6` |
| 10 | `Tipo Packaging` | `Descrizione Prodotto` | Estrae il materiale dell'imballaggio dall'attributo composto | `Plastica / Busta`, `Vetro / Bottiglia / Barattolo`, `Lattina / Metallo`, `Cartone / Scatola`, `Altro / Non specificato` |
| 11 | `Modalità Conservazione` | `Descrizione Prodotto` | Estrae la catena termica dall'attributo composto | `Temperatura Ambiente / Altro`, `Refrigerato / Fresco`, `Surgelato` |
| 12 | `Stato Notificante (Pulito)` | `Stato Notificante` | Trasforma `5.407` trattini `"-"` in `NULL` e traduce DC | 50 Stati USA + `Distretto della Columbia` + territori |
| 13 | `Ragione Sociale (Pulita)` | `Ragione Sociale Notificante` | Entity Resolution: unifica suffissi (`INC`, `LLC`, `CORP`) e punteggiatura | `10.113` aziende pulite (da `10.991` grezze) |

### 2.4 Dettaglio dei 4 Pilastri ETL e delle Formule

#### Pilastro 1 — Localizzazione e Bonifica Geografica
* **Risoluzione Omonimie USA/Europa in `Città Notificante (IT)`:** La formula verifica prima `[Nazione Notificante]` e poi traduce la città con `CASE LOWER(TRIM([Città Notificante]))`. Esempio cruciale: `"Warsaw"` compare **1.774 volte negli USA** (*Warsaw, Indiana*, polo mondiale dell'ortopedia) e **0 volte in Polonia**; allo stesso modo `"Berlin"` (22 USA vs 17 Germania), `"Geneva"` (8 USA vs 8 Svizzera), `"Paris"` (6 USA vs 14 Francia), `"Rome"`, `"Venice"`, `"Naples"`, `"Syracuse"`, `"Athens"` appartengono agli USA. Senza il controllo sulla nazione, le mappe geografiche avrebbero spostato migliaia di richiami americani in Europa.
* **Pulizia Refusi e Segnaposto:** `"Veronaverona"` $\rightarrow$ `"Verona"`, `"Saluggia, VC"` $\rightarrow$ `"Saluggia"`, `"Geneva 15"` $\rightarrow$ `"Ginevra"`, `"Malm¿"` $\rightarrow$ `"Malmö"`, `"Stenl?se"` $\rightarrow$ `"Stenløse"`. I valori `"-"`, `"Unknown"`, `"N/A"` sono convertiti in `NULL`.
* **`Stato Notificante (Pulito)` e Alias `Nazione Notificante`:** Rimozione dei `5.407` trattini `"-"` sulle righe extra-USA (`NULL`) e unificazione delle due etichette della Corea del Sud (`"Korea (the Republic of)"` e `"Korea, Republic Of (South)"`) sotto il singolo alias `"Corea del Sud"`, più `"Fiji"` $\rightarrow$ `"Figi"` e `"Hong Kong SAR"` $\rightarrow$ `"Hong Kong"`.

#### Pilastro 2 — Categorizzazione Semantica (`Categoria Ragione di Richiamo`)
La catena `IF / ELSEIF` mappa `33.701` motivazioni uniche nelle 6 categorie richieste con un ordinamento logico anti-falso-positivo:
1. **Patogeni prioritari:** `Listeria` (`7.654` casi), `Salmonella` (`4.228`), `E.Coli` (`563`).
2. **Farmaci non dichiarati prima di `"undeclared"`:** `540` integratori adulterati con principi attivi sintetici (es. *"contains undeclared sildenafil / tadalafil / steroids"*) vengono intercettati subito come **`adulterazioni farmaci`** (`17.574` casi totali incluse impurità `NDMA`, errori `cGMP`, sub/super-potenza), evitando che finiscano per errore tra gli allergeni.
3. **Allergeni specifici (`7.651` casi):** invece di cercare il verbo generico `"contains"` (presente anche in *"contains Listeria"* o *"contains metal"*), cerca `"allergen"`, `"undeclared"` o pattern specifici (`"contains milk"`, `"contains peanut"`, `"contains soy"`, `"contains sesame"`, `"sulfite"`...).
4. **Corpi estranei (`6.186` casi):** `"foreign"`, `"metal"`, `"plastic"`, `"glass"`, `"wood"`, `"rubber"`, `"stone"`, `"insect"`, `"rodent"`, `"bone"`, `"fragment"`, `"wire"`.
5. **Residuo (`Altro` = `60.681` casi):** difetti meccanici/software di dispositivi medici, etichettatura generica, difetti amministrativi.

#### Pilastro 3 — Eliminazione Attributi Multivalore e Composti (1NF)
1. **Scissione di `Tipo Prodotto` $\rightarrow$ `Tipo Prodotto (Atomico)`:** Separa il campo composto `"Food/Cosmetics"` (`29.907` righe) controllando nella descrizione parole chiave cosmetiche (`"cosmetic"`, `"shampoo"`, `"lotion"`, `"soap"`, `"tattoo"`, `"mouthwash"`, `"toothpaste"`, `"sunscreen"`, `"eyebrow"`, `"cleanser"`, `"moisturizer"`): ottiene **`Cibo e Bevande` (`29.737`)** e **`Cosmetici` (`170`)**, affiancati a `Dispositivi` (`40.311`), `Medicinali` (`18.048`), `Prodotti Biologici` (`12.598`), `Prodotti per Animali` (`3.664`), `Tabacco` (`9`).
2. **Scomposizione di `Modello di distribuzione`:**
   * `Portata Distributiva` classifica le `10.453` combinazioni testuali in 4 livelli atomici: `Internazionale / Export` (`33.155`), `Nazionale (Tutti gli USA)` (`28.633`), `Regionale (Multi-Stato)` (`23.745`), `Locale (Singolo Stato)` (`19.004`).
   * `Distribuzione - Suddivisione 1, 2, 3` usa `TRIM(SPLIT(REPLACE([Distribution Pattern], "_x000D_", " "), ",", n))` per estrarre i primi tre stati della lista.
3. **Gestione Allergeni Multipli (`Dettaglio Allergene` e `Numero Allergeni Coinvolti`) — con Fix Sottostringa `"nut"` vs `"peanut"`:**
   * Nella prima stesura, il controllo booleano per contare quanti allergeni co-occorrono nella stessa cella conteneva `"nut"`, che veniva attivato per sottostringa anche dalla parola `"peanut"` (somma `1 + 1 = 2`, nascondendo le sole arachidi dentro `"Più Allergeni Contemporaneamente"`).
   * Nel workbook aggiornato la somma booleana controlla esplicitamente `"tree nut"`, `"hazelnut"`, `"pistachio"`, `"almond"`, `"walnut"`, `"cashew"`, `"pecan"` separatamente da `"peanut"`.
   * Risultato esatto filtrando `Categoria Ragione di Richiamo = "Allergeni non dichiarati"` (`7.651` record): **`Latte / Latticini` (`1.926`)**, **`Più Allergeni Contemporaneamente` (`1.434`)**, **`Arachidi` (`808`)**, **`Soia` (`679`)**, **`Frutta a guscio` (`636`)**, **`Grano / Glutine` (`496`)**, **`Uova` (`378`)**, **`Solfiti` (`231`)**, **`Pesce / Crostacei` (`143`)**, **`Sesamo` (`86`)**, `Non applicabile / Altro` (`834`). *(Sull'intero dataset di 104.537 record: `Latte / Latticini` `2.569`, `Più Allergeni Contemporaneamente` `1.878`, `Frutta a guscio` `1.503`, `Arachidi` `1.265`, `Soia` `849`, `Grano / Glutine` `698`, `Uova` `536`, `Pesce / Crostacei` `407`, `Solfiti` `231`, `Sesamo` `123`).*
4. **Decomposizione di `Descrizione Prodotto` (`Tipo Packaging` e `Modalità Conservazione`):**
   * `Tipo Packaging`: `Plastica / Busta` (`11.814`), `Vetro / Bottiglia / Barattolo` (`7.281`), `Lattina / Metallo` (`6.105`), `Cartone / Scatola` (`3.795`), `Altro / Non specificato` (`75.542`).
   * `Modalità Conservazione`: `Refrigerato / Fresco` (`3.884`), `Surgelato` (`3.849`), `Temperatura Ambiente / Altro` (`96.804`).

#### Pilastro 4 — Entity Resolution (`Ragione Sociale (Pulita)`) & Connessione `.hyper`
* La formula `TRIM(REPLACE(... UPPER([Recalling Firm Name]) ...))` rimuove virgole, punti e i suffissi `"INCORPORATED"`, `"CORPORATION"`, `"INC"`, `"LLC"`, riducendo i duplicati aziendali da `10.991` a `10.113` entità pulite (sanando `292` grandi aziende frammentate come *ICU Medical* [`937`], *Zimmer Biomet* [`875`], *Newly Weds Foods* [`657`]).
* I puntatori XML del file `.twb` sono stati consolidati sui percorsi locali della workstation (`Usa_recalls.xlsx` e `Usa_recalls.hyper`).

---

## 3. Strategia Visiva: Come Non Ripetere Qlik e Produrre Nuove Informazioni

Nei tuoi due report PDF realizzati su **Qlik Sense** (*Geopolitica dei Controlli e Respingimenti Frontalieri* e *Matrici Alimentari, Pericoli Chimici e Biologici*), avevi già impiegato **6 tipi di grafico**:

| # | Grafico Già Usato in Qlik | Cosa Mostrava in Qlik | Perché NON lo ripetiamo su Tableau (o come lo evolviamo) | Nuovo Grafico Scelto in Tableau | Nuova Informazione Prodotta in Tableau |
|---|---|---|---|---|---|
| 1 | **Mappa Coropletica Mondiale** (poligoni colorati) | Volume allerte per Paese d'origine nel mondo | Le coropletiche distorcono la percezione a favore di aree vaste (es. Texas o Montana sembrano grandi ma hanno pochi richiami rispetto a New Jersey o Massachusetts). | **Mappa a Simboli Proporzionali (Bolle su Stati USA)** *(Foglio 1)* | Mostra **volume (dimensione bolla) + severità/concentrazione (colore)** sugli Stati USA, rendendo visibili piccoli hub industriali ad altissima densità come *New Jersey* (`5.775`) e *Massachusetts* (`4.853`). |
| 2 | **Barre Affiancate Dogana vs Scaffale** | Bloccate in dogana vs distribuite a scaffale per Top Paesi | In USA non c'è il blocco doganale RASFF ma la responsabilità delle singole imprese e la classificazione medica `Classe I / II / III`. | **Barre Orizzontali Impilate Top 15 Aziende** *(Foglio 2)* | Isola la **responsabilità aziendale** (`Ragione Sociale (Pulita)`) distinguendo chi fa molti richiami di `Classe II` (biomedicale) da chi genera crisi letali di `Classe I` (alimentare). |
| 3 | **Bubble Scatter Plot Rischio Paese** | Paesi per Totale Notifiche vs % Rischio Grave | Su Tableau abbiamo `Tipo Prodotto (Atomico)` (7 settori molto diversi tra loro) dove conta vedere sia il peso del settore sia quanta `Classe I` letale contiene. | **Barre Impilate al 100% (o Barre Impilate per Classe) su Settore** *(Foglio 3)* | Rivela il paradosso: `Dispositivi` ha più volumi (`40.311`), ma `Cibo e Bevande` (`29.737`) ha il **43,6% di `Classe I`** e genera il **64,3% di tutti i richiami mortali FDA**. |
| 4 | **Treemap Contaminanti Specifici** | Gerarchia delle singole sostanze RASFF (Salmonella, Aflatossina...) | Usare un'altra Treemap identica per le cause riporterebbe lo stesso schema visivo di Qlik; inoltre su `Dettaglio Allergene` la Treemap non isola visivamente i multi-allergeni quanto i cerchi organici. | **Barre Orizzontali Impilate Cause x Classe** *(Foglio 4)* + **Bolle Compatte (*Packed Bubbles*) Allergeni** *(Foglio 5)* | Il Foglio 4 separa **frequenza vs letalità** (`adulterazioni farmaci` = 86,5% Classe II vs `Listeria` = 82,1% Classe I); il Foglio 5 mette in risalto `Latte`, `Più Allergeni` e `Arachidi` (ora corretto). |
| 5 | **Linee Multiple Stagionalità Mensile** | Andamento mensile aggregato da Gennaio a Dicembre | Le linee multiple sovrapposte con 6-7 serie creano effetto "spaghetti" e nascondono la somma totale dei richiami anno per anno. | **Grafico ad Area Impilata Storica (2012–2026)** *(Foglio 6)* | Mostra contemporaneamente il **volume totale annuo** (altezza dell'area) e il contributo di ogni causa nei picchi storici (2015–2017 e 2022–2023). |
| 6 | **Heatmap Categoria vs Pericolo** | Matrice categorie alimentari vs famiglie di pericolo | Qui l'ETL ha estratto 3 nuove dimensioni operative assenti in Qlik (`Stato`, `Portata Distributiva`, `Modalità Conservazione`, `Tipo Packaging`). | **Torta a 3 fette (`Stato`)** *(Foglio 7)* + **Vista a Cerchi (`Portata x Classe`)** *(Foglio 8)* + **Barre Impilate al 100% (`Conservazione`)** *(Foglio 9)* + **Barre Impilate (`Packaging`)** *(Foglio 10)* | Dimostra empiricamente che l'ETL funziona: **>52% dei richiami Refrigerati/Surgelati è Listeria**, la portata **Regionale Multi-Stato ha il picco di Classe I (32,4%)**, e **Plastica/Busta** guida i rischi alimentari. |

---

## 4. Le 3 Dashboard da Realizzare e i 10 Grafici nel Dettaglio

---

### DASHBOARD 1: Geografia Industriale, Settori e Responsabilità Aziendale
**Domanda guida:** *Dove si concentrano i richiami negli USA, quali settori generano davvero il rischio mortale (`Classe I`) e quali aziende notificano di più?*

```
+---------------------------------------------------------------------------------------------------+
|  FILTRI GLOBALI: [Data Centro Classificazione (Anno)]  [Tipo Prodotto (Atomico)]  [Classe Prodotto]|
+-------------------------------------------------+-------------------------------------------------+
|  FOGLIO 1 (Sinistra - 50%):                     |  FOGLIO 2 (Destra - 50%):                       |
|  🔵 Mappa a Simboli Proporzionali (Bolle USA)   |  📊 Barre Orizzontali Impilate                  |
|  Stato Notificante (Pulito)                     |  Top 15 Ragione Sociale (Pulita) x Classe       |
+-------------------------------------------------+-------------------------------------------------+
|  FOGLIO 3 (In basso a tutta larghezza - 100%):                                                    |
|  📊 Barre Impilate al 100% (o Barre Impilate) — Tipo Prodotto (Atomico) x Classe Prodotto         |
+---------------------------------------------------------------------------------------------------+
```

#### 🔹 Foglio 1 — Mappa a Simboli Proporzionali (*Symbol Map* a Bolle sugli Stati USA)
* **📊 Grafico da scegliere su Tableau:** **Mappa a Simboli (*Symbol Maps*)** — nel menu *Indicatori (Marks)* imposta **Cerchio (*Circle*)**.
* **⚖️ Perché questo grafico e NON un altro:**
  * *Perché NON la Mappa Riempita (Coropletica) già usata in Qlik:* In una mappa coropletica l'area geografica influenza l'occhio. Stati piccoli e densamente industrializzati come **New Jersey** (`5.775` richiami, 4° posto nazionale!) e **Massachusetts** (`4.853`, 7° posto) appaiono minuscoli rispetto a Stati enormi ma con pochissimi richiami. La **Mappa a Simboli (Bolle)** rende la grandezza del cerchio esattamente proporzionale al numero di richiami e lascia libero il **Colore** per esprimere una seconda metrica (o l'intensità di volume), evitando di ripetere la coropletica di Qlik.
* **💡 Cosa esprime il grafico (Numeri Reali):**
  * Evidenzia i grandi poli produttivi e logistici statunitensi: **California** (`11.156` richiami), **Illinois** (`7.363`), **Florida** (`6.521`), **New Jersey** (`5.775`, polo farmaceutico/alimentare), **Pennsylvania** (`5.285`), **New York** (`4.898`), **Massachusetts** (`4.853`, polo biomedicale), **Texas** (`4.691`), **Ohio** (`3.863`) e **Indiana** (`3.612`, sede di *Warsaw*, capitale delle protesi ortopediche!).
* **🛠️ Come costruirlo su Tableau:**
  1. Trascina **`Nazione Notificante`** su **Filtri** e spunta **`Stati Uniti`** (così la mappa centra gli USA escludendo i 5.407 record esteri senza Stato).
  2. Fai doppio clic su **`Stato Notificante (Pulito)`**: Tableau genera automaticamente `Latitudine` e `Longitudine`.
  3. Nel menu **Indicatori (*Marks*)**, cambia da *Automatico/Mappa* a **Cerchio (*Circle*)**.
  4. Trascina **`ID Prodotto`** (tasto destro $\rightarrow$ **Misura $\rightarrow$ Conteggio (`CNT`)**) su **Dimensione (*Size*)** e anche su **Colore (*Color*)** (oppure metti `Classe Prodotto` su Colore in versione torta/cerchio, o usa `CNT(ID Prodotto)` con scala arancione-rossa e bordo cerchio bianco).
  5. Trascina **`Città Notificante (IT)`** o **`CNTD(ID Evento)`** su **Info (*Tooltip*)**.

#### 🔹 Foglio 2 — Grafico a Barre Orizzontali Impilate (*Stacked Bar Chart*) — Top 15 Aziende
* **📊 Grafico da scegliere su Tableau:** **Barre in Orizzontale Impilate** (*Indicatori*: **Barra**).
* **⚖️ Perché questo grafico e NON un altro:**
  * *Perché NON barre verticali:* I nomi aziendali (es. `MEDLINE INDUSTRIES LP - NORTHFIELD`) sono lunghi; in verticale si troncherebbero o ruoterebbero di 90° diventando illeggibili.
  * *Perché NON grafico a torta o bolle:* Con 15 entità, serve confrontare lunghezze precise lungo un asse comune allineato a sinistra (il canale percettivo più accurato secondo Cleveland & McGill) e scomporre ogni barra per severità (`Classe Prodotto`).
* **💡 Cosa esprime il grafico (Numeri Reali):**
  * Dimostra che la **quantità** di richiami non coincide con la **pericolosità mortale**:
    * I colossi biomedicali guidano la classifica per volume ma sono quasi interamente **`Classe II`**: **`ICU MEDICAL`** (`937` totali: `837` Classe II, `87` Classe I), **`ZIMMER BIOMET`** (`875` totali: `872` Classe II, solo `3` Classe I), **`MEDLINE INDUSTRIES LP - NORTHFIELD`** (`822`: `750` Classe II), **`SIEMENS MEDICAL SOLUTIONS USA`** (`776`: `759` Classe II).
    * Al contrario, aziende alimentari e farmaceutiche specifiche esplodono in **`Classe I` (rosso)**: **`GARDEN-FRESH FOODS`** (`634` totali, di cui **`610` Classe I** = `96,2%`!), **`KING BIO`** (`493` totali, **`465` Classe I** = `94,3%`), **`CUSTOMED`** (`682`, **`412` Classe I**) e **`NEWLY WEDS FOODS`** (`657`, **`220` Classe I**).
* **🛠️ Come costruirlo su Tableau:**
  1. Trascina **`ID Prodotto`** (Conteggio `CNT`) su **Colonne** e **`Ragione Sociale (Pulita)`** su **Righe**.
  2. Trascina **`Ragione Sociale (Pulita)`** su **Filtri** $\rightarrow$ scheda **Primi (*Top*)** $\rightarrow$ **Per campo: Primi 15 per `ID Prodotto` (Conteggio)**.
  3. Clicca su **Ordinamento decrescente** nella barra degli strumenti in alto.
  4. Trascina **`Classe Prodotto`** su **Colore (*Color*)** (imposta Rosso per `Classe I`, Arancione/Blu per `Classe II`, Grigio/Verde per `Classe III`).

#### 🔹 Foglio 3 — Grafico a Barre Impilate al 100% (*100% Stacked Bar*) per Settore Merceologico
* **📊 Grafico da scegliere su Tableau:** **Barre Orizzontali Impilate al 100%** (oppure Barre Impilate standard su `Tipo Prodotto (Atomico)`).
* **⚖️ Perché questo grafico e NON la Treemap di Qlik:**
  * In Qlik avevi già usato una Treemap. Inoltre, una Treemap semplice di `Tipo Prodotto (Atomico)` mostrerebbe solo rettangoli proporzionali al volume (`Dispositivi` `40.311` > `Cibo e Bevande` `29.737`), nascondendo la composizione interna del rischio!
  * Con le **Barre Orizzontali Impilate al 100%** (normalizzate tramite calcolo tabellare rapido *Percentuale del totale* lungo `Classe Prodotto`), tutte le categorie partono da 0% a 100% e mettono a nudo l'incidenza relativa di `Classe I` per settore.
* **💡 Cosa esprime il grafico (Numeri Reali):**
  * Svela il dato più importante del comparto:
    * **`Prodotti per Animali`** (`3.664` casi): **47,7% di `Classe I`** (`1.746` casi).
    * **`Cibo e Bevande`** (`29.737` casi): **43,6% di `Classe I`** (`12.957` casi — che rappresentano il **64,3%** di tutti i richiami mortali dell'intera FDA!).
    * **`Medicinali`** (`18.048` casi): **9,7% `Classe I`** (`1.751`), **`80,8%` `Classe II`** (`14.576`).
    * **`Dispositivi`** (`40.311` casi): solo **9,1% `Classe I`** (`3.664`), ma **88,3% `Classe II`** (`35.608`).
    * **`Prodotti Biologici`** (`12.598` casi): solo **0,4% `Classe I`** (`46`), ma **31,9% `Classe III`** (`4.023` — errori formali/etichettatura sacche plasma).
    * **`Cosmetici`** (`170` casi, isolati grazie all'ETL 1NF): **92,9% `Classe II`** (`158` casi).
* **🛠️ Come costruirlo su Tableau:**
  1. Trascina **`Tipo Prodotto (Atomico)`** su **Righe** e **`ID Prodotto`** (Conteggio `CNT`) su **Colonne**.
  2. Trascina **`Classe Prodotto`** su **Colore (*Color*)**.
  3. Clicca con il tasto destro su `CNT(ID Prodotto)` in Colonne $\rightarrow$ **Calcolo tabellare rapido (*Quick Table Calculation*)** $\rightarrow$ **Percentuale del totale (*Percent of Total*)**; poi tasto destro di nuovo $\rightarrow$ **Calcola usando (*Compute Using*)** $\rightarrow$ **`Classe Prodotto`** (o *Cella*).
  4. Trascina anche `CNT(ID Prodotto)` su **Etichetta** (e nell'etichetta metti la `%` o il conteggio) e ordina i settori per `% di Classe I`.

---

### DASHBOARD 2: Epidemiologia delle Cause, Focus Allergeni e Trend Storico
**Domanda guida:** *Perché vengono richiamati i prodotti, quali allergeni reali si nascondono nelle etichette (dopo la pulizia multivalore) e come si sono evolute le 6 cause tra il 2012 e il 2026?*

```
+---------------------------------------------------------------------------------------------------+
|  FILTRI GLOBALI: [Tipo Prodotto (Atomico)]  [Classe Prodotto]  [Nazione Notificante]              |
+-------------------------------------------------+-------------------------------------------------+
|  FOGLIO 4 (Sinistra - 50%):                     |  FOGLIO 5 (Destra - 50%):                       |
|  📊 Barre Orizzontali Impilate                  |  🫧 Bolle Compatte (Packed Bubbles)             |
|  Categoria Ragione di Richiamo x Classe Prodotto|  Dettaglio Allergene (dopo fix "peanut"!)       |
+-------------------------------------------------+-------------------------------------------------+
|  FOGLIO 6 (In basso a tutta larghezza - 100%):                                                    |
|  ⛰️ Grafico ad Area Impilata (Stacked Area Chart) — Andamento Storico 2012-2026 delle 6 Cause    |
+---------------------------------------------------------------------------------------------------+
```

#### 🔹 Foglio 4 — Grafico a Barre Orizzontali Impilate su `Categoria Ragione di Richiamo`
* **📊 Grafico da scegliere su Tableau:** **Barre Orizzontali Impilate** (*Indicatori*: **Barra**).
* **⚖️ Perché questo grafico e NON una Torta o Barre Semplici:**
  * Una Torta mostrerebbe solo le quote di volume delle 6 cause ma perderebbe completamente il dato della gravità clinica. Un grafico a barre affiancate triplicherebbe le barre (`6 x 3 = 18` barre), rendendo difficile leggere il totale per causa. Le **Barre Orizzontali Impilate** mostrano **simultaneamente** il totale di ogni causa (lunghezza barra) e la sua letalità interna (`Classe I` vs `Classe II`).
* **💡 Cosa esprime il grafico (Numeri Reali — escluso `Altro`):**
  * Mette in luce la netta dicotomia tra **volume** e **pericolo mortale**:
    1. **`adulterazioni farmaci`** (`17.574` casi): è la 1ª causa per volume ma all'**86,5% è `Classe II`** (`15.200` casi, `1.226` `Classe I`).
    2. **`Listeria`** (`7.654` casi): è all'**82,1% `Classe I`** (`6.283` casi mortali!).
    3. **`Allergeni non dichiarati`** (`7.651` casi): `4.510` `Classe II` e `2.609` `Classe I` (`34,1%` mortali, es. arachidi/latte/uova).
    4. **`Corpi estranei`** (`6.186` casi): all'**83,5% `Classe II`** (`5.164` casi, `728` `Classe I`).
    5. **`Salmonella`** (`4.228` casi): la causa proporzionalmente più letale — **86,7% `Classe I`** (`3.665` casi!).
    6. **`E.Coli`** (`563` casi): **64,1% `Classe I`** (`361` casi).
* **🛠️ Come costruirlo su Tableau:**
  1. Trascina **`Categoria Ragione di Richiamo`** su **Filtri** e togli la spunta a **`Altro`** (così i `60.681` casi generici non schiacciano le 6 cause critiche!).
  2. Trascina **`Categoria Ragione di Richiamo`** su **Righe** e **`ID Prodotto`** (Conteggio `CNT`) su **Colonne**, ordinando in modo decrescente.
  3. Trascina **`Classe Prodotto`** su **Colore (*Color*)**.

#### 🔹 Foglio 5 — Grafico a Bolle Compatte (*Packed Bubbles*) su `Dettaglio Allergene`
* **📊 Grafico da scegliere su Tableau:** **Bolle Compatte (*Packed Bubbles*)** (ultima icona in basso a destra nel menu **"Mostra" / *Show Me***).
* **⚖️ Perché questo grafico e NON un Grafico a Torta o Barre (e perché NON era in Qlik):**
  * Con **10 categorie** di allergeni, una Torta produrrebbe 10 spicchi difficili da confrontare ad occhio (specialmente per gli allergeni minori come `Solfiti` e `Sesamo`), e le etichette si accavallerebbero.
  * Inoltre non ripete i grafici a barre né la Treemap già usata in Qlik: le **Bolle Compatte** creano una visualizzazione organica ad altissimo impatto visivo in cui la gerarchia delle dimensioni emerge all'istante e valorizza il lavoro ETL fatto sugli allergeni multipli.
* **💡 Cosa esprime il grafico (Numeri Reali su `Allergeni non dichiarati` = `7.651` record):**
  * **`Latte / Latticini`** (`1.926` casi — `2.569` considerando l'intero dataset): primo allergene singolo per contaminazione trasversale nelle linee dolciarie, salse e panificati.
  * **`Più Allergeni Contemporaneamente`** (`1.434` casi — `1.878` sull'intero dataset): **dimostra concretamente l'utilità della normalizzazione 1NF!** Senza il conteggio multi-allergene, questi casi sarebbero rimasti nascosti dentro un singolo allergene scelto a caso.
  * **`Arachidi`** (`808` casi — `1.265` su tutto il dataset): **riemerso correttamente grazie al fix `"nut"` vs `"peanut"`** nel `.twb`!
  * **`Soia`** (`679` / `849`), **`Frutta a guscio`** (`636` / `1.503`), **`Grano / Glutine`** (`496` / `698`), **`Uova`** (`378` / `536`), **`Solfiti`** (`231`), **`Pesce / Crostacei`** (`143` / `407`) e **`Sesamo`** (`86` / `123` — l'allergene emergente sancito dal *FASTER Act* 2023).
* **🛠️ Come costruirlo su Tableau:**
  1. Trascina **`Categoria Ragione di Richiamo`** su **Filtri** e spunta solo **`Allergeni non dichiarati`**. *(Opzionale: in `Dettaglio Allergene` su Filtri puoi escludere `Non applicabile / Altro` per mostrare solo i 10 allergeni identificati).*
  2. Tieni premuto `Cmd` (o `Ctrl`) e seleziona **`Dettaglio Allergene`** + **`ID Prodotto`** (Conteggio `CNT`).
  3. Apri **"Mostra" (*Show Me*)** in alto a destra e clicca su **Bolle compatte (*Packed Bubbles*)**.
  4. Trascina **`CNT(ID Prodotto)`** anche su **Etichetta (*Label*)** per visualizzare sia il nome dell'allergene sia il numero esatto dentro ogni bolla.

#### 🔹 Foglio 6 — Grafico ad Area Impilata (*Stacked Area Chart*) dell'Andamento Storico 2012–2026
* **📊 Grafico da scegliere su Tableau:** **Grafico ad Area (continuo)** — nel menu **"Mostra"** scegli **Grafico ad area (continuo)** oppure imposta **Indicatori = Area**.
* **⚖️ Perché questo grafico e NON il Grafico a Linee Multiple già usato in Qlik:**
  * In Qlik avevi già realizzato un grafico a linee multiple mensili (`Stagionalità Mensile dei Pericoli Alimentari`).
  * Con 6 categorie che si intersecano tra il 2012 e il 2026, le linee multiple creano l'effetto "spaghetti" (linee che si incrociano rendendo confuso l'andamento complessivo). Il **Grafico ad Area Impilata** permette di leggere **sia il volume totale aggregato anno per anno** (profilo superiore dell'area) **sia lo spessore delle singole bande** (peso di ciascuna causa nel tempo).
* **💡 Cosa esprime il grafico (Numeri Reali Anno per Anno):**
  * **Picco storico 2015–2017:** nel **2015** `adulterazioni farmaci` tocca il massimo storico (`2.332` casi) insieme al picco assoluto di **`Listeria` (`1.218` casi)**; nel **2016** esplode **`E.Coli` (`225` casi)** e **`Corpi estranei` (`648`)**; nel **2017** raggiunge il record **`Allergeni non dichiarati` (`1.267` casi)**.
  * **Ripresa post-pandemica (2022–2024):** dopo il calo del 2020–2021 (riduzione ispezioni COVID-19), risalgono `adulterazioni farmaci` (**2022:** `1.399`, **2023:** `1.311`), gli **`Allergeni non dichiarati`** raddoppiano dal 2021 (`303`) al **2023 (`610`)** in concomitanza con l'entrata in vigore del *FASTER Act* sul sesamo, e i **`Corpi estranei`** risalgono nel **2024 (`639` casi)**. *(Nota: il 2026 è parziale al 09/10/2026 con `4.670` record totali).*
* **🛠️ Come costruirlo su Tableau:**
  1. Trascina **`Categoria Ragione di Richiamo`** su **Filtri** ed escludi **`Altro`**.
  2. Trascina **`Data Centro Classificazione`** su **Colonne** (Tableau imposta `ANNO(Data Centro Classificazione)`).
  3. Trascina **`ID Prodotto`** (Conteggio `CNT`) su **Righe**.
  4. Nel menu **Indicatori (*Marks*)**, seleziona **Area** e trascina **`Categoria Ragione di Richiamo`** su **Colore (*Color*)**.

---

### DASHBOARD 3: Governance Operativa, Portata Distributiva, Conservazione e Packaging
**Domanda guida:** *Quanti richiami sono ancora aperti (`In corso`), quanto viaggia il pericolo (`Portata Distributiva`) e come le variabili estratte dalla descrizione (`Modalità Conservazione` e `Tipo Packaging`) spiegano le contaminazioni?*

```
+---------------------------------------------------------------------------------------------------+
|  FILTRI GLOBALI: [Tipo Prodotto (Atomico)]  [Stato (Terminato / In corso / Completato)]           |
+-------------------------------------------------+-------------------------------------------------+
|  FOGLIO 7 (In alto a sinistra - 50%):           |  FOGLIO 8 (In alto a destra - 50%):             |
|  🥧 Grafico a Torta (Pie Chart)                 |  ⚪ Vista a Cerchi (Circle Matrix) / Heatmap    |
|  Stato (Terminato / In corso / Completato)      |  Portata Distributiva x Classe Prodotto         |
+-------------------------------------------------+-------------------------------------------------+
|  FOGLIO 9 (In basso a sinistra - 50%):          |  FOGLIO 10 (In basso a destra - 50%):           |
|  📊 Barre Verticali Impilate al 100%            |  📊 Barre Orizzontali Impilate                  |
|  Modalità Conservazione x Cause di Richiamo     |  Tipo Packaging x Cause di Richiamo             |
+-------------------------------------------------+-------------------------------------------------+
```

#### 🔹 Foglio 7 — Grafico a Torta / Ciambella (*Pie Chart*) su `Stato`
* **📊 Grafico da scegliere su Tableau:** **Grafico a Torta (*Pie*)** nel menu *Indicatori* (o *Mostra*).
* **⚖️ Perché il Grafico a Torta qui è la scelta giusta (e NON altrove):**
  * La Data Visualization sconsiglia i grafici a torta quando ci sono più di 4–5 categorie (come sugli allergeni o sugli stati USA), ma li premia quando si vuole rappresentare una proporzione **Parte-sul-Tutto (*Part-to-Whole*) con esattamente 3 categorie** e una fetta maggioritaria netta. `Stato` ha esattamente 3 valori (`Terminato`, `In corso`, `Completato`)! Inoltre, in Qlik non hai usato nessuna Torta nelle due dashboard.
* **💡 Cosa esprime il grafico (Numeri Reali):**
  * L'**80,8% (`84.502` lotti)** dei richiami dal 2012 è stato formalmente chiuso e bonificato (**`Terminato`**).
  * L'**1,4% (`1.480` lotti)** ha completato il recupero ed è in attesa dell'audit finale FDA (**`Completato`**).
  * Il **17,7% (`18.555` lotti)** risulta ancora **`In corso`** — costituisce il perimetro di rischio attivo su cui focalizzare i filtri cliccando direttamente sulla fetta arancione/rossa!
* **🛠️ Come costruirlo su Tableau:**
  1. Nel menu **Indicatori (*Marks*)**, seleziona **Torta (*Pie*)**.
  2. Trascina **`Stato`** su **Colore (*Color*)** (Verde = `Terminato`, Blu = `Completato`, Rosso/Arancione = `In corso`).
  3. Trascina **`ID Prodotto`** (Conteggio `CNT`) su **Angolo (*Angle*)**, poi ancora su **Etichetta (*Label*)** (impostando *Calcolo tabellare rapido $\rightarrow$ Percentuale del totale*) insieme a **`Stato`** su **Etichetta**.

#### 🔹 Foglio 8 — Matrice a Cerchi Proporzionali / Tabella di Evidenziazione (`Portata Distributiva` vs `Classe Prodotto`)
* **📊 Grafico da scegliere su Tableau:** **Tabella di Evidenziazione a Cerchi** (Indicatori: **Cerchio (*Circle*)** con Dimensione + Colore, oppure **Quadrato (*Square*)** dal menu *Mostra $\rightarrow$ Tabella di evidenziazione*).
* **⚖️ Perché questo grafico e NON un grafico a barre raggruppate (e come si distingue dalla Heatmap di Qlik):**
  * Qui incrociamo **due dimensioni discrete ordinali** ($4$ livelli geografici di distribuzione $\times$ $3$ livelli di gravità). La variante con **Cerchi proporzionali nella matrice** (anziché i soli quadrati uniformi usati in Qlik per *Categoria Alimento vs Pericolo*) aggiunge una **doppia codifica** (dimensione del cerchio = volume assoluto; colore = intensità o `% di riga`) in una griglia compatta $4 \times 3$.
* **💡 Cosa esprime il grafico (Numeri Reali):**
  * Rivela una correlazione controintuitiva tra geografia logistica e gravità clinica:
    * **`Regionale (Multi-Stato)`** (`23.745` casi) presenta il picco assoluto e percentuale di rischio mortale **`Classe I` (`7.700` casi = `32,4%` della fascia!)**, perché i cibi freschi e deperibili (colpiti da *Listeria*, *Salmonella*, allergeni) viaggiano su catene distributive regionali tra Stati limitrofi.
    * **`Internazionale / Export`** (`33.155` casi) e **`Nazionale (Tutti gli USA)`** (`28.633` casi) sono invece dominati da **`Classe II`** (rispettivamente `25.089` [`75,7%`] e `23.026` [`80,4%`]), tipica di dispositivi medici e farmaci distribuiti su scala globale/federale.
    * **`Locale (Singolo Stato)`** (`19.004` casi) ha la quota più alta di violazioni formali **`Classe III`** (`3.974` casi = `20,9%`), spesso legate a emocomponenti locali o etichettature regionali.
* **🛠️ Come costruirlo su Tableau:**
  1. Trascina **`Portata Distributiva`** su **Righe** e **`Classe Prodotto`** su **Colonne**.
  2. Nel menu **Indicatori (*Marks*)**, seleziona **Cerchio (*Circle*)** (oppure **Quadrato** se preferisci la Heatmap piena).
  3. Trascina **`ID Prodotto`** (Conteggio `CNT`) su **Dimensione (*Size*)**, **Colore (*Color*)** e **Etichetta (*Label*)**. *(Consiglio pro: clicca col destro sull'etichetta o usa un secondo pill di `CNT(ID Prodotto)` con Calcolo tabellare $\rightarrow$ Percentuale del totale lungo `Classe Prodotto` per mostrare il `32,4%` accanto al `7.700`!)*.

#### 🔹 Foglio 9 — Grafico a Barre Verticali Impilate al 100% (*100% Stacked Column*) — `Modalità Conservazione` vs Cause
* **📊 Grafico da scegliere su Tableau:** **Barre Verticali Impilate al 100%** (*Indicatori*: **Barra**).
* **⚖️ Perché questo grafico al 100% e NON Barre con Valori Assoluti:**
  * I prodotti a `Temperatura Ambiente / Altro` (`96.804` righe totali, `38.274` con causa specifica) sono quasi **13 volte più numerosi** dei `Refrigerato / Fresco` (`3.884`, `3.028` con causa specifica) e dei `Surgelato` (`3.849`, `2.554` con causa specifica). In un grafico con valori assoluti, le barre del freddo sarebbero minuscole e illeggibili!
  * Normalizzando al **100%**, le 3 colonne hanno pari altezza e permettono un confronto scientifico perfetto della **composizione percentuale dei pericoli per regime termico**.
* **💡 Cosa esprime il grafico (Numeri Reali — escluso `Altro`):**
  * È la prova regina del valore aggiunto dall'ETL su `Descrizione Prodotto`:
    * **`Refrigerato / Fresco`** (`3.028` casi con causa specifica): la **`Listeria` esplode al 55,8% (`1.690` casi)**, seguita da `Salmonella` (`15,3%`, `463`) e `Allergeni` (`14,1%`, `426`).
    * **`Surgelato`** (`2.554` casi con causa specifica): **`Listeria` al 52,4% (`1.339` casi)** e **`Allergeni non dichiarati` al 26,4% (`673` casi — gelati e dolci surgelati)**!
    * **`Temperatura Ambiente / Altro`** (`38.274` casi con causa specifica): **`Listeria` crolla al 12,1%** (`4.625`), lasciando il dominio ad **`adulterazioni farmaci` (`45,1%`, `17.255`)**, **`Allergeni non dichiarati` (`17,1%`, `6.552`)** e **`Corpi estranei` (`15,0%`, `5.745`)**.
  * Conferma la biologia alimentare: *Listeria monocytogenes* è un batterio psicrotrofo che sopravvive e prolifera nella catena del freddo.
* **🛠️ Come costruirlo su Tableau:**
  1. Trascina **`Categoria Ragione di Richiamo`** su **Filtri** e togli la spunta a **`Altro`**.
  2. Trascina **`Modalità Conservazione`** su **Colonne** e **`ID Prodotto`** (Conteggio `CNT`) su **Righe**.
  3. Nel menu **Indicatori (*Marks*)**, scegli **Barra** e trascina **`Categoria Ragione di Richiamo`** su **Colore (*Color*)**.
  4. Tasto destro su `CNT(ID Prodotto)` in Righe $\rightarrow$ **Calcolo tabellare rapido $\rightarrow$ Percentuale del totale** $\rightarrow$ **Calcola usando $\rightarrow$ `Categoria Ragione di Richiamo`**.
  5. Trascina `CNT(ID Prodotto)` anche su **Etichetta** (con `%` e conteggio) per mostrare le percentuali dentro i segmenti.

#### 🔹 Foglio 10 — Grafico a Barre Orizzontali Impilate (*Stacked Bar*) — `Tipo Packaging` vs Cause
* **📊 Grafico da scegliere su Tableau:** **Barre Orizzontali Impilate** (*Indicatori*: **Barra**).
* **⚖️ Perché questo grafico e NON una Torta o Barre al 100%:**
  * A differenza del Foglio 9 (dove una categoria era 13x più grande), qui i 4 materiali estratti da `Descrizione Prodotto` (escludendo `Altro / Non specificato` e `Altro`) hanno volumi confrontabili tra loro (`2.115` – `8.395`). Le **Barre Orizzontali Impilate in valore assoluto** mostrano sia **quale packaging genera più richiami in assoluto** (`Plastica / Busta` in testa) sia il **profilo di rischio specifico di ciascun materiale**.
* **💡 Cosa esprime il grafico (Numeri Reali — escluso `Altro` e `Altro / Non specificato`):**
  * **`Plastica / Busta`** (`8.395` casi con causa specifica): è l'imballaggio con il volume più alto di crisi critiche — guida per **`Listeria` (`2.064`, `24,6%`)**, **`Allergeni non dichiarati` (`1.951`, `23,2%`)**, **`Salmonella` (`1.399`, `16,7%`)**, **`Corpi estranei` (`879`, `10,5%` — lembi di film plastico tranciati)** ed **`E.Coli` (`244`)**, oltre a `adulterazioni farmaci` (`1.858`, `22,1%`).
  * **`Vetro / Bottiglia / Barattolo`** (`4.800` casi con causa specifica): è dominato per il **`74,4%` da `adulterazioni farmaci` (`3.569` casi — fiale, flaconi e sciroppi)**, seguito da **`Allergeni non dichiarati` (`502`, `10,5%` — salse in barattolo)** e **`Corpi estranei` (`463`, `9,6%` — schegge di vetro!)**.
  * **`Cartone / Scatola`** (`2.355` casi con causa specifica): mix trasversale tra **`adulterazioni farmaci` (`812`, `34,5%`)**, **`Listeria` (`510`, `21,7%`)**, **`Allergeni non dichiarati` (`444`, `18,9%` — prodotti da forno)** e `Salmonella` (`327`).
  * **`Lattina / Metallo`** (`2.115` casi con causa specifica): alta incidenza relativa di **`Corpi estranei` (`450`, `21,3%` — trucioli/frammenti metallici di aggraffatura)** insieme ad `adulterazioni farmaci` (`710`, `33,6%`) e `Allergeni` (`445`, `21,0%`).
* **🛠️ Come costruirlo su Tableau:**
  1. Trascina **`Tipo Packaging`** su **Filtri** e togli la spunta a **`Altro / Non specificato`**.
  2. Trascina **`Categoria Ragione di Richiamo`** su **Filtri** e togli la spunta a **`Altro`**.
  3. Trascina **`Tipo Packaging`** su **Righe** e **`ID Prodotto`** (Conteggio `CNT`) su **Colonne**, poi ordina in modo decrescente.
  4. Nel menu **Indicatori (*Marks*)**, scegli **Barra** e trascina **`Categoria Ragione di Richiamo`** su **Colore (*Color*)**.

---

## 5. Checklist Finale di Assemblaggio e Interattività in Tableau

1. **Coerenza Cromatica Unificata tra tutte le Dashboard:**
   * `Classe Prodotto`: **Rosso** = `Classe I` (mortale), **Arancione/Ambra** = `Classe II` (reversibile), **Blu/Grigio chiaro** = `Classe III` (lieve).
   * `Categoria Ragione di Richiamo`: mantieni gli stessi 6 colori nel Foglio 4, Foglio 6, Foglio 9 e Foglio 10 così l'occhio associa immediatamente `Listeria` = Viola/Rosso scuro, `Allergeni` = Blu, `adulterazioni farmaci` = Arancione, `Corpi estranei` = Grigio/Marrone, `Salmonella` = Verde/Teal, `E.Coli` = Giallo ocra.
2. **Dimensione Dashboard = `Automatico`:** Nel pannello sinistro della Dashboard imposta *Dimensioni $\rightarrow$ Automatico* per sfruttare tutta la larghezza dello schermo.
3. **Attiva l'Imbuto (*Usa come filtro*) su ogni Foglio chiave:** Clicca sulla Mappa (Foglio 1), sui Settori (Foglio 3), sulle Barre Cause (Foglio 4), sulle Bolle Allergeni (Foglio 5) e sulla Torta Stato (Foglio 7) e premi l'icona **Imbuto** in alto a destra nella cornice. Esempio: cliccando su **`In corso`** nel Foglio 7 vedrai istantaneamente solo i `18.555` richiami attivi nei grafici di Portata, Conservazione e Packaging!
4. **Propaga i Filtri in alto:** Clicca sulla freccetta di ogni filtro globale in alto nella dashboard $\rightarrow$ **Applica ai fogli di lavoro $\rightarrow$ Fogli di lavoro selezionati** (o *Tutti quelli che utilizzano questa origine dati* se vuoi filtrare coerentemente tutto il workbook).
5. **Verifica del Tooltip:** Inserisci sempre nei tooltip almeno `ID Evento` (`CNTD`), `ID Prodotto` (`CNT`) e `Città Notificante (IT)` così passando il mouse su qualsiasi barra, bolla o stato si leggono i dettagli reali senza affollare i grafici.
