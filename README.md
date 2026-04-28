# sysaudit

> **University project** — Fondamenti e Amministrazione di Sistemi, University of Trento (2025/2026).
> A CLI tool to snapshot a Linux machine's state and detect configuration drift over time.
> The rest of this README is in Italian as it was written for the course instructor.

Tool da terminale per fare snapshot dello stato di una macchina Linux e confrontarli per rilevare cosa è cambiato (pacchetti, utenti, porte aperte, hash dei file di config, dischi).

L'idea è: prendi uno snapshot prima, uno dopo, e il diff ti dice cosa è driftato.

## Come funziona

`collect.sh` raccoglie i dati grezzi dal sistema (pacchetti installati, utenti, porte in ascolto, hash SHA256 dei file di config, utilizzo dischi) e li stampa su stdout in sezioni. `snapshot.py` legge quello stdout e salva tutto in un JSON in `snapshots/`. `diff.py` confronta due snapshot e stampa le differenze.

```bash
./scripts/collect.sh | python3 scripts/snapshot.py
python3 scripts/diff.py snapshots/2026-04-01T10-00-00.json snapshots/2026-04-08T10-00-00.json
```

## Eseguire con Docker

Ho preparato un ambiente Docker per evitare dipendenze sul sistema host.

```bash
make test   # esegue i test
make dev    # shell interattiva dentro il container
make demo   # demo con drift simulato (modifica /etc/hosts, aggiunge utente, apre porta)
```

oppure direttamente:

```bash
docker compose run --rm test
docker compose run --rm dev
docker compose run --rm dev sh -lc "bash scripts/demo_drift.sh"
```

## Provisioning con Ansible

Il playbook `provision/deploy.yml` installa sysaudit su una macchina remota e configura uno snapshot giornaliero via cron.

```bash
ansible-playbook -i provision/inventory.ini provision/deploy.yml
```

L'inventory di default punta a `localhost` via connessione locale, quindi si può testare anche senza macchine remote.

## Struttura

```
scripts/
  collect.sh      bash, raccolta dati
  snapshot.py     parsing + salvataggio JSON
  diff.py         confronto tra snapshot
provision/
  deploy.yml      playbook Ansible
  inventory.ini   inventory di esempio
tests/
  test_diff.py    unit test sulla logica di diff
  test_snapsht.py unit test sulla generazione degli snapshot
snapshots/        cartella per salvataggio snapshot (gitignored)
```

## Requisiti

- Linux (testato su Ubuntu 22.04)
- Python 3.8+
- Docker (per i test e la demo)
- Ansible (opzionale, solo per il provisioning)
