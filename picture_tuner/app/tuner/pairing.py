"""Finding a TV in the home network and asking it for permission."""
import asyncio
import ipaddress
import logging
import socket
import ssl

from .tv import TV, TV_PORT, closed_by_tv, connect_new, key_refused, port_open, real_client, unsigned, unsigned_mark

log = logging.getLogger("tuner")

PAIR_SECONDS = 90
BUSY_RETRIES, BUSY_PAUSE = 4, 15  # the pause is long on purpose: asking often makes a busy TV refuse for longer


class PairError(Exception):
    """code: what the page says about it: "silent", "busy", "timeout" or "refused"."""

    def __init__(self, code, text):
        super().__init__(text)
        self.code = code


def own_address():
    """This computer's address in the home network. Nothing is sent: connecting a UDP socket only picks a route."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 9))
            return s.getsockname()[0]
        except OSError:
            return None


async def is_lg(ip, port=TV_PORT):
    """Whether an LG TV answers there: its certificate names LG Electronics. Other programs use this port too."""
    context = ssl.create_default_context()
    context.check_hostname, context.verify_mode = False, ssl.CERT_NONE  # the TV signs its own; it is only read here
    for _ in range(2):  # a TV sometimes leaves the first connection without an answer
        try:
            _, writer = await asyncio.wait_for(asyncio.open_connection(ip, port, ssl=context), 4)
        except asyncio.TimeoutError:
            continue
        except OSError:
            return False
        certificate = writer.get_extra_info("ssl_object").getpeercert(binary_form=True)
        writer.close()
        return b"LG Electronics" in (certificate or b"")
    return False


async def scan(addresses, answers=port_open, lg=is_lg):
    """LG TVs that are on, among the 254 addresses around each of these. The TV's own announcements do not reach a
    container, so each address is asked once whether the TV's port is open."""
    networks = {ipaddress.ip_network(f"{a}/24", strict=False) for a in addresses}
    ips = [str(ip) for net in sorted(networks) for ip in net.hosts() if str(ip) not in addresses]
    there = await asyncio.gather(*(answers(ip) for ip in ips))
    ips = [ip for ip, yes in zip(ips, there) if yes]
    return [ip for ip, yes in zip(ips, await asyncio.gather(*map(lg, ips))) if yes]


async def pair(ip, key_file, old_ip=None, make_client=real_client, answers=port_open):
    """Connects, and waits for the person to press Accept on the TV where it has not been asked yet, or has forgotten it.
    old_ip: where this TV was before; it still knows the key from there, so it need not ask again."""
    if not await answers(ip):
        raise PairError("silent", f"{ip} does not answer")
    client = await make_client(ip, key_file)
    borrowed = None
    if old_ip and old_ip != ip and not client.is_registered():
        borrowed = client.client_key = await client.storage.get_key(old_ip)
        if await client.storage.get_key(unsigned_mark(old_ip)):
            client.manifest = unsigned(client.manifest)
    known = client.is_registered()
    try:
        await _connect(client, ip)
        if known:
            try:
                await client.get_power_state()
            except Exception as e:
                if not key_refused(e):
                    raise
                log.info("the TV does not know this app any more")
                await client.disconnect()
                borrowed = client.client_key = None  # the saved one stays until there is a new one
                await _connect(client, ip)
        if not client.is_registered():
            raise PairError("refused", "no key received")
        if borrowed:
            await client.storage.set_key(ip, borrowed)
            if "signed" not in client.manifest:
                await client.storage.set_key(unsigned_mark(ip), True)
        return await TV._about(client)
    finally:
        if client.is_connected():
            await client.disconnect()
        if key_file.exists():
            key_file.chmod(0o600)  # whoever has this file can control the TV


async def _connect(client, ip):
    for attempt in range(BUSY_RETRIES + 1):
        try:
            return await asyncio.wait_for(connect_new(client, ip), PAIR_SECONDS)
        except asyncio.TimeoutError:
            raise PairError("timeout", "nobody accepted the request on the TV in time") from None
        except Exception as e:
            if not closed_by_tv(e):
                raise PairError("refused", f"the TV did not allow the connection: {e or type(e).__name__}") from None
            if attempt == BUSY_RETRIES:
                raise PairError("busy", "the TV is in standby or busy") from None
            log.info("the TV is in standby or busy; trying again in %s seconds", BUSY_PAUSE)
            await asyncio.sleep(BUSY_PAUSE)
