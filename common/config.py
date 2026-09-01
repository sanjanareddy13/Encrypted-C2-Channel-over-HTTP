"""
Shared configuration for the Encrypted C2 Channel project.
Both the server and the agent import settings from here.
"""

# ===============================
# AES Encryption Configuration
# ===============================

import os

AES_KEY = os.getenv(
    "AES_KEY",
    "0123456789ABCDEF0123456789ABCDEF"
).encode()

# ===============================
# Agent Configuration
# ===============================

BEACON_INTERVAL = 10

# ±20% jitter
JITTER_MIN = 0.8
JITTER_MAX = 1.2

# ===============================
# Detection Configuration
# ===============================

BEACON_HISTORY_SIZE = 20

SUSPICIOUS_STD_THRESHOLD = 0.5
