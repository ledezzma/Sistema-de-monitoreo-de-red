import socket #obtener ip local
import ipaddress #validar ip
from concurrent.futures import ThreadPoolExecutor #ejecutar funciones en paralelo
from scapy.all import ARP, Ether, srp #escaneo ARP
from mac_vendor_lookup import MacLookup #fabricante por MAC
from monitoreo import ping #módulo 3, ya no vive aquí


#obtener la IP local
def obtener_ip_local():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


def obtener_rango_red(ip_local, netmask="255.255.255.0"):
    interface = ipaddress.IPv4Interface(f"{ip_local}/{netmask}")
    network = interface.network
    return str(network)  # ahora regresamos el CIDR completo, ej "192.168.1.0/24"


def hostname(ip):
    try:
        nombre = socket.gethostbyaddr(ip)[0]
    except (socket.herror, socket.gaierror):
        nombre = "Desconocido o Privado"
    return nombre

def escanear_por_arp(rango_red):

    arp = ARP(pdst=rango_red)
    ether = Ether(dst="ff:ff:ff:ff:ff:ff")
    paquete = ether / arp

    resultado = srp(paquete, timeout=3, verbose=0)[0]

    mac_lookup = MacLookup()
    dispositivos_arp = {}

    for enviado, recibido in resultado:
        ip = recibido.psrc
        mac = recibido.hwsrc
        try:
            fabricante = mac_lookup.lookup(mac)
        except Exception:
            fabricante = "Desconocido"

        dispositivos_arp[ip] = {
            "mac": mac,
            "fabricante": fabricante
        }

    return dispositivos_arp


def escanear_dispositivos(maximos_hilos=30):
    """
    Combina ARP (MAC + fabricante) con ping (latencia + pérdida) y hostname (DNS reverso).
    """
    ip_local = obtener_ip_local()
    rango = obtener_rango_red(ip_local)

    # Primero, descubrimos qué hay en la red vía ARP
    info_arp = escanear_por_arp(rango)

    dispositivos_activos = []

    def probar_ip(ip):
        resultado = ping(ip)
        if resultado["available"]:
            resultado["hostname"] = hostname(ip)
            # Le agregamos MAC y fabricante si el ARP los detectó
            datos_arp = info_arp.get(ip, {"mac": "Desconocida", "fabricante": "Desconocido"})
            resultado["mac"] = datos_arp["mac"]
            resultado["fabricante"] = datos_arp["fabricante"]
            dispositivos_activos.append(resultado)

    ips_a_probar = list(info_arp.keys())

    with ThreadPoolExecutor(max_workers=maximos_hilos) as executor:
        executor.map(probar_ip, ips_a_probar)

    return dispositivos_activos


if __name__ == "__main__":
    print("IP local:", obtener_ip_local())
    dispositivos = escanear_dispositivos()
    print(f"Se encontraron {len(dispositivos)} dispositivos activos en la red:")
    print("\n")
    for dispositivo in dispositivos:
        print(f"IP: {dispositivo['host']}, MAC: {dispositivo['mac']}, \n"
              f"Fabricante: {dispositivo['fabricante']},\n Hostname: {dispositivo['hostname']}, \n"
              f"Latencia: {dispositivo['latency_ms']} ms, Pérdida: {dispositivo['packet_loss']}% \n",
              )
