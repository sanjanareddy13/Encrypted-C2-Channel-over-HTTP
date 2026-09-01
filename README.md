\# Encrypted HTTP Beacon Demonstration



A Python-based cybersecurity demonstration project that shows how periodic

encrypted HTTP communication can be implemented and monitored in an

authorized laboratory environment.



\## Project Overview



The project demonstrates a simplified client-server communication model.



The demo agent periodically sends an encrypted HTTP check-in containing basic

information such as:



\- Agent ID

\- Hostname

\- Operating system/platform

\- Beacon timing



The server decrypts the received payload, stores beacon information in SQLite,

and provides a simple web dashboard for monitoring.



This project is designed for cybersecurity education, testing, and defensive

analysis.



\## Security and Safety



This is a controlled demonstration project.



The public version intentionally does \*\*not\*\* include remote command execution,

persistence mechanisms, credential theft, or other offensive functionality.



The demo agent only sends periodic encrypted check-ins to the local server.



\## Architecture



```text

+-------------------------+

|   Safe Demo Agent       |

|                         |

|  Generate Agent ID      |

|  Collect Demo Metadata  |

|  AES Encrypt Payload    |

|  HTTP POST Check-in     |

+------------+------------+

&#x20;            |

&#x20;            | Encrypted HTTP

&#x20;            v

+-------------------------+

|      Flask Server       |

|                         |

|  Receive Beacon         |

|  Decrypt Payload        |

|  Validate Agent ID      |

|  Store Beacon Data      |

+------------+------------+

&#x20;            |

&#x20;            v

+-------------------------+

|       SQLite DB         |

|                         |

|  Agent Information      |

|  Beacon History         |

|  Timing Statistics      |

+-------------------------+

&#x20;            |

&#x20;            v

+-------------------------+

|    Monitoring Dashboard |

+-------------------------+

