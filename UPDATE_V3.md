# Structure Engine V3

Questa modifica introduce:

- distinzione tra BOS e CHOCH;
- stato della struttura esplicito;
- campi `structure_event` e `choch` nei segnali;
- test automatici di base;
- nessun cambiamento al motore ordini: il progetto resta research-only.

## Installazione test

```bat
pip install -r requirements-dev.txt
pytest -q
```

## Nota critica

Il CHOCH richiede un `previous_trend` affidabile. Nella prossima modifica
verrà mantenuto lo stato per simbolo/timeframe invece di inferirlo da una
singola finestra.
