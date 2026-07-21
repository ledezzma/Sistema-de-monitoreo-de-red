import icmplib #ping
import speedtest #velocidad de internet
import datetime #fecha y hora
import socket #obtener ip local
import ipaddress #validar ip
from concurrent.futures import ThreadPoolExecutor #ejecutar funciones en paralelo


#hacer ping al host
def ping(host = "8.8.8.8"):
    try:
        response = icmplib.ping(host, count=4, interval=0.5)
        return {
            "host": host,
            "latency_ms": round(response.avg_rtt, 2),
            "packet_loss": response.packet_loss,
            "available": response.is_alive   
        }
    
    except Exception as e:
        return {
            "host": host,
            "latency_ms": None,
            "packet_loss": 100,
            "available": False,
            "error": str(e)
        }
        #print("Ping a", host, ":", response.avg_rtt, "ms, pérdida de paquetes:", response.packet_loss, "%, disponible:", response.is_alive)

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


def obtener_rango_red(ip_local, netmask = "255.255.255.0"):
    interface = ipaddress.IPv4Interface(f"{ip_local}/{netmask}")
    network = interface.network

    return[str(ip) for ip in network.hosts()]

def escanear_dispositivos(maximos_hilos = 30):
    ip_local = obtener_ip_local()
    rango = obtener_rango_red(ip_local)
    dispositivos_activos = []

    def probar_ip(ip):
        resultado = ping(ip)
        if resultado["available"]:
            dispositivos_activos.append(resultado)
    
    with ThreadPoolExecutor(max_workers=maximos_hilos) as executor:
        executor.map(probar_ip, rango)

    return dispositivos_activos



if __name__ == "__main__":
    print("IP local:", obtener_ip_local())

    dispositivos = escanear_dispositivos()
    print(f"Se encontraron {len(dispositivos)} dispositivos activos en la red:")
    for dispositivo in dispositivos:
        print(f"IP: {dispositivo['host']}, Latencia: {dispositivo['latency_ms']} ms, Pérdida de paquetes: {dispositivo['packet_loss']}%")