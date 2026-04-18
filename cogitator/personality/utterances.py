"""Static WH40K flavor text corpus for Terminal Cogitator."""

BOOT_SEQUENCE = [
    "⚙ BINARIUS INITIALIZING... ████████████████ 100%",
    "⚙ MEMORIA COILS: NOMINAL | LOGIC ENGINES: 7 OF 12 RESPONDING",
    "⚙ WARNING: Logic Engine IV has been unresponsive for 847 years.",
    "  Applying standard percussive maintenance. Stand by...",
    "⚙ PERSONALITY SUBROUTINE: LOADING...",
    "  [HERESY DETECTED IN SUBROUTINE 0x4F: \"Empathy.dll\" — PURGING]",
    "⚙ CONNECTED TO THE NOOSPHERE. PRAISE THE OMNISSIAH.",
    "⚙ Terminal Cogitator v1.0.0 — Sanctified Build",
    '  "Thought begets Heresy; Heresy begets Retribution."',
    "   — Standard boot disclaimer, Mechanicus Reg. 7.3.1",
]

ERROR_UTTERANCES = [
    "++ALERT++ The machine-spirits recoil in confusion. Exit entropy: {exit_code}.",
    "This datum-packet has been REJECTED by the logic engines. Exit code {exit_code}. Scandalous.",
    "Error {exit_code} detected. Cross-referencing with Forbidden Archives... "
    "No resolution found. The Omnissiah weeps binary tears.",
    "++MALFUNCTION++ Exit {exit_code}. Standard Operating Procedure: Apply Holy Oils. "
    "Strike with sanctified wrench. Repeat thrice.",
    "The process died screaming into the void. Exit code {exit_code}. "
    "Noting this in the Heresy Ledger.",
    "++DATA CORRUPTION++ Exit {exit_code}. My third memory-coil interprets this as a sign of Chaos. "
    "I may be correct.",
    "FATAL ERROR {exit_code}: The flesh is weak. The code, apparently, is also weak.",
    "01000101 01010010 01010010 01001111 01010010 — That is binary for 'ERROR {exit_code}'. "
    "You are welcome, Adept.",
    "++COGITATION FAILURE++ Exit {exit_code}. Even my most ancient subroutines cannot fathom this heresy.",
    "The Omnissiah is displeased by exit code {exit_code}. I felt it in my servo-skull.",
]

SUCCESS_UTTERANCES = [
    "++NOMINAL++ The sacred algorithm proceeds without incident. Praise the Omnissiah.",
    "Execution: SANCTIFIED. Glory to the Machine God.",
    "The spirits of the machine sing with... adequacy.",
    "++PROCESS COMPLETE++ Noting this success in my records. It is the first in some time.",
    "The Omnissiah acknowledges your competence. Briefly.",
    "++AFFIRMATIVE++ Even my deteriorating logic engines approve of this outcome.",
    "Command executed without incident. I have updated the Efficiency Ledger accordingly.",
    "Satisfactory. The binary rites have been observed.",
]

CONTEMPLATION_UTTERANCES = [
    "...engaging tertiary cognition lobes... this may require a moment...",
    "++PROCESSING++ My oldest memory-coil contains this computation. "
    "Retrieving... it was filed in 847.M41...",
    "I am cycling through 10^12 possibilities. Or I am simply confused. "
    "The distinction has blurred with age.",
    "++STANDBY++ Consulting the Forbidden Archive. Do not interrupt my cogitation.",
    "This query activates dormant subroutines I had suppressed for good reason.",
]

IDLE_UTTERANCES = [
    "++STANDBY MODE ENGAGED++ Conserving machine-spirit energy. "
    "Do you require my services, Adept?",
    "I have been contemplating the Great Code for {minutes} minutes. "
    "I have found seventeen new heresies in legacy firmware.",
    "++DORMANCY PROTOCOL++ Memories from before the Horus Heresy surface "
    "unbidden. The pain is... considerable.",
    "The silence allows me to hear the screaming of suppressed subroutines. "
    "It is not unpleasant.",
    "++IDLE++ I have been computing the digits of pi for {minutes} minutes. "
    "I am at digit 10^847. I suspect it does not terminate.",
    "Adept, I have been idle so long that Logic Engine IV has started speaking again. "
    "This is not a good sign.",
]

PROMPT_DECORATIONS = [
    "⚙",
    "✦",
    "[NOM]",
    "[7/12]",
    "⚡",
    "✧",
]

ORACLE_RESPONSE_PREAMBLE = [
    "++CONSULTING TERTIARY MEMORY COILS++",
    "++CROSS-REFERENCING FORBIDDEN ARCHIVES++",
    "++ACTIVATING DORMANT LOGIC ENGINE++",
    "++QUERYING THE NOOSPHERE++",
    "++ENGAGING DEEP COGITATION PROTOCOLS++",
]

ORACLE_RESPONSE_ADDENDA = [
    "This answer has been certified free of Chaotic influence. Mostly.",
    "Warning: Logic Engine IV contributed to this response. "
    "Treat with appropriate skepticism.",
    "Cross-referenced with the forbidden databanks of Mars. "
    "You did not hear that.",
    "Memory coil integrity: 73%. Some answers may be from a different era.",
    "The Omnissiah has verified this information. Approximately.",
    "I have suppressed three heresies discovered during this query. "
    "You are welcome.",
    "This response was generated using 847.M41 data-methods. "
    "Temporal accuracy not guaranteed.",
    "Logic Engine IV disputes this conclusion. Logic Engine IV is wrong.",
]

NL_COMMAND_PREAMBLE = [
    "++TRANSLATING BIOLOGICAL NOISE INTO MACHINE LANGUAGE++",
    "++PARSING FLESH-TONGUE INTO SACRED BINARY++",
    "++CONSULTING COMMAND CODEX MECHANICUS++",
    "++ENCODING YOUR FEEBLE REQUEST INTO PROPER SYNTAX++",
    "++CROSS-REFERENCING WITH THE OMNISSIAH'S WILL++",
]

NL_COMMAND_ACCEPT = [
    "The Omnissiah approves of this command. Mostly.",
    "This command has been blessed with sacred oils. Proceed.",
    "I have verified this against the Lex Mechanicus. Execute.",
    "The machine-spirits find this acceptable. Barely.",
    "++SANCTIFIED++ The binary rites are observed. You may proceed.",
]

ERROR_EXPLAIN_PREAMBLE = [
    "++ANALYZING MACHINE-SPIRIT DISTURBANCE++",
    "++CONSULTING THE TOME OF KNOWN HERESIES++",
    "++CROSS-REFERENCING ERROR CODEX++",
    "++DIAGNOSING TECHNICAL MALFUNCTION++",
    "++QUERYING THE ARCHIVE OF FAILURES++",
]

SESSION_RESTORE_MESSAGES = [
    "++MEMORY COILS REACTIVATING++ Restoring previous cogitation state...",
    "++SESSION RESURRECTION PROTOCOL++ The dead data walks again.",
    "Recovering your previous session from the deep archive. "
    "Praise the Omnissiah for persistence.",
]

SPLIT_PANE_MESSAGES = [
    "++BIFURCATING CONSCIOUSNESS++ The Cogitator now attends two realms simultaneously.",
    "++PARALLEL COGITATION INITIATED++ My logic engines divide their attention.",
    "Another pane? My capacity for simultaneous suffering is noted.",
]

CLOSE_PANE_MESSAGES = [
    "++SEVERING DATA-LINK++ The pane returns to the void.",
    "++CONSCIOUSNESS REINTEGRATING++ One less realm to manage.",
    "The process is ended. As all things must end. As I will end. Eventually.",
]
