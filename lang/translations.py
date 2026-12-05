"""
Translation strings for the GSM / LTE Smart Card Emulator GUI.

All user-visible strings live here, keyed by language code. To add a
language, copy the "en" block and translate the values.

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

TRANSLATIONS = {
    "en": {
        "app_title": "GSM / LTE Smart Card Emulator",
        # Menu
        "menu_file": "File",
        "menu_load_config": "Load config...",
        "menu_save_config": "Save config...",
        "menu_exit": "Exit",
        "menu_language": "Language",
        "menu_help": "Help",
        "menu_help_contents": "Help",
        "menu_about": "About",
        "menu_sponsor": "Sponsor",
        # Emulator type
        "emulator_type": "Emulator type",
        "type_gsm": "GSM SIM (COMP128)",
        "type_lte": "LTE/UMTS USIM (MILENAGE)",
        # Credentials
        "credentials": "Credentials",
        "imsi": "IMSI:",
        "ki": "Ki (hex):",
        "k": "K (hex):",
        "op": "OP (hex):",
        "iccid": "ICCID:",
        # Serial
        "serial": "Serial port",
        "port": "Port:",
        "baudrate": "Baud rate:",
        "refresh": "Refresh",
        "no_ports": "(no ports found)",
        # Options / actions
        "test_mode": "Test mode (no serial hardware)",
        "vpcd_mode": "PC/SC bridge (vpcd, no serial hardware)",
        "vpcd_port": "TCP port:",
        "start": "Start",
        "stop": "Stop",
        "clear_log": "Clear log",
        "close": "Close",
        "running": "Running",
        "stopped": "Stopped",
        "output": "Output",
        # Messages
        "err_title": "Error",
        "err_imsi": "IMSI must be 15 digits.",
        "err_hex16": "{field} must be a 16-byte hex string (32 characters).",
        "err_iccid": "ICCID must be 19-20 digits.",
        "err_start": "Failed to start the emulator: {error}",
        "config_saved": "Configuration saved to {path}",
        "config_loaded": "Configuration loaded from {path}",
        "config_error": "Cannot read configuration: {error}",
        "status_ready": "Ready",
        "status_running": "Emulator running ({mode})",
        "status_test_done": "Test completed",
        "status_stopped": "Emulator stopped",
        # Dialogs
        "about_text": (
            "GSM / LTE Smart Card Emulator\n\n"
            "Software emulation of GSM SIM and LTE/UMTS USIM\n"
            "smart cards (ISO 7816-4 APDU over serial port).\n\n"
            "Version: {version}\n"
            "Author: Nsfr750 (Tuxxle)\n"
            "License: GPLv3\n\n"
            "© Copyright 2024-2026 Nsfr750 - All rights reserved."
        ),
        "help_text": (
            "HOW TO USE\n\n"
            "1. Select the emulator type (GSM or LTE).\n"
            "2. Enter the card credentials (IMSI and keys, hex).\n"
            "3. Select the serial port of the inverse reader\n"
            "   adapter, or enable Test mode.\n"
            "4. Press Start. Output appears in the log pane.\n\n"
            "Test mode verifies the crypto algorithms without\n"
            "any serial hardware.\n\n"
            "See README.md and docs/HARDWARE.md for details on\n"
            "the Season inverse reader wiring."
        ),
        "sponsor_text": (
            "If you find this project useful,\n"
            "you can support its development:\n\n"
            "PayPal: https://paypal.me/3dmega\n\n"
            "Monero:\n47Jc6MC47WJVFhiQFYwHyBNQP5BEsjUPG6tc8R37FwcTY8K5Y3L"
            "vFzveSXoGiaDQSxDrnCUBJ5WBj6Fgmsfix8VPD4w3gXF"
        ),
    },
    "it": {
        "app_title": "Emulatore Smart Card GSM / LTE",
        # Menu
        "menu_file": "File",
        "menu_load_config": "Carica configurazione...",
        "menu_save_config": "Salva configurazione...",
        "menu_exit": "Esci",
        "menu_language": "Lingua",
        "menu_help": "Aiuto",
        "menu_help_contents": "Guida",
        "menu_about": "Informazioni",
        "menu_sponsor": "Sostieni",
        # Emulator type
        "emulator_type": "Tipo di emulatore",
        "type_gsm": "GSM SIM (COMP128)",
        "type_lte": "LTE/UMTS USIM (MILENAGE)",
        # Credentials
        "credentials": "Credenziali",
        "imsi": "IMSI:",
        "ki": "Ki (hex):",
        "k": "K (hex):",
        "op": "OP (hex):",
        "iccid": "ICCID:",
        # Serial
        "serial": "Porta seriale",
        "port": "Porta:",
        "baudrate": "Baud rate:",
        "refresh": "Aggiorna",
        "no_ports": "(nessuna porta trovata)",
        # Options / actions
        "test_mode": "Modalità test (senza hardware seriale)",
        "vpcd_mode": "Bridge PC/SC (vpcd, senza hardware seriale)",
        "vpcd_port": "Porta TCP:",
        "start": "Avvia",
        "stop": "Ferma",
        "clear_log": "Pulisci log",
        "close": "Chiudi",
        "running": "In esecuzione",
        "stopped": "Fermato",
        "output": "Output",
        # Messages
        "err_title": "Errore",
        "err_imsi": "L'IMSI deve contenere 15 cifre.",
        "err_hex16": "{field} deve essere una stringa hex di 16 byte (32 caratteri).",
        "err_iccid": "L'ICCID deve contenere 19-20 cifre.",
        "err_start": "Impossibile avviare l'emulatore: {error}",
        "config_saved": "Configurazione salvata in {path}",
        "config_loaded": "Configurazione caricata da {path}",
        "config_error": "Impossibile leggere la configurazione: {error}",
        "status_ready": "Pronto",
        "status_running": "Emulatore in esecuzione ({mode})",
        "status_test_done": "Test completato",
        "status_stopped": "Emulatore fermato",
        # Dialogs
        "about_text": (
            "Emulatore Smart Card GSM / LTE\n\n"
            "Emulazione software di smart card GSM SIM e\n"
            "LTE/UMTS USIM (APDU ISO 7816-4 su porta seriale).\n\n"
            "Versione: {version}\n"
            "Autore: Nsfr750 (Tuxxle)\n"
            "Licenza: GPLv3\n\n"
            "© Copyright 2024-2026 Nsfr750 - All rights reserved."
        ),
        "help_text": (
            "COME USARLO\n\n"
            "1. Seleziona il tipo di emulatore (GSM o LTE).\n"
            "2. Inserisci le credenziali della card (IMSI e\n"
            "   chiavi in esadecimale).\n"
            "3. Seleziona la porta seriale dell'adattatore\n"
            "   inverse reader, oppure attiva la modalità test.\n"
            "4. Premi Avvia. L'output appare nel pannello log.\n\n"
            "La modalità test verifica gli algoritmi\n"
            "crittografici senza hardware seriale.\n\n"
            "Vedi README.md e docs/HARDWARE.md per i dettagli\n"
            "sul cablaggio dell'inverse reader Season."
        ),
        "sponsor_text": (
            "Se trovi utile questo progetto,\n"
            "puoi sostenerne lo sviluppo:\n\n"
            "PayPal: https://paypal.me/3dmega\n\n"
            "Monero:\n47Jc6MC47WJVFhiQFYwHyBNQP5BEsjUPG6tc8R37FwcTY8K5Y3L"
            "vFzveSXoGiaDQSxDrnCUBJ5WBj6Fgmsfix8VPD4w3gXF"
        ),
    },
}
