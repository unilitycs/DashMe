# Key Influencers (Dashboard 3 Power BI): da dove viene il 2,53x

Nota del 7 dicembre 2026. Il visual assegna lo stesso moltiplicatore, 2,53x, a cinque fattori: Rame, Metilmercurio, Zinco, Svizzera e Lettonia.

## Cosa è documentato

La [pagina Microsoft sul visual Key Influencers](https://learn.microsoft.com/en-us/power-bi/visuals/power-bi-visualization-influencers) (consultata il 7 dicembre 2026) dice:

> The visual runs the analysis on a sample of 10,000 data points.

Non dice come vengono estratte le 10.000 righe. Descrive il moltiplicatore come rapporto tra la quota del gruppo e la media di tutti gli altri valori, e cita anche una regressione logistica senza spiegare come le due cose si combinino.

## Cosa si osserva

- 2,53 è uguale a 100 / 39,54, cioè corrisponde a un gruppo con il 100% di positivi (39,54% è la "Media (esclusi selezionati)" mostrata con Rame selezionato).
- Sul dataset completo nessuno dei cinque gruppi arriva al 100%. Anche le barre accanto ai moltiplicatori restano sotto (nello screenshot: Rame circa 98%, Zinco 94%, Metilmercurio 82%).

| Gruppo | Test | Quota archivio | Positivi | Rapporto con 39,54% | Valore nel visual | Righe attese su 10.000 |
|---|---:|---:|---:|---:|---:|---:|
| Rame | 1.538 | 0,063% | 97,9% | 2,48x | 2,53x | 6 |
| Zinco | 1.538 | 0,063% | 94,1% | 2,38x | 2,53x | 6 |
| Svizzera | 1.831 | 0,076% | 86,4% | 2,19x | 2,53x | 8 |
| Metilmercurio | 2.054 | 0,085% | 81,9% | 2,07x | 2,53x | 8 |
| Lettonia | 2.544 | 0,105% | 66,0% | 1,67x | 2,53x | 10 |
| Finlandia | 42.344 | 1,747% | 85,3% | 2,16x | 2,22x | 175 |

I rapporti usano per tutti la stessa base (39,54%). Il visual esclude dalla media il valore selezionato, quindi per gli altri gruppi la base può differire leggermente. Le righe attese presuppongono un campione proporzionale.

## Cosa è solo una deduzione

Che il 2,53x dipenda dal campione. Un gruppo con 6-10 righe può risultare tutto positivo anche se nell'archivio non lo è, mentre la Finlandia, con molte più righe, resta vicina al suo valore reale.

La spiegazione non è dimostrata:

- il campione non è ispezionabile;
- con un'estrazione casuale semplice, 10 righe lettoni tutte positive avrebbero una probabilità di circa il 2% (0,66^10). L'estrazione potrebbe quindi essere diversa, oppure nel calcolo c'è altro.

## Una prova indiretta (non eseguita)

Il campione in sé resta non ispezionabile. Si può però evitare che il visual debba campionare: filtrare il visual su un sottoinsieme sotto le 10.000 righe (per esempio Lettonia, Svizzera e pochi altri Paesi piccoli). Se i moltiplicatori tornano coerenti con le barre, l'ipotesi del campione si rafforza.

## Come rifare i conti

Dati: `data/raw/Contamination_european_food.csv`. "Positivo" significa `ResultValue > 0`; il denominatore include tutte le righe del gruppo.

Dalla cartella principale del progetto, con DuckDB:

```sql
WITH c AS (
  SELECT CountryName AS paese, ContaminantName AS analita, TRY_CAST(ResultValue AS DOUBLE) AS v
  FROM read_csv('data/raw/Contamination_european_food.csv', header=true, all_varchar=true)
),
tot AS (SELECT count(*) AS n FROM c),
g AS (
  SELECT 'Rame' AS gruppo, v FROM c WHERE analita ILIKE 'copper%' UNION ALL
  SELECT 'Zinco', v FROM c WHERE analita ILIKE 'zinc%' UNION ALL
  SELECT 'Metilmercurio', v FROM c WHERE analita ILIKE '%methyl%mercury%' UNION ALL
  SELECT 'Svizzera', v FROM c WHERE paese = 'Switzerland' UNION ALL
  SELECT 'Lettonia', v FROM c WHERE paese = 'Latvia' UNION ALL
  SELECT 'Finlandia', v FROM c WHERE paese = 'Finland'
)
SELECT gruppo,
       count(*) AS test,
       round(100.0 * count(*) / max(n), 3) AS quota_archivio_pct,
       round(100.0 * count(*) FILTER (v > 0) / count(*), 1) AS positivi_pct,
       round(100.0 * count(*) FILTER (v > 0) / count(*) / 39.54, 2) AS rapporto,
       round(10000.0 * count(*) / max(n), 0) AS righe_attese
FROM g, tot
GROUP BY gruppo
ORDER BY test;
```
