"""Plain-English descriptions of NSL-KDD attack types, connection flags and features.

Used by the dashboard to explain what an incident actually is. Descriptions follow the DARPA 1998/1999
intrusion-detection evaluation attack documentation (MIT Lincoln Laboratory).
"""

ATTACK_INFO = {
    "normal": "Legitimate network traffic — no attack.",
    # DoS
    "back": "Denial of service against an Apache web server using requests with thousands of slashes, "
            "which make the server slow down.",
    "land": "Denial of service: a spoofed packet whose source and destination address/port are identical, "
            "which crashes some TCP/IP stacks.",
    "neptune": "SYN-flood denial of service: floods a host with half-open TCP connections so it cannot "
               "accept real ones.",
    "pod": "'Ping of death': an oversized ICMP packet that crashes vulnerable systems.",
    "smurf": "ICMP echo-reply flood: pings sent to a broadcast address with the victim's spoofed address, "
             "so many machines reply to the victim at once.",
    "teardrop": "Denial of service using overlapping IP fragments that crash the victim's packet "
                "reassembly.",
    "apache2": "Denial of service against Apache by sending requests with very many headers.",
    "mailbomb": "Denial of service by flooding a mail server with a huge number of messages.",
    "processtable": "Denial of service that fills the server's process table with long-lived connections.",
    "udpstorm": "Denial of service that creates an endless UDP echo/chargen loop between two services.",
    # Probe
    "satan": "Reconnaissance with the SATAN vulnerability scanner — probes a host for known weaknesses.",
    "ipsweep": "Reconnaissance: a ping sweep to discover which machines on a network are alive.",
    "nmap": "Reconnaissance with the nmap port scanner to map open ports and services.",
    "portsweep": "Reconnaissance: scanning many ports to find which services are listening.",
    "mscan": "Reconnaissance with mscan, which scans many hosts for multiple known vulnerabilities.",
    "saint": "Reconnaissance with the SAINT vulnerability scanner (successor to SATAN).",
    # R2L
    "ftp_write": "Remote access: abuses a writable anonymous FTP area to plant files (e.g. .rhosts) that "
                 "later give the attacker a login.",
    "guess_passwd": "Remote access by repeatedly guessing passwords (e.g. over telnet).",
    "imap": "Remote access via a buffer overflow in the IMAP mail server, giving root on the target.",
    "multihop": "Remote access that hops through several compromised machines to reach the target.",
    "phf": "Remote access by exploiting the vulnerable 'phf' CGI script to run commands on a web server.",
    "spy": "Long-term covert access used to quietly monitor a system.",
    "warezclient": "Remote access misuse: downloading illegal software ('warez') that an attacker previously "
                   "uploaded to an anonymous FTP server — the server is being used as a distribution point.",
    "warezmaster": "Remote access misuse: uploading illegal software ('warez') to an anonymous FTP server so "
                   "others can download it.",
    "named": "Remote access via a buffer overflow in the DNS server (BIND 'named').",
    "sendmail": "Remote access via a buffer overflow in the sendmail mail server.",
    "snmpgetattack": "Remote access: reads device information using a guessed SNMP community string. The "
                     "traffic looks exactly like normal SNMP monitoring, which makes it very hard to detect.",
    "snmpguess": "Remote access: guessing SNMP community strings (passwords) to gain control of network devices.",
    "xlock": "Remote access: tricks a user with a fake screen-lock to capture their password.",
    "xsnoop": "Remote access: captures keystrokes from an unprotected X-Window display.",
    "worm": "A self-propagating program that spreads from machine to machine.",
    # U2R
    "buffer_overflow": "Privilege escalation: overflows a program's buffer to obtain a root (administrator) shell.",
    "loadmodule": "Privilege escalation by exploiting the 'loadmodule' program to become root.",
    "perl": "Privilege escalation by exploiting a bug in a setuid perl interpreter to become root.",
    "rootkit": "Installs tools that hide the attacker's root access and activity.",
    "httptunnel": "Hides covert command traffic inside ordinary-looking HTTP connections.",
    "ps": "Privilege escalation through a race condition in the 'ps' program.",
    "sqlattack": "Privilege escalation by exploiting a database (SQL) server.",
    "xterm": "Privilege escalation via a buffer overflow in xterm.",
}

CATEGORY_INFO = {
    "normal": "Normal traffic",
    "DoS": "Denial of Service — making a service unavailable",
    "Probe": "Probe — reconnaissance / scanning",
    "R2L": "Remote to Local — an outsider gaining access to a machine",
    "U2R": "User to Root — a user escalating to administrator privileges",
}

FLAG_INFO = {
    "SF": "normal connection: established and closed properly",
    "S0": "connection attempt with no reply (typical of SYN floods and scans)",
    "REJ": "connection attempt rejected",
    "RSTO": "connection reset (aborted) by the originator",
    "RSTR": "connection reset (aborted) by the responder",
    "RSTOS0": "originator sent a SYN then a reset, no reply seen",
    "S1": "established, not closed",
    "S2": "established, originator closed, no reply from responder",
    "S3": "established, responder closed, no reply from originator",
    "SH": "originator sent a SYN then a FIN, no reply (half-open)",
    "OTH": "no SYN seen, just midstream traffic",
}

FAMILIES = {
    "Basic connection": ["duration", "protocol_type", "service", "flag", "src_bytes", "dst_bytes", "land",
                         "wrong_fragment", "urgent"],
    "Content (inside the session)": ["hot", "num_failed_logins", "logged_in", "num_compromised", "root_shell",
                                     "su_attempted", "num_root", "num_file_creations", "num_shells",
                                     "num_access_files", "num_outbound_cmds", "is_host_login", "is_guest_login"],
    "Traffic: same host/service, last 2 s": ["count", "srv_count", "serror_rate", "srv_serror_rate", "rerror_rate",
                                             "srv_rerror_rate", "same_srv_rate", "diff_srv_rate",
                                             "srv_diff_host_rate"],
    "Host: last 100 connections to this host": ["dst_host_count", "dst_host_srv_count", "dst_host_same_srv_rate",
                                                "dst_host_diff_srv_rate", "dst_host_same_src_port_rate",
                                                "dst_host_srv_diff_host_rate", "dst_host_serror_rate",
                                                "dst_host_srv_serror_rate", "dst_host_rerror_rate",
                                                "dst_host_srv_rerror_rate"],
}

FEATURE_INFO = {
    "duration": "Length of the connection (seconds)",
    "protocol_type": "Transport protocol (tcp / udp / icmp)",
    "service": "Network service at the destination (http, ftp, smtp, private…)",
    "flag": "Final status of the connection",
    "src_bytes": "Bytes sent from source to destination",
    "dst_bytes": "Bytes sent back from destination to source",
    "land": "1 if source and destination address/port are identical",
    "wrong_fragment": "Number of malformed packet fragments",
    "urgent": "Number of urgent packets",
    "hot": "Number of 'hot' indicators (system directories, program creation/execution)",
    "num_failed_logins": "Failed login attempts",
    "logged_in": "1 if a login succeeded",
    "num_compromised": "Number of 'compromised' conditions",
    "root_shell": "1 if a root shell was obtained",
    "su_attempted": "1 if 'su root' was attempted",
    "num_root": "Number of root accesses",
    "num_file_creations": "Files created",
    "num_shells": "Shell prompts opened",
    "num_access_files": "Operations on access-control files",
    "num_outbound_cmds": "Outbound FTP commands (always 0 in this dataset)",
    "is_host_login": "1 if the login is on the 'host' list",
    "is_guest_login": "1 if it was a guest / anonymous login",
    "count": "Connections to the same host in the past 2 s",
    "srv_count": "Connections to the same service in the past 2 s",
    "serror_rate": "Share of those same-host connections with SYN errors",
    "srv_serror_rate": "Share of same-service connections with SYN errors",
    "rerror_rate": "Share of same-host connections that were rejected",
    "srv_rerror_rate": "Share of same-service connections that were rejected",
    "same_srv_rate": "Share of same-host connections to the same service",
    "diff_srv_rate": "Share of same-host connections to different services",
    "srv_diff_host_rate": "Share of same-service connections to different hosts",
    "dst_host_count": "Connections to this destination host (of the last 100)",
    "dst_host_srv_count": "Of those, connections to the same service",
    "dst_host_same_srv_rate": "Share to the same service",
    "dst_host_diff_srv_rate": "Share to different services",
    "dst_host_same_src_port_rate": "Share from the same source port",
    "dst_host_srv_diff_host_rate": "Share of same-service connections from different hosts",
    "dst_host_serror_rate": "Share with SYN errors",
    "dst_host_srv_serror_rate": "Share of same-service connections with SYN errors",
    "dst_host_rerror_rate": "Share that were rejected",
    "dst_host_srv_rerror_rate": "Share of same-service connections that were rejected",
}


def source_location(incident_id: str) -> str:
    """INC-000123 is row 123 (0-based) of KDDTrain+.txt, i.e. line 124 of the file; NOV- ids come from KDDTest+."""
    prefix, num = incident_id.split("-")
    n = int(num)
    fname = "KDDTrain+.txt" if prefix == "INC" else "KDDTest+.txt"
    return f"Row {n:,} of data/raw/{fname} (line {n + 1:,} of the file)"


def plain_summary(r) -> str:
    """One readable sentence describing the connection record."""
    login = "login succeeded" if r["logged_in"] == 1 else "no successful login"
    if r["is_guest_login"] == 1:
        login += " (as a guest / anonymous user)"
    parts = [f"A {int(r['duration']):,}-second {r['protocol_type'].upper()} connection to the '{r['service']}' service",
             f"status {r['flag']} ({FLAG_INFO.get(r['flag'], 'other')})",
             f"{int(r['src_bytes']):,} bytes sent and {int(r['dst_bytes']):,} received",
             login]
    extras = []
    for col, text in [("hot", "'hot' indicators"), ("num_failed_logins", "failed logins"),
                      ("wrong_fragment", "malformed fragments"), ("num_file_creations", "files created"),
                      ("root_shell", "root shell obtained")]:
        if r[col]:
            extras.append(f"{int(r[col])} {text}")
    if extras:
        parts.append(", ".join(extras))
    parts.append(f"{int(r['count'])} connections to the same host in the previous 2 seconds")
    return "; ".join(parts) + "."

# One-line plain meanings for tables (what an analyst needs at a glance).
ATTACK_SHORT = {
    "normal": "No attack — ordinary traffic",
    "back": "Crashes a web server with malformed requests (DoS)",
    "land": "Spoofed packet that makes a computer talk to itself and crash (DoS)",
    "neptune": "SYN flood — overwhelms a server with fake connection requests (DoS)",
    "pod": "Ping of death — an oversized ping that crashes the target (DoS)",
    "smurf": "Ping flood amplified through a whole network (DoS)",
    "teardrop": "Broken, overlapping packet fragments that crash the target (DoS)",
    "apache2": "Overloads an Apache web server with huge requests (DoS)",
    "mailbomb": "Floods a mail server with messages (DoS)",
    "processtable": "Ties up all of a server's processes (DoS)",
    "udpstorm": "Endless UDP echo loop that jams the network (DoS)",
    "satan": "Scanner looking for security holes (reconnaissance)",
    "ipsweep": "Pings many addresses to find live computers (reconnaissance)",
    "nmap": "Port scan to map open services (reconnaissance)",
    "portsweep": "Scans many ports to find running services (reconnaissance)",
    "mscan": "Scans many machines for known weaknesses (reconnaissance)",
    "saint": "Vulnerability scanner (reconnaissance)",
    "ftp_write": "Plants files via anonymous FTP to get a login (break-in)",
    "guess_passwd": "Repeated password guessing (break-in)",
    "imap": "Exploits the mail server to get admin access (break-in)",
    "multihop": "Breaks in by hopping through other hacked machines (break-in)",
    "phf": "Exploits a web script to run commands (break-in)",
    "spy": "Hidden long-term spying on a system (break-in)",
    "warezclient": "Downloads pirated software an attacker hid on an FTP server (misuse)",
    "warezmaster": "Uploads pirated software to an FTP server (misuse)",
    "named": "Exploits the DNS server to get access (break-in)",
    "sendmail": "Exploits the mail server to get access (break-in)",
    "snmpgetattack": "Reads network devices with a guessed password; looks like normal traffic (break-in)",
    "snmpguess": "Guesses network-device passwords (break-in)",
    "xlock": "Fake lock screen that steals a password (break-in)",
    "xsnoop": "Records keystrokes from an open display (break-in)",
    "worm": "Self-spreading malicious program",
    "buffer_overflow": "Overflows a program to become administrator (privilege escalation)",
    "loadmodule": "Abuses a system program to become administrator (privilege escalation)",
    "perl": "Abuses a perl bug to become administrator (privilege escalation)",
    "rootkit": "Hides an attacker's admin access (privilege escalation)",
    "httptunnel": "Hides attacker commands inside web traffic",
    "ps": "Abuses the 'ps' program to become administrator (privilege escalation)",
    "sqlattack": "Abuses a database to gain higher privileges",
    "xterm": "Abuses the terminal program to become administrator (privilege escalation)",
}
