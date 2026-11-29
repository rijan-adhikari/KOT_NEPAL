# LAN deployment notes

## Intended topology
One always-on computer (mini PC, desktop or laptop) runs Docker Compose and PostgreSQL. Waiter tablets, cashier PCs and kitchen display devices connect to that server over the restaurant's trusted Wi-Fi/Ethernet network.

## Addressing
Reserve a DHCP address for the server in the router, e.g. 192.168.1.50. Configure client devices to use `http://192.168.1.50:8000`. Do not assume this example address is the restaurant's actual network.

## Network safety
- Keep PostgreSQL port 5432 private to the Docker network; do not publish it to the LAN.
- Allow API access only from the trusted restaurant LAN using the host firewall.
- Do not port-forward the API or database from the internet.
- Change all sample passwords before first startup.
- Add authentication, authorization, TLS strategy and encrypted backups before production use.

## Availability
The API and database currently require the local server to be running. Internet loss does not interrupt devices on the same LAN, but server or power failure does. Use a UPS and scheduled database backups before real service.
