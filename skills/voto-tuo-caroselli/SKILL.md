---
name: voto-tuo-caroselli
description: Crea caroselli Instagram per la campagna "Il voto è tuo" (@voto.tuo, Ora!) a partire dal copy in un file di testo. Genera l'anteprima PNG 1080x1350 nello schema grafico standard della campagna (copertina con immagine AI, titoletti gialli, foto ritagliate in basso a destra), controlla da sola che i testi non si sovrappongano, e (opzionale) costruisce il carosello in Canva. Usala quando si chiede di fare, rifare o aggiornare un carosello, una serie di slide o un post social per Ora! / voto.tuo.
---

# Caroselli "Il voto è tuo"

Pipeline: **copy (.txt) → JSON per slide → copertine AI → foto nelle slide → anteprima PNG → controllo → (Canva)**.
Gli script sono in `scripts/` (Python). Si lavora in una **cartella di lavoro** dell'utente (non dentro la skill): gli script usano la cartella corrente, oppure `VT_WORKDIR`.
Requisiti: Python 3 con `playwright` e `pillow` (`pip install playwright pillow && playwright install chromium`) e il connettore **Canva** attivo (serve per immagini AI, ritagli e montaggio).

## Primo uso (una volta per persona)
1. Cartella di lavoro vuota con `content/Caroselli.txt` (formato sotto).
2. `config.default.json` contiene gli id Canva di chi ha creato la skill. Nel proprio account servono:
   - `template_design_id`: il design "VT Carosello 01" (modello del montaggio Canva), condiviso dal team o copiato con `copy-design`;
   - `logo_asset_id`: `assets/logo.png` caricato su Canva (`create-upload-url` + POST dei byte);
   - `scratch_design_id`: un design di prova qualsiasi (una copia di "VT ultime 2 slides" va bene). Serve solo per **esportare a piena risoluzione** le immagini generate/ritagliate in Canva (vedi sotto). Mettere gli id in `<cartella di lavoro>/config.json`.
3. Le 2 slide fisse finali (proposte + "Firma ora") sono in `assets/final_proposte.png` e `final_cta.png`: se cambiano le proposte, riesportarle da Canva.

## Formato del copy
```
Carosello 3
Slide 1, copertina
Titolo riga 1.
Titolo riga 2.
Slide 2, Articolo 48
# Articolo 48
"Le leggi per l'elezione delle Camere si applicano ..."
# Che vuol dire
Chi governa non può cambiare le regole e usarle subito per sé.
Slide 8
Rendiamo stabili le regole come primo passo: ...
Le nostre proposte di modifica della Costituzione →
```
- **Titoletti**: i marcatori `# Titolo` nel copy vengono usati così. Se mancano: titoletto 1 = intestazione "Slide N, titolo"; titoletto 2 = da `content/titles.json` (`{"05/04": [null, "Che vuol dire"]}`) oppure **lo scegli tu**: proponi per ogni slide un titolo breve e pertinente ("Il risultato", "Cosa chiede l'OSCE", "Per te vuol dire"…), scrivilo in `titles.json` e mostralo all'utente.
- Prima frase → blocco 1; il resto → blocco 2. Una frase sola con due periodi viene divisa. "Per te vuol dire che…" diventa titoletto + frase.
- Le righe "Incolla ... l'immagine" vengono ignorate; la slide con "Rendiamo stabili le regole" diventa la chiusura.

## Schema grafico standard (feedback del responsabile social, 26/11) — non cambiarlo
Più standardizzazione, meno fantasia.
- **Slide di contenuto**: sempre **titoletto giallo storto + frase breve + titoletto giallo storto + frase** (la seconda più grande), font **Anton**, titoletti non appiccicati al logo, **una slide su tre su sfondo giallo** (titoletti bianchi). Foto in basso a destra, la sinistra resta libera.
- **Copertina**: immagine a tutto schermo e **3 righe di titolo attaccate e sovrapposte a strati**: bianca dritta (sotto) / gialla con testo nero, leggermente obliqua (-1°, sopra la prima) / bianca dritta (sopra la gialla). Padding verticale abbondante: i bordi non devono toccare le scritte delle righe vicine. Righe da `content/titles.json` (`"NN/01": [r1, r2, r3]`); se mancano, prime 3 righe del copy (proponile e mostrale). Senza immagine: sfondo grigio scuro `#3b3b3b`.
- **Chiusura**: sfondo giallo, titolo, eventuale frase, bottone nero in basso. Le 2 slide fisse finali si aggiungono da sole.
- Il vecchio mix di layout (box, strisce, liste, grafici) esiste solo con `VT_LEGACY=1`: non è più lo standard.

## 1. Copertine con immagine AI (Canva `generate-image`)
Ogni copertina ha un'immagine generata, pertinente e **eye-catching**, salvata come `photos/NN/01.jpg` (1080×1350). Le scritte (3 righe, in basso: `bottom:150px`) non devono coprire l'elemento forte.
**Regole del prompt** (formato 4:5, `aspectRatio: PORTRAIT_4_5`):
- **Un solo soggetto**, **nessun elemento ripetuto** (es. una sola scheda, non una scheda sulla bilancia e un'altra nell'urna).
- Resto **in bianco e nero o toni tenui** + **UN elemento a colore a contrasto** (giallo `#FFD95A`, rosso…) **oppure un elemento psicologicamente saliente** (un volto, un bavaglio, manette, denaro…).
- Stile: collage editoriale a carta strappata, texture a mezzatinta, alto contrasto.
- **Nessun testo, lettera, numero o logo** nell'immagine; nessun volto di persone reali.
- Composizione: **quinto superiore vuoto e scuro** (c'è il logo), soggetto tra il 20% e il 68% dell'altezza, **terzo inferiore scuro e calmo** (titoli).
**Procedura** (le miniature restituite da Canva non bastano, serve il file a piena risoluzione):
1. `generate-image` (più caroselli in parallelo), poi `get-generate-image-job` finché SUCCESS → `media id`.
2. Nel design di prova (`scratch_design_id`): `read-design` con `open_transaction`, `edit-design` `add_page` 1080×1350 (una per copertina), rileggi gli id pagina, `insert_fill` dell'asset a 1080×1345, `commit`.
3. `export-design` tipo `jpg` (qualità 92, 1080×1350) delle pagine nuove → scarica gli URL con `curl` in `photos/NN/01.jpg`.
4. Mostra all'utente il contact sheet delle copertine prima di rifare le altre.

## 2. Foto dentro le slide (linee guida)
Le foto **non vanno in tutte le slide, non sono obbligatorie**. Mettere una foto solo se: c'è spazio abbastanza sotto il testo (angolo in basso a destra) **e** l'immagine è bella, storica o di alta qualità, con **soggetto inequivocabile** e **attinenza chiara** con la slide. Nel dubbio, niente foto (es. concetti astratti, economia, procedure). Dire sempre all'utente quali slide hanno la foto e perché le altre no.
- **Senza sfondo** (ritaglio con Canva `remove-background`), oppure disegni/stampe storiche in bianco e nero resi trasparenti (inchiostro nero, bianco → trasparente: es. la vignetta "Gerry-mander" del 1812). Mai foto rettangolari con sfondo a tutta larghezza.
- **Spalle intere**: i ritratti ufficiali stretti hanno le spalle tagliate ai lati e dopo il ritaglio sembrano mutilati → scartarli. Preferire foto a mezzo busto con le spalle visibili (persona al podio, alla scrivania, col leggio come base). **Mai sfumare i bordi** per mascherare un taglio.
- Ritratti d'epoca stretti (spalle tagliate dall'inquadratura): dopo il ritaglio troncare l'immagine all'altezza in cui la sagoma tocca il bordo sinistro/destro, così non resta nessun taglio verticale; il bordo inferiore coincide con il bordo della slide (si ottiene una testa con l'attacco delle spalle).
- **Fonti**: Wikimedia Commons (`photos.py search` / `sheet` / `pick`), solo licenze libere; meglio pubblico dominio o CC0. **CC BY / CC BY-SA vanno citate nella didascalia** (`photos/credits.json`). Niente persone inventate dall'AI nelle slide: volti reali solo da foto vere e pertinenti alla persona citata.
- **Procedura**: cerca candidati → guarda il contact sheet → scegli → `upload-asset-from-url` (URL Wikimedia pubblico, senza query string) → `remove-background` → pagina di prova nel design `scratch_design_id` con le **stesse proporzioni** dell'immagine → `insert_fill` → `commit` → `export-design` **png** con `transparent_background: true` → scarica in `photos/NN/SS.png` → ritaglia i bordi trasparenti (bbox dell'alpha) → rigenera.
- Lo slot è in basso a destra (600×460, `background-size: contain`, allineato in basso a destra). Il testo si restringe da solo per non toccare la foto.

## 3. Anteprima e controllo (sempre, prima di consegnare)
`python <skill>/scripts/generate.py [N ...]` → `output/carosello-NN/*.png` (1080×1350) e `output/anteprima.html` (tutte le slide in galleria). I JSON in `content/carosello-NN.json` si possono correggere a mano; `--reparse` li rigenera dal txt (sovrascrive).
**Double check obbligatorio dei testi** (la chiusura con testo lungo finiva sotto il bottone):
1. Il generatore ridimensiona da solo i testi (titoletti, chiusura, righe di copertina) e poi fa un **controllo automatico**: segnala testo fuori margine, sul logo, sulla foto, sotto il bottone. In fondo stampa `ATTENZIONE: …` con carosello/slide, oppure "nessuna sovrapposizione"; il rapporto è anche in `output/qa-report.txt`.
2. Se ci sono avvisi: accorcia il testo (d'accordo con l'utente) o aggiusta lo schema, poi rigenera finché non ce ne sono.
3. Anche senza avvisi, **guarda a occhio le slide** (anteprima o contact sheet): le chiusure con frase extra, le slide con foto, le copertine con titoli lunghi. Una riga mancante o tagliata il controllo automatico non la vede.
4. Controlla che le foto abbiano le spalle intere e la copertina non abbia elementi ripetuti.
Riporta all'utente cosa hai verificato e cosa no.

## 4. Montaggio in Canva (editabile, schema standard) — prima versione, validata sul carosello 1
I font di marca (Anton per la copertina, il font dei caroselli pubblicati per i titoletti) **non si possono scegliere via tool**: si ottengono solo **riusando le pagine del carosello originale pubblicato** ("VT copertina fuorisede", `DAHbhHZ9Z4I`, 12 pagine) come modelli e sostituendo i testi (`replace_text` ne mantiene il font). Per questo in Canva i titoletti e le frasi escono nel font originale di Ora!, non in Anton come nell'anteprima PNG (la copertina sì è in Anton).
Pagine-modello di `DAHbhHZ9Z4I`: **1** copertina (foto + logo + 3 righe: striscia bianca, striscia gialla obliqua in gruppo, riga bianca) · **3** contenuto con 2 titoletti evidenziati in giallo + 2 frasi + foto in basso a destra · (**7** variante su sfondo giallo con titoletto bianco, 1 solo titoletto).
Procedura per un carosello:
1. `merge-designs` `create_new_design` con UNA operazione `insert_pages` dal design `DAHbhHZ9Z4I`, `page_numbers` = `[1, 3, 3, …, 1]` (copertina, una pagina 3 per slide di contenuto, un'ultima pagina 1 per la chiusura); poi `modify_existing_design` per accodare le 2 slide fisse (pagine [2,1] del design di prova con "proposte" e "Firma ora"). Sposta il design nella cartella `folder_id`.
2. `read-design` con `open_transaction` sulle pagine create → id delle pagine e degli elementi.
3. **Copertina (pagina 1)**: `update_fill` dello sfondo con l'asset dell'immagine AI + `crop_media` (0,0,1080,1345); elimina l'ultimo testo ("Condividi…"); `replace_text` sulle 3 righe (la gialla è dentro un gruppo: locator `PAGINA-GRUPPO-TESTO`); sposta in basso le righe (`position_element`: striscia bianca top ≈866, testo r1 ≈877, gruppo ≈703, riga 3 ≈1112 con `resize_element` larghezza 940) così non coprono il soggetto.
4. **Contenuto (pagina 3)**: elimina la foto di esempio (se la slide non ha foto); `replace_text` sui 2 titoletti e le 2 frasi; `format_text` (corpo 66 px, titoletti 61 px, si riduce se il testo è lungo; `text_align: start` sulle frasi); posiziona: titoletto 1 top 350, frase 1 top ≈445, titoletto 2 sotto la frase 1 (+36 px), frase 2 sotto il titoletto 2. Il titoletto evidenziato ha il giallo **solo dietro il testo**: dai al box larghezza = testo+140 e `left` = (116 + larghezza testo/2) − larghezza box/2 per allinearlo a sinistra. Larghezze stimate con Arial Bold × 0,975 (titoletti) e × 0,965 (frasi). Le righe si contano con larghezza 835 px.
5. **Sfondo giallo** (1 slide su 3): sulla pagina 3 inserisci un rettangolo giallo `#FFD95A` a tutta pagina e due rettangoli bianchi (ruotati −2°) dietro i titoletti, poi `layer_element` `back` nell'ordine bianco2, bianco1, giallo (chiamata separata, servono i locator restituiti). I titoletti restano evidenziati in giallo con una cornice bianca.
6. **Chiusura (pagina 1 riusata)**: elimina sfondo, strisce, gruppo e gli altri testi; il testo grande diventa il titolo (86 px, maiuscolo, a sinistra); rettangolo giallo a tutta pagina e rettangolo nero arrotondato (bottone) con un `add_text` bianco 44 px (questo è in Arial).
7. `commit`. Controlla sempre la miniatura restituita da ogni chiamata (testo che esce dal box, sovrapposizioni).
Limiti noti: foto in basso a destra nelle slide di contenuto (il ritaglio senza sfondo, `insert_fill` con l'asset PNG trasparente) non ancora provate in Canva; la variante gialla ha 2 titoletti con cornice bianca invece che bianchi; costo ≈ 1 chiamata per slide + 2-3 di preparazione.

## Cose da non fare
- Non importare PPTX/PDF generati in locale in Canva (serve un URL pubblico: non si carica nulla su siti di terzi).
- Non pubblicare su Instagram da qui: i PNG/design si caricano a mano.
- Non modificare i design originali di Ora!: lavora su copie o nuovi design. Non usare come "scratch" un design che contiene lavoro vero: leggi sempre il contenuto prima.
- Non consegnare senza il double check dei testi (sezione 3).
