# portfolio-authentication-backend

[![CI](https://github.com/kaepsis/portfolio-authentication-backend/actions/workflows/ci.yml/badge.svg)](https://github.com/kaepsis/portfolio-authentication-backend/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2-D71F00?logo=sqlalchemy&logoColor=white)
![MariaDB](https://img.shields.io/badge/MariaDB-11-003545?logo=mariadb&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![JWT](https://img.shields.io/badge/JWT-HS256-000000?logo=jsonwebtokens&logoColor=white)
![pytest](https://img.shields.io/badge/tested%20with-pytest-0A9EDC?logo=pytest&logoColor=white)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)

API di autenticazione utenti realizzata con **FastAPI**, **SQLAlchemy 2**, **Alembic** e **MariaDB**, eseguita in Docker: registrazione con verifica dell'email, login con JWT, ruoli, logout con revoca dei token, rate limiting del login e invalidazione delle sessioni dopo il cambio password.

**🚀 Demo live: <https://auth.demo.kaepsis.dev>** · documentazione interattiva su [/docs](https://auth.demo.kaepsis.dev/docs). Ogni push su `master` viene pubblicato in automatico, dopo che lint e test della CI sono passati.

**Indice:** [Funzionalità](#funzionalità) · [Dettagli](#dettagli) · [API](#api) · [Avvio](#avvio) · [Struttura](#struttura-del-progetto) · [Tecnologie](#tecnologie) · [Come è stato realizzato](#come-è-stato-realizzato)

## Funzionalità

| Funzionalità | Stato | Note |
|---|---|---|
| Registrazione utenti | ✅ Fatto | `POST /users` — validazione del formato email e della lunghezza password (8–128), email duplicata → `409` |
| Login | ✅ Fatto | `POST /auth/login` (flusso OAuth2 password) restituisce un access token JWT |
| Autenticazione JWT | ✅ Fatto | Tutti gli endpoint tranne registrazione, login, verifica email e health check richiedono un token valido |
| Autorizzazione per ruoli | ✅ Fatto | Regole solo-admin e solo-sé-stessi, protezione dell'ultimo admin |
| Logout | ✅ Fatto | `POST /auth/logout` revoca il token corrente (blocklist tramite `jti`); `POST /auth/logout-all` revoca tutti i token dell'utente |
| Creazione del primo admin | ✅ Fatto | Script da riga di comando, password chiesta senza mostrarla e mai scritta nel codice |
| Test automatici | ✅ Fatto | pytest + `TestClient` su database SQLite temporaneo |
| CI | ✅ Fatto | GitHub Actions: ruff e pytest a ogni push su `master` e a ogni pull request |
| Rate limiting | ✅ Fatto | Login bloccato con `429` dopo 5 tentativi falliti in 15 minuti, per coppia email + IP |
| Verifica email | ✅ Fatto | Alla registrazione viene inviato un link di verifica valido 24 ore; senza verifica il login risponde `403` |

## Dettagli

### 🔐 Password e login

- **Registrazione** — password salvate con hash **Argon2id** (salt casuale per ogni password); l'hash non viene mai restituito dall'API.
- **Verifica email** — dopo la registrazione `POST /users` invia un'email con un link a `GET /auth/verify-email?token=...`. Il token è un JWT firmato con scadenza di 24 ore; aprendo il link l'utente viene segnato come verificato (colonna `is_verified`). Un link non valido, scaduto o riferito a un utente inesistente viene rifiutato con `400`. Gli admin creati da riga di comando nascono già verificati, e la migrazione che ha aggiunto la colonna ha segnato come verificati gli utenti già esistenti.
- **Login** — stesso messaggio di errore per email sbagliata *e* password sbagliata, più una verifica su un hash fittizio, così il tempo di risposta non rivela quali email sono registrate. Un utente con credenziali corrette ma email non verificata riceve `403`.
- **Rate limiting sul login** — ogni login fallito viene salvato nella tabella `login_attempts` con email (normalizzata in minuscolo) e IP. Dopo 5 fallimenti in 15 minuti per la stessa coppia email + IP, il login risponde `429 Too Many Requests` con header `Retry-After: 900`, anche se la password è giusta. Il controllo avviene prima della verifica della password, così un client bloccato non fa calcolare Argon2 al server. Un login riuscito azzera il contatore; i tentativi più vecchi della finestra vengono eliminati al login.
- **Cambio password** — ogni utente può cambiare solo la propria password e deve inviare quella attuale (`current_password`); una password errata, o un tentativo su un altro account (anche da admin), viene rifiutato con `403`.

### 🎟️ Token e sessioni

- **JWT** — token HS256 firmati con `JWT_SECRET`, scadenza di 30 minuti, `iat`/`exp` in UTC, `jti` univoco. Il token contiene solo l'id dell'utente e la sua `token_version` (claim `tv`): ruolo ed esistenza vengono letti dal database a ogni richiesta, quindi un utente declassato o eliminato perde l'accesso immediatamente.
- **Tipi di token** — access token e token di verifica sono firmati con la stessa chiave ma hanno un claim `typ` diverso (`access` / `verify`): un token di verifica non può essere usato per autenticarsi, e un access token non può verificare un'email.
- **Logout** — ogni token ha un `jti` casuale; `POST /auth/logout` lo salva nella tabella `revoked_tokens` fino alla scadenza del token stesso, e ogni richiesta autenticata rifiuta gli id revocati. Le voci scadute della blocklist vengono eliminate al login. Il logout chiude solo la sessione da cui viene chiamato.
- **Invalidazione dei token dopo il cambio password** — ogni utente ha un contatore `token_version`, copiato nel claim `tv` del JWT al login. Il cambio password incrementa il contatore nella stessa transazione, e ogni richiesta autenticata rifiuta i token con un `tv` diverso da quello nel database: tutti i token emessi prima del cambio, su qualsiasi dispositivo, smettono di funzionare subito.
- **Logout ovunque** — `POST /auth/logout-all` incrementa la `token_version` dell'utente (lo stesso meccanismo del cambio password), così tutti i suoi token, su qualsiasi dispositivo, smettono di funzionare subito.

### 👥 Ruoli e autorizzazione

- **Ruoli** — `ADMIN` / `DEFAULT`, validati tramite enum. `401` senza un token valido, `403` se il ruolo non basta.
- **Regole di autorizzazione** — elencare, leggere ed eliminare utenti e cambiare i ruoli è riservato agli admin; ogni utente può modificare solo il proprio profilo (display name) e la propria password, admin compresi.
- **Protezione dell'ultimo admin** — declassare o eliminare l'unico admin rimasto viene rifiutato con `409 Conflict`. Il conteggio degli admin viene letto con `SELECT ... FOR UPDATE`, così due admin che si declassano a vicenda nello stesso momento vengono serializzati invece di superare entrambi il controllo.
- **Primo admin** — la registrazione via API non accetta mai un ruolo: il primo `ADMIN` si crea con uno script da riga di comando che usa direttamente il service, valida email e password con le stesse regole dell'API e chiede la password due volte senza mostrarla a schermo.
- **Endpoint separato per la password** — `PATCH /users/{id}/password` (solo sé stessi); `PATCH /users/{id}` modifica solo il display name.
- **Utente corrente** — `GET /users/me` restituisce il profilo dell'utente loggato.

### ✅ Qualità

- **Test** — pytest con `TestClient` di FastAPI; ogni test parte da un database SQLite nuovo, creato dai modelli SQLAlchemy. Coprono login errato, token non validi, scaduti o firmati con una chiave sbagliata, logout, registrazione con email non valida o password troppo corta, email duplicata, permessi admin, eliminazione di un utente da parte di un admin, protezione dell'ultimo admin, logout ovunque, rate limiting del login (blocco dopo 5 fallimenti e azzeramento dopo un login riuscito), cambio password (password attuale errata, e invalidazione dei vecchi token dopo un cambio riuscito), modifica del display name di altri utenti e verifica email (invio del link alla registrazione, login bloccato prima della verifica, link non valido, scaduto o di un utente inesistente, separazione tra access token e token di verifica). L'invio delle email è sostituito da un servizio finto che salva i messaggi in memoria, così i test non hanno bisogno di un server SMTP.
- **CI** — workflow GitHub Actions (`.github/workflows/ci.yml`): su una macchina pulita installa le dipendenze da `uv.lock` e lancia `ruff check`, `ruff format --check` e `pytest`. Non usa né Docker né MariaDB né il file `.env`: i test girano su SQLite con una chiave JWT finta.

## API

| Metodo | Endpoint | Accesso |
|---|---|---|
| `GET` | `/health` | pubblico |
| `POST` | `/auth/login` | pubblico (form data: `username` = email, `password`) |
| `POST` | `/auth/logout` | utente loggato |
| `POST` | `/auth/logout-all` | utente loggato |
| `GET` | `/auth/verify-email` | pubblico (query: `token`, il link arriva via email) |
| `POST` | `/users` | pubblico |
| `GET` | `/users` | admin |
| `GET` | `/users/me` | utente loggato |
| `GET` | `/users/{id}` | admin |
| `PATCH` | `/users/{id}` | solo sé stessi (display name) |
| `PATCH` | `/users/{id}/password` | solo sé stessi (body: `current_password`, `password`) |
| `PATCH` | `/users/{id}/role` | admin (non si può declassare l'ultimo admin) |
| `DELETE` | `/users/{id}` | admin (non si può eliminare l'ultimo admin) |

Documentazione interattiva: <https://auth.demo.kaepsis.dev/docs> per la demo, <http://127.0.0.1:8000/docs> in locale (usa il pulsante **Authorize** per fare login).

## Avvio

Requisiti: Docker Desktop.

1. Copia `.env.example` in `.env` nella root del progetto e compila i valori:

   ```env
   MARIADB_USER=...
   MARIADB_PASSWORD=...
   MARIADB_DATABASE=...
   JWT_SECRET=...   # es. python -c "import secrets; print(secrets.token_urlsafe(64))"
   ```

   `MARIADB_HOST` e `MARIADB_PORT` vengono impostati da `compose.yml` per il container dell'app.

2. Avvia lo stack — le migrazioni del database vengono applicate automaticamente all'avvio:

   ```bash
   docker compose up -d --build
   ```

3. Crea il primo admin (ti chiede email e password; la password non viene mostrata):

   ```bash
   docker exec -it -w /app pf-authentication uv run python -m app.cli.create_admin
   ```

L'API è in ascolto su `127.0.0.1:8000`, MariaDB su `127.0.0.1:3307`.

### Email

In sviluppo le email non vengono inviate davvero: lo stack include **Mailpit**, un server SMTP finto che le raccoglie e le mostra su <http://127.0.0.1:8025>. Lì trovi il link di verifica dopo ogni registrazione. L'app legge `SMTP_HOST`, `SMTP_PORT` (impostati da `compose.yml`) e `APP_BASE_URL` (l'indirizzo usato nei link, di default `http://127.0.0.1:8000`).

### Migrazioni del database

```bash
docker exec -w /app pf-authentication uv run alembic revision --autogenerate -m "descrizione"
docker exec -w /app pf-authentication uv run alembic upgrade head
```

### Test e lint

```bash
docker exec -w /app pf-authentication uv run pytest -v
docker exec -w /app pf-authentication uv run ruff check .
docker exec -w /app pf-authentication uv run ruff format .
```

I test usano un database SQLite temporaneo e non toccano MariaDB.

## Struttura del progetto

```text
app/
├── api/         # router FastAPI (auth, users) e dependency di autenticazione
├── auth/        # creazione e verifica dei JWT (accesso e verifica email)
├── cli/         # script da riga di comando (creazione del primo admin)
├── db/          # engine e sessioni SQLAlchemy, modelli e ruoli
├── services/    # logica applicativa: utenti, token revocati, tentativi di login e invio email
├── utils/       # hashing delle password, messaggi, eccezioni HTTP e filtro dei log
└── web/         # landing page servita su /
migrations/      # migrazioni Alembic
tests/           # test pytest e fixture
main.py          # crea l'app FastAPI e collega i service
```

## Tecnologie

Python 3.14 · FastAPI · SQLAlchemy 2 · Alembic · MariaDB 11 · Argon2 (argon2-cffi) · PyJWT · Mailpit · pytest · Ruff · uv · Docker Compose · GitHub Actions

## Come è stato realizzato

Ho scritto il codice dell'applicazione e la maggior parte dei test personalmente, come progetto di studio. Ho usato Claude (Anthropic) come tutor e revisore: mi ha spiegato i concetti (JWT, Argon2, revoca dei token, lock sulle righe del database), ha revisionato le mie modifiche trovando dei bug e ha scritto questo README e la configurazione della CI. Alcuni piccoli refactor e alcuni test sono stati scritti dall'AI su mia richiesta e poi revisionati da me.
