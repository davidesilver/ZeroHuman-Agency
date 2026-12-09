---
type: handoff
date: 2026-10-13
status: in_progress
seq: 1
prev: /Users/claw/Progetti/Personal Assistant/docs/handoff/2026-10-12-social-engine.md
---

# Handoff: Social skills per ZeroHuman

## Obiettivo

Riprendere il lavoro social di ZeroHuman dalla sezione “Dove vogliamo andare” del handoff del 12 ottobre e integrare indicazioni curate per LinkedIn e Instagram. L'utente ha approvato skill locali/versionate nei prompt Writer/Adapter; Creative Production va usata per visual solo quando c'è un brief concreto.

## A che punto siamo

Integrazione locale completata nei prompt e nella documentazione. Controlli statici riferiti dalla sessione: `python3 -m py_compile` sui Python modificati, Ruff sui file toccati e `git diff --check` passati. Nessuna suite di test eseguita. Nessuna migration remota applicata, nessun OAuth/account social configurato e nessun contenuto pubblicato.

Il tentativo di recuperare l'output dell'ultimo controllo Supabase è stato troncato dalla soglia di contesto: stato di CLI, link al progetto e migration pendenti da verificare nuovamente.

Repo: `/Users/claw/Progetti/ZeroHuman-Agency`, branch `main`, HEAD `06b5c63bf3ffa78f2e3f0933fe48b04cfdcb3bbb`. `git status --short` mostra modifiche già presenti sia precedenti sia della sessione corrente; non ripristinarle né committarle. La lista completa è consultabile con `git status --short`.

Upstream letti in copie sotto `work/`:
- Instagram: `Jakeschincariol/instagram-agent-skill`, HEAD `d03c56bb598be770c60b201f94237e5d1a4268a6`.
- LinkedIn: repository fratello, HEAD `add2c23882fe79180737d242ff80a5da205eda6a`.
Entrambi indicati MIT. La posizione esatta delle copie `work/` va verificata nella nuova sessione.

## Provato e NON ha funzionato

- `codex review --uncommitted` ha segnalato un P2 nel lavoro già pendente su `postiz_publisher.py`: il mapping supporta LinkedIn/Instagram/Twitter ma altri canali configurati potrebbero regredire. Non è stato modificato perché estraneo all'integrazione social approvata; rivalutare separatamente se rientra nel perimetro.
- Lo stesso comando di review ha tentato `pytest`, ma il binario non era disponibile nel PATH (`command not found`). Non considerare ciò un esito di test.
- L'ultimo comando di ricognizione Supabase ha prodotto output non recuperabile dopo il troncamento del contesto. Non dedurre da questo che la CLI sia installata, che il progetto sia linkato o che ci sia una sola migration pendente.

## Problemi incontrati e come risolti

- Le istruzioni Instagram upstream e le superfici ufficiali non chiariscono in modo uniforme i limiti hashtag. L'integrazione usa un limite conservativo di massimo 5 hashtag per feed/Reel e vieta di aggirarlo con un primo commento; verificare i requisiti correnti di Postiz prima di pubblicare.
- Le skill di origine contengono automazioni d'interazione. L'integrazione ne esclude DM, commenti, inbox, scraping e pubblicazione automatica.

## Decisioni prese

- Istruzioni social selezionate, concise e versionate nel repo; caricate dinamicamente per LinkedIn/Instagram e aggiunte dopo identità/skill dal database.
- Creative Production resta un passaggio manuale lato host, per visual su brief concreto; conservare diritti e provenienza degli asset.
- Il copy non forza CTA, aneddoti personali o hashtag inventati; i punteggi euristici non garantiscono autenticità o qualità.
- L'utente ha autorizzato a riprendere il primo passo del handoff 12 ottobre (migration e verifica health DB), ma si deve ispezionare l'intero insieme di migration pendenti prima di `db push`, perché il comando può applicarne più di una.

## File toccati

Modifiche di questa integrazione:
- `python/src/content_engine/prompts/skills/social_platform_creation.md` — linee guida condivise e per LinkedIn/Instagram.
- `python/src/content_engine/agents/platform_skill.py` — caricamento dei prompt di piattaforma.
- `python/src/content_engine/agents/writer.py`, `python/src/content_engine/agents/adapter.py` — composizione prompt e rimozione di regole generiche/obsolete.
- `python/scripts/seed_agent_system.py` — testo di default aggiornato per le nuove configurazioni (non aggiorna le righe DB già esistenti).
- `docs/SOCIAL_SKILL_INTEGRATION.md`, `docs/AGENTS.md` — provenienza, vincoli e convenzioni.

Nel working tree sono presenti anche cambiamenti precedenti dell'utente/sessione: auth/setup, Postiz, scheduler, schema, servizi locali, test Postiz e `.gitignore`. Non attribuirli alla modifica appena approvata; controllare lo status e i diff prima di intervenire.

## Dove vogliamo andare

1. Leggi `/Users/claw/Progetti/Personal Assistant/docs/handoff/2026-10-12-social-engine.md` e questa nota, quindi continua dal suo passo di applicazione migration.
2. Consulta la skill Supabase, la CLI e la documentazione ufficiale corrente. Rileva senza esporre segreti se CLI è disponibile e se il progetto giusto è linkato; elenca tutte le migration locali e lo stato remoto. Non eseguire `db push` finché è chiaro che cosa verrà applicato. L'autorizzazione utente già data copre il push delle migration previste dal handoff solo dopo tale verifica.
3. Se è applicabile in sicurezza, applica migration e verifica `/health/db` con lo script locale o il probe documentato. Altrimenti annota la condizione concreta che manca e lascia intatti i dati remoti.
4. Non configurare OAuth/account né pubblicare: mancano scelta account e credenziali/consenso specifici.
5. Riesamina la P2 preesistente su `postiz_publisher.py` solo se la correzione è richiesta dal percorso necessario; altrimenti segnalala separatamente.

## Da sapere prima di toccare qualcosa

- Prima di qualunque comando di scrittura Supabase, ricontrollare `git status --short`, `supabase/migrations/`, `supabase status`/`migration list` secondo CLI disponibile e progetto linkato. Non stampare valori di `.env` o token.
- `POSTIZ_MODE` risulta disabilitato nel handoff precedente; non abilitare invii live.
- La skill Supabase richiede verifica su documentazione ufficiale aggiornata e uso della CLI con `--help` prima dei comandi.
- Nessun commit o push Git è stato richiesto.

## Skill suggerite

- `handoff` — già usata per questa nota.
- `supabase:supabase` — migration e verifica DB.
- `creative-production:intake` / `creative-production:produce` — solo se si riceve un brief visual concreto.
- Skill LinkedIn/Instagram upstream documentate in `docs/SOCIAL_SKILL_INTEGRATION.md`.
