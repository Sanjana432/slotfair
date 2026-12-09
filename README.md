# SlotFair

SlotFair is a waitlist dispatch engine for cancelled appointments. It filters candidates by service type and time window, then offers the vacancy in request arrival order. It uses fictional appointment IDs.

~~~sh
python -m unittest discover -v
python app.py
~~~

Open http://127.0.0.1:8094 and replay a late response with a 10-minute deadline. The first offer expires at minute 20. The next eligible request books the first slot, while the oldest request books the compatible second slot. Select an early or declined response to see the audit trail change.

The replay creates a fresh SQLite database for each run. The engine also accepts a file path. A concurrent test opens two independent connections against the same file. BEGIN IMMEDIATE serializes claims, and partial unique indexes guarantee one active offer or booking per slot and per request. Response processing expires outstanding offers before applying a reply. Repeated replies return the original terminal state.

The allocation policy prioritizes arrival time within the compatible subset. It uses integer simulation minutes. A real deployment would need a persistent notification outbox, authenticated booking links, and service-specific scheduling policies. The [FHIR appointment resource](https://hl7.org/fhir/R5/appointment.html) documents related scheduling states. This project uses its own data model.
