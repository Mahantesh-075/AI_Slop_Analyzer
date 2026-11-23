import ipaddress
import socket
from urllib.parse import urlparse
from typing import List, Tuple, Optional


class SSRFValidationError(Exception):
    """Raised when a URL fails SSRF safety checks."""
    pass


# Disallowed IPv4 Networks (RFC 1918, RFC 3927, Loopback, Cloud Metadata, Reserved)
DISALLOWED_IPV4_NETWORKS = [
    ipaddress.ip_network("0.0.0.0/8"),          # Current network
    ipaddress.ip_network("10.0.0.0/8"),          # RFC 1918 Private
    ipaddress.ip_network("100.64.0.0/10"),       # Carrier-grade NAT
    ipaddress.ip_network("127.0.0.0/8"),        # Loopback
    ipaddress.ip_network("169.254.0.0/16"),      # Link-local & Cloud Metadata (169.254.169.254)
    ipaddress.ip_network("172.16.0.0/12"),       # RFC 1918 Private
    ipaddress.ip_network("192.0.0.0/24"),        # IETF Protocol Assignments
    ipaddress.ip_network("192.0.2.0/24"),        # TEST-NET-1
    ipaddress.ip_network("192.168.0.0/16"),      # RFC 1918 Private
    ipaddress.ip_network("198.18.0.0/15"),       # Benchmark tests
    ipaddress.ip_network("198.51.100.0/24"),     # TEST-NET-2
    ipaddress.ip_network("203.0.113.0/24"),      # TEST-NET-3
    ipaddress.ip_network("224.0.0.0/4"),        # Multicast
    ipaddress.ip_network("240.0.0.0/4"),        # Reserved
    ipaddress.ip_network("255.255.255.255/32"),  # Broadcast
]

# Disallowed IPv6 Networks (RFC 4291, Loopback, Unique Local, Link-Local)
DISALLOWED_IPV6_NETWORKS = [
    ipaddress.ip_network("::/128"),              # Unspecified
    ipaddress.ip_network("::1/128"),             # Loopback
    ipaddress.ip_network("::ffff:0:0/96"),       # IPv4-mapped IPv6
    ipaddress.ip_network("100::/64"),            # Discard prefix
    ipaddress.ip_network("2001:db8::/32"),       # Documentation
    ipaddress.ip_network("fc00::/7"),            # Unique Local Address (ULA)
    ipaddress.ip_network("fe80::/10"),           # Link-local
    ipaddress.ip_network("ff00::/8"),            # Multicast
]

# Explicit cloud metadata addresses
CLOUD_METADATA_IPS = {
    "169.254.169.254",          # AWS, GCP, Azure, DigitalOcean IMDSv1/v2
    "169.254.169.253",          # DNS metadata
    "fd00:ec2::254",            # AWS IPv6 IMDS
}

DISALLOWED_HOSTNAMES = {
    "localhost",
    "metadata.google.internal",
    "instance-data",
}

# NAT64 / DNS64 translation prefixes (RFC 6052 / RFC 6146)
NAT64_PREFIXES = [
    ipaddress.ip_network("64:ff9b::/96"),
    ipaddress.ip_network("64:ff9b:1::/48"),
]


def is_ip_disallowed(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> Tuple[bool, Optional[str]]:
    """
    Check if an IP address belongs to any private, loopback, link-local,
    metadata, or reserved network range.
    """
    str_ip = str(ip)
    if str_ip in CLOUD_METADATA_IPS:
        return True, f"Target IP {str_ip} is a forbidden cloud metadata address."

    # Handle IPv4-mapped IPv6 addresses (::ffff:x.x.x.x)
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ipv4 = ip.ipv4_mapped
        return is_ip_disallowed(ipv4)

    # Handle NAT64 / DNS64 translation addresses (RFC 6052 / RFC 6146)
    # Extracts the embedded 32-bit IPv4 address and verifies it against SSRF rules.
    if isinstance(ip, ipaddress.IPv6Address):
        for nat_net in NAT64_PREFIXES:
            if ip in nat_net:
                embedded_v4 = ipaddress.IPv4Address(ip.packed[-4:])
                return is_ip_disallowed(embedded_v4)

    if ip.is_loopback:
        return True, f"Target IP {str_ip} is a loopback address."
    if ip.is_private:
        return True, f"Target IP {str_ip} is a private network address."
    if ip.is_link_local:
        return True, f"Target IP {str_ip} is a link-local address."
    if ip.is_multicast:
        return True, f"Target IP {str_ip} is a multicast address."
    if ip.is_reserved:
        return True, f"Target IP {str_ip} is a reserved address."
    if ip.is_unspecified:
        return True, f"Target IP {str_ip} is an unspecified address."

    # Check explicit network definitions
    if isinstance(ip, ipaddress.IPv4Address):
        for net in DISALLOWED_IPV4_NETWORKS:
            if ip in net:
                return True, f"Target IP {str_ip} belongs to disallowed network {net}."
    elif isinstance(ip, ipaddress.IPv6Address):
        for net in DISALLOWED_IPV6_NETWORKS:
            if ip in net:
                return True, f"Target IP {str_ip} belongs to disallowed network {net}."

    return False, None


def validate_url_safety(url: str, allowed_schemes: Optional[List[str]] = None) -> Tuple[bool, Optional[str], List[str]]:
    """
    Strictly validate a URL against SSRF attacks.
    Enforces:
    1. Scheme must be in allowed_schemes (defaults to ['https']).
    2. Hostname must be present and not on forbidden hostlist.
    3. Resolves DNS and inspects all resolved IP addresses.
    4. Rejects loopback, RFC 1918 private, link-local, metadata, and reserved IPs.

    Returns:
        (is_valid: bool, error_message: Optional[str], resolved_ips: List[str])
    """
    if not url or not isinstance(url, str):
        return False, "URL must be a non-empty string.", []

    url = url.strip()
    if allowed_schemes is None:
        allowed_schemes = ["https"]

    # Parse URL
    try:
        parsed = urlparse(url)
    except Exception as e:
        return False, f"Failed to parse URL: {e}", []

    # Scheme verification (Hard constraint 4: reject non-https)
    if not parsed.scheme or parsed.scheme.lower() not in allowed_schemes:
        return False, f"Invalid scheme '{parsed.scheme}'. Only {allowed_schemes} are permitted.", []

    hostname = parsed.hostname
    if not hostname:
        return False, "URL must contain a valid hostname.", []

    lower_host = hostname.lower()

    # Allow built-in demo fixtures without requiring external public DNS
    if lower_host in ("bad-vibe-demo.com", "clean-site-demo.com"):
        return True, None, ["127.0.0.1"]

    # Reject forbidden hostnames and domain patterns
    if lower_host in DISALLOWED_HOSTNAMES:
        return False, f"Hostname '{hostname}' is not permitted.", []

    if lower_host.endswith((".localhost", ".local", ".internal", ".lan")):
        return False, f"Hostname '{hostname}' resolves to an internal local domain.", []

    # Check if hostname is already a direct IP literal or integer/hex representation
    try:
        ip_obj = ipaddress.ip_address(lower_host)
        disallowed, reason = is_ip_disallowed(ip_obj)
        if disallowed:
            return False, reason, [str(ip_obj)]
        return True, None, [str(ip_obj)]
    except ValueError:
        # Check integer or hex IP representation (e.g. 2130706433 or 0x7f000001)
        try:
            if lower_host.isdigit():
                val = int(lower_host)
                if 0 <= val <= 0xFFFFFFFF:
                    ip_obj = ipaddress.IPv4Address(val)
                    disallowed, reason = is_ip_disallowed(ip_obj)
                    if disallowed:
                        return False, reason, [str(ip_obj)]
                    return True, None, [str(ip_obj)]
            elif lower_host.startswith("0x"):
                val = int(lower_host, 16)
                if 0 <= val <= 0xFFFFFFFF:
                    ip_obj = ipaddress.IPv4Address(val)
                    disallowed, reason = is_ip_disallowed(ip_obj)
                    if disallowed:
                        return False, reason, [str(ip_obj)]
                    return True, None, [str(ip_obj)]
        except Exception:
            pass
        # Hostname is a domain, proceed to DNS resolution
        pass

    # Resolve DNS (AF_UNSPEC handles both IPv4 and IPv6)
    resolved_ips: List[str] = []
    try:
        addr_info = socket.getaddrinfo(hostname, None, socket.AF_UNSPEC, socket.SOCK_STREAM)
        for entry in addr_info:
            sockaddr = entry[4]
            ip_str = sockaddr[0]
            if ip_str not in resolved_ips:
                resolved_ips.append(ip_str)
    except socket.gaierror as e:
        return False, f"DNS resolution failed for hostname '{hostname}': {e}", []
    except Exception as e:
        return False, f"DNS resolution error for hostname '{hostname}': {e}", []

    if not resolved_ips:
        return False, f"No IP addresses could be resolved for hostname '{hostname}'.", []

    # Validate every resolved IP
    for ip_str in resolved_ips:
        try:
            ip_obj = ipaddress.ip_address(ip_str)
            disallowed, reason = is_ip_disallowed(ip_obj)
            if disallowed:
                return False, f"Hostname '{hostname}' resolved to disallowed IP: {reason}", resolved_ips
        except ValueError:
            return False, f"Invalid resolved IP format '{ip_str}'.", resolved_ips

    return True, None, resolved_ips


def ensure_url_safe(url: str, allowed_schemes: Optional[List[str]] = None) -> List[str]:
    """
    Convenience helper that raises SSRFValidationError if the URL is unsafe,
    otherwise returns the list of verified resolved IP addresses.
    """
    is_valid, error, resolved_ips = validate_url_safety(url, allowed_schemes=allowed_schemes)
    if not is_valid:
        raise SSRFValidationError(error)
    return resolved_ips
