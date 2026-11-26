# voto-tuo (plugin Claude Code)

Skill per i colleghi di Ora!: genera i caroselli Instagram "Il voto è tuo" dal copy: schema grafico standard, copertine con immagine AI (Canva), foto ritagliate nelle slide (Wikimedia, solo licenze libere), controllo automatico che i testi non si sovrappongano e anteprima PNG 1080x1350. Il montaggio in Canva è ancora da aggiornare allo schema standard.

## Installazione
Il modo più semplice: copia la cartella `skills/voto-tuo-caroselli/` in `~/.claude/skills/` (su Windows `C:\Users\<nome>\.claude\skills\`) e riavvia Claude Code.
La cartella intera è anche strutturata come plugin (`.claude-plugin/plugin.json`).

## Requisiti
- Connettore Canva attivo in Claude.
- `pip install playwright pillow` e `playwright install chromium`.
- Accesso (anche in sola copia) al design Canva "VT Carosello 01", usato come modello: vedi "Primo uso" in `skills/voto-tuo-caroselli/SKILL.md`.

## Uso
Apri una cartella vuota con `content/Caroselli.txt` e chiedi: "fai il carosello 2 di Caroselli.txt". La skill si attiva da sola.
